"""ACF-007: what is inside a cache item (item_loot_template), per class, for the Encounter Journal.

A cache rolls one row per class: item_loot_template holds a reference per class, and CONDITION_CLASS (15) on the rows
(SourceType 5 = item loot, 10 = reference loot) keeps a player's own class. So its contents are kept per class, in the
shape of an encounter's loot with the class id in place of the difficulty:
    {item: {'name', 'loot': {class id: [(item, chance, pool)]}, 'picks': {class id: [how many pool n drops]}}}
Only the items in CACHES are opened in the journal; a raid's tier cache (59000-59339) has the same table shape and can
be added here.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Optional

CACHES = (66200, 66201, 66202, 66203)       # Azeroth Heroic / Mythic x Armor / Weapon (ACF-074)
CLASSES = {1: 'Warrior', 2: 'Paladin', 3: 'Hunter', 4: 'Rogue', 5: 'Priest', 6: 'Death Knight', 7: 'Shaman',
           8: 'Mage', 9: 'Warlock', 11: 'Druid'}
ITEM_LOOT, REFERENCE_LOOT = 5, 10           # conditions.SourceTypeOrReferenceId
CONDITION_CLASS = 15


def _allowed(groups: Optional[Dict[int, List[dict]]], cls: int) -> bool:
    """Class conditions of one loot row: ElseGroups are alternatives, the rows of one must all hold."""
    return not groups or any(all(bool(c['v'] & (1 << (cls - 1))) != bool(c['n']) for c in g) for g in groups.values())


def contents(db, loot, sort_key, load_items, report: Optional[list] = None) -> Dict[int, dict]:
    """loot = journal._Loot (reference rows, item cache); load_items(ids) fills loot-item data for sort_key."""
    ids = ','.join(map(str, CACHES))
    names = {r['entry']: r['name'] for r in db.w(f"SELECT entry, name FROM item_template WHERE entry IN ({ids})")}
    top = defaultdict(list)
    for r in db.w("SELECT Entry, Item, Reference, Chance, GroupId, MinCount, MaxCount FROM item_loot_template "
                  f"WHERE Entry IN ({ids})"):
        top[r['Entry']].append(r)
    conds = defaultdict(lambda: defaultdict(list))
    for r in db.w("SELECT SourceTypeOrReferenceId t, SourceGroup g, SourceEntry i, ElseGroup e, ConditionValue1 v, "
                  "NegativeCondition n FROM conditions WHERE SourceTypeOrReferenceId IN (5, 10) "
                  f"AND ConditionTypeOrReference = {CONDITION_CLASS}"):
        conds[(r['t'], r['g'], r['i'])][r['e']].append(r)

    def walk(rows, kind, entry, cls, scale, got, pools, depth=0):
        chances = loot._group_chances(rows)
        size, total = defaultdict(int), defaultdict(float)
        for r, ch in chances:
            if r['GroupId'] and not r['Reference']:
                size[r['GroupId']] += 1
                total[r['GroupId']] += ch
        for r, ch in chances:
            if not _allowed(conds.get((kind, entry, r['Item'])), cls):
                continue
            p = scale * min(ch, 100.0) / 100.0
            if r['Reference']:
                if depth < 4:
                    walk(loot.ref.get(r['Reference'], []), REFERENCE_LOOT, r['Reference'], cls, p, got, pools, depth + 1)
                continue
            got[r['Item']] = max(got.get(r['Item'], 0.0), p)
            g = r['GroupId']
            if g and size[g] > 1 and 90 <= total[g] <= 110 and scale >= 99.9:
                pools.setdefault(r['Item'], (kind, entry, g))

    raw = {}
    for cache in CACHES:
        for cls in CLASSES:
            got, pools = {}, {}
            walk(top[cache], ITEM_LOOT, cache, cls, 100.0, got, pools)
            if got:
                raw[(cache, cls)] = (got, pools)
    load_items({i for got, _ in raw.values() for i in got})
    out = {}
    for (cache, cls), (got, pools) in raw.items():
        c = out.setdefault(cache, {'name': names.get(cache, str(cache)), 'loot': {}, 'picks': {}})
        num, rows = {}, []
        for i in sorted((i for i in got if i in loot.items), key=lambda i: sort_key((i, got[i]))):
            k = pools.get(i)
            if k and k not in num:
                num[k] = len(num) + 1
            rows.append((i, got[i], num.get(k, 0)))
        c['loot'][cls], c['picks'][cls] = rows, [1] * len(num)
    if report is not None:
        report += [f"  cache without contents: {i} {names.get(i, '?')} (item_loot_template)" for i in CACHES if i not in out]
    return out
