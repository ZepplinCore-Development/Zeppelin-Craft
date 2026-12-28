"""F-081 Expanded Disenchanting — white gear disenchant-flag generator.

Whites STAY white (quality 1): core patch 0033 lowers the server disenchant
quality gate to 1-4, and only items we flag with a DisenchantID qualify.
Flagged items carry NO stats, so they never compete with greens (Justin,
2026-12-27). The player-facing signal is the "Disenchantable." description;
items with stock flavor text keep that text and have no marker. The SQL sets
every stat pair to 0 explicitly, so re-applying it also cleans rows that still
carry the +1 stat this generator used to give.

Each item uses the disenchant table a stock green of its class (weapon /
armor) and item level uses, so materials follow item level (ACI-659). Those
tables also hold the runed rod bonus rows. Required skill stays 1.

Vendor-sold items are excluded entirely — an infinitely purchasable
disenchantable item is a gold->materials faucet. Exclusion is live
`npc_vendor` membership at generation time; previously-flagged items that
turn out to be vendor-sold are reverted to pure stock values directly
against the DB (stock base already has them clean, so rebuilds need no
revert SQL).

Discovery is a live query for white statless armor/weapons (Blizzard
test/dev items name-filtered). Claimed entries persist in
data/f081_whites_roster.json and are re-emitted every run.

Output is split per owning zpak so the I-244 apply-cascade keeps the flags
live when a zpak regenerates its item INSERTs:
  - stock entries           -> zpaks/zep-items/sql/zz_[F-081]_purge_whites.sql
  - goblin zone (84300-799) -> zpaks/zep-goblin-start/sql/zz_[I-243]_purge_whites.sql
  - gilneas zone (85100-499) -> zpaks/zep-gilneas-start/sql/zz_[I-499]_purge_whites.sql
Entries in an unmapped custom range are skipped with a warning — add the
range to CUSTOM_ZPAK_RANGES (and reserve it in Item Reservations.csv).

Re-run (then `zep world sql changed`) after adding white gear OR changing
vendor stock.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from ..creature.common import get_db_connection

DATA_DIR = Path(__file__).parent / "data"
ROSTER_PATH = DATA_DIR / "f081_whites_roster.json"

DESCRIPTION = "Disenchantable."

STOCK_MAX_ENTRY = 56899  # below the custom reservation blocks

# Custom entry ranges -> owning zpak (see Item Reservations.csv). The file
# emitted into a custom zpak must sort AFTER its zz_[AUTO,*] item INSERTs so
# the I-244 cascade re-applies it on regen.
CUSTOM_ZPAK_RANGES = {
    "zep-goblin-start": [(84300, 84799)],
    "zep-gilneas-start": [(85100, 85499)],
}

ZPAK_OUTPUT_FILES = {
    "zep-items": "zz_[F-081]_purge_whites.sql",
    "zep-goblin-start": "zz_[I-243]_purge_whites.sql",
    "zep-gilneas-start": "zz_[I-499]_purge_whites.sql",
}

# Stock green bands: (highest ItemLevel, armor DisenchantID, weapon DisenchantID).
# No stock green sits at 66-78 (Classic ends at 65, Outland starts at 79);
# whites there use the first Outland band.
DISENCHANT_BANDS = [
    (15, 1, 21), (20, 2, 22), (25, 3, 23), (30, 4, 24), (35, 5, 25),
    (40, 6, 26), (45, 7, 27), (50, 8, 28), (55, 9, 29), (60, 10, 30),
    (65, 11, 31), (80, 12, 32), (101, 13, 32), (129, 14, 33),
    (153, 15, 34), (999, 16, 35),
]

# Every stat pair is written as 0: flagged whites have no stats.
NO_STATS_SET = ", ".join(
    f"`stat_type{i}` = 0, `stat_value{i}` = 0" for i in range(1, 11))

DISCOVERY_SQL = """
SELECT entry, name, class, subclass, InventoryType FROM item_template
WHERE Quality = 1
  AND ((class = 2 AND subclass NOT IN (14, 20))
       OR (class = 4 AND subclass IN (1, 2, 3, 4, 6)))
  AND InventoryType NOT IN (0, 4, 18, 19)
  AND stat_value1 = 0 AND stat_value2 = 0 AND stat_value3 = 0
  AND stat_value4 = 0 AND stat_value5 = 0 AND stat_value6 = 0
  AND stat_value7 = 0 AND stat_value8 = 0 AND stat_value9 = 0
  AND stat_value10 = 0
  AND entry NOT IN (SELECT DISTINCT item FROM npc_vendor)
  AND name NOT LIKE '[PH]%' AND name NOT LIKE 'Test %'
  AND name NOT LIKE '%(test)%' AND name NOT LIKE 'Monster %'
  AND name NOT LIKE '%Deprecated%' AND name NOT LIKE 'OLD%'
  AND name NOT LIKE '%QA %' AND name NOT LIKE '90 Epic%'
  AND name NOT LIKE 'PVP %' AND name NOT LIKE 'CRobinson%'
"""

# Restores the columns this generator sets; stock base is already clean so
# rebuilds never need this. Items with stock flavor text keep it.
VENDOR_REVERT_SQL = (
    "UPDATE `item_template` SET `Quality` = 1, `DisenchantID` = 0,"
    " `RequiredDisenchantSkill` = -1,"
    f" `description` = IF(`description` = '{DESCRIPTION}', '', `description`)"
    " WHERE `entry` IN ({ids})"
)


def _zpak_for_entry(entry: int) -> str | None:
    if entry <= STOCK_MAX_ENTRY:
        return "zep-items"
    for zpak, ranges in CUSTOM_ZPAK_RANGES.items():
        if any(lo <= entry <= hi for lo, hi in ranges):
            return zpak
    return None


def disenchant_id(item_class: int, item_level: int) -> int:
    """DisenchantID of a stock green of this class (2 weapon, 4 armor) and level."""
    for top, armor, weapon in DISENCHANT_BANDS:
        if item_level <= top:
            return weapon if item_class == 2 else armor
    raise ValueError(f"no disenchant band for item level {item_level}")


def load_roster() -> Dict[str, List[int]]:
    if ROSTER_PATH.exists():
        with open(ROSTER_PATH) as f:
            return {k: list(v) for k, v in json.load(f).items()}
    return {}


def save_roster(roster: Dict[str, List[int]]):
    with open(ROSTER_PATH, "w") as f:
        json.dump({k: sorted(set(v)) for k, v in sorted(roster.items())},
                  f, indent=1)
        f.write("\n")


def run(craft_root: Path, dry_run: bool = False):
    """Discover and emit the per-zpak disenchant-flag SQL.

    Returns (written_paths, summary) with the coverage, discovery, skip and
    revert counts.
    """
    roster = load_roster()
    claimed = {e for entries in roster.values() for e in entries}

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT item FROM npc_vendor")
        vendor_items = {r[0] for r in cur.fetchall()}

        cur.execute(DISCOVERY_SQL)
        discovered = cur.fetchall()

        skipped_unmapped = []
        new_count = 0
        for entry, name, *_ in discovered:
            if entry in claimed:
                continue
            zpak = _zpak_for_entry(entry)
            if zpak is None:
                skipped_unmapped.append((entry, name))
                continue
            roster.setdefault(zpak, []).append(entry)
            claimed.add(entry)
            new_count += 1

        # Vendor-sold entries leave the roster and revert to stock values.
        reverted = sorted(claimed & vendor_items)
        if reverted:
            roster = {z: [e for e in entries if e not in vendor_items]
                      for z, entries in roster.items()}
            claimed -= vendor_items
            if not dry_run:
                cur.execute(VENDOR_REVERT_SQL.format(
                    ids=",".join(map(str, reverted))))
                conn.commit()

        # Which roster entries still exist, and which have stock flavor text
        all_entries = sorted(claimed)
        present: set = set()
        flavored: set = set()
        de_ids: Dict[int, int] = {}
        for i in range(0, len(all_entries), 1000):
            chunk = all_entries[i:i + 1000]
            cur.execute(
                "SELECT entry, description, class, ItemLevel FROM item_template"
                f" WHERE entry IN ({','.join(map(str, chunk))})")
            for entry, desc, item_class, item_level in cur.fetchall():
                present.add(entry)
                de_ids[entry] = disenchant_id(item_class, item_level)
                if desc and desc != DESCRIPTION:
                    flavored.add(entry)  # keep stock flavor text
    finally:
        conn.close()

    missing = [e for e in all_entries if e not in present]
    total = 0

    written = []
    for zpak, filename in ZPAK_OUTPUT_FILES.items():
        entries = sorted(e for e in roster.get(zpak, ()) if e in present)
        if not entries:
            continue
        total += len(entries)
        out_path = craft_root / "zpaks" / zpak / "sql" / filename
        lines = [
            "-- F-081 Expanded Disenchanting: flag non-vendor white statless",
            "-- armor/weapons as disenchantable. Items STAY white (core patch 0033",
            "-- lowers the disenchant quality gate to 1-4) and have no stats; the",
            "-- 'Disenchantable.' description is the player-facing signal.",
            "-- Vendor-sold items are excluded (gold->mats faucet).",
            "-- DisenchantID = the table of a stock green of that class and item level.",
            "-- AUTO-GENERATED by `zep world item purge-whites` — do NOT hand-edit.",
            "",
        ]
        for title, ids, desc_set in (
                ("Marked with the description",
                 [e for e in entries if e not in flavored],
                 f", `description` = '{DESCRIPTION}'"),
                ("Stock flavor text kept, so no marker",
                 [e for e in entries if e in flavored], "")):
            if not ids:
                continue
            lines += [f"-- {title} ({len(ids)} items)"]
            for de_id in sorted({de_ids[e] for e in ids}):
                group = [e for e in ids if de_ids[e] == de_id]
                lines += [
                    f"UPDATE `item_template` SET `Quality` = 1, {NO_STATS_SET},"
                    f" `DisenchantID` = {de_id}, `RequiredDisenchantSkill` = 1{desc_set}"
                    f" WHERE `entry` IN ({', '.join(map(str, group))});",
                ]
            lines.append("")
        if not dry_run:
            out_path.write_text("\n".join(lines), encoding="utf-8")
        written.append(out_path)

    if not dry_run:
        save_roster(roster)

    summary = {
        "_discovered_new": new_count,
        "_total": total,
        "_flavored": len(flavored),
        "_skipped_unmapped": skipped_unmapped,
        "_missing_from_db": missing,
        "_vendor_reverted": reverted,
    }
    return written, summary
