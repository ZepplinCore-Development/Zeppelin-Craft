"""F-179 Existing Item Scaler — clone stock BOP dungeon items into heroic
and mythic variants using the per-era piecewise budget engine.

Walks azeroth dungeon maps → creature spawns → creature_loot_template →
filters to BOP equippable weapons/armor (no sets, no proc effects, no
relics, no vanity). Each anchor is cloned twice (heroic ilvl 66, mythic
ilvl 76), pushed to Epic quality, stats rescaled to the new budget via
the role-bucket allowlist.

Entry IDs come from F179_RESERVATIONS — heroic anchors get IDs in
66300-69299, mythic in 69300-72299. The stock entry -> index mapping is
pinned in data/f179_anchor_ids.json: new anchors are appended, anchors that
no longer drop keep their ID and their row. IDs never move, because players
own these items (I-627).

A plain run rebuilds EVERY row with today's budget curves, so it also
rebalances items nobody asked about. To fix one kind of item, limit the
rewrite with `--only CLASS:SUBCLASS`; all other rows stay byte-identical.
Add `--keep-stats` when the fix is not about stats, or they are rerolled (I-682).

CLI: `zep world item scale-existing [--tier azeroth] [--difficulty heroic|mythic]
                                    [--seed N] [--only 2:7 ...] [--quiet]`
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from ..creature.common import get_db_connection
from ..dbc_utils import DBCConfig, DBCConnection
from ..loot.sectioned_file import (
    SECTION_F179_AZEROTH, SECTION_ORDER, FILE_HEADER, combined_path,
)
from ..sectioned_sql import write_section
from .generator import _difficulty_flags
from .role_classifier import (
    classify, stat_pool_for, INV_VANITY,
)
from .scaler import (
    compute_budget, compute_weapon_damage, compute_weapon_dps,
    compute_armor, compute_shield_block, distribute_stats, DPS_BUDGET_WEIGHT,
)


# Reservations for cloned-and-scaled relic spells. F-179 relic scaling reads
# the stock relic's spell from DBC, clones it under a new ID with scaled
# effect_base_points (ilvl ratio), and emits the cloned spell to the DBC
# pipeline. Each (tier, difficulty) gets its own block.
F179_RELIC_SPELL_RESERVATIONS: Dict[Tuple[str, str], Tuple[int, int]] = {
    ("azeroth",   "heroic"): (900700, 900799),
    ("azeroth",   "mythic"): (900800, 900899),
    # outland/northrend reserved when those tiers come online
}
RELIC_SUBCLASSES = (7, 8, 9, 10)  # libram, idol, totem, sigil

# Reservation ranges — mirror Scripts/Item Scripts/Item Reservations.csv
# Expanded to 3000 IDs per (tier, difficulty) after reference-table chasing
# was added — azeroth anchor count grew from 420 → 1752 (refs add many more
# items per cloned creature). 3000-ID buffer leaves headroom for outland/
# northrend ref expansion when those tiers come online.
F179_RESERVATIONS: Dict[Tuple[str, str], Tuple[int, int]] = {
    ("azeroth",   "heroic"): (66300, 69299),
    ("azeroth",   "mythic"): (69300, 72299),
    ("outland",   "heroic"): (72300, 75299),
    ("outland",   "mythic"): (75300, 78299),
    ("northrend", "heroic"): (78300, 81299),
    ("northrend", "mythic"): (81300, 84299),
}

# Map IDs per tier — Azeroth from creatures_heroic.json.
AZEROTH_MAP_IDS = [33, 34, 36, 43, 47, 48, 70, 90, 109, 129,
                   189, 209, 229, 230, 289, 329, 349, 389, 429]
TIER_MAPS = {"azeroth": AZEROTH_MAP_IDS}  # outland/northrend added in future phases

# Target stat count per (tier, difficulty) — heroic is rare-bumped-to-epic
# with 4 stats, mythic is full epic with 5 stats.
STAT_COUNT_TARGET = {
    ("azeroth",   "heroic"): 4,
    ("azeroth",   "mythic"): 5,
    ("outland",   "heroic"): 4,
    ("outland",   "mythic"): 5,
    ("northrend", "heroic"): 5,
    ("northrend", "mythic"): 5,
}

TIER_ITEM_LEVEL = {
    ("azeroth",   "heroic"): 66,
    ("azeroth",   "mythic"): 76,
    ("outland",   "heroic"): 130,
    ("outland",   "mythic"): 146,
    ("northrend", "heroic"): 200,
    ("northrend", "mythic"): 232,
}

TIER_REQUIRED_LEVEL = {"azeroth": 60, "outland": 68, "northrend": 78}

OUTPUT_FILENAME_TEMPLATE = "zz_[AUTO,F-179]_{tier}_{difficulty}_scaled.sql"

# Column order matches F-013's preset for diff-friendliness.
COLUMN_ORDER = [
    "entry", "class", "subclass", "SoundOverrideSubclass", "name",
    "displayid", "Quality", "Flags", "InventoryType", "AllowableClass",
    "AllowableRace", "ItemLevel", "RequiredLevel",
    "bonding", "flagsCustom", "VerifiedBuild",
    "DisenchantID", "RequiredDisenchantSkill",
]
WEAPON_COLUMNS = ["dmg_min1", "dmg_max1", "delay"]
ARMOR_COLUMNS = ["armor", "block"]
RELIC_COLUMNS = ["spellid_1", "spelltrigger_1", "TotemCategory"]

# Disenchant tier mapping (same as F-013's get_disenchant).
DISENCHANT = {
    ("azeroth",   "heroic"): (65, 175),
    ("azeroth",   "mythic"): (65, 225),
    ("outland",   "heroic"): (66, 275),
    ("outland",   "mythic"): (66, 325),
    ("northrend", "heroic"): (68, 350),
    ("northrend", "mythic"): (68, 375),
}


_ANCHOR_FILTERS = """
  AND it.class IN (2, 4)
  AND it.entry < 56900
  AND it.bonding = 1
  AND it.ItemSet = 0
  AND (
    it.spellid_1 = 0
    OR (it.class = 4 AND it.subclass IN (7, 8, 9, 10))
  )
  AND it.InventoryType NOT IN (4, 18)
"""
# Relics (class=4, subclass 7-10) ARE allowed through with spellid_1 > 0 —
# their effect spell IS the relic's value, not a proc. F-179 clones the
# spell with scaled base_points. All other items are still proc-excluded
# (Phase 7/8a deferred).
_ANCHOR_COLUMNS = """
  it.entry, it.name, it.class, it.subclass, it.InventoryType,
  it.ItemLevel, it.Quality, it.bonding, it.ItemSet, it.spellid_1,
  it.AllowableClass, it.AllowableRace, it.displayid, it.Flags,
  it.dmg_min1, it.dmg_max1, it.delay,
  it.stat_type1, it.stat_value1, it.stat_type2, it.stat_value2,
  it.stat_type3, it.stat_value3, it.stat_type4, it.stat_value4,
  it.stat_type5, it.stat_value5, it.stat_type6, it.stat_value6,
  it.stat_type7, it.stat_value7, it.stat_type8, it.stat_value8,
  it.stat_type9, it.stat_value9, it.stat_type10, it.stat_value10
"""

# Two-leg UNION: (1) direct items from creature_loot_template, (2) items
# delivered via reference_loot_template (the shared loot pools bosses use,
# e.g. dragon raid drops, BRD shared tables). Both legs filter to creatures
# F-074 has cloned (difficulty_entry_1 > 0). The Beast in UBRS, Onyxia-
# style ref-based bosses, etc. only surface here via the reference leg.
ANCHOR_SQL_TEMPLATE = f"""
SELECT DISTINCT {_ANCHOR_COLUMNS}
FROM item_template it
JOIN creature_loot_template clt ON clt.Item = it.entry
JOIN creature_template ct ON ct.lootid = clt.Entry
WHERE ct.difficulty_entry_1 > 0
  AND clt.Reference = 0
{_ANCHOR_FILTERS}

UNION

SELECT DISTINCT {_ANCHOR_COLUMNS}
FROM item_template it
JOIN reference_loot_template rlt ON rlt.Item = it.entry
JOIN creature_loot_template clt ON clt.Reference = rlt.Entry
JOIN creature_template ct ON ct.lootid = clt.Entry
WHERE ct.difficulty_entry_1 > 0
  AND clt.Reference > 0
{_ANCHOR_FILTERS}

ORDER BY entry
"""


ANCHOR_IDS_PATH = Path(__file__).parent / "data" / "f179_anchor_ids.json"

_anchor_cache: Dict[str, List[Dict]] = {}


def load_anchor_ids(tier: str) -> Dict[int, int]:
    """Pinned {stock entry: index} for a tier (scaled ID = range start + index)."""
    data = json.loads(ANCHOR_IDS_PATH.read_text())
    return {int(k): int(v) for k, v in data.get(tier, {}).items()}


def pin_anchor_ids(tier: str, anchors: List[Dict]) -> Dict[int, int]:
    """Append any anchor without a pinned index after the highest one, save,
    and return the full mapping. Existing indexes never change."""
    ids = load_anchor_ids(tier)
    new = [a["entry"] for a in anchors if a["entry"] not in ids]
    if new:
        nxt = max(ids.values(), default=-1) + 1
        for i, entry in enumerate(sorted(new)):
            ids[entry] = nxt + i
        data = json.loads(ANCHOR_IDS_PATH.read_text())
        data[tier] = {str(k): v for k, v in sorted(ids.items(), key=lambda x: x[1])}
        ANCHOR_IDS_PATH.write_text(json.dumps(data, indent=1) + "\n")
    return ids


def discover_anchors(tier: str) -> List[Dict]:
    """In-scope F-179 anchors for the tier, sorted by entry: everything that
    drops now plus every pinned anchor that no longer does (its scaled copy
    may be in a player's bags). Cached per process; the query is slow."""
    if tier not in _anchor_cache:
        _anchor_cache[tier] = _query_anchors(tier)
    return _anchor_cache[tier]


def _query_anchors(tier: str) -> List[Dict]:
    map_ids = TIER_MAPS.get(tier)
    if not map_ids:
        raise ValueError(f"No map ID list for tier {tier!r}")
    sql = ANCHOR_SQL_TEMPLATE.format(maps=",".join(str(m) for m in map_ids))

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql)
        rows = list(cur.fetchall())
        retired = set(load_anchor_ids(tier)) - {int(r[0]) for r in rows}
        if retired:
            cur.execute(f"SELECT {_ANCHOR_COLUMNS} FROM item_template it WHERE it.entry IN "
                        f"({','.join(str(e) for e in sorted(retired))})")
            rows += cur.fetchall()
    finally:
        conn.close()

    # Dedup by entry, sorted ascending.
    seen = {}
    for r in rows:
        e = int(r[0])
        if e not in seen:
            seen[e] = r
    out = []
    for e in sorted(seen):
        r = seen[e]
        out.append({
            "entry": e,
            "name": r[1],
            "class": int(r[2]),
            "subclass": int(r[3]),
            "InventoryType": int(r[4]),
            "ItemLevel": int(r[5]),
            "Quality": int(r[6]),
            "bonding": int(r[7]),
            "AllowableClass": int(r[10]),
            "AllowableRace": int(r[11]),
            "displayid": int(r[12]),
            "Flags": int(r[13]),
            "dmg_min1": int(r[14]),
            "dmg_max1": int(r[15]),
            "delay": int(r[16]),
            "stats": [(int(r[17 + 2*i]), int(r[18 + 2*i])) for i in range(10)],
        })
    return out


def _role_for_bucket(bucket: str) -> str:
    """Map bucket → role token used by compute_weapon_dps ('physical' / 'caster' / 'healer').
    Only weapons consult this; armor doesn't need it."""
    if "CASTER" in bucket: return "caster"
    if "HEALER" in bucket: return "healer"
    return "physical"


def _pick_stat_ids(anchor: Dict, bucket: str, target_count: int, rng: random.Random) -> List[int]:
    """Build the stat-ID list for the scaled item:
       1. Keep every original stat ID that's in the bucket's allowlist
       2. Fill remaining slots from bucket primaries (not yet picked), then secondaries
       3. Cap at target_count
    """
    pool = stat_pool_for(bucket)
    allowed = set(pool["primary"]) | set(pool["secondary"])

    out: List[int] = []
    # Keep originals that fit the bucket's allowlist (preserves item identity).
    for stat_id, val in anchor["stats"]:
        if stat_id > 0 and stat_id in allowed and stat_id not in out:
            out.append(stat_id)
            if len(out) >= target_count:
                return out[:target_count]

    # Add primaries the original didn't have.
    for sid in pool["primary"]:
        if sid not in out:
            out.append(sid)
            if len(out) >= target_count:
                return out[:target_count]

    # Fill with secondaries (uniform sample without replacement, seeded).
    remaining_secs = [s for s in pool["secondary"] if s not in out]
    rng.shuffle(remaining_secs)
    for sid in remaining_secs:
        out.append(sid)
        if len(out) >= target_count:
            break
    return out[:target_count]


def _cell_rng(anchor_entry: int, tier: str, difficulty: str, base_seed: int) -> random.Random:
    """Deterministic RNG per anchor × tier × difficulty × seed."""
    key = f"{base_seed}:{tier}:{difficulty}:{anchor_entry}"
    h = hashlib.sha256(key.encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def scale_anchor(anchor: Dict, tier: str, difficulty: str,
                 new_entry: int, base_seed: int) -> Tuple[Dict, str]:
    """Produce a scaled row dict + bucket for one anchor at the given
    tier/difficulty. Returns (row, bucket)."""
    item_level = TIER_ITEM_LEVEL[(tier, difficulty)]
    required_level = TIER_REQUIRED_LEVEL[tier]
    quality = 4  # all F-179 scaled items are Epic
    target_stat_count = STAT_COUNT_TARGET[(tier, difficulty)]

    bucket = classify(anchor["entry"], anchor["stats"],
                      anchor["class"], anchor["subclass"], anchor["InventoryType"])
    if bucket.startswith("FALLBACK"):
        raise ValueError(f"anchor {anchor['entry']} ({anchor['name']}): {bucket}")

    rng = _cell_rng(anchor["entry"], tier, difficulty, base_seed)

    # Stat budget — for weapons, subtract DPS×W since the weapon contributes
    # damage budget on top of stats. Per-era DPS curves committed in F-013 P7.
    total_budget = compute_budget(
        anchor["InventoryType"], item_level, quality, subclass=anchor["subclass"]
    )
    if anchor["class"] == 2:
        role = _role_for_bucket(bucket)
        wdps = compute_weapon_dps(anchor["class"], anchor["subclass"], item_level, role)
        if wdps is not None:
            stat_budget = max(0.0, total_budget - wdps * DPS_BUDGET_WEIGHT)
        else:
            stat_budget = total_budget
    else:
        stat_budget = total_budget

    stat_ids = _pick_stat_ids(anchor, bucket, target_stat_count, rng)
    stats = distribute_stats(stat_ids, stat_budget, rng)

    row = {
        "entry": new_entry,
        "class": anchor["class"],
        "subclass": anchor["subclass"],
        "SoundOverrideSubclass": -1,
        "name": anchor["name"],
        "displayid": anchor["displayid"],
        "Quality": quality,
        "Flags": _difficulty_flags(difficulty),
        "InventoryType": anchor["InventoryType"],
        "AllowableClass": anchor["AllowableClass"],
        "AllowableRace": anchor["AllowableRace"],
        "ItemLevel": item_level,
        "RequiredLevel": required_level,
        "bonding": 1,  # BIND_ON_PICKUP
        "flagsCustom": 0,
        "VerifiedBuild": 0,
    }
    de_id, de_skill = DISENCHANT[(tier, difficulty)]
    row["DisenchantID"] = de_id
    row["RequiredDisenchantSkill"] = de_skill

    # Weapon-only: recompute damage/delay via per-era DPS curves.
    if anchor["class"] == 2:
        wd = compute_weapon_damage(anchor["class"], anchor["subclass"], item_level,
                                   _role_for_bucket(bucket))
        if wd is not None:
            row["dmg_min1"], row["dmg_max1"], row["delay"] = wd

    # Armor + shield block — for class=4 only.
    if anchor["class"] == 4:
        try:
            armor = compute_armor(anchor["class"], anchor["subclass"],
                                  anchor["InventoryType"], item_level)
        except Exception:
            armor = 0
        if armor and armor > 0:
            row["armor"] = armor
        # A shield with block 0 never blocks, whatever the sheet says (I-682).
        block = compute_shield_block(anchor["subclass"], item_level)
        if block > 0:
            row["block"] = block

    # Stat slots.
    for i, (sid, val) in enumerate(stats, start=1):
        row[f"stat_type{i}"] = sid
        row[f"stat_value{i}"] = val
    # Remember how many slots are populated for the emitter — AC's
    # item_template has no StatsCount column in this build, but the row
    # formatter needs to know how many stat_type/value pairs to write.
    row["_stat_count"] = len(stats)

    return row, bucket


def _format_value(v) -> str:
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(v)


def _format_row(row: Dict) -> str:
    """DELETE + INSERT SET, one variable per line — matches F-013 style."""
    entry = row["entry"]
    lines = [f"DELETE FROM `item_template` WHERE `entry` = {entry};",
             "INSERT INTO `item_template` SET"]
    var_lines = []
    for col in COLUMN_ORDER:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    for col in WEAPON_COLUMNS:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    for col in ARMOR_COLUMNS:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    for col in RELIC_COLUMNS:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    # Stat columns: only emit up to the count actually used.
    n = row.get("_stat_count", 0)
    for i in range(1, n + 1):
        var_lines.append(f"  `stat_type{i}` = {row[f'stat_type{i}']}")
        var_lines.append(f"  `stat_value{i}` = {row[f'stat_value{i}']}")
    lines.append(",\n".join(var_lines) + ";")
    return "\n".join(lines)


# --- Relic spell cloning -----------------------------------------------------

_SPELL_COLUMNS_CACHE: Optional[List[str]] = None


def _get_spell_columns(dbc_conn) -> List[str]:
    """Return the spell table's column list (cached after first call)."""
    global _SPELL_COLUMNS_CACHE
    if _SPELL_COLUMNS_CACHE is None:
        cur = dbc_conn.cursor()
        cur.execute("DESCRIBE spell")
        _SPELL_COLUMNS_CACHE = [row[0] for row in cur.fetchall()]
        cur.close()
    return _SPELL_COLUMNS_CACHE


def _clone_scaled_spell_sql(dbc_conn, stock_id: int, new_id: int,
                             ratio: float, comment: str) -> str:
    """Emit DBC SQL that clones spell `stock_id` to `new_id` with
    effect_base_points_1/2/3 scaled by `ratio`. Uses INSERT-SELECT with
    dynamic column list — only base_points columns are transformed.
    """
    cols = _get_spell_columns(dbc_conn)
    select_terms = []
    for c in cols:
        if c == "id":
            select_terms.append(str(new_id))
        elif c in ("effect_base_points_1", "effect_base_points_2",
                   "effect_base_points_3"):
            select_terms.append(f"ROUND(`{c}` * {ratio:.4f})")
        else:
            select_terms.append(f"`{c}`")
    cols_sql = ", ".join(f"`{c}`" for c in cols)
    select_sql = ", ".join(select_terms)
    return (
        f"-- {comment}\n"
        f"DELETE FROM `spell` WHERE `id` = {new_id};\n"
        f"INSERT INTO `spell` ({cols_sql})\n"
        f"  SELECT {select_sql} FROM `spell` WHERE `id` = {stock_id};"
    )


def _load_stock_spell_ids(anchor_entries: List[int]) -> Dict[int, int]:
    """Return {anchor_entry: stock spell_id} for the given anchor item IDs,
    reading spellid_1 from item_template."""
    if not anchor_entries:
        return {}
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        in_clause = ",".join(str(e) for e in anchor_entries)
        cur.execute(
            f"SELECT entry, spellid_1 FROM item_template "
            f"WHERE entry IN ({in_clause})"
        )
        out = {int(r[0]): int(r[1]) for r in cur.fetchall() if r[1]}
        cur.close()
    finally:
        conn.close()
    return out


def scale_relic(anchor: Dict, tier: str, difficulty: str, new_entry: int,
                new_spell_id: int, dbc_conn) -> Tuple[Dict, str]:
    """Build the F-179 scaled-relic row and the cloned-spell SQL block.

    Relics carry value in their spell, not stats — the row has no stat
    distribution. The cloned spell uses the same effect/aura/target as
    the stock spell, with effect_base_points scaled by `target_ilvl /
    stock_ilvl`. Stock relic spell name + description are preserved
    (descriptions reference `$s1`, which automatically uses the new
    base_points value).
    """
    target_ilvl = TIER_ITEM_LEVEL[(tier, difficulty)]
    stock_ilvl = anchor["ItemLevel"]
    ratio = target_ilvl / stock_ilvl if stock_ilvl > 0 else 1.0

    stock_spell_id = _load_stock_spell_ids([anchor["entry"]]).get(anchor["entry"], 0)
    if stock_spell_id == 0:
        # Relic with no spell (shouldn't happen but defensive)
        spell_sql = f"-- {anchor['name']} ({anchor['entry']}): no stock spellid_1; skipped"
    else:
        comment = (f"{anchor['name']} {difficulty} ilvl {target_ilvl} — "
                   f"cloned spell {stock_spell_id} → {new_spell_id} "
                   f"(ratio {ratio:.3f})")
        spell_sql = _clone_scaled_spell_sql(
            dbc_conn, stock_spell_id, new_spell_id, ratio, comment,
        )

    de_id, de_skill = DISENCHANT[(tier, difficulty)]
    row = {
        "entry": new_entry,
        "class": anchor["class"],
        "subclass": anchor["subclass"],
        "SoundOverrideSubclass": -1,
        "name": anchor["name"],
        "displayid": anchor["displayid"],
        "Quality": 4,
        "Flags": _difficulty_flags(difficulty),
        "InventoryType": anchor["InventoryType"],
        "AllowableClass": anchor["AllowableClass"],
        "AllowableRace": anchor["AllowableRace"],
        "ItemLevel": target_ilvl,
        "RequiredLevel": TIER_REQUIRED_LEVEL[tier],
        "bonding": 1,
        "flagsCustom": 0,
        "VerifiedBuild": 0,
        "DisenchantID": de_id,
        "RequiredDisenchantSkill": de_skill,
        "spellid_1": new_spell_id if stock_spell_id else 0,
        "spelltrigger_1": 1,  # ON_EQUIP
        "TotemCategory": 0,
        "_stat_count": 0,
        "_spell_sql": spell_sql,
    }
    return row, classify(anchor["entry"], anchor["stats"], anchor["class"],
                          anchor["subclass"], anchor["InventoryType"])


def _discover_clone_drops(anchor_entries: List[int], tier: str) -> Dict[int, List[Tuple[int, int]]]:
    """For each anchor entry, return the list of (heroic_clone_entry,
    mythic_clone_entry) tuples for stock creatures that drop it inside the
    tier's dungeon maps.

    F-074 sets `creature_template.difficulty_entry_1` = heroic clone entry
    and `difficulty_entry_2` = mythic clone entry on stock creature rows.
    Each clone's lootid = its own entry (F-074 convention), and F-074's
    INSERT SELECT FROM base_lootid copies the stock items onto the clone's
    loot table. Phase 4 UPDATEs that table in place — swapping stock Items
    with their scaled F-179 entries while preserving Chance/GroupId/etc.
    """
    if not anchor_entries:
        return {}
    in_anchors = ",".join(str(e) for e in anchor_entries)
    # Two-leg UNION: direct items + ref-delivered items. F-074's heroic_convertor
    # expands ref rows into direct item rows on the clone's lootid, so the
    # UPDATEs we emit (matching `Entry = clone AND Item = stock`) hit the
    # expanded rows correctly even when the stock loot came via a reference.
    # No `creature` (spawn) JOIN — Scorn/Gyth are summoned dynamically.
    sql = f"""
    SELECT DISTINCT
        clt.Item AS stock_anchor,
        ct.difficulty_entry_1 AS heroic_clone,
        ct.difficulty_entry_2 AS mythic_clone,
        ct.entry AS stock_creature,
        ct.name AS creature_name
    FROM creature_loot_template clt
    JOIN creature_template ct ON ct.lootid = clt.Entry
    WHERE clt.Item IN ({in_anchors})
      AND clt.Reference = 0
      AND ct.difficulty_entry_1 > 0
      AND ct.difficulty_entry_2 > 0

    UNION

    SELECT DISTINCT
        rlt.Item AS stock_anchor,
        ct.difficulty_entry_1 AS heroic_clone,
        ct.difficulty_entry_2 AS mythic_clone,
        ct.entry AS stock_creature,
        ct.name AS creature_name
    FROM reference_loot_template rlt
    JOIN creature_loot_template clt ON clt.Reference = rlt.Entry
    JOIN creature_template ct ON ct.lootid = clt.Entry
    WHERE rlt.Item IN ({in_anchors})
      AND clt.Reference > 0
      AND ct.difficulty_entry_1 > 0
      AND ct.difficulty_entry_2 > 0
    """
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
    finally:
        conn.close()

    out: Dict[int, List[Tuple[int, int, int, str]]] = defaultdict(list)
    for r in rows:
        anchor = int(r[0])
        out[anchor].append((int(r[1]), int(r[2]), int(r[3]), str(r[4]) if r[4] else ""))
    return out


# Per-tier section name mapping (extend when outland/northrend land).
F179_TIER_SECTION = {
    "azeroth": SECTION_F179_AZEROTH,
}


def run_loot_wiring(craft_root: Path, tier: str, verbose: bool = True) -> Tuple[Path, int, int]:
    """Phase 4 — emit creature_loot_template UPDATE rows that swap each stock
    anchor for its F-179 scaled heroic/mythic version on the respective
    creature clones.

    Output goes into the F-179 section of the combined F-074+F-179 file
    (see `cli/lib/loot/sectioned_file.py`). F-074's section is preserved
    automatically. Whenever either section changes, the combined file's
    hash updates and `sql changed` re-applies the whole thing in the
    correct order — F-074 DELETE+INSERT first, F-179 UPDATEs second.

    Returns (output_path, heroic_update_count, mythic_update_count).
    """
    if tier not in TIER_MAPS:
        raise ValueError(f"No map list for tier {tier!r}")
    if tier not in F179_TIER_SECTION:
        raise ValueError(f"No section mapping for tier {tier!r} — extend "
                         f"F179_TIER_SECTION + sectioned_file.SECTION_ORDER")

    anchors = discover_anchors(tier)
    if not anchors:
        raise RuntimeError(f"No anchors discovered for tier {tier}")

    heroic_start, _ = F179_RESERVATIONS[(tier, "heroic")]
    mythic_start, _ = F179_RESERVATIONS[(tier, "mythic")]

    # Build stock_entry -> (heroic_scaled, mythic_scaled) from the pinned IDs.
    # Relics are no longer skipped — they get scaled via scale_relic.
    scaled_by_stock: Dict[int, Tuple[int, int]] = {}
    ids = pin_anchor_ids(tier, anchors)
    for a in anchors:
        idx = ids[a["entry"]]
        try:
            b = classify(a["entry"], a["stats"], a["class"], a["subclass"], a["InventoryType"])
            if b.startswith("FALLBACK"):
                continue
        except Exception:
            continue
        scaled_by_stock[a["entry"]] = (heroic_start + idx, mythic_start + idx)

    drops = _discover_clone_drops(list(scaled_by_stock), tier)

    heroic_count = mythic_count = 0
    anchors_with_drops = 0
    body: List[str] = [
        f"-- F-179 loot wiring — tier: {tier}",
        f"-- Generated by `zep world item scale-existing --tier {tier}`",
        f"-- UPDATEs the rows F-074's section inserted; swap stock Item for",
        f"-- scaled F-179 entry while preserving Chance / GroupId / MinCount / MaxCount.",
        "",
    ]

    for stock_anchor in sorted(drops):
        if stock_anchor not in scaled_by_stock:
            continue
        anchors_with_drops += 1
        scaled_h, scaled_m = scaled_by_stock[stock_anchor]
        name = next((a["name"] for a in anchors if a["entry"] == stock_anchor), "?")
        body.append(f"-- {name} (stock {stock_anchor}) → heroic {scaled_h} / mythic {scaled_m}")
        seen_pairs = set()
        for hc, mc, stock_creature, cname in drops[stock_anchor]:
            pair = (hc, mc)
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            body.append(
                f"UPDATE `creature_loot_template` SET `Item` = {scaled_h} "
                f"WHERE `Entry` = {hc} AND `Item` = {stock_anchor};"
            )
            body.append(
                f"UPDATE `creature_loot_template` SET `Item` = {scaled_m} "
                f"WHERE `Entry` = {mc} AND `Item` = {stock_anchor};"
            )
            heroic_count += 1
            mythic_count += 1
        body.append("")

    summary = [
        f"-- Anchors with clone drops wired: {anchors_with_drops} / {len(scaled_by_stock)} scaled",
        f"-- UPDATE statements emitted: heroic={heroic_count}, mythic={mythic_count}",
        "",
    ]
    body = body[:5] + summary + body[5:]

    out_path = combined_path(craft_root)
    write_section(
        out_path, F179_TIER_SECTION[tier], "\n".join(body),
        section_order=SECTION_ORDER, file_header=FILE_HEADER,
    )
    if verbose:
        print(f"  [{tier} loot wiring] {anchors_with_drops} anchors → "
              f"{heroic_count} heroic + {mythic_count} mythic UPDATEs → "
              f"{out_path.name} ({F179_TIER_SECTION[tier]} section)")
    return out_path, heroic_count, mythic_count


def _read_blocks(path: Path) -> Dict[int, str]:
    """{entry: DELETE+INSERT block} of an already generated scaled-item file."""
    return {int(m[1]): m[0] for m in re.finditer(
        r"^DELETE FROM `item_template` WHERE `entry` = (\d+);\n"
        r"INSERT INTO `item_template` SET\n.*?;$", path.read_text(), re.S | re.M)}


def rewrite_only(craft_root: Path, tier: str, difficulty: str,
                 only: Set[Tuple[int, int]], seed: int = 0,
                 verbose: bool = True, keep_stats: bool = False) -> Tuple[Path, int]:
    """Rebuild only the rows whose (class, subclass) is in `only`, in place.
    Every other row, the IDs, the relic spells and the loot wiring stay as
    they are. With `keep_stats` the rewritten rows keep the stats they have in
    the file (everything else is rebuilt). Returns (output_path, rewritten_count)."""
    if any(c == 4 and s in RELIC_SUBCLASSES for c, s in only):
        raise ValueError("relics carry cloned spells; rebuild them with a full run")
    path = (craft_root / "zpaks" / "zep-dungeons" / "sql"
            / OUTPUT_FILENAME_TEMPLATE.format(tier=tier, difficulty=difficulty))
    res_start, _ = F179_RESERVATIONS[(tier, difficulty)]
    ids = load_anchor_ids(tier)
    old = _read_blocks(path)
    text = path.read_text()
    buckets: Dict[str, int] = defaultdict(int)
    count = 0
    for anchor in discover_anchors(tier):
        entry = res_start + ids.get(anchor["entry"], -1)
        if anchor["entry"] not in ids or entry not in old:
            continue  # new or skipped anchor: a full run adds it
        bucket = classify(anchor["entry"], anchor["stats"], anchor["class"],
                          anchor["subclass"], anchor["InventoryType"])
        buckets[bucket] += 1
        if (anchor["class"], anchor["subclass"]) not in only:
            continue
        row, bucket = scale_anchor(anchor, tier, difficulty, entry, seed)
        if keep_stats:
            kept = {k: int(v) for k, v in re.findall(
                r"`(stat_(?:type|value)\d+)` = (-?\d+)", old[entry])}
            row = {k: v for k, v in row.items() if not re.match(r"stat_(type|value)\d+$", k)}
            row.update(kept)
            row["_stat_count"] = sum(k.startswith("stat_type") for k in kept)
        text = text.replace(old[entry], _format_row(row), 1)
        count += 1
        if verbose:
            print(f"  [{tier}/{difficulty}] {entry} {anchor['name']} "
                  f"← anchor {anchor['entry']} ({bucket})")
    text = re.sub(r"^-- Buckets: .*$", lambda _: "-- Buckets: " + ", ".join(
        f"{b}:{n}" for b, n in sorted(buckets.items(), key=lambda x: -x[1])),
        text, count=1, flags=re.M)
    path.write_text(text)
    return path, count


def run(craft_root: Path, tier: str, difficulty: str, seed: int = 0,
        verbose: bool = True) -> Tuple[Path, int]:
    """Generate the scaled-item SQL file for one (tier, difficulty). Returns
    (output_path, item_count)."""
    if (tier, difficulty) not in F179_RESERVATIONS:
        raise ValueError(f"No F-179 reservation for ({tier!r}, {difficulty!r})")

    res_start, res_end = F179_RESERVATIONS[(tier, difficulty)]
    anchors = discover_anchors(tier)
    ids = pin_anchor_ids(tier, anchors)
    # Index order, so relic spell IDs below are append-only as well.
    anchors = sorted(anchors, key=lambda a: ids[a["entry"]])
    if ids and max(ids.values()) > res_end - res_start:
        raise RuntimeError(
            f"{tier}/{difficulty}: {max(ids.values()) + 1} anchor IDs overflow reservation "
            f"{res_start}-{res_end} ({res_end - res_start + 1} IDs). "
            f"Expand the reservation."
        )

    out_dir = craft_root / "zpaks" / "zep-dungeons" / "sql"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / OUTPUT_FILENAME_TEMPLATE.format(tier=tier, difficulty=difficulty)

    # Relic spell ID allocation — per-(tier, difficulty), assigned in stable
    # order over the relic-only subset of anchors. Skip if reservation absent.
    relic_spell_start = None
    if (tier, difficulty) in F179_RELIC_SPELL_RESERVATIONS:
        relic_spell_start, _ = F179_RELIC_SPELL_RESERVATIONS[(tier, difficulty)]

    # Open one DBC connection for the whole regen — used by scale_relic to
    # query stock spells and emit cloned-spell SQL.
    dbc_conn = None
    if relic_spell_start is not None:
        cfg = DBCConfig.from_env()
        dbc_mgr = DBCConnection(cfg)
        dbc_conn = dbc_mgr.get_connection(cfg.live)

    bucket_counts: Dict[str, int] = defaultdict(int)
    sql_blocks: List[str] = []
    spell_blocks: List[str] = []
    relic_idx = 0
    skipped_other = 0

    try:
        for anchor in anchors:
            new_entry = res_start + ids[anchor["entry"]]
            is_relic = (anchor["class"] == 4 and
                        anchor["subclass"] in RELIC_SUBCLASSES)
            try:
                if is_relic and dbc_conn is not None:
                    new_spell_id = relic_spell_start + relic_idx
                    relic_idx += 1
                    row, bucket = scale_relic(
                        anchor, tier, difficulty, new_entry, new_spell_id, dbc_conn,
                    )
                    if row.get("_spell_sql"):
                        spell_blocks.append(row["_spell_sql"])
                else:
                    row, bucket = scale_anchor(anchor, tier, difficulty, new_entry, seed)
            except ValueError as e:
                skipped_other += 1
                if verbose:
                    print(f"  [{tier}/{difficulty}] SKIP entry {anchor['entry']}: {e}")
                continue
            bucket_counts[bucket] += 1
            sql_blocks.append(_format_row(row))
            if verbose:
                print(f"  [{tier}/{difficulty}] {new_entry} {anchor['name']} "
                      f"← anchor {anchor['entry']} ({bucket})")
    finally:
        if dbc_conn is not None:
            dbc_mgr.close_all()

    # File header.
    header = [
        f"-- F-179 Existing Item Scaler: {tier} {difficulty}",
        f"-- AUTO-generated by `zep world item scale-existing` (F-179). DO NOT EDIT.",
        f"-- Anchors discovered: {len(anchors)}  scaled: {len(sql_blocks)}  "
        f"skipped: {skipped_other}  relics scaled: {relic_idx}",
        f"-- Reservation: {res_start}-{res_end} ({res_end - res_start + 1} IDs)",
        f"-- Buckets: " + ", ".join(f"{b}:{n}" for b, n in sorted(bucket_counts.items(), key=lambda x: -x[1])),
        "",
    ]
    out_path.write_text("\n".join(header) + "\n\n".join(sql_blocks) + "\n")

    # Cloned-relic spell SQL → DBC pipeline file (one per tier/difficulty).
    if spell_blocks:
        spell_path = (craft_root / "zpaks" / "zep-items" / "dbc"
                      / f"[AUTO,F-179]_{tier}_{difficulty}_relic_spells.sql")
        spell_header = [
            f"-- F-179 cloned relic spells: {tier} {difficulty}",
            f"-- AUTO-generated by `zep world item scale-existing` (F-179). DO NOT EDIT.",
            f"-- {len(spell_blocks)} spells cloned from stock relics with",
            f"-- effect_base_points scaled by target_ilvl/stock_ilvl ratio.",
            "",
        ]
        spell_path.write_text("\n".join(spell_header) + "\n\n".join(spell_blocks) + "\n")
        if verbose:
            print(f"  [{tier}/{difficulty}] wrote {len(spell_blocks)} relic spell clones → {spell_path.name}")

    return out_path, len(sql_blocks)
