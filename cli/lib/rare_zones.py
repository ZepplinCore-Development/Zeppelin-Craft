"""ACF-244 Rare Hunts in every zone: the zone event (one live rare per zone, respawn 60 s after looting, map skull) for the
STOCK rares and rare elites of every open-world zone, without the per-zone loot work (trophy quests, green/blue).

  survey -> every stock rare (rank 4) and rare elite (rank 2) spawned on the four continents, grouped by zone
            (the .map area grid walked up AreaTable, as rare.scan), with each rare's stock pool and quest links.
  build  -> zpaks/zep-rares/sql/zz_[F-244]_rare_zones.sql: per zone a ZEPRARE zone pool; each rare's stock pool
            (one rare, its spawn spots, max 1) nested under it, a one-spawn pool for an unpooled spawn;
            spawntimesecs 60 (rare.ZONE_RESPAWN). Rare elites are demoted to rare by the de-L33TER (ACF-080, creatures.json
            'rare_solo'), not here. Map bounds for every zone go to ZepRaresData.lua (rare_map).

Zones with a rare plan (zpaks/zep-rares/plans/*.json, e.g. Thousand Needles) are owned by that plan and skipped.
A zone needs at least 2 rares: one rare would just respawn every minute - those zones are FLAGGED for new rares
(`zep world rare plan --init`) and left on stock timers until they have a second.
"""
from __future__ import annotations

import json
from collections import defaultdict

from lib import rare as rl
from lib.display_reach import _q
from lib.terrain_reader import MapHeightReader

CONTINENTS = {0: 'Eastern Kingdoms', 1: 'Kalimdor', 530: 'Outland', 571: 'Northrend'}
MIN_RARES = 2
# capital cities: no rare hunt (Stormwind's Sewer Beast stays stock)
CITIES = {1519, 1537, 1637, 1638, 1657, 1497, 3487, 3557, 3703, 4395}
# level 1-6 starter areas (classic + Open Azeroth ids): no rare spawns there (user rule 2026-12-15)
STARTER_AREAS = {'Northshire Valley', 'Northshire', 'Coldridge Valley', 'Deathknell', 'Shadowglen',
                 'Valley of Trials', 'Camp Narache', 'Sunstrider Isle', 'Ammen Vale'}
# zones that get no rare hunt (user 2026-12-15): Cataclysm zones are empty on this server; Quel'Danas, Moonglade
# and Deadwind Pass are not questing zones; Wintergrasp is a PvP zone; plus the goblin/worgen start zones
NO_RARE_ZONES = {'Hyjal', 'Uldum', "Vashj'ir", "Kelp'thar Forest", 'Shimmering Expanse', 'Abyssal Depths',
                 'Tol Barad', 'Tol Barad Peninsula', 'Highlands', 'Gilneas', 'Gilneas City', 'Kezan', 'The Lost Isles',
                 "Isle of Quel'Danas", 'Moonglade', 'Deadwind Pass', 'Wintergrasp', "Hrothgar's Landing",
                 'Crestfall', 'Havenswood'}
# pool_template block 247000-247999 (ACF-244 IDs): zone pools 247000-247099 (one per zone, zone order),
# one-rare pools for unpooled stock rares 247100-247999
POOL0, ZONE_POOLS, RARE_POOL0, POOL1 = rl.ZONES_POOL0, 100, 247100, rl.ZONES_POOL1
# rare elites whose creature_template row another feature's generated file owns (full INSERT): they join
# the zone pool but keep their rank (single-file ownership)
FOREIGN_TEMPLATES = {3652: 'zep-goblin-start / zep-gilneas-start AUTO creature_template',
                     3672: 'zep-goblin-start AUTO creature_template'}
OUT_SQL = rl.ZPAK / 'sql' / 'zz_[F-244]_rare_zones.sql'
ZONES_JSON = rl.ZPAK / 'zones.json'


STOCK_TEMPLATE_SQL = rl.CRAFT.parent / 'Zeppelin-Core' / 'data' / 'sql' / 'base' / 'db_world' / 'creature_template.sql'
RANK_FIELD = 20                       # `rank` is the 21st column of the base creature_template INSERT rows


def stock_ranks() -> dict[int, int]:
    """entry -> STOCK rank from AzerothCore's base creature_template.sql. The live table cannot tell a stock rare
    (4) from a rare elite the de-L33TER already demoted (2 -> 4), so 'is a rare elite' comes from here."""
    import csv
    out = {}
    with open(STOCK_TEMPLATE_SQL, encoding='utf-8', errors='replace') as f:
        for line in f:
            if not line.startswith('('):
                continue
            row = next(csv.reader([line.strip().rstrip(',;')[1:-1]], quotechar="'", escapechar='\\',
                                  skipinitialspace=True))
            try:
                out[int(row[0])] = int(row[RANK_FIELD])
            except (ValueError, IndexError):
                continue
    return out


def planned_zones() -> set[int]:
    return {int(json.loads(p.read_text())['zone']) for p in (rl.ZPAK / 'plans').glob('*.json')}


def survey():
    """{zone_id: dict(zone, name, map, rares=[dict(entry, name, rank, level, spawns=[...], pools={...},
    quest_kill=[qids], script, ...)])} for every zone on the continents holding a stock rare spawn."""
    area = rl._area_table()
    ft = {int(r[0]): tuple(int(x) for x in r[1:4]) for r in _q(
        "SELECT id, faction_group, friend_group, enemy_group FROM factiontemplate", dbc=True)}

    def friendly(fac):
        g, fr, _ = ft.get(fac, (0, 0, 0))
        return bool((g | fr) & (1 | 2 | 4))

    tmpl = {}
    for r in _q("SELECT entry, name, minlevel, maxlevel, `rank`, faction, ScriptName, AIName FROM creature_template "
                "WHERE `rank` IN (2, 4) AND type <> 8 AND npcflag = 0 AND (unit_flags & 0x02000002) = 0 "
                "AND (flags_extra & 0x80) = 0"):
        r = list(r) + [''] * (8 - len(r))
        if friendly(int(r[5])):
            continue
        tmpl[int(r[0])] = dict(entry=int(r[0]), name=r[1], level=f'{r[2]}-{r[3]}' if r[2] != r[3] else r[2],
                               rank=int(r[4]), script=r[6], ai=r[7])
    if not tmpl:
        return {}
    stock = stock_ranks()
    for e, t in tmpl.items():
        if stock.get(e) == 2:
            t['rank'] = 2                    # a stock rare elite, demoted or not
    ents = ','.join(map(str, tmpl))
    kill = defaultdict(list)
    for r in _q("SELECT ID, RequiredNpcOrGo1, RequiredNpcOrGo2, RequiredNpcOrGo3, RequiredNpcOrGo4 FROM quest_template "
                f"WHERE RequiredNpcOrGo1 IN ({ents}) OR RequiredNpcOrGo2 IN ({ents}) OR RequiredNpcOrGo3 IN ({ents}) "
                f"OR RequiredNpcOrGo4 IN ({ents})"):
        for e in r[1:]:
            if int(e) in tmpl:
                kill[int(e)].append(int(r[0]))
    pool_of = {int(r[0]): int(r[1]) for r in _q(
        "SELECT pc.guid, pc.pool_entry FROM pool_creature pc JOIN creature c ON c.guid = pc.guid "
        f"WHERE c.id IN ({ents})")}
    mother = {int(r[0]): int(r[1]) for r in _q("SELECT pool_id, mother_pool FROM pool_pool")}
    # a pool id that ALSO holds quests or gameobjects (stock clash, e.g. 359 = Silver Covenant dailies + Sister
    # Riven): AC refuses a quest pool as a child ("quest pools cannot be part of mother pools")
    mixed = {int(r[0]) for r in _q("SELECT DISTINCT pool_entry FROM pool_quest UNION "
                                   "SELECT DISTINCT pool_entry FROM pool_gameobject")}

    reader = MapHeightReader(rl.DATA_MAPS, cache_size=256)
    zones = {}
    for r in _q("SELECT c.guid, c.id, c.map, c.position_x, c.position_y, c.spawntimesecs FROM creature c "
                "LEFT JOIN game_event_creature e ON e.guid = c.guid "
                f"WHERE c.id IN ({ents}) AND c.map IN ({','.join(map(str, CONTINENTS))}) "
                "AND (c.phaseMask & 1) AND e.guid IS NULL"):
        guid, e, m, x, y = int(r[0]), int(r[1]), int(r[2]), float(r[3]), float(r[4])
        aid = reader.get_area(m, x, y)
        zid = rl.top_zone(area, aid)
        chain, a_ = set(), aid
        while a_ and a_ not in chain:
            chain.add(a_)
            a_ = area.get(a_, (0, ''))[0]
        in_starter = any(area.get(a_, (0, ''))[1] in STARTER_AREAS for a_ in chain)
        if not zid:
            continue
        z = zones.setdefault(zid, dict(zone=zid, name=area.get(zid, (0, f'zone {zid}'))[1], map=m, rares={}))
        rr = z['rares'].setdefault(e, dict(tmpl[e], spawns=[], quest_kill=kill.get(e, [])))
        p = pool_of.get(guid)
        if p is not None and POOL0 <= p <= POOL1:
            p = None                         # our own one-rare pool from an earlier build: the stock state is unpooled
        m_ = mother.get(p)
        rr['spawns'].append(dict(guid=guid, x=x, y=y, respawn=int(r[5]), pool=p, mother=None if m_ is not None and POOL0 <= m_ <= POOL1 else m_,
                                 mixed=p in mixed, starter=in_starter))
    for z in zones.values():
        z['rares'] = sorted(z['rares'].values(), key=lambda r: r['entry'])
    return zones


def wma_of() -> dict[int, tuple[int, str]]:
    """zone id -> (WorldMapArea id, map file name) on the continents."""
    return {int(r[2]): (int(r[0]), r[3]) for r in _q(
        "SELECT id, map_id, area_id, area_name FROM worldmaparea WHERE map_id IN (0,1,530,571) AND area_id <> 0",
        dbc=True)}


def usable(r, z, zones_of_pool, entries_of_pool):
    """(bool, reason) - may this stock rare join its zone's pool?"""
    if r['quest_kill']:
        return False, f"quest kill target ({','.join(map(str, r['quest_kill']))})"
    pools = {s['pool'] for s in r['spawns']}
    if any(s['mother'] for s in r['spawns']):
        return False, 'stock pool already nested'
    if any(s.get('starter') for s in r['spawns']):
        return False, 'spawns in a level 1-6 starter area'
    if any(s.get('mixed') for s in r['spawns']):
        return False, 'stock pool id also holds quests/gameobjects'
    if None in pools and len(pools) > 1:
        return False, 'spawns partly pooled'
    for pl in pools - {None}:
        if len(zones_of_pool[pl]) > 1:
            return False, f'stock pool {pl} spans zones'
        if len(entries_of_pool[pl]) > 1:
            return False, f'stock pool {pl} holds several rares'
    return True, ''


def classify(zones):
    """Per zone: verdict ('plan' / 'city' / 'nomap' / 'flag' / 'ok'), usable rares, excluded rares with reasons."""
    from collections import defaultdict as dd
    planned, wma = planned_zones(), wma_of()
    zones_of_pool, entries_of_pool = dd(set), dd(set)
    for z in zones.values():
        for r in z['rares']:
            for sp in r['spawns']:
                if sp['pool']:
                    zones_of_pool[sp['pool']].add(z['zone'])
                    entries_of_pool[sp['pool']].add(r['entry'])
    out = {}
    for zid, z in sorted(zones.items(), key=lambda kv: (list(CONTINENTS).index(kv[1]['map']), kv[1]['name'])):
        ok, bad = [], []
        for r in z['rares']:
            u, why = usable(r, z, zones_of_pool, entries_of_pool)
            (ok if u else bad).append(r if u else (r, why))
        if zid in planned:
            v = 'plan'
        elif zid in CITIES:
            v = 'city'
        elif z['name'] in NO_RARE_ZONES:
            v = 'skip'
        elif zid not in wma:
            v = 'nomap'
        else:
            v = 'ok' if len(ok) >= MIN_RARES else 'flag'
        out[zid] = dict(z, verdict=v, ok=ok, excluded=bad, wma=wma.get(zid, (0, ''))[0])
    return out


def unrared_zones(zones):
    """Leveling zones on the continents with a world map but no stock rare at all (cities and start areas aside)."""
    wma = wma_of()
    rows = _q("SELECT w.area_id, w.map_id, a.name_enus FROM worldmaparea w JOIN areatable a ON a.id = w.area_id "
              "WHERE w.map_id IN (0,1,530,571) AND w.area_id <> 0", dbc=True)
    area = rl._area_table()
    return sorted((r[2], int(r[0])) for r in rows if int(r[0]) not in zones and int(r[0]) not in CITIES
                  and int(r[0]) in wma and r[2] not in NO_RARE_ZONES and r[2] not in STARTER_AREAS
                  and area.get(int(r[0]), (0, ''))[0] == 0)


def build(log=print):
    """Write OUT_SQL + ZONES_JSON. Returns the classified zones."""
    zones = classify(survey())
    lines = ["-- GENERATED by `zep world rare zones --build` (cli/lib/rare_zones.py) - do not edit.",
             "-- ACF-244 Rare Hunts in every zone: stock rares + rare elites, one alive per zone, 5 min respawn.",
             "-- Per zone a ZEPRARE zone pool (core ZepRares); each rare's stock pool nested under it, or a one-rare",
             "-- pool for an unpooled rare. Rare elites -> rare via the de-L33TER (creatures.json Rare_Hunts).",
             f"DELETE FROM pool_pool WHERE mother_pool BETWEEN {POOL0} AND {POOL1} OR pool_id BETWEEN {POOL0} AND {POOL1};",
             f"DELETE FROM pool_creature WHERE pool_entry BETWEEN {POOL0} AND {POOL1};",
             f"DELETE FROM pool_template WHERE entry BETWEEN {POOL0} AND {POOL1};", ""]
    zp, rp = POOL0, RARE_POOL0
    side, guids, elites = [], [], []
    for zid, z in zones.items():
        if z['verdict'] != 'ok':
            continue
        if zp >= POOL0 + ZONE_POOLS or rp > POOL1:
            raise ValueError('pool block 247000-247999 is full')
        name = z['name'].replace("'", "''")
        lines.append(f"-- {z['name']} (zone {zid}): {len(z['ok'])} rares")
        lines.append(f"INSERT INTO pool_template (entry, max_limit, description) VALUES "
                     f"({zp}, 1, 'ZEPRARE {zid} {name} rare zone (ACF-244 stock)');")
        kids = []
        for r in z['ok']:
            pools = sorted({sp['pool'] for sp in r['spawns']} - {None})
            if not pools:
                rn = r['name'].replace("'", "''")
                lines.append(f"INSERT INTO pool_template (entry, max_limit, description) VALUES "
                             f"({rp}, 1, 'ACF-244 stock rare {rn} ({name})');")
                lines.append("INSERT INTO pool_creature (guid, pool_entry, chance, description) VALUES " + ', '.join(
                    f"({sp['guid']}, {rp}, 0, '{rn}')" for sp in r['spawns']) + ';')
                pools = [rp]
                rp += 1
            kids += [(pl, r['name']) for pl in pools]
            guids += [sp['guid'] for sp in r['spawns']]
            if r['rank'] == 2 and r['entry'] not in FOREIGN_TEMPLATES:
                elites.append(r['entry'])
        lines.append("INSERT INTO pool_pool (pool_id, mother_pool, chance, description) VALUES " + ', '.join(
            f"({pl}, {zp}, 0, '{n.replace(chr(39), chr(39) * 2)}')" for pl, n in kids) + ';')
        lines.append("")
        side.append(dict(zone=zid, name=z['name'], map=z['map'], wma=z['wma'], pool=zp,
                         rares=[r['name'] for r in z['ok']]))
        zp += 1
    lines.append(f"-- every zone rare respawns {rl.ZONE_RESPAWN} s after it is looted (unlooted: after its corpse is gone); the zone pool then rolls a different rare")
    lines.append(f"UPDATE creature SET spawntimesecs = {rl.ZONE_RESPAWN} WHERE guid IN (" +
                 ', '.join(map(str, sorted(guids))) + ");")
    # sticky: an entry once demoted stays listed (a re-run must never drop it - the live table no longer says it was
    # an elite, and AC updates after the base file made some stock rank-4 rares elite); remove one by hand only
    elites = sorted((set(elites) | _listed_elites()) - set(FOREIGN_TEMPLATES))
    OUT_SQL.write_text('\n'.join(lines) + '\n')
    ZONES_JSON.write_text(json.dumps(dict(
        zones=side, rare_elites=elites,
        flagged=[dict(zone=zid, name=z['name'], rares=[r['name'] for r in z['ok']])
                 for zid, z in zones.items() if z['verdict'] == 'flag'],
        no_rares=[dict(zone=i, name=n) for n, i in unrared_zones(zones)]), indent=1) + '\n')
    _sync_creatures_json(elites)
    log(f"wrote {OUT_SQL.name}: {len(side)} zones, {len(guids)} spawns, {rp - RARE_POOL0} new rare pools; "
        f"{len(elites)} rare elites for the de-L33TER")
    return zones


CREATURES_JSON = rl.CRAFT / 'cli' / 'lib' / 'creature' / 'data' / 'creatures.json'


def _listed_elites() -> set[int]:
    return set(json.loads(CREATURES_JSON.read_text()).get('Rare_Hunts', {}).get('rare_solo', []))


def _sync_creatures_json(elites):
    """Rewrite only the "Rare_Hunts" block of the hand-formatted creatures.json (de-L33TER input), last in the file.
    Regenerate the de-L33TER SQL afterwards: `zep world creature normal`."""
    import re
    s = CREATURES_JSON.read_text()
    s = re.sub(r',\s*"Rare_Hunts": \{.*?\n    \}', '', s, flags=re.S)
    block = ('    "Rare_Hunts": {\n'
             '        "_comment": "GENERATED by zep world rare zones --build (ACF-244): zone-pool rare elites -> rank 4 rare",\n'
             f'        "rare_solo": [{", ".join(map(str, elites))}]\n    }}')
    s = s.rstrip()
    assert s.endswith('}')
    s = s[:-1].rstrip() + ',\n' + block + '\n}\n'
    json.loads(s)
    CREATURES_JSON.write_text(s)
