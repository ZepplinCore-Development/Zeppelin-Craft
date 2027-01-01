"""ACF-008: class loot tables from the boss loot of the Outland Heroic dungeons.

One reference_loot_template table per class. Each holds every bind-on-pickup
blue or epic piece of gear the Outland Heroic bosses drop that suits any role
of that class, off-spec included (role_classifier.suitable_classes). One
satchel row per class points at them, as in the F-074 caches (satchel.py): the
table's GroupId is the class's place in CLASSES, Chance 0 = equal odds, and a
class condition on every item hides the other classes' picks.

Pool = the DungeonEncounter rows with difficulty 1 (Heroic) of the 16 maps ->
instance_encounters -> the Heroic creature's loot, plus EXTRA_CREATURES and
CHESTS, whose loot no encounter row leads to. Trash and world drops stay out.

An item whose value sits in a spell needs a line in SPELL_ITEMS: stats alone
cannot place it. The run stops on an unknown one, so a new drop cannot slip
into the wrong table.

CLI: `zep world item class-loot [--show CLASS] [--dry-run]`
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..item.generator import CLASS_BITMASK
from ..item.role_classifier import (
    ARMOR_SUBCLASS, INV_ACCESSORY, INV_REAL_ARMOR, INV_RELIC, INV_VANITY, classify, suitable_classes)

OUTPUT_FILENAME = "zz_[AUTO,F-008]_outland_heroic_class_loot.sql"

MAPS = (269, 540, 542, 543, 545, 546, 547, 552, 553, 554, 555, 556, 557, 558, 560, 585)
HEROIC = 1

# Booked in Scripts/Item Scripts/Item Reservations.csv (row 66200-66299).
REF_BASE = 9100600

# Table = REF_BASE + place, GroupId = place + 1. Death knights come last: the
# Azeroth caches leave them out (they start at 55), but at 70 they run Outland.
CLASSES: Tuple[Tuple[int, str], ...] = (
    (1, "warrior"), (2, "paladin"), (3, "hunter"), (4, "rogue"), (5, "priest"),
    (7, "shaman"), (8, "mage"), (9, "warlock"), (11, "druid"), (6, "deathknight"),
)

EXTRA_CREATURES = (18478,)            # Avatar of the Martyred, second half of Exarch Maladaar
CHESTS = (
    185169,                           # Reinforced Fel Iron Chest, Heroic (Vazruden and Nazan)
    184849,                           # Cache of the Legion, Heroic (The Mechanar)
    187372,                           # The Talon King's Coffer (Sethekk Halls)
)

MIN_ITEM_LEVEL = 100
STOCK_MAX = 56900

_CASTERS = ("priest", "shaman", "mage", "warlock", "druid")
_HEALERS = ("priest", "paladin", "shaman", "druid")
_TANKS = ("warrior", "paladin", "shaman", "druid", "deathknight")
_ALL_SPELL = ("paladin",) + _CASTERS
_BY_STATS = None                      # the stats already say it; the spell only adds to them

SPELL_ITEMS: Dict[int, Optional[Tuple[str, ...]]] = {
    # school spell power
    17872: ("mage", "warlock"),       # fire
    16638: ("mage", "shaman"),        # nature (on a ring that also has frost)
    17896: ("mage", "shaman"),        # frost (the same ring)
    17897: ("mage",),                 # frost
    18016: ("priest", "warlock"),     # shadow
    18017: ("priest", "warlock"),     # shadow
    28869: _BY_STATS,                 # spell penetration
    33491: _BY_STATS,                 # spell penetration
    # attack power in druid forms
    44908: ("druid",),
    44910: ("druid",),
    # small extras
    17746: _BY_STATS,                 # stealth
    35126: _BY_STATS,                 # shorter silences
    43588: _BY_STATS,                 # shorter disarms
    # weapon effects
    33489: _BY_STATS,                 # haste on use
    34107: _BY_STATS,                 # life drain on hit
    34199: _BY_STATS,                 # armor on hit
    35131: _BY_STATS,                 # haste on hit
    # trinkets
    15603: _ALL_SPELL,                # mana when struck
    33089: ("warrior", "paladin", "shaman"),   # heal on block
    33297: _CASTERS,                  # spell haste on cast
    33400: _HEALERS,                  # mana regeneration
    33479: _TANKS,                    # armor
    33486: _CASTERS,                  # threat drop
    33807: _BY_STATS,                 # haste
    34000: _ALL_SPELL,                # spell power
    34106: _BY_STATS,                 # armor penetration
    34210: ("priest", "mage", "warlock", "druid"),   # spirit
    34320: _ALL_SPELL,                # spell power on spell crit
    38334: _ALL_SPELL,                # mana regeneration while casting
    39228: _TANKS,                    # absorb
    45054: ("priest", "warlock", "druid", "shaman", "mage"),   # extra periodic damage
    45057: _TANKS,                    # dodge at low health
    45059: _HEALERS,                  # stores healing
    45064: _HEALERS,                  # releases it
    45354: _BY_STATS,                 # attack power on hit
    60061: _HEALERS,                  # spell haste on heal
    60066: _BY_STATS,                 # attack power on crit
}


def _pool() -> Dict[int, dict]:
    """item entry -> item row + 'sources' (boss or chest names)."""
    from ..journal import _Db, _Loot     # the loot resolver the Encounter Journal uses

    db = _Db()
    loot = _Loot(db)
    maps = ",".join(map(str, MAPS))
    encounters = db.d(f"SELECT id, name_enus FROM dungeonencounter "
                      f"WHERE map_id IN ({maps}) AND difficulty = {HEROIC}")
    ids = ",".join(str(r["id"]) for r in encounters)
    bosses = db.w(f"SELECT e.entry, ct.name, COALESCE(h.lootid, ct.lootid) AS lootid "
                  f"FROM instance_encounters e JOIN creature_template ct ON ct.entry = e.creditEntry "
                  f"LEFT JOIN creature_template h ON h.entry = ct.difficulty_entry_1 "
                  f"WHERE e.creditType = 0 AND e.entry IN ({ids})")
    lost = {r["id"]: r["name_enus"] for r in encounters}
    for b in bosses:
        lost.pop(b["entry"], None)
    if lost:
        raise ValueError(f"no credit creature for encounters: {lost}")
    bosses += db.w(f"SELECT ct.name, COALESCE(h.lootid, ct.lootid) AS lootid FROM creature_template ct "
                   f"LEFT JOIN creature_template h ON h.entry = ct.difficulty_entry_1 "
                   f"WHERE ct.entry IN ({','.join(map(str, EXTRA_CREATURES))})")

    sources: Dict[int, List[str]] = {}
    for b in bosses:
        for item in loot.creature(b["lootid"]):
            sources.setdefault(item, []).append(b["name"])
    for chest in CHESTS:
        for item in loot.gameobject(chest, HEROIC):
            sources.setdefault(item, []).append(f"chest {chest}")

    stat_cols = ", ".join(f"stat_type{i}, stat_value{i}" for i in range(1, 11))
    rows = db.w(f"SELECT entry, name, class, subclass, InventoryType, Quality, ItemLevel, AllowableClass, "
                f"spellid_1, spellid_2, {stat_cols} FROM item_template "
                f"WHERE entry IN ({','.join(map(str, sources))}) AND class IN (2, 4) AND bonding = 1 "
                f"AND Quality IN (3, 4) AND ItemLevel >= {MIN_ITEM_LEVEL} AND entry < {STOCK_MAX} "
                f"AND InventoryType NOT IN (0, {', '.join(map(str, INV_VANITY))}) ORDER BY entry")
    return {r["entry"]: dict(r, sources=sources[r["entry"]]) for r in rows}


def _classes_for(item: dict) -> List[str]:
    """Class names an item goes to, sorted by its stats, spell and class limit."""
    stats = [(item[f"stat_type{i}"], item[f"stat_value{i}"]) for i in range(1, 11)]
    fits = set(suitable_classes(stats, item["class"], item["subclass"], item["InventoryType"]))
    if item["InventoryType"] not in INV_RELIC:
        spells = [s for s in (item["spellid_1"], item["spellid_2"]) if s > 0]
        unknown = [s for s in spells if s not in SPELL_ITEMS]
        if unknown:
            raise ValueError(f"{item['entry']} {item['name']}: spell {unknown} is not in SPELL_ITEMS")
        wanted = [set(SPELL_ITEMS[s]) for s in spells if SPELL_ITEMS[s] is not _BY_STATS]
        if wanted:
            # The spell decides who wants an accessory; armor and weapon types still count.
            both = set.intersection(*wanted)
            fits = both if item["InventoryType"] in INV_ACCESSORY else fits & both
    mask = item["AllowableClass"]
    return [name for cid, name in CLASSES if name in fits and (mask == -1 or mask & CLASS_BITMASK[cid])]


def build() -> Tuple[Dict[str, List[dict]], List[dict]]:
    """({class name: item rows}, items that suit nobody)."""
    tables: Dict[str, List[dict]] = {name: [] for _, name in CLASSES}
    nobody = []
    for item in _pool().values():
        stats = [(item[f"stat_type{i}"], item[f"stat_value{i}"]) for i in range(1, 11)]
        item["bucket"] = classify(item["entry"], stats, item["class"], item["subclass"], item["InventoryType"])
        names = _classes_for(item)
        if not names:
            nobody.append(item)
        for name in names:
            tables[name].append(item)
    for name, items in tables.items():
        if not any(kind(i) == "armor" for i in items) or not any(kind(i) == "weapon" for i in items):
            raise ValueError(f"{name}: table without armor or without weapons")
    return tables, nobody


def kind(item: dict) -> str:
    if item["class"] == 2:
        return "weapon"
    if item["InventoryType"] in INV_REAL_ARMOR and item["subclass"] in ARMOR_SUBCLASS:
        return "armor"
    return "accessory" if item["InventoryType"] in INV_ACCESSORY else "off-hand/relic"


def render(tables: Dict[str, List[dict]]) -> str:
    last = REF_BASE + len(CLASSES) - 1
    lines = [
        "-- ACF-008: Outland Heroic boss loot by class, one reference table per class.",
        "-- AUTO-generated by `zep world item class-loot`. DO NOT EDIT.",
        "-- GroupId = the class's place in the list; a satchel row must use the same one.",
        "",
        f"DELETE FROM `reference_loot_template` WHERE `Entry` BETWEEN {REF_BASE} AND {last};",
        f"DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 10 "
        f"AND `SourceGroup` BETWEEN {REF_BASE} AND {last};",
    ]
    for place, (cid, name) in enumerate(CLASSES):
        ref, items = REF_BASE + place, tables[name]
        lines += ["", f"-- {name}: {len(items)} items",
                  "INSERT INTO `reference_loot_template` (`Entry`, `Item`, `Chance`, `GroupId`, `Comment`) VALUES"]
        lines.append(",\n".join(
            "({}, {}, 0, {}, '{}')".format(ref, i["entry"], place + 1,
                                           f"{name} - {i['name']}".replace("'", "''")) for i in items) + ";")
        lines.append("INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, "
                     "`ConditionTypeOrReference`, `ConditionValue1`, `Comment`) VALUES")
        lines.append(",\n".join(
            f"(10, {ref}, {i['entry']}, 15, {CLASS_BITMASK[cid]}, 'Outland Heroic class loot - {name}')"
            for i in items) + ";")
    return "\n".join(lines) + "\n"


def output_path(craft_root: Path) -> Path:
    return Path(craft_root) / "zpaks" / "zep-dungeons" / "sql" / OUTPUT_FILENAME
