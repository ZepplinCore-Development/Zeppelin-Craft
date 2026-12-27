"""ACF-244 / ACI-618 - one achievement per Rare Hunt zone: kill each of the zone's rares.

The zones and their rares are read from the live world DB (the ZEPRARE zone pools, exactly what the core rolls
from), so a zone plan or `rare zones --build` that has been applied is picked up by the next run. Shaped like
stock Bloody Rare (1311 / 1312): type 0 (kill creature) criteria, one per rare, named after it, in the Exploration
category of the zone's continent.

Writes three files and keeps the ids in zpaks/zep-rares/achievement_ids.json:
  zep-rares/dbc/[AUTO,F-244]_achievement.sql, [AUTO,F-244]_achievement_criteria.sql   (client + server DBC)
  zep-rares/sql/zz_[F-244]_rare_achievements.sql                                      (world DB)

Traps:
- The core SKIPS a kill criterion that has no `achievement_criteria_data` row (AchievementMgr: `if (!data ...)
  continue`), silently. The world file gives every criterion the empty row (type 0), as stock has for 1311.
- An issued achievement must never disappear: the worldserver deletes every character's row of an achievement that
  is missing from the DBC at boot. A zone whose pool is gone is still written, from the rares last seen (RETAINED).
- Ids are keyed on zone, and on zone:entry for criteria, because a character's progress hangs on them.
- A phased zone only one side can enter (plan "phase_mask" and one "sides", Gilneas) gets that side's achievement;
  everywhere else both sides can go and kill, also in a zone whose trophies are for one side.
- Account-wide sharing (ACF-254) shares the finished achievement, not single kills.
"""
from __future__ import annotations

import json
from collections import defaultdict

from lib import rare as rl
from lib.loremaster import LOC_FLAGS, _alloc, _q, _rows

ACH_RANGE = (5400, 5499)
CRIT_RANGE = (14200, 15199)
ID_FILE = rl.ZPAK / 'achievement_ids.json'
SQL_ACH = rl.ZPAK / 'dbc' / '[AUTO,F-244]_achievement.sql'
SQL_CRIT = rl.ZPAK / 'dbc' / '[AUTO,F-244]_achievement_criteria.sql'
SQL_DATA = rl.ZPAK / 'sql' / 'zz_[F-244]_rare_achievements.sql'

CONTINENT_CATEGORY = {0: 14777, 1: 14778, 530: 14779, 571: 14780}   # Exploration > Eastern Kingdoms ...
ICON, ICON_NORTHREND = 134, 3638      # the icons of stock Bloody Rare and Frostbitten
POINTS = 10
FIRST_ORDER = 100                     # after the stock Explore <zone> rows of the category


def _side_locked() -> dict:
    """{zone id: achievement faction} for phased zones only one side can enter."""
    out = {}
    for p in (rl.ZPAK / 'plans').glob('*.json'):
        plan = json.loads(p.read_text())
        if rl.phase_mask(plan) != 1 and len(rl.sides(plan)) == 1:
            out[int(plan['zone'])] = {'A': 1, 'H': 0}[rl.sides(plan)]
    return out


def zones(world_query, dbc_query) -> dict:
    """{zone id: {name, category, faction, rares: {entry: name}}} of every live ZEPRARE zone pool."""
    found = defaultdict(lambda: {'rares': {}, 'map': None})
    for desc, map_id, entry, name in _rows(world_query(
            "SELECT DISTINCT pt.description, c.map, c.id, ct.name FROM pool_template pt "
            "JOIN pool_pool pp ON pp.mother_pool = pt.entry JOIN pool_creature pc ON pc.pool_entry = pp.pool_id "
            "JOIN creature c ON c.guid = pc.guid JOIN creature_template ct ON ct.entry = c.id "
            "WHERE pt.description LIKE 'ZEPRARE %'"), 'zone pools'):
        z = found[int(desc.split()[1])]
        z['map'] = int(map_id)
        z['rares'][int(entry)] = name
    if not found:
        return {}
    names = {int(i): n for i, n in _rows(dbc_query(
        f"SELECT id, name_enus FROM areatable WHERE id IN ({','.join(map(str, found))})"), 'areatable')}
    explore = {n[len('Explore '):]: int(c) for n, c in _rows(dbc_query(
        "SELECT name_enus, category FROM achievement WHERE name_enus LIKE 'Explore %' "
        f"AND category IN ({','.join(map(str, CONTINENT_CATEGORY.values()))})"), 'explore achievements')}
    locked = _side_locked()
    # the Explore row first: Azuremyst, Ghostlands and their neighbours are on the Outland map
    return {zid: dict(name=names[zid], category=explore.get(names[zid]) or CONTINENT_CATEGORY[z['map']],
                      faction=locked.get(zid, -1), rares=z['rares']) for zid, z in found.items()}


def generate(world_query, dbc_query, write=True):
    """Regenerate the three SQL files and the id file. Returns (rows, changed); a row = (zone id, achievement id,
    zone dict, retained)."""
    ids = json.loads(ID_FILE.read_text()) if ID_FILE.exists() else {'achievement': {}, 'criteria': {}, 'zones': {}}
    live = zones(world_query, dbc_query)
    seen = {int(k): dict(v, rares={int(e): n for e, n in v['rares'].items()}) for k, v in ids['zones'].items()}
    every = {**seen, **live}
    used_a, used_c = set(ids['achievement'].values()), set(ids['criteria'].values())

    rows, ach, crit, order = [], [], [], defaultdict(lambda: FIRST_ORDER)
    for zid, z in sorted(every.items(), key=lambda kv: (kv[1]['category'], kv[1]['name'])):
        aid = _alloc(ids['achievement'], str(zid), ACH_RANGE, used_a)
        rows.append((zid, aid, z, zid not in live))
        ach.append((aid, f"""INSERT INTO `achievement` SET
  `id` = {aid},
  `faction` = {z['faction']},
  `map` = -1,
  `previous` = 0,
  `name_enus` = {_q('Rare Hunt: ' + z['name'])},
  `name_flags` = {LOC_FLAGS},
  `desc_enus` = {_q(f"Kill all of the rare creatures of {z['name']} listed below.")},
  `desc_flags` = {LOC_FLAGS},
  `category` = {z['category']},
  `points` = {POINTS},
  `order_in_category` = {order[z['category']]},
  `flags` = 0,
  `spell_icon` = {ICON_NORTHREND if z['category'] == CONTINENT_CATEGORY[571] else ICON},
  `reward_enus` = '',
  `reward_flags` = {LOC_FLAGS},
  `min_criteria_demand` = 0,
  `linked_achievement` = 0;"""))
        order[z['category']] += 1
        for i, (entry, name) in enumerate(sorted(z['rares'].items(), key=lambda r: r[1]), 1):
            cid = _alloc(ids['criteria'], f'{zid}:{entry}', CRIT_RANGE, used_c)
            crit.append((cid, f"""INSERT INTO `achievement_criteria` SET
  `id` = {cid},
  `achievement_id` = {aid},
  `type` = 0,
  `req_asset_id` = {entry},
  `req_asset_count` = 1,
  `desc_enus` = {_q(name)},
  `desc_flags` = {LOC_FLAGS},
  `flags` = 0,
  `ui_order` = {i};"""))
    ids['zones'] = {str(k): dict(v, rares={str(e): n for e, n in v['rares'].items()}) for k, v in every.items()}

    def head(what):
        return (f'-- [F-244] zep-rares: GENERATED by `zep world rare achievements` - do not hand-edit.\n-- {what}\n\n')

    files = {
        SQL_ACH: head('One achievement per Rare Hunt zone (ACI-618).')
        + f"DELETE FROM `achievement` WHERE `id` BETWEEN {ACH_RANGE[0]} AND {ACH_RANGE[1]};\n\n"
        + '\n\n'.join(s for _, s in sorted(ach)) + '\n',
        SQL_CRIT: head('Kill each rare of the zone (ACI-618).')
        + f"DELETE FROM `achievement_criteria` WHERE `id` BETWEEN {CRIT_RANGE[0]} AND {CRIT_RANGE[1]};\n\n"
        + '\n\n'.join(s for _, s in sorted(crit)) + '\n',
        SQL_DATA: head('The core ignores a kill criterion without a row here, so each gets the empty one (ACI-618).')
        + f"DELETE FROM `achievement_criteria_data` WHERE `criteria_id` BETWEEN {CRIT_RANGE[0]} AND {CRIT_RANGE[1]};\n"
        + "INSERT INTO `achievement_criteria_data` (`criteria_id`, `type`, `value1`, `value2`, `ScriptName`) VALUES\n"
        + ',\n'.join(f"({c}, 0, 0, 0, '')" for c, _ in sorted(crit)) + ';\n',
    }
    changed = any(not f.exists() or f.read_text() != text for f, text in files.items())
    if write:
        for f, text in files.items():
            f.write_text(text)
        ID_FILE.write_text(json.dumps(ids, indent=1, sort_keys=True, ensure_ascii=False) + '\n')
    return rows, changed


def sync(world_query, dbc_query, apply_dbc):
    """PATCH-Z preprocessor `rare-achievement-sync` (zep-legacy, before dbc-export): regenerate, then always apply
    all three files (idempotent, under a second). Returns (ok, message)."""
    rows, changed = generate(world_query, dbc_query)
    if not rows:
        return False, 'rare-achievement-sync: no ZEPRARE zone pools in the world DB'
    for f, apply in ((SQL_ACH, apply_dbc), (SQL_CRIT, apply_dbc), (SQL_DATA, world_query)):
        ok, out = apply(f.read_text())
        if not ok:
            return False, f'rare-achievement-sync: applying {f.name} failed: {out.strip()}'
    kept = [z['name'] for _, _, z, retained in rows if retained]
    return True, (f"rare-achievement-sync: applied {len(rows)} zones, {sum(len(z['rares']) for _, _, z, _ in rows)} "
                  f"rares, SQL {'changed' if changed else 'unchanged'}"
                  + (f"; RETAINED (no zone pool any more): {', '.join(kept)}" if kept else ''))
