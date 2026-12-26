"""
Outland Mythic dungeon generator (ACF-074, Phase 2).

Outland Heroics are stock content and stay as they are. This adds only the
Mythic difficulty: a third creature_template per creature, copied from its
HEROIC template and made stronger, linked by difficulty_entry_2. It never
writes difficulty_entry_1, a Heroic template or a Normal/Heroic loot table, and
it has its own output file, so the Azeroth clones (random stat rolls) are not
rerolled.

The SQL reads the Heroic rows when it is applied, so it is static and
idempotent: the generator itself only uses the database to check the lists.
"""

import json
from pathlib import Path
from typing import Dict, List

from .common import DATA_DIR, get_db_connection, write_sql_file

OUTPUT_FILENAME = "zz_[AUTO,F-074]_outland_mythic.sql"
DATA_FILE = DATA_DIR / "dungeons_outland_mythic.json"

MIN_LEVEL = 70

# Mythic / Heroic. Same step as the Azeroth clones (middle of the
# HEROIC_STATS and MYTHIC_STATS ranges in heroic.py: boss 8.15/6.15 health and
# 7.0/5.0 damage, elite 4.15/3.15 and 3.0/2.0).
BOSS_HEALTH, BOSS_DAMAGE = 1.32, 1.4
TRASH_HEALTH, TRASH_DAMAGE = 1.32, 1.5

# Tables keyed by the difficulty's own template entry. Without a copy the
# Mythic creature loses that data (reputation, auras, resistances, ...).
CLONE_TABLES = (
    ("creature_template_model", "CreatureID"),
    ("creature_template_addon", "entry"),
    ("creature_template_movement", "CreatureId"),
    ("creature_template_resistance", "CreatureID"),
    ("creature_template_spell", "CreatureID"),
    ("creature_onkill_reputation", "creature_id"),
    ("creature_questitem", "CreatureEntry"),
)

SAI_NORMAL, SAI_HEROIC, SAI_MYTHIC = 0x2, 0x4, 0x8
SAI_ALL_DIFFICULTIES = 0x1E


def load_dungeons() -> Dict:
    data = json.loads(DATA_FILE.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def _clone_rows(table: str, key: str, source: str, new_entry: int) -> List[str]:
    return [
        f"DELETE FROM `{table}` WHERE `{key}` = {new_entry};",
        f"CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `{table}` WHERE `{key}` = {source};",
        f"UPDATE `tmp_mythic` SET `{key}` = {new_entry};",
        f"INSERT INTO `{table}` SELECT * FROM `tmp_mythic`;",
        "DROP TEMPORARY TABLE `tmp_mythic`;",
    ]


def creature_sql(entry: int, new_entry: int, name: str, is_boss: bool) -> List[str]:
    health = BOSS_HEALTH if is_boss else TRASH_HEALTH
    damage = BOSS_DAMAGE if is_boss else TRASH_DAMAGE
    lines = [
        f"-- {name} ({entry} -> {new_entry})",
        f"SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = {entry});",
    ]
    lines += _clone_rows("creature_template", "entry", "@heroic", new_entry)
    lines += [
        "UPDATE `creature_template` SET",
        f"    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = {entry}) n), ' (2)'),",
        f"    `HealthModifier` = ROUND(`HealthModifier` * {health}, 3),",
        f"    `DamageModifier` = ROUND(`DamageModifier` * {damage}, 3)",
        f"WHERE `entry` = {new_entry};",
        f"UPDATE `creature_template` SET `difficulty_entry_2` = {new_entry} WHERE `entry` = {entry};",
    ]
    for table, key in CLONE_TABLES:
        lines += _clone_rows(table, key, "@heroic", new_entry)
    lines.append("")
    return lines


def _sai_cast_sql(cast: Dict, columns: List[str]) -> List[str]:
    where = f"`source_type` = 0 AND `entryorguid` = {cast['entry']} AND `id` = "
    old, new = cast["id"], cast["new_id"]
    values = {
        "id": str(new),
        "event_flags": f"(`event_flags` & ~{SAI_ALL_DIFFICULTIES}) | {SAI_MYTHIC}",
        "action_param1": str(cast["spell"]),
        "comment": f"CONCAT((SELECT `name` FROM `creature_template` WHERE `entry` = {cast['entry']}), "
                   f"' - In Combat - Cast ''{cast['note']}'' (Mythic Dungeon)')",
    }
    cols = ", ".join(f"`{c}`" for c in columns)
    select = ", ".join(values.get(c, f"`{c}`") for c in columns)
    return [
        f"DELETE FROM `smart_scripts` WHERE {where}{new};",
        f"INSERT INTO `smart_scripts` ({cols})",
        f"SELECT {select}",
        f"FROM `smart_scripts` WHERE {where}{old};",
        # No difficulty bit = all difficulties: narrow it to Normal + Heroic.
        f"UPDATE `smart_scripts` SET `event_flags` = IF(`event_flags` & {SAI_NORMAL | SAI_HEROIC}, "
        f"`event_flags` & ~{SAI_MYTHIC}, `event_flags` | {SAI_NORMAL | SAI_HEROIC}) WHERE {where}{old};",
    ]


def dungeon_sql(key: str, d: Dict, names: Dict[int, str], sai_columns: List[str]) -> List[str]:
    map_id, title = d["map_id"], key.replace("_", " ")
    entries = ", ".join(str(e) for e in d["creatures"])
    lines = [f"-- ===== {title} (map {map_id}) =====", ""]

    lines.append("-- Level gate (no key or reputation, unlike Heroic)")
    lines.append(f"DELETE FROM `dungeon_access_template` WHERE `id` = {d['access_id']};")
    lines.append(
        "INSERT INTO `dungeon_access_template` (`id`, `map_id`, `difficulty`, `min_level`, `max_level`, "
        f"`min_avg_item_level`, `comment`) VALUES ({d['access_id']}, {map_id}, 2, {MIN_LEVEL}, 0, 0, "
        f"'{title.replace(chr(39), chr(39) * 2)} - Mythic');")
    lines.append("")

    lines.append("-- Everything that spawns on Heroic spawns on Mythic")
    for table in ("creature", "gameobject"):
        lines.append(f"UPDATE `{table}` SET `spawnMask` = `spawnMask` | 4 "
                     f"WHERE `map` = {map_id} AND `spawnMask` & 2;")
    lines.append("")

    for i, entry in enumerate(d["creatures"]):
        lines += creature_sql(entry, d["entry_start"] + i, names[entry], entry in d["bosses"])

    lines.append("-- Heroic SmartAI rows also run on Mythic")
    lines.append(f"UPDATE `smart_scripts` SET `event_flags` = `event_flags` | {SAI_MYTHIC} "
                 f"WHERE `source_type` = 0 AND `event_flags` & {SAI_HEROIC} AND `entryorguid` IN ({entries});")
    for cast in d.get("sai_casts", []):
        lines += _sai_cast_sql(cast, sai_columns)
    lines.append("")

    if d.get("spell_difficulty"):
        ids = ", ".join(str(s) for s in d["spell_difficulty"])
        lines.append("-- Mythic casts the Heroic spell (an empty slot falls back to the Normal one)")
        lines.append("UPDATE `spelldifficulty_dbc` SET `DifficultySpellID_3` = `DifficultySpellID_2` "
                     f"WHERE `ID` IN ({ids});")
        lines.append("")

    lines.append("-- Boss credit (dungeonencounter rows with difficulty 2)")
    for enc_id, credit, last, name in d["encounters"]:
        lines.append(f"DELETE FROM `instance_encounters` WHERE `entry` = {enc_id};")
        lines.append("INSERT INTO `instance_encounters` (`entry`, `creditType`, `creditEntry`, "
                     f"`lastEncounterDungeon`, `comment`) VALUES ({enc_id}, 0, {credit}, {last}, "
                     f"'{name.replace(chr(39), chr(39) * 2)}');")
    lines.append("")
    return lines


def check(cursor, key: str, d: Dict) -> Dict[int, str]:
    """Refuse lists that would leave a creature without its Mythic version."""
    if len(set(d["creatures"])) != len(d["creatures"]):
        raise ValueError(f"{key}: duplicate entry in creatures")
    if not set(d["bosses"]) <= set(d["creatures"]):
        raise ValueError(f"{key}: a boss is missing from creatures")
    marks = ", ".join(["%s"] * len(d["creatures"]))
    cursor.execute(f"SELECT entry, name, difficulty_entry_1 FROM creature_template WHERE entry IN ({marks})",
                   d["creatures"])
    rows = {r[0]: r for r in cursor.fetchall()}
    bad = [e for e in d["creatures"] if e not in rows or not rows[e][2]]
    if bad:
        raise ValueError(f"{key}: no template or no Heroic version: {bad}")
    cursor.execute(
        "SELECT DISTINCT ct.entry, ct.name FROM creature c JOIN creature_template ct ON ct.entry = c.id "
        "WHERE c.map = %s AND ct.difficulty_entry_1 > 0", (d["map_id"],))
    missing = [r for r in cursor.fetchall() if r[0] not in rows]
    if missing:
        raise ValueError(f"{key}: spawned creatures with a Heroic version are not listed: {missing}")
    return {e: r[1] for e, r in rows.items()}


def run(output_path: Path) -> Dict[str, int]:
    """Write the SQL file; returns {dungeon: creatures}."""
    dungeons = load_dungeons()
    queries: List[str] = []
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SHOW COLUMNS FROM smart_scripts")
        sai_columns = [r[0] for r in cursor.fetchall()]
        for key, d in dungeons.items():
            queries += dungeon_sql(key, d, check(cursor, key, d), sai_columns)
    finally:
        conn.close()
    write_sql_file(output_path, "zep world creature mythic-outland (ACF-074). DO NOT EDIT BY HAND", queries)
    return {k: len(d["creatures"]) for k, d in dungeons.items()}
