"""Orchestrator for F-013 — walks the matrix, writes one AUTO SQL file
per (tier, difficulty)."""

import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from .generator import RELIC_SPELL_BASE, RELIC_SPELL_SLOTS, generate_row
from .matrix import MatrixCell, iter_cells
from .reservations import RESERVATIONS, entry_id, range_for

# F-013 Phase 6: relic spell SQL file (effect-aura spells used by relic items
# emitted via build_relic_for_cell). Lives in the zep-items zpak alongside
# F-028's own spell file so PATCH-Z picks them up via the same DBC pipeline.
RELIC_SPELL_FILENAME = "[AUTO,F-013]_relic_spells.sql"

DATA_DIR = Path(__file__).parent / "data"

OUTPUT_FILENAME_TEMPLATE = "zz_[AUTO,F-013]_{tier}_{difficulty}_items.sql"

# Column write order for the INSERT SET — matches the legacy hand-authored
# files for diff-friendliness and ensures explicit column ordering.
COLUMN_ORDER = [
    "entry", "class", "subclass", "SoundOverrideSubclass", "name",
    "displayid", "Quality", "Flags", "InventoryType", "AllowableClass",
    "AllowableRace", "ItemLevel", "RequiredLevel",
    "bonding",
    "flagsCustom", "VerifiedBuild",
    "DisenchantID", "RequiredDisenchantSkill",
]

# Weapon-only columns (emitted when generator.compute_weapon_damage returns
# values for the cell). Non-weapons leave these at item_template defaults.
WEAPON_COLUMNS = ["dmg_min1", "dmg_max1", "delay"]

# Armor / shield columns (only emitted when generator computes them for the cell).
ARMOR_COLUMNS = ["armor", "block"]

# Relic columns (only emitted for F-013 Phase 6 relic cells).
RELIC_COLUMNS = ["spellid_1", "spelltrigger_1", "TotemCategory", "description"]


def _load_tier_config():
    with open(DATA_DIR / "tier_config.json") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def _format_value(v) -> str:
    if isinstance(v, str):
        return f"'{v}'"
    return str(v)


def _format_row(row: dict) -> str:
    """Format one item_template row as DELETE + INSERT SET, one var per line."""
    entry = row["entry"]
    lines = [f"DELETE FROM `item_template` WHERE `entry` = {entry};"]
    lines.append("INSERT INTO `item_template` SET")

    var_lines = []
    for col in COLUMN_ORDER:
        var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    # Weapon damage (only present for class=2 weapons)
    for col in WEAPON_COLUMNS:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    # Armor / block (only present for class=4 armor items + shields)
    for col in ARMOR_COLUMNS:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    # Relic columns (only present for F-013 Phase 6 effect-aura relics)
    for col in RELIC_COLUMNS:
        if col in row:
            var_lines.append(f"  `{col}` = {_format_value(row[col])}")
    # Stats: stat_type1/stat_value1 ... stat_typeN/stat_valueN
    for i, (stat_type, stat_value) in enumerate(row["stats"], start=1):
        var_lines.append(f"  `stat_type{i}` = {stat_type}")
        var_lines.append(f"  `stat_value{i}` = {stat_value}")

    lines.append(",\n".join(var_lines) + ";")
    return "\n".join(lines)


def _generate_for(
    tier: str, difficulty: str, seed: int, verbose: bool
) -> Tuple[List[str], List[str]]:
    """Generate SQL statements for one (tier, difficulty) — does not write.

    Returns (item_statements, relic_spell_statements). Relic cells emit a
    spell SQL block alongside the item; non-relic cells contribute only items.
    """
    tier_cfg = _load_tier_config()[tier]
    required_level = tier_cfg["required_level"]
    item_level = tier_cfg[f"{difficulty}_item_level"]

    # Range cleanup FIRST: the reservation block belongs exclusively to this
    # (tier, difficulty), so clear it wholesale before re-inserting. Older
    # generations emitted more entries (e.g. rare-quality variants, 718/file)
    # and per-entry DELETE+INSERT never removed the orphans — stale rows with
    # ancient stat rolls (Mp5-343 rings etc.) lingered in item_template and
    # poisoned `zep world item validate` cohorts.
    lo, hi = range_for(tier, difficulty)
    item_statements: List[str] = [
        f"-- Clear the full reservation range (orphan-proof idempotency)\n"
        f"DELETE FROM `item_template` WHERE `entry` BETWEEN {lo} AND {hi};"
    ]
    spell_statements: List[str] = []
    for cell in iter_cells():
        eid = entry_id(tier, difficulty, cell.matrix_index)
        row = generate_row(
            cell,
            entry_id=eid,
            item_level=item_level,
            required_level=required_level,
            seed_base=seed,
            tier=tier,
            difficulty=difficulty,
        )
        if row is None:
            # Cell skipped (e.g. relic cell with no preset)
            continue
        # Side-channel: a relic row carries its spell SQL; collect & strip
        spell_sql = row.pop("_relic_spell_sql", None)
        if spell_sql:
            spell_statements.append(spell_sql)
        item_statements.append(_format_row(row))
        if verbose:
            print(f"  [{tier}/{difficulty}] {eid} {cell.label}")

    return item_statements, spell_statements


def _write_file(output_path: Path, header: str, statements: Iterable[str]):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n\n".join(statements)
    text = f"-- {header}\n-- AUTO-generated by `zep world item generate` (F-013). DO NOT EDIT.\n\n{body}\n"
    output_path.write_text(text, encoding="utf-8")


def run(
    craft_root: Path,
    tier: str,
    difficulty: str,
    seed: int = 0,
    output_path: Path = None,
    verbose: bool = False,
) -> Tuple[Path, int]:
    """Generate one (tier, difficulty) SQL file. Returns (path, item_count).

    Also accumulates relic spell SQL — caller passes via run_all() which
    writes a single consolidated relic spell file after all tiers run.
    """
    if (tier, difficulty) not in RESERVATIONS:
        raise ValueError(f"Unknown (tier, difficulty): ({tier}, {difficulty})")

    if output_path is None:
        filename = OUTPUT_FILENAME_TEMPLATE.format(tier=tier, difficulty=difficulty)
        output_path = craft_root / "zpaks" / "zep-dungeons" / "sql" / filename

    item_statements, _spell_statements = _generate_for(tier, difficulty, seed, verbose)
    header = f"F-013 Heroic and Mythic Item Generator: {tier} {difficulty}"
    _write_file(output_path, header, item_statements)
    return output_path, len(item_statements) - 1  # minus the range-cleanup stmt


def _relic_spell_path(craft_root: Path) -> Path:
    """Where F-013 writes its relic spell DBC SQL — under the zep-items zpak
    alongside F-028's spell file, so PATCH-Z picks them up identically."""
    return craft_root / "zpaks" / "zep-items" / "dbc" / RELIC_SPELL_FILENAME


_SPELL_BLOCK_RE = re.compile(r"^DELETE FROM `spell` WHERE `id` = (\d+);", re.M)


def _spell_blocks(text: str) -> Dict[int, str]:
    """Split relic spell SQL into {spell id: DELETE + INSERT block}."""
    starts = list(_SPELL_BLOCK_RE.finditer(text))
    ends = [m.start() for m in starts[1:]] + [len(text)]
    return {int(m.group(1)): text[m.start():end].strip()
            for m, end in zip(starts, ends)}


def _write_relic_spells(
    craft_root: Path, spell_statements: List[str], scope: List[Tuple[str, str]]
) -> Path:
    """Write the relic spells of the (tier, difficulty) pairs in `scope`.

    All six pairs share one DBC SQL file, so the spells of pairs outside the
    scope are kept as they are in the file. Without that, `generate --tier X`
    would drop the other tiers' relic spells.
    """
    path = _relic_spell_path(craft_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    header = ("-- F-013 Phase 6 relic effect-aura spells\n"
              "-- AUTO-generated by `zep world item generate` (F-013 via F-028 helper).\n"
              "-- One spell per (tier, difficulty, class, role) relic matrix cell.\n"
              "-- DO NOT EDIT.\n")

    blocks: Dict[int, str] = {}
    if path.exists():
        kept = [RELIC_SPELL_BASE[pair] for pair in RESERVATIONS if pair not in scope]
        blocks = {sid: block
                  for sid, block in _spell_blocks(path.read_text(encoding="utf-8")).items()
                  if any(base <= sid < base + RELIC_SPELL_SLOTS for base in kept)}
    blocks.update(_spell_blocks("\n".join(spell_statements)))

    body = "\n\n".join(blocks[sid] for sid in sorted(blocks))
    path.write_text(header + "\n" + body + "\n\n", encoding="utf-8")
    return path


def run_all(
    craft_root: Path,
    tiers: List[str],
    difficulties: List[str],
    seed: int = 0,
    verbose: bool = False,
):
    """Run a subset of (tier, difficulty) combos. Yields (tier, difficulty, path, count).

    Also updates the one relic spell SQL file all six combos share, after all
    tiers complete; only the spells of the combos in this run are replaced.
    """
    all_spell_statements: List[str] = []
    scope: List[Tuple[str, str]] = []
    for tier in tiers:
        for difficulty in difficulties:
            if (tier, difficulty) not in RESERVATIONS:
                continue
            # Inline run() so we can capture spell statements too
            filename = OUTPUT_FILENAME_TEMPLATE.format(tier=tier, difficulty=difficulty)
            output_path = craft_root / "zpaks" / "zep-dungeons" / "sql" / filename
            item_statements, spell_statements = _generate_for(tier, difficulty, seed, verbose)
            header = f"F-013 Heroic and Mythic Item Generator: {tier} {difficulty}"
            _write_file(output_path, header, item_statements)
            all_spell_statements.extend(spell_statements)
            scope.append((tier, difficulty))
            yield tier, difficulty, output_path, len(item_statements) - 1  # minus cleanup

    # Write the consolidated relic spell file (Phase 6) — only when any tier
    # generated relic spells. Skips writing if no relic cells fired.
    if all_spell_statements:
        spell_path = _write_relic_spells(craft_root, all_spell_statements, scope)
        if verbose:
            print(f"  Wrote {len(all_spell_statements)} relic spells → {spell_path.name}")
