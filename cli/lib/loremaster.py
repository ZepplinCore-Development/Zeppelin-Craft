"""ACF-245 - per-zone Loremaster achievements for Eastern Kingdoms and Kalimdor.

Generates the DBC SQL that turns stock Loremaster of Eastern Kingdoms / Kalimdor (1676/1677,
1678/1680) from one summed quest total into metas (criteria type 8) over one achievement per
zone and side (criteria type 11, COMPLETE_QUESTS_IN_ZONE). The Loremaster (1681/1682) is left
untouched: it already rolls the four continent metas up.

BOTH FACTIONS (ACF-254, decision 2026-12-23): achievements are shared by the account, and every
continent meta, whichever side it belongs to, lists the zone achievements of BOTH sides, so it takes
a Horde and an Alliance character. Outland and Northrend (STOCK_METAS) keep their stock criteria and
get the other side's zones added. Zones where each side has its own achievement carry the side in the
title, or the meta would list the same name twice.

Counting rules (they mirror what AchievementMgr counts, see COMPLETE_QUESTS_IN_ZONE):
- the core counts every rewarded quest whose QuestSortID == the criteria's zone id, minus
  SpecialFlags 0x100 (NO_LOREMASTER_COUNT). So the zone id IS the QuestSortID.
- "achievable" quests for a side = not disabled, not daily/weekly/monthly/repeatable, not
  NO_LOREMASTER_COUNT / UNAVAILABLE / TRACKING, no class restriction, race mask open to the side,
  and given by a spawned creature / gameobject not hostile to that side, or by an item.
  AllowableRaces alone is useless for side: most stock quests have 0 (any race).
- RACE_LOCKED zones (goblin Kezan / Lost Isles, worgen Gilneas) get an achievement but stay out
  of the continent meta, or it would be impossible for every other race (decision 2026-12-13).
  All other starter zones (Elwynn, Tirisfal, Azuremyst, Eversong...) are in the meta.
- CITIES AND SUB-AREAS COUNT TOWARD THEIR ZONE (decision 2026-12-17): a quest sort that is a capital
  (CITY_PARENT, areatable gives it no parent) or a sub-area of a zone (areatable.zone_id chain:
  Northshire Valley 9 -> Northshire 6170 -> Elwynn 12, Booty Bay 35 -> Stranglethorn, Gilneas City
  4755 -> Gilneas) is folded into the zone's achievement. The core's type 11 criterion matches ONE
  QuestSortID, so a merged zone gets one type 11 criterion per member sort and the stock summed
  form: achievement flags SUMM|BAR (0x88), every criterion carries the full requirement as its count
  and flags 3 (bar, hidden) - exactly stock 1676's shape. Dungeon / raid / battleground sub-areas
  (same name as an instance Map row: Gnomeregan, Zul'Gurub, Alterac Valley...) are not folded in.
- quests handed out only during a game event (Darkmoon Faire, holidays) are left out.
- an ExclusiveGroup > 0 counts once (only one quest of the group can be done).
- the requirement is REQUIRE_SHARE (90%, as stock Outland/Northrend) of the achievable count (rounded down), so one broken or
  chain-exclusive quest never blocks the zone. Zones with fewer than MIN_QUESTS achievable
  quests for a side, or under MIN_SIDE_SHARE of the other side's count, get none for that side.

IDs are kept stable across regenerations in loremaster_ids.json next to the SQL: a character's
progress is keyed on the achievement / criteria id, so a regenerated zone keeps its id.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from lib import zone_icons

ZPAK = Path(__file__).resolve().parents[2] / 'zpaks' / 'zep-legacy'
ID_FILE = ZPAK / 'loremaster_ids.json'
SQL_ACH = ZPAK / 'dbc' / '[AUTO,F-245]_achievement.sql'
SQL_CRIT = ZPAK / 'dbc' / '[AUTO,F-245]_achievement_criteria.sql'

ACH_RANGE = (5200, 5399)
CRIT_RANGE = (13700, 14199)
CATEGORY = 14861          # Quests > Classic
REQUIRE_SHARE = 0.90     # stock Outland/Northrend zones sit at 89-94% of achievable quests
MIN_QUESTS = 5
MIN_SIDE_SHARE = 0.10    # a side with under 10% of the other side's count gets none (Durotar Alliance: 6 stray
                         # neutral / holiday quests vs 88 Horde once Orgrimmar is folded in)
DEFAULT_ICON = 3490       # stock Loremaster of Eastern Kingdoms icon: a continent map, so give a zone that
                          # falls back to it an entry in cli/data/zone_icons.json
LOC_FLAGS = 16712190

# continent -> (map id, {side: stock meta id}); side 0 Horde, 1 Alliance
CONTINENTS = {
    'Eastern Kingdoms': (0, {1: 1676, 0: 1677}),
    'Kalimdor': (1, {1: 1678, 0: 1680}),
}
# stock Outland / Northrend metas: {side: (meta id, that side's own zone achievements)}. Zones with one
# achievement for both sides (Zangarmarsh, Icecrown...) are already in both metas.
STOCK_METAS = {
    'Outland': {1: (1262, (1189, 1191, 1192)), 0: (1274, (1271, 1272, 1273))},
    'Northrend': {1: (41, (33, 34, 35, 37)), 0: (1360, (1358, 1356, 1359, 1357))},
}
# zones that belong to a continent but whose zone map is not on map 0/1
EXTRA_ZONES = {4298: 0}   # Plaguelands: The Scarlet Enclave (death knight start, map 609)
# race-locked starter zones: own achievement over their race-only quests, never in the continent meta
RACE_LOCKED = {4737: 'goblin', 4720: 'goblin', 4714: 'worgen', 4755: 'worgen'}  # Kezan, Lost Isles, Gilneas, Gilneas City

# capitals: areatable gives them no parent zone, so their zone is named here
CITY_PARENT = {1637: 14, 1638: 215, 1497: 85, 3487: 3430,      # Orgrimmar, Thunder Bluff, Undercity, Silvermoon
               1519: 12, 1537: 1, 1657: 141, 3557: 3524}      # Stormwind, Ironforge, Darnassus, The Exodar
ACH_FLAGS_SUMM = 0x8 | 0x80                 # ACHIEVEMENT_FLAG_SUMM | BAR, as stock 1676 (136)
CRIT_FLAGS_SUMM = 0x1 | 0x2                 # progress bar + hidden, as stock 1676's criteria

RACES = {1: 1 | 4 | 8 | 64 | 1024 | 2048,   # human dwarf nightelf gnome draenei worgen
         0: 2 | 16 | 32 | 128 | 256 | 512}  # orc undead tauren troll goblin bloodelf
ALL_PLAYABLE = RACES[0] | RACES[1]
STOCK_RACES = {1: 1101, 0: 690}             # stock 3.3.5 race masks: a quest open to all of them is open to the side
GROUP_MASK = {1: 2, 0: 4}                   # FactionTemplate group bits: 2 Alliance, 4 Horde
SIDE_NAME = {0: 'Horde', 1: 'Alliance'}

QF_EXCLUDE = 0x400 | 0x1000 | 0x4000 | 0x8000        # tracking, daily, unavailable, weekly
SF_EXCLUDE = 0x1 | 0x10 | 0x100                      # repeatable, monthly, no loremaster count


def _rows(ok_out, what):
    ok, out = ok_out
    if not ok:
        raise RuntimeError(f'{what} query failed: {out}')
    lines = [l for l in (out or '').strip().split('\n') if l]
    return [l.split('\t') for l in lines[1:]]


def zones(dbc_query):
    """{zone_id: (continent, name)} for every zone map on maps 0/1 plus EXTRA_ZONES."""
    maps = {m: c for c, (m, _) in CONTINENTS.items()}
    out = {}
    for map_id, area_id in _rows(dbc_query(
            'SELECT map_id, area_id FROM worldmaparea WHERE map_id IN (0,1) AND area_id > 0'), 'worldmaparea'):
        out[int(area_id)] = maps[int(map_id)]
    for area_id, map_id in EXTRA_ZONES.items():
        out[area_id] = maps[map_id]
    names = {int(i): n for i, n in _rows(dbc_query(
        f"SELECT id, name_enus FROM areatable WHERE id IN ({','.join(map(str, out))})"), 'areatable')}
    return {z: (c, names.get(z, str(z))) for z, c in out.items()}


def members(world_query, dbc_query, zs):
    """{zone: [quest sorts counted for it]}: the zone itself, its capital (CITY_PARENT) and every
    sub-area whose areatable.zone_id chain reaches it, except dungeon / raid / battleground areas
    (an instance Map row with the area's name). A zone that is itself folded into another zone
    (Gilneas City, the Cata start valleys 6170...) is no zone of its own."""
    areas = {int(i): (int(z), n) for i, z, n in _rows(dbc_query(
        'SELECT id, zone_id, name_enus FROM areatable'), 'areatable')}
    instances = {n for (n,) in _rows(dbc_query(
        'SELECT name_enus FROM map WHERE instance_type IN (1, 2, 3)'), 'map')}
    sorts = {int(s) for (s,) in _rows(world_query(
        'SELECT DISTINCT QuestSortID FROM quest_template WHERE QuestSortID > 0'), 'quest sorts')}

    def root(a):
        top, seen = None, set()
        while a and a not in seen:
            seen.add(a)
            if a in zs:
                top = a
            a = CITY_PARENT.get(a) or areas.get(a, (0, ''))[0]
        return top

    out = {z: [z] for z in zs}
    for s in sorted(sorts | set(zs)):
        r = root(s)
        if r is None or r == s:
            continue
        if s not in zs and s not in CITY_PARENT and areas.get(s, (0, ''))[1] in instances:
            continue
        out[r].append(s)
        out.pop(s, None)
    return {z: m for z, m in out.items() if root(z) == z}


def _faction_templates(dbc_query):
    return {int(r[0]): tuple(map(int, r[1:])) for r in _rows(dbc_query(
        'SELECT id, faction_group, friend_group, enemy_group FROM factiontemplate'), 'factiontemplate')}


def _giver_ok(tpl, side):
    """A giver serves a side unless it is hostile to it or aligned only with the other side
    (enemy_group alone misses e.g. Orgrimmar riding trainers, which are not flagged hostile)."""
    if tpl is None:
        return True
    group, friend, enemy = tpl
    own, other = GROUP_MASK[side], GROUP_MASK[1 - side]
    aligned = group | friend
    return not (enemy & own) and not (aligned & other and not aligned & own)


def achievable(world_query, dbc_query, zone_ids):
    """Per zone and side, two key sets: 'open' (quests every stock race of the side can take) and
    'any' (also race-only quests, e.g. goblin Kezan). A key is a quest id, or ('x', group) for
    ExclusiveGroup > 0 so a group counts once. Returns ({zone: {side: {'open': set, 'any': set}}},
    {zone: {side: [quest ids]}})."""
    tpls = _faction_templates(dbc_query)
    zl = ','.join(map(str, zone_ids))
    quests = _rows(world_query(f"""
        SELECT q.ID, q.QuestSortID, q.AllowableRaces, IFNULL(a.AllowableClasses,0), IFNULL(a.ExclusiveGroup,0)
        FROM quest_template q LEFT JOIN quest_template_addon a ON a.ID = q.ID
        WHERE q.QuestSortID IN ({zl})
          AND (q.Flags & {QF_EXCLUDE}) = 0 AND (IFNULL(a.SpecialFlags,0) & {SF_EXCLUDE}) = 0
          AND q.ID NOT IN (SELECT entry FROM disables WHERE sourceType = 1)
          AND q.ID NOT IN (SELECT quest FROM game_event_creature_quest)
          AND q.ID NOT IN (SELECT quest FROM game_event_gameobject_quest)
          AND q.ID NOT IN (SELECT questId FROM game_event_seasonal_questrelation)"""), 'quest_template')
    # givers: spawned creature / gameobject faction template; item-started = None (no faction gate)
    givers = defaultdict(list)
    for qid, fac in _rows(world_query("""
            SELECT qs.quest, ct.faction FROM creature_queststarter qs
            JOIN creature_template ct ON ct.entry = qs.id
            WHERE EXISTS (SELECT 1 FROM creature c WHERE c.id = qs.id)"""),
            'creature_queststarter'):
        givers[int(qid)].append(tpls.get(int(fac), (0, 0, 0)))
    for qid, fac in _rows(world_query("""
            SELECT qs.quest, IFNULL(ga.faction,0) FROM gameobject_queststarter qs
            LEFT JOIN gameobject_template_addon ga ON ga.entry = qs.id
            WHERE EXISTS (SELECT 1 FROM gameobject g WHERE g.id = qs.id)"""), 'gameobject_queststarter'):
        givers[int(qid)].append(tpls.get(int(fac), (0, 0, 0)))
    for (qid,) in _rows(world_query('SELECT startquest FROM item_template WHERE startquest > 0'), 'item_template'):
        givers[int(qid)].append(None)

    # chain: a follow-up started from a neutral item/object inherits the side of its predecessors
    prev = {}
    reward_next = defaultdict(list)
    for qid, pq, rn in _rows(world_query("""
            SELECT q.ID, IFNULL(a.PrevQuestID,0), q.RewardNextQuest
            FROM quest_template q LEFT JOIN quest_template_addon a ON a.ID = q.ID"""), 'quest chain'):
        if int(pq):
            prev[int(qid)] = abs(int(pq))
        if int(rn):
            reward_next[int(rn)].append(int(qid))
    memo = {}

    def side_ok(qid, side, depth=0):
        if (qid, side) in memo:
            return memo[qid, side]
        memo[qid, side] = False                       # cycle guard
        if qid in givers:
            ok = any(_giver_ok(g, side) for g in givers[qid])
        else:                                         # only reachable as an auto follow-up
            ok = any(side_ok(p, side, depth + 1) for p in reward_next.get(qid, ()))
        if ok and qid in prev:
            ok = side_ok(prev[qid], side, depth + 1)
        memo[qid, side] = ok
        return ok

    keys = defaultdict(lambda: {s: {'open': set(), 'any': set()} for s in (0, 1)})
    ids = defaultdict(lambda: {0: [], 1: []})
    for qid, sort, races, classes, xgroup in quests:
        qid, sort, races, classes, xgroup = int(qid), int(sort), int(races), int(classes), int(xgroup)
        if classes:
            continue
        races = races & ALL_PLAYABLE or ALL_PLAYABLE
        for side in (0, 1):
            if not races & RACES[side] or not side_ok(qid, side):
                continue
            key = ('x', xgroup) if xgroup > 0 else qid
            keys[sort][side]['any'].add(key)
            if races & STOCK_RACES[side] == STOCK_RACES[side]:
                keys[sort][side]['open'].add(key)
            ids[sort][side].append(qid)
    return keys, ids


def plan(world_query, dbc_query, issued=()):
    """Zone achievements to emit: dicts (continent, zone, name, faction, available, required, in_meta,
    retained). `issued` = zone:faction keys that already have an id (loremaster_ids.json): one the
    rules no longer produce is still emitted (retained, out of the meta), because the worldserver
    DELETES every character's row of an achievement that vanished from the DBC at startup.
    Every zone counts the quests open to every race of the side and is in the continent meta,
    except RACE_LOCKED zones (goblin Kezan / Lost Isles, worgen Gilneas): those get an achievement
    over their race-only quests but stay out of the meta. Starter zones like Elwynn stay in."""
    zs = zones(dbc_query)
    mem = members(world_query, dbc_query, zs)
    keys, _ = achievable(world_query, dbc_query, [s for m in mem.values() for s in m])
    merged = {z: {s: {k: set().union(*(keys[m][s][k] for m in mem[z])) for k in ('open', 'any')}
                  for s in (0, 1)} for z in mem}
    out = []
    for zone in mem:
        cont, name = zs[zone]
        per = {}
        for side in (0, 1):
            k = merged[zone][side]
            if zone in RACE_LOCKED:
                if len(k['any']) >= MIN_QUESTS:
                    per[side] = (k['any'], False)
            elif len(k['open']) >= MIN_QUESTS:
                per[side] = (k['open'], True)
        if len(per) == 2:
            small = min(per, key=lambda sd: len(per[sd][0]))
            if len(per[small][0]) < MIN_SIDE_SHARE * len(per[1 - small][0]):
                del per[small]
        if len(per) == 2 and per[0] == per[1]:
            groups = [(-1, *per[0])]
        else:
            groups = [(s, *v) for s, v in per.items()]
        for faction, ks, in_meta in groups:
            out.append(dict(continent=cont, zone=zone, name=name, faction=faction, available=len(ks),
                            required=max(1, math.floor(len(ks) * REQUIRE_SHARE)), in_meta=in_meta,
                            retained=False, sorts=mem[zone],
                            cities=[zs[s][1] for s in mem[zone][1:] if s in zs]))
    emitted = {f"{r['zone']}:{r['faction']}" for r in out}
    for key in sorted(set(issued) - emitted):
        zone, faction = map(int, key.split(':'))
        if zone not in mem:     # gone, or folded into another zone: see loremaster_ids.json retirement
            continue
        side = 0 if faction == -1 else faction
        ks = merged[zone][side]['any' if zone in RACE_LOCKED else 'open']
        cont, name = zs[zone]
        out.append(dict(continent=cont, zone=zone, name=name, faction=faction, available=len(ks),
                        required=max(1, math.floor(len(ks) * REQUIRE_SHARE)), in_meta=False, retained=True,
                        sorts=mem[zone], cities=[zs[s][1] for s in mem[zone][1:] if s in zs]))
    out.sort(key=lambda r: (r['continent'], not r['in_meta'], r['name'], r['faction']))
    return out


def _icons(dbc_query):
    """{zone name: icon} of the stock "Explore <zone>" achievements. Zones without a usable one have their own
    picture: lib/zone_icons.py, which wins over this."""
    return {n[len('Explore '):]: int(i) for n, i in _rows(dbc_query(
        "SELECT name_enus, spell_icon FROM achievement WHERE name_enus LIKE 'Explore %'"), 'achievement')}


def _alloc(table, key, rng, used):
    if key in table:
        return table[key]
    nxt = max([rng[0] - 1, *used]) + 1
    if nxt > rng[1]:
        raise RuntimeError(f'ACF-245 id range {rng} exhausted')
    table[key] = nxt
    used.add(nxt)
    return nxt


def _q(s):
    return "'" + s.replace("'", "''") + "'"


def generate(world_query, dbc_query, write=True):
    """Regenerate the SQL + id map. Returns (rows, achievement ids, meta child counts, changed):
    changed = the SQL files differ from what is on disk (nothing to apply when False)."""
    ids = json.loads(ID_FILE.read_text()) if ID_FILE.exists() else {'achievement': {}, 'criteria': {}}
    rows = plan(world_query, dbc_query, issued=[k for k in ids['achievement'] if not k.startswith('meta:')])
    icons, own_icons = _icons(dbc_query), zone_icons.spell_icons()
    used_a, used_c = set(ids['achievement'].values()), set(ids['criteria'].values())

    ach, crit = [], []
    sided = {z for z in (r['zone'] for r in rows) if sum(r['zone'] == z for r in rows) > 1}
    meta_children = defaultdict(list)   # meta id -> [(ach id, name)]
    order = 20
    for r in rows:
        key = f"{r['zone']}:{r['faction']}"
        aid = _alloc(ids['achievement'], key, ACH_RANGE, used_a)
        cid = _alloc(ids['criteria'], key, CRIT_RANGE, used_c)
        title = f"{r['name']} Quests" + (f" ({SIDE_NAME[r['faction']]})" if r['zone'] in sided else '')
        icon = own_icons.get(r['zone']) or icons.get(r['name'], DEFAULT_ICON)
        summ = len(r['sorts']) > 1
        where = r['name'] + (f" (including {' and '.join(r['cities'])})" if r['cities'] else '')
        ach.append((aid, f"""INSERT INTO `achievement` SET
  `id` = {aid},
  `faction` = {r['faction']},
  `map` = -1,
  `previous` = 0,
  `name_enus` = {_q(title)},
  `name_flags` = {LOC_FLAGS},
  `desc_enus` = {_q(f"Complete {r['required']} quests in {where}.")},
  `desc_flags` = {LOC_FLAGS},
  `category` = {CATEGORY},
  `points` = 10,
  `order_in_category` = {order},
  `flags` = {ACH_FLAGS_SUMM if summ else 0},
  `spell_icon` = {icon},
  `reward_enus` = '',
  `reward_flags` = {LOC_FLAGS},
  `min_criteria_demand` = 0,
  `linked_achievement` = 0;""", r))
        order += 1
        # one type 11 criterion per member sort; the zone's own keeps the zone's original key/id
        for i, sort in enumerate(r['sorts'], 1):
            cid = _alloc(ids['criteria'], key if sort == r['zone'] else f'{key}:{sort}', CRIT_RANGE, used_c)
            crit.append((cid, f"""INSERT INTO `achievement_criteria` SET
  `id` = {cid},
  `achievement_id` = {aid},
  `type` = 11,
  `req_asset_id` = {sort},
  `req_asset_count` = {r['required']},
  `desc_enus` = {_q(f"Complete {r['required']} quests in {where}")},
  `desc_flags` = {LOC_FLAGS},
  `flags` = {CRIT_FLAGS_SUMM if summ else 1},
  `ui_order` = {i};"""))
        metas = CONTINENTS[r['continent']][1]
        if r['in_meta']:
            for meta in metas.values():
                meta_children[meta].append((aid, title))

    meta_sql, meta_crit = [], []
    for cont, (_, metas) in CONTINENTS.items():
        for side, meta in sorted(metas.items()):
            meta_sql.append(f"""UPDATE `achievement` SET
  `desc_enus` = 'Complete the {cont} quest achievements of both the Alliance and the Horde.',
  `flags` = 0
WHERE `id` = {meta};""")
            for i, (aid, title) in enumerate(meta_children[meta], 1):
                cid = _alloc(ids['criteria'], f'meta:{meta}:{aid}', CRIT_RANGE, used_c)
                meta_crit.append((cid, f"""INSERT INTO `achievement_criteria` SET
  `id` = {cid},
  `achievement_id` = {meta},
  `type` = 8,
  `req_asset_id` = {aid},
  `req_asset_count` = 0,
  `desc_enus` = {_q(title)},
  `desc_flags` = {LOC_FLAGS},
  `flags` = 0,
  `ui_order` = {i};"""))

    names = {int(i): n for i, n in _rows(dbc_query(
        'SELECT id, name_enus FROM achievement WHERE id IN (' + ','.join(
            str(z) for sides in STOCK_METAS.values() for _, zs_ in sides.values() for z in zs_) + ')'), 'stock zones')}
    stock_sql = []
    for cont, sides in STOCK_METAS.items():
        for side, (meta, own) in sorted(sides.items()):
            stock_sql.append(f"""UPDATE `achievement` SET
  `desc_enus` = 'Complete the {cont} quest achievements of both the Alliance and the Horde.'
WHERE `id` = {meta};""")
            suffix = f' ({SIDE_NAME[side]})'
            other_meta = sides[1 - side][0]
            for i, aid in enumerate(own, 1):
                title = names[aid].removesuffix(suffix) + suffix      # the live DBC DB may have it already
                stock_sql.append(f"UPDATE `achievement` SET `name_enus` = {_q(title)} WHERE `id` = {aid};")
                cid = _alloc(ids['criteria'], f'meta:{other_meta}:{aid}', CRIT_RANGE, used_c)
                meta_crit.append((cid, f"""INSERT INTO `achievement_criteria` SET
  `id` = {cid},
  `achievement_id` = {other_meta},
  `type` = 8,
  `req_asset_id` = {aid},
  `req_asset_count` = 0,
  `desc_enus` = {_q(title)},
  `desc_flags` = {LOC_FLAGS},
  `flags` = 0,
  `ui_order` = {20 + i};"""))

    head = ('-- [AUTO,F-245] zep-legacy: GENERATED by `zep world quest loremaster` - do not hand-edit.\n'
            f'-- Zone achievements require {int(REQUIRE_SHARE * 100)}% of the quests a side can do in the zone.\n\n')
    all_ach = sorted(a for a, *_ in ach)
    a_sql = head + f"DELETE FROM `achievement` WHERE `id` BETWEEN {ACH_RANGE[0]} AND {ACH_RANGE[1]};\n\n"
    a_sql += '\n\n'.join(s for _, s, _ in sorted(ach)) + '\n\n-- Stock continent metas (1676/1677/1678/1680)\n'
    a_sql += '\n\n'.join(meta_sql) + '\n\n-- Stock Outland / Northrend metas and their per-side zones\n'
    a_sql += '\n\n'.join(stock_sql) + '\n'
    metas = sorted(m for _, (_, ms) in CONTINENTS.items() for m in ms.values())
    c_sql = head + (f"DELETE FROM `achievement_criteria` WHERE `id` BETWEEN {CRIT_RANGE[0]} AND {CRIT_RANGE[1]};\n"
                    f"-- stock summed type 11 criteria of the continent metas, replaced by type 8 below\n"
                    f"DELETE FROM `achievement_criteria` WHERE `achievement_id` IN ({','.join(map(str, metas))});\n\n")
    c_sql += '\n\n'.join(s for _, s in sorted(crit + meta_crit)) + '\n'
    old = tuple(f.read_text() if f.exists() else '' for f in (SQL_ACH, SQL_CRIT))
    changed = old != (a_sql, c_sql)
    if write and changed:
        SQL_ACH.write_text(a_sql)
        SQL_CRIT.write_text(c_sql)
    if write:
        ID_FILE.write_text(json.dumps(ids, indent=1, sort_keys=True) + '\n')
    return rows, all_ach, {m: len(meta_children[m]) for m in metas}, changed


def sync(world_query, dbc_query, apply_sql):
    """PATCH-Z preprocessor `loremaster-sync` (zep-legacy, runs before dbc-export): regenerate from
    the live world DB and ALWAYS apply both files to the live DBC database with apply_sql(text) ->
    (ok, out): they are idempotent and take <1 s, and "changed on disk" is no proof the DBC DB has
    them (a manual `zep world quest loremaster` writes without applying). Returns (ok, message)."""
    rows, _, metas, changed = generate(world_query, dbc_query)
    kept = [r for r in rows if r['retained']]
    note = f"{len(rows)} zone achievements, metas {metas}, SQL {'changed' if changed else 'unchanged'}" + (
        f"; RETAINED (rules no longer produce them): {', '.join(r['name'] for r in kept)}" if kept else '')
    for f in (SQL_ACH, SQL_CRIT):
        ok, out = apply_sql(f.read_text())
        if not ok:
            return False, f"loremaster-sync: applying {f.name} failed: {out.strip()}"
    return True, f"loremaster-sync: applied ({note})"
