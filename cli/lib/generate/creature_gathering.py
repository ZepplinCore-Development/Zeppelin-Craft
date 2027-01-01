"""
Generate bonus yield SQL for creatures gathered with herbalism/mining/engineering.

Some creatures use skinning_loot_template but are gathered with herbalism or mining, or
salvaged with engineering (controlled by type_flags bits). The pruning shears and mining pick generators only
cover gameobject nodes, so this script extends bonus yield to creature gathering.

Uses the same per-item SourceEntry + NegativeCondition condition pattern.
"""

from pathlib import Path
from typing import Dict, List

from .common import (
    CREATURE_HERB_BONUS_GROUP,
    CREATURE_MINING_BONUS_GROUP,
    CREATURE_SALVAGE_BONUS_GROUP,
    bonus_group,
    check_source_groups,
    default_output_path,
    query_rows,
    sql_escape,
)

# Gathering type configs
GATHER_TYPES = [
    {
        'name': 'Herbalism',
        'type_flag': 256,
        'ref_start': 96000,
        'ref_end': 96099,
        'slot_start': 20000,
        'first_group': CREATURE_HERB_BONUS_GROUP,
        'tiers': [
            {'name': 'Journeyman', 'spell': 91140, 'chance': 10, 'tier_id': 1},
            {'name': 'Artisan', 'spell': 91141, 'chance': 20, 'tier_id': 2},
            {'name': 'Master', 'spell': 91142, 'chance': 30, 'tier_id': 3},
            {'name': 'Grand Master', 'spell': 91143, 'chance': 40, 'tier_id': 4},
        ],
        'tool': 'Pruning Shears',
    },
    {
        'name': 'Mining',
        'type_flag': 512,
        'ref_start': 96500,
        'ref_end': 96599,
        'slot_start': 20500,
        'first_group': CREATURE_MINING_BONUS_GROUP,
        'tiers': [
            {'name': 'Journeyman', 'spell': 91158, 'chance': 10, 'tier_id': 1},
            {'name': 'Artisan', 'spell': 91159, 'chance': 20, 'tier_id': 2},
            {'name': 'Master', 'spell': 91160, 'chance': 30, 'tier_id': 3},
            {'name': 'Grand Master', 'spell': 91161, 'chance': 40, 'tier_id': 4},
        ],
        'tool': 'Mining Pick',
    },
    {
        'name': 'Engineering',
        'type_flag': 32768,
        'ref_start': 96600,
        'ref_end': 96699,
        'slot_start': 21000,
        'first_group': CREATURE_SALVAGE_BONUS_GROUP,
        # Every bonus is exactly one item; the tables behind a reference row are included.
        'one_item': True,
        'tiers': [
            {'name': 'Journeyman', 'spell': 91214, 'chance': 10, 'tier_id': 1},
            {'name': 'Artisan', 'spell': 91215, 'chance': 20, 'tier_id': 2},
            {'name': 'Master', 'spell': 91216, 'chance': 30, 'tier_id': 3},
            {'name': 'Grand Master', 'spell': 91217, 'chance': 40, 'tier_id': 4},
        ],
        'tool': 'Tinkering Tools',
    },
]

OUTPUT_FILENAME = 'zz_[AUTO,F-001]_creature_gathering_loot.sql'


def generate(craft_root: Path, output: Path = None) -> Path:
    """Generate creature gathering bonus yield SQL.

    Returns the path to the generated file.
    """
    output = output or default_output_path(craft_root, OUTPUT_FILENAME)

    lines: List[str] = []
    lines.append('-- =====================================================')
    lines.append('-- CREATURE GATHERING BONUS YIELD SYSTEM')
    lines.append('-- =====================================================')
    lines.append('-- Extends pruning shears / mining pick / tinkering tools bonus yield to creatures')
    lines.append("-- that are 'skinned' using herbalism, mining or engineering (type_flags)")
    lines.append('-- =====================================================')
    lines.append('')

    # Cleanup
    lines.append('-- Cleanup existing entries')
    lines.append('DELETE FROM reference_loot_template WHERE Entry BETWEEN 96000 AND 96099;')
    lines.append('DELETE FROM reference_loot_template WHERE Entry BETWEEN 96500 AND 96599;')
    lines.append('DELETE FROM reference_loot_template WHERE Entry BETWEEN 96600 AND 96699;')
    lines.append('DELETE FROM skinning_loot_template WHERE Reference BETWEEN 96000 AND 96099;')
    lines.append('DELETE FROM skinning_loot_template WHERE Reference BETWEEN 96500 AND 96599;')
    lines.append('DELETE FROM skinning_loot_template WHERE Reference BETWEEN 96600 AND 96699;')
    lines.append('DELETE FROM conditions WHERE SourceTypeOrReferenceId = 10 AND SourceGroup BETWEEN 96000 AND 96099;')
    lines.append('DELETE FROM conditions WHERE SourceTypeOrReferenceId = 10 AND SourceGroup BETWEEN 96500 AND 96599;')
    lines.append('DELETE FROM conditions WHERE SourceTypeOrReferenceId = 10 AND SourceGroup BETWEEN 96600 AND 96699;')
    lines.append('')

    total_tables = 0

    for gt in GATHER_TYPES:
        loot_tables = _query_loot_tables(gt['type_flag'])
        check_source_groups('skinning_loot_template', [lt['entry'] for lt in loot_tables])
        _generate_for_type(lines, gt, loot_tables)
        total_tables += len(loot_tables)

    lines.append('-- Done!')
    output.write_text('\n'.join(lines) + '\n')
    return output


def _query_loot_tables(type_flag: int) -> list:
    """Get unique skinning loot tables for a specific gather type."""
    query = f"""
    SELECT DISTINCT slt.Entry, MIN(ct.name) as example_name
    FROM skinning_loot_template slt
    JOIN creature_template ct ON ct.skinloot = slt.Entry
    WHERE (ct.type_flags & {type_flag}) != 0
    GROUP BY slt.Entry
    ORDER BY slt.Entry;
    """
    rows = query_rows(query)
    return [{
        'entry': int(r[0]),
        'example_name': r[1] if len(r) > 1 and r[1] != 'NULL' else f'Entry {r[0]}',
    } for r in rows]


def _query_items(entry: int) -> list:
    """Get loot items for a skinning loot table (excluding references)."""
    query = f"""
    SELECT Item, Chance, QuestRequired, MinCount, MaxCount
    FROM skinning_loot_template
    WHERE Entry = {entry}
        AND Reference = 0
        AND Item > 0
    ORDER BY Item;
    """
    rows = query_rows(query)
    return [{
        'item': int(r[0]),
        'chance': float(r[1]),
        'quest_req': int(r[2]),
        'min_count': int(r[3]),
        'max_count': int(r[4]),
    } for r in rows]


# Independent rolls may come up empty this often before a bonus is turned into one group roll.
MAX_EMPTY_BONUS = 0.2


def _query_salvage_items(entry: int) -> list:
    """Items of a salvage table with their relative weight as `chance`, references included.

    Weights are the chance to see the item on a corpse: its own chance, or an equal share of
    what its group leaves over (chance 0), times the chance of the reference row it sits behind.
    """
    def read(table, table_entry, factor, depth):
        rows = query_rows(f"""
        SELECT Item, Reference, Chance, GroupId, MinCount, MaxCount FROM {table}
        WHERE Entry = {table_entry} AND Reference NOT BETWEEN 96000 AND 96999
        ORDER BY Item;
        """)
        used: Dict[int, float] = {}
        equal: Dict[int, int] = {}
        for _, _, chance, group, _, _ in rows:
            used[int(group)] = used.get(int(group), 0) + float(chance)
            equal[int(group)] = equal.get(int(group), 0) + (float(chance) == 0)
        for item, ref, chance, group, min_count, max_count in rows:
            weight = float(chance)
            if not weight and int(group):
                weight = max(0.0, 100 - used[int(group)]) / equal[int(group)]
            if int(ref):
                if depth >= 3:
                    raise RuntimeError(f'salvage table {entry}: references nested too deep')
                read('reference_loot_template', abs(int(ref)), factor * weight / 100, depth + 1)
                continue
            if int(item) in found:
                # conditions bind to an item id, so an item may appear once per bonus table
                raise RuntimeError(f'salvage table {entry}: item {item} listed twice')
            found[int(item)] = {
                'item': int(item), 'chance': factor * weight, 'quest_req': 0,
                'min_count': int(min_count), 'max_count': int(max_count),
            }

    found: Dict[int, dict] = {}
    read('skinning_loot_template', entry, 1.0, 0)
    return [found[i] for i in sorted(found) if found[i]['chance'] > 0]


def _one_item_rows(items: list, group: int) -> list:
    """(item, chance, group) for a bonus of exactly one item, in the proportions of the table."""
    total = sum(item['chance'] for item in items)
    shares = [round(item['chance'] * 100 / total, 3) for item in items]
    top = shares.index(max(shares))
    shares[top] = round(shares[top] + 100 - sum(shares), 3)
    return [(item, share, group) for item, share in zip(items, shares)]


def _bonus_rows(items: list, group: int) -> list:
    """(item, chance, group) for one bonus reference.

    Zero-chance items share `group` (one of them always drops); the others roll on their own.
    When nothing is guaranteed and all rolls would miss in over 20% of bonuses (e.g. herb table
    100045: 20/20/20/20/5/15 = 33% empty, so a 40% tool paid out 27%), the items become one
    group scaled to 100%: every bonus then yields exactly one item, in the same proportions.
    """
    miss = 1.0
    for item in items:
        miss *= max(0.0, 1 - item['chance'] / 100) if item['chance'] else 0.0
    if miss > MAX_EMPTY_BONUS:
        total = sum(item['chance'] for item in items)
        return [(item, round(item['chance'] * 100 / total, 3), group) for item in items]
    return [(item, item['chance'], group if item['chance'] == 0 else 0) for item in items]


def _generate_for_type(lines: List[str], gt: dict, loot_tables: list):
    """Generate all 3 phases for a single gather type."""
    type_name = gt['name']
    tiers = gt['tiers']
    tool = gt['tool']

    lines.append(f'-- =====================================================')
    lines.append(f'-- {type_name.upper()} CREATURES ({len(loot_tables)} unique loot tables)')
    lines.append(f'-- Tool: {tool}')
    lines.append(f'-- =====================================================')
    for lt in loot_tables:
        lines.append(f"-- {lt['example_name']} (Loot Entry: {lt['entry']})")
    lines.append('')

    # Phase 1: Create reference loot tables
    if gt['ref_start'] + len(loot_tables) * len(tiers) - 1 > gt['ref_end']:
        raise RuntimeError(f"{type_name}: {len(loot_tables)} loot tables do not fit the reference range")

    items_by_entry: Dict[int, list] = {}
    ref_id = gt['ref_start']

    for lt in loot_tables:
        entry = lt['entry']
        name = lt['example_name']

        items = _query_salvage_items(entry) if gt.get('one_item') else _query_items(entry)
        items_by_entry[entry] = items

        if not items:
            ref_id += 4
            continue

        lines.append(f"-- {name} (Entry: {entry})")
        for tier in tiers:
            tier_ref_id = ref_id + (tier['tier_id'] - 1)
            tier_name = tier['name']
            lines.append(f"-- {name} - {tier_name} {tool} Bonus (Ref {tier_ref_id})")
            group = bonus_group(gt['first_group'], tier['tier_id'])
            bonus_rows = _one_item_rows if gt.get('one_item') else _bonus_rows
            for item, chance, group_id in bonus_rows(items, group):
                lines.append(f"INSERT INTO reference_loot_template (Entry, Item, Chance, GroupId, QuestRequired, MinCount, MaxCount, Comment) VALUES")
                lines.append(f"    ({tier_ref_id}, {item['item']}, {chance}, {group_id}, 0, {item['min_count']}, {item['max_count']}, 'Bonus from {tier_name} {tool}');")
            lines.append('')

        ref_id += 4
        lines.append('')

    # Phase 2: Link references to skinning loot tables
    lines.append(f'-- Link {type_name} creature references to skinning_loot_template')
    lines.append('')

    ref_id = gt['ref_start']
    item_slot_id = gt['slot_start']

    for lt in loot_tables:
        entry = lt['entry']
        if not items_by_entry.get(entry):
            ref_id += 4
            continue

        for tier in tiers:
            tier_ref_id = ref_id + (tier['tier_id'] - 1)
            chance = tier['chance']
            lines.append(f"INSERT INTO skinning_loot_template (Entry, Item, Reference, Chance, QuestRequired, LootMode, GroupId, MinCount, MaxCount, Comment) VALUES")
            lines.append(f"    ({entry}, {item_slot_id}, {tier_ref_id}, {chance}, 0, 1, 0, 1, 1, '{tier['name']} {tool} Bonus');")
            item_slot_id += 1

        ref_id += 4
        lines.append('')

    # Phase 3: Per-item conditions with NegativeCondition
    lines.append(f'-- {type_name} creature conditions (per-item with mutual exclusion)')
    lines.append('')

    ref_id = gt['ref_start']
    for lt in loot_tables:
        entry = lt['entry']
        name = lt['example_name']
        sql_name = sql_escape(name)
        items = items_by_entry.get(entry, [])

        if not items:
            ref_id += 4
            continue

        for tier in tiers:
            tier_ref_id = ref_id + (tier['tier_id'] - 1)
            tier_name = tier['name']
            spell_id = tier['spell']

            lines.append(f"-- {name} - {tier_name} {tool} conditions (Ref {tier_ref_id})")
            for item in items:
                item_id = item['item']

                # Positive: MUST have this tier's aura
                lines.append(f"INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, Comment) VALUES")
                lines.append(f"    (10, {tier_ref_id}, {item_id}, 0, 0, 1, 0, {spell_id}, 0, 0, 0, '{tier_name} {tool} - {sql_name}');")

                # Negative: MUST NOT have higher tier auras
                for higher_tier in tiers:
                    if higher_tier['tier_id'] > tier['tier_id']:
                        higher_name = higher_tier['name']
                        higher_spell = higher_tier['spell']
                        lines.append(f"INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, Comment) VALUES")
                        lines.append(f"    (10, {tier_ref_id}, {item_id}, 0, 0, 1, 0, {higher_spell}, 0, 0, 1, 'Block {tier_name} if {higher_name} active - {sql_name}');")

            lines.append('')

        ref_id += 4
        lines.append('')
