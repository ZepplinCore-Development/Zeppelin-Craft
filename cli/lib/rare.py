"""ACF-244 Rare Spawn Generator: scan a zone's mob types, plan rares in a reviewable JSON, build SQL.

Pipeline (one zone at a time):
  scan  -> every killable mob type spawned in the zone, its spawn layout (camp / roaming) and the
           zone's stock rares (rank 2 rare elites get demoted to rank 4 by build).
  plan  -> the zone's plan JSON (zpaks/zep-rares/plans/<zone>.json), hand-reviewed: rares, names,
           spawn points, loot, quests. `plan --init` seeds one from the scan (TODO text to fill).
  build -> zpaks/zep-rares/sql/zz_[F-244]_rares_<zone>.sql (idempotent, owned rows DELETE+INSERT).

Zone of a spawn = the extracted .map area grid walked up AreaTable (creature.zoneId is 0 for
~99% of spawns). Mob filter = the ACF-094 gap scan's (not critter / trigger / npcflag,
attackable, not friendly to a side or a town faction, phase 1, not event).
"""
from __future__ import annotations

import math
from collections import defaultdict
from pathlib import Path

from lib.display_reach import _q
from lib.terrain_reader import MapHeightReader

CRAFT = Path(__file__).resolve().parents[2]
DATA_MAPS = CRAFT.parent / 'data' / 'maps'
ZPAK = CRAFT / 'zpaks' / 'zep-rares'

# ID blocks (ACF-244 note, IDs section). Per zone: an offset of 100 per zone slot.
ENTRY_BASE = 9440000      # creature_template entries 9440000-9449999
GUID_BASE = 14400000      # creature guids 14400000-14499999 (waypoint path = guid * 10)
# AC spawn ids must stay below 0xFFFFFF (16,777,215): the next spawn id is MAX(guid)+1, and a guid at or
# above it halts the worldserver at boot ("Creature spawn id overflow", TCE00007). The pilot shipped at
# 24400000 and did exactly that (2026-12-13); build() still deletes that legacy block.
LEGACY_GUID_BASE = 24400000
SPAWN_ID_MAX = 0xFFFFFF
POOL_BASE = 244000        # pool_template entries 244000-244999: 20 per zone slot
STOCK_POOL_OFF = 10       # stock rare j: pool POOL_BASE + 20*slot + 10 + j (generated rares + i, i < 10)
ZONE_POOL_OFF = 19        # the zone pool: POOL_BASE + 20*slot + 19, description "ZEPRARE <zoneId> ..." (core ZepRares)
ZONE_RESPAWN = 300        # every zone rare respawns 5 min after a kill: the zone pool then rolls a DIFFERENT rare
QUEST_BASE = 244000       # quest ids 244000-246999: 40 per zone slot (generated rares 2i/2i+1, stock rares +20)
QUEST_SPAN = 3000
QUEST_STRIDE = 40
STOCK_QUEST_OFF = 20      # stock rare j: quests QUEST_BASE + 40*slot + 20 + 2j (A), +1 (H)
ITEM_STRIDE = 80          # items_first of a new zone = 85600 + 80*slot (generated rares +0..39, stock rares +40..79)
STOCK_ITEM_OFF = 40       # stock rare j: items_first + 40 + 4j = trophy A, trophy H, green, blue (as generated rares)
SIDE_GROUP = {'A': 2, 'H': 4}

# named_solo_fight (cli/lib/creature/normal.py): health 2.0-2.5, damage 2.0-2.3, rank 4 here
RARE_HEALTH = 2.25
RARE_DAMAGE = 2.15


def _area_table():
    return {int(r[0]): (int(r[1]), r[2]) for r in _q("SELECT id, zone_id, name_enus FROM areatable", dbc=True)}


def top_zone(area, aid):
    seen = set()
    while aid in area and area[aid][0] and aid not in seen:
        seen.add(aid)
        aid = area[aid][0]
    return aid


def _clusters(pts, link=60.0):
    """Single-linkage clusters of (x, y) points, link distance in yards."""
    n = len(pts)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            if math.dist(pts[i], pts[j]) <= link:
                parent[find(i)] = find(j)
    groups = defaultdict(list)
    for i in range(n):
        groups[find(i)].append(i)
    return sorted(groups.values(), key=len, reverse=True)


def scan(zone_id: int, map_id: int):
    """Mob types spawned in the zone. Returns (mobs, stock_rares) as lists of dicts."""
    area = _area_table()
    ft = {int(r[0]): tuple(int(x) for x in r[1:4]) for r in _q(
        "SELECT id, faction_group, friend_group, enemy_group FROM factiontemplate", dbc=True)}

    def friendly_to_players(fac):
        g, fr, _ = ft.get(fac, (0, 0, 0))
        return bool((g | fr) & (1 | 2 | 4))

    tmpl = {}
    for r in _q("SELECT entry, name, minlevel, maxlevel, `rank`, type, family, faction, lootid, "
                "HealthModifier, DamageModifier, ScriptName FROM creature_template "
                "WHERE type <> 8 AND npcflag = 0 AND (unit_flags & 0x02000002) = 0 AND (flags_extra & 0x80) = 0"):
        r = list(r) + [''] * (12 - len(r))   # mysql batch drops trailing empty fields
        tmpl[int(r[0])] = dict(entry=int(r[0]), name=r[1], minlevel=int(r[2]), maxlevel=int(r[3]), rank=int(r[4]),
                               type=int(r[5]), family=int(r[6]), faction=int(r[7]), lootid=int(r[8]),
                               health=float(r[9]), damage=float(r[10]), script=r[11])
    reader = MapHeightReader(DATA_MAPS, cache_size=256)
    spawns = defaultdict(list)
    for r in _q(f"SELECT c.guid, c.id, c.position_x, c.position_y, c.position_z, c.orientation, c.MovementType, "
                f"c.wander_distance, c.spawntimesecs FROM creature c "
                f"LEFT JOIN game_event_creature e ON e.guid = c.guid "
                f"WHERE c.map = {map_id} AND (c.phaseMask & 1) AND e.guid IS NULL"):
        e = int(r[1])
        if e not in tmpl or friendly_to_players(tmpl[e]['faction']):
            continue
        x, y = float(r[2]), float(r[3])
        if top_zone(area, reader.get_area(map_id, x, y)) != zone_id:
            continue
        spawns[e].append(dict(guid=int(r[0]), x=x, y=y, z=float(r[4]), o=float(r[5]), move=int(r[6]),
                              wander=float(r[7]), respawn=int(r[8])))
    mobs, stock = [], []
    for e, sp in spawns.items():
        t = dict(tmpl[e])
        pts = [(s['x'], s['y']) for s in sp]
        cl = _clusters(pts)
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        radius = sorted(math.dist(p, (cx, cy)) for p in pts)[int(0.9 * (len(pts) - 1))]
        big = cl[0]
        # camp: most spawns stand in groups of 3+; roaming: spread over the zone in ones and twos
        grouped = sum(len(c) for c in cl if len(c) >= 3)
        shape = 'camp' if grouped >= 0.6 * len(sp) else 'roaming'
        t.update(spawns=sp, n=len(sp), clusters=[[sp[i] for i in c] for c in cl], radius=round(radius),
                 shape=shape, area=area.get(reader.get_area(map_id, *pts[big[0]]), (0, '?'))[1])
        (stock if t['rank'] in (2, 4) else mobs).append(t)
    mobs.sort(key=lambda m: -m['n'])
    stock.sort(key=lambda m: m['entry'])
    return mobs, stock


def _farthest(points, k, start):
    """Farthest-point sample of k points, seeded with points[start]."""
    chosen = [start]
    while len(chosen) < min(k, len(points)):
        best = max((i for i in range(len(points)) if i not in chosen),
                   key=lambda i: min(math.dist(points[i][:2], points[c][:2]) for c in chosen))
        chosen.append(best)
    return [points[i] for i in chosen]


def camp_points(spawns, k=4, min_cluster=3):
    """Pool points for a camp rare: k spawn positions of the source mobs spread over their camps
    (clusters of >= min_cluster spawns). Spawn spots are known-good ground (no heightmap guess)."""
    pts = [(s['x'], s['y']) for s in spawns]
    cand = [spawns[i] for c in _clusters(pts) if len(c) >= min_cluster for i in c]
    if not cand:
        cand = spawns
    cx = sum(s['x'] for s in cand) / len(cand)
    cy = sum(s['y'] for s in cand) / len(cand)
    seed = min(range(len(cand)), key=lambda i: math.dist((cand[i]['x'], cand[i]['y']), (cx, cy)))
    return [[round(v, 3 if n == 3 else 2) for n, v in enumerate(p)]
            for p in _farthest([(s['x'], s['y'], s['z'], s['o']) for s in cand], k, seed)]


def roam_path(spawns, max_hop=260.0):
    """A closed patrol through the source mob's own spawn spots (navmesh ground), as a loop.

    Nearest-neighbour tour + 2-opt over every spawn, then legs longer than max_hop yards are
    reported: AC paths each waypoint leg on the navmesh with a ~74-point cap (~300 yd)."""
    pts = [(s['x'], s['y'], s['z']) for s in spawns]
    n = len(pts)
    if n < 3:
        return [list(map(lambda v: round(v, 2), p)) for p in pts], []
    d = lambda a, b: math.dist(pts[a][:2], pts[b][:2])  # noqa: E731
    tour = [0]
    left = set(range(1, n))
    while left:
        nxt = min(left, key=lambda j: d(tour[-1], j))
        tour.append(nxt)
        left.remove(nxt)
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b, c, e = tour[i - 1], tour[i], tour[j], tour[(j + 1) % n]
                if d(a, c) + d(b, e) < d(a, b) + d(c, e) - 1e-6:
                    tour[i:j + 1] = reversed(tour[i:j + 1])
                    improved = True
    path = [[round(v, 2) for v in pts[i]] for i in tour]
    long_legs = [(i, round(math.dist(path[i][:2], path[(i + 1) % n][:2]))) for i in range(n)
                 if math.dist(path[i][:2], path[(i + 1) % n][:2]) > max_hop]
    return path, long_legs


# --------------------------------------------------------------------------- plan

def _liquid_fn():
    import importlib.util
    spec = importlib.util.spec_from_file_location('liquid_at', CRAFT / 'Scripts' / 'F-094' / 'liquid_at.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.liquid


def patrol(path, map_id, max_hop=260.0, max_dz=12.0):
    """Out-and-back patrol from a tour (no long closing leg back to the start). Legs over max_hop
    get heightmap midpoints when the ground there is dry and within max_dz of the leg's line
    (a mesa top or a river bed is refused). Returns (points, legs still too long)."""
    reader = MapHeightReader(DATA_MAPS, cache_size=256)
    liquid = _liquid_fn()

    def split(a, b, depth=0):
        if math.dist(a[:2], b[:2]) <= max_hop or depth > 4:
            return [a]
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        mz = reader.get_height(map_id, mx, my)
        lz = (a[2] + b[2]) / 2
        if mz is None or abs(mz - lz) > max_dz or liquid(reader, map_id, mx, my):
            return [a]
        m = [round(mx, 2), round(my, 2), round(mz, 2)]
        return split(a, m, depth + 1) + split(m, b, depth + 1)
    out = []
    for i in range(len(path) - 1):
        out += split(path[i], path[i + 1])
    out.append(path[-1])
    legs = [(i, round(math.dist(out[i][:2], out[i + 1][:2]))) for i in range(len(out) - 1)
            if math.dist(out[i][:2], out[i + 1][:2]) > max_hop]
    # back the same way: the waypoint list loops, so the return trip is listed explicitly
    return out + out[-2:0:-1], legs


def open_tour(spawns):
    """roam_path's loop opened at its longest leg, so the patrol never takes that leg."""
    loop, _ = roam_path(spawns)
    n = len(loop)
    cut = max(range(n), key=lambda i: math.dist(loop[i][:2], loop[(i + 1) % n][:2]))
    return loop[cut + 1:] + loop[:cut + 1]


RARE_SIZE = 1.15   # a rare stands this much larger than its source mob, as seen in game


def _disp(did):
    r = _q(f"SELECT id, model_id, texture_variation_1, texture_variation_2, texture_variation_3, creature_model_scale "
           f"FROM creaturedisplayinfo WHERE id = {int(did)}", dbc=True)[0]
    r += [''] * (6 - len(r))
    return dict(id=int(r[0]), model=int(r[1]), skins=tuple(x.lower() for x in r[2:5]), scale=float(r[5] or 1))


def _src_model(entry):
    r = _q(f"SELECT CreatureID, CreatureDisplayID, DisplayScale FROM creature_template_model "
           f"WHERE CreatureID = {int(entry)} ORDER BY Idx LIMIT 1")[0]
    return int(r[1]), float(r[2] or 1)


def zone_skins(entries):
    """(model, skin names) of every display the zone's own creatures can show (our rares excluded)."""
    entries = [e for e in entries if not ENTRY_BASE <= e < ENTRY_BASE + 10000]
    if not entries:
        return set()
    ids = [r[0] for r in _q("SELECT DISTINCT CreatureDisplayID FROM creature_template_model WHERE CreatureID IN "
                             f"({','.join(map(str, entries))})")]
    out = set()
    for r in _q("SELECT id, model_id, texture_variation_1, texture_variation_2, texture_variation_3 FROM "
                f"creaturedisplayinfo WHERE id IN ({','.join(ids)})", dbc=True):
        r += [''] * (5 - len(r))
        out.add((int(r[1]), tuple(x.lower() for x in r[2:5])))
    return out


def pick_display(src_entry, used):
    """A display of the source's model whose skin no creature in the zone wears, so the rare stands out.

    Stock rows only (no new DBC rows, the skin already ships with the model). Prefers the skin most stock
    displays use (well-trodden = renders on every model option). None when the model has no free skin."""
    did, _ = _src_model(src_entry)
    src = _disp(did)
    cands = {}
    for r in _q("SELECT id, texture_variation_1, texture_variation_2, texture_variation_3 FROM creaturedisplayinfo "
                f"WHERE model_id = {src['model']} AND texture_variation_1 <> '' ORDER BY id", dbc=True):
        r += [''] * (4 - len(r))
        sk = tuple(x.lower() for x in r[1:4])
        if (src['model'], sk) in used or sk == src['skins']:
            continue
        cands.setdefault(sk, []).append(int(r[0]))
    if not cands:
        return None
    return max(cands.values(), key=lambda v: (len(v), -v[0]))[0]


def display_scale(src_entry, display, size=RARE_SIZE):
    """creature_template_model.DisplayScale making the rare `size` x the source mob's in-game size.
    In-game size = DisplayScale x CreatureDisplayInfo.creature_model_scale, so a new display's own scale is divided out."""
    did, ds = _src_model(src_entry)
    return round(ds * _disp(did)['scale'] * size / _disp(display or did)['scale'], 3)


def restyle(plan, mobs=None):
    """Fill each rare's `display` (zone-unique skin) where it is null; returns [(key, display or None)]."""
    if mobs is None:
        mobs = [m for ms in scan(plan['zone'], plan['map']) for m in ms]
    used = zone_skins([m['entry'] for m in mobs])
    out = []
    for r in plan['rares']:
        r.pop('scale', None)
        r.setdefault('size', RARE_SIZE)
        if not r.get('display'):
            r['display'] = pick_display(r['source'], used)
        out.append((r['key'], r['display']))
    return out


def plan_init(zone_id, map_id, zone_name, slot, picks):
    """Seed a plan from the scan. picks = [(shape, [source entries])]; first entry = template source."""
    mobs, stock = scan(zone_id, map_id)
    by = {m['entry']: m for m in mobs}
    rares = []
    for i, (shape, entries) in enumerate(picks):
        src = by[entries[0]]
        sp = [s for e in entries for s in by[e]['spawns']]
        r = dict(key=src['name'].lower().replace(' ', '_'), source=entries[0], name='TODO', subname='',
                 level=src['maxlevel'] + 1, size=RARE_SIZE, display=None, respawn=4 * 3600, shape=shape,
                 trophy=dict(name='TODO', display=0),
                 quests={s: dict(ender=0, title='TODO', details='TODO', objectives='TODO', request='TODO',
                                 offer='TODO') for s in 'AH'},
                 green=dict(base=0, name='TODO', ilvl=0, req=0, stats={}),
                 blue=dict(base=0, name='TODO', ilvl=0, req=0, stats={}))
        if shape == 'camp':
            r['points'] = camp_points(sp)
        else:
            pts, legs = patrol(open_tour(sp), map_id)
            r['path'] = pts
            r['long_legs'] = legs
        rares.append(r)
    used = zone_skins([m['entry'] for m in mobs + stock])
    for r in rares:
        r['display'] = pick_display(r['source'], used)
    own_starter = {int(r[0]) for r in _q(
        "SELECT DISTINCT ct.entry FROM creature_template ct JOIN creature_loot_template l ON l.Entry = ct.lootid "
        "JOIN item_template it ON it.entry = l.Item WHERE it.startquest > 0 AND it.Quality > 0 AND ct.entry IN ("
        + ','.join(str(m['entry']) for m in stock or [{'entry': 0}]) + ")")}
    def own_gear(entry, q):
        """An item of quality q that only this creature drops (its own loot table, no reference), or None."""
        r = _q(f"SELECT it.entry FROM creature_template ct JOIN creature_loot_template l ON l.Entry = ct.lootid "
               f"AND l.Reference = 0 JOIN item_template it ON it.entry = l.Item WHERE ct.entry = {entry} AND "
               f"it.Quality = {q} AND it.class IN (2, 4) AND (SELECT COUNT(DISTINCT x.Entry) FROM creature_loot_template x "
               f"WHERE x.Item = it.entry) = 1 AND NOT EXISTS (SELECT 1 FROM reference_loot_template rl WHERE rl.Item = it.entry)")
        return dict(own=int(r[0][0])) if r else dict(base=0, name='TODO', ilvl=0, req=0, stats={})
    stock_rows = [dict(key=m['name'].split()[0].lower().strip("'"), entry=m['entry'],
                       trophy=None if m['entry'] in own_starter else dict(name='TODO', display=0, description=''),
                       quests=None if m['entry'] in own_starter else
                       {s: dict(ender_key='TODO', title='TODO', details='TODO', objectives='TODO',
                                request='TODO', offer='TODO') for s in 'AH'},
                       green=own_gear(m['entry'], 2), blue=own_gear(m['entry'], 3))
                  for m in stock]
    return dict(zone=zone_id, map=map_id, zone_name=zone_name, slot=slot, items_first=85600 + slot * ITEM_STRIDE,
                world_map_area=0, hubs={}, reward=dict(xp_difficulty=5, money=2200, rep_value=5),
                demote=[m['entry'] for m in stock if m['rank'] == 2], rares=rares,
                stock=[m['entry'] for m in stock], stock_trophies=stock_rows)


# --------------------------------------------------------------------------- build

_COLS = {}


def _cols(table):
    """[(column, is_numeric, nullable)] in table order."""
    if table not in _COLS:
        _COLS[table] = [(r[1], r[2] in ('tinyint', 'smallint', 'mediumint', 'int', 'bigint', 'float', 'double',
                                        'decimal'), r[3] == 'YES')
                        for r in _q("SELECT ORDINAL_POSITION, COLUMN_NAME, DATA_TYPE, IS_NULLABLE FROM "
                                    f"information_schema.COLUMNS WHERE TABLE_SCHEMA='acore_world' AND TABLE_NAME='{table}' "
                                    "ORDER BY ORDINAL_POSITION")]
    return _COLS[table]


def _rows(table, where):
    cols = _cols(table)
    names = ', '.join(f'`{c}`' for c, _, _ in cols)
    # leading constant keeps _q's numeric-first-column row filter happy for any table
    out = []
    for r in _q(f"SELECT 1 AS zep_row, {names} FROM {table} WHERE {where}"):
        r = r + [''] * (len(cols) + 1 - len(r))  # the query output strips trailing empty fields
        if len(r) != len(cols) + 1:
            raise ValueError(f'{table} ({where}): {len(r) - 1} fields for {len(cols)} columns')
        out.append({c: _unescape(v) for (c, _, _), v in zip(cols, r[1:])})
    return out


def _unescape(v):
    """mysql --batch escapes \\n \\t \\\\ \\0 inside values."""
    if '\\' not in v:
        return v
    out, i = [], 0
    while i < len(v):
        if v[i] == '\\' and i + 1 < len(v):
            out.append({'n': '\n', 't': '\t', '0': '\0', '\\': '\\'}.get(v[i + 1], v[i + 1]))
            i += 2
        else:
            out.append(v[i])
            i += 1
    return ''.join(out)


def _lit(table, col, v):
    num = {c: n for c, n, _ in _cols(table)}[col]
    null = {c: nl for c, _, nl in _cols(table)}[col]
    if v is None or (v == 'NULL' and null):
        return 'NULL'
    if num:
        return str(v)
    return "'" + str(v).replace('\\', '\\\\').replace("'", "''") + "'"


def _insert_set(table, row):
    lines = [f"  `{c}` = {_lit(table, c, row[c])}" for c, _, _ in _cols(table) if c in row]
    return f"INSERT INTO `{table}` SET\n" + ',\n'.join(lines) + ';\n'


def _insert_values(table, rows):
    if not rows:
        return ''
    cols = [c for c, _, _ in _cols(table) if c in rows[0]]
    vals = ',\n'.join('  (' + ', '.join(_lit(table, c, r[c]) for c in cols) + ')' for r in rows)
    return f"INSERT INTO `{table}` ({', '.join(f'`{c}`' for c in cols)}) VALUES\n{vals};\n"


STAT = {'str': 4, 'agi': 3, 'sta': 7, 'int': 5, 'spi': 6}
TEAM = {'A': 469, 'H': 67}
RACES = {'A': 3149, 'H': 946}  # incl. goblin / worgen (Quests guidance note)
REP = {'A': 69, 'H': 81}       # Darnassus / Thunder Bluff, as the zone's ACF-094 quests
TROPHY_TEMPLATE = 5877         # Cracked Silithid Carapace: stock rare-drop quest starter (Silithid Ravager)


def ids(plan, i):
    s = plan['slot']
    it = plan['items_first'] + i * 4
    return dict(entry=ENTRY_BASE + s * 100 + i, pool=POOL_BASE + s * 20 + i,
                guid=GUID_BASE + s * 100 + i * 10, quest={'A': QUEST_BASE + s * QUEST_STRIDE + i * 2,
                                                          'H': QUEST_BASE + s * QUEST_STRIDE + i * 2 + 1},
                trophy={'A': it, 'H': it + 1}, green=it + 2, blue=it + 3)


def stock_ids(plan, j):
    """IDs of plan['stock_trophies'][j]: the stock entry keeps its own template, loot table and spawns."""
    q = QUEST_BASE + plan['slot'] * QUEST_STRIDE + STOCK_QUEST_OFF + j * 2
    it = plan['items_first'] + STOCK_ITEM_OFF + j * 4
    st = plan['stock_trophies'][j]
    out = dict(entry=st['entry'], lootid=t_lootid(st['entry']))
    if st.get('trophy'):
        out.update(quest={'A': q, 'H': q + 1}, trophy={'A': it, 'H': it + 1})
    for k, n in (('green', 2), ('blue', 3)):
        g = st.get(k)
        out[k] = g['own'] if g and 'own' in g else it + n
    return out


def stock_view(plan, j):
    """plan['stock_trophies'][j] as a rare dict (name, level, shape + points/path, quests, trophy) for test/render.
    Shape: a stock spawn on a waypoint path is 'roaming' (path = its waypoints), else 'camp' (points = spawns)."""
    st = plan['stock_trophies'][j]
    e = st['entry']
    _, name, lvl = _q(f"SELECT entry, name, maxlevel FROM creature_template WHERE entry = {e}")[0]   # _q keeps numeric-first rows
    sp = _q(f"SELECT c.guid, c.position_x, c.position_y, c.position_z, c.orientation, c.MovementType, "
            f"IFNULL(ca.path_id, 0) FROM creature c LEFT JOIN creature_addon ca ON ca.guid = c.guid "
            f"WHERE c.id = {e} AND c.map = {plan['map']} ORDER BY c.guid")
    r = dict(st, name=name, level=int(lvl), stock=True, area=plan.get('stock_areas', {}).get(str(e), ''),
             respawn=int(_q(f"SELECT spawntimesecs FROM creature WHERE id = {e} ORDER BY guid")[0][0]))
    path_id = next((int(x[6]) for x in sp if int(x[5]) == 2 and int(x[6])), 0)
    if path_id:
        r['shape'] = 'roaming'
        r['path'] = [[float(w[1]), float(w[2]), float(w[3])] for w in _q(
            f"SELECT point, position_x, position_y, position_z FROM waypoint_data WHERE id = {path_id} ORDER BY point")]
    else:
        r['shape'] = 'camp'
        r['points'] = [[float(x[1]), float(x[2]), float(x[3]), float(x[4])] for x in sp]
    return r


def entries(plan):
    """Every rare of the plan as [(key, rare dict, ids)]: generated rares, then stock rares with trophies."""
    out = [(r['key'], r, ids(plan, i)) for i, r in enumerate(plan['rares'])]
    out += [(st['key'], stock_view(plan, j), stock_ids(plan, j)) for j, st in enumerate(plan.get('stock_trophies', []))
            if st.get('trophy')]   # a stock rare with its own stock starter has no trophy quest to test
    return out


def _item(base_id, entry, spec, quality):
    row = _rows('item_template', f'entry = {base_id}')[0]
    row.update(entry=entry, name=spec['name'], Quality=quality, ItemLevel=spec['ilvl'], RequiredLevel=spec['req'],
               bonding=2, maxcount=0, startquest=0, itemset=0, RandomProperty=0, RandomSuffix=0, description='',
               BuyPrice=spec.get('buy', row['BuyPrice']), SellPrice=spec.get('sell', row['SellPrice']),
               VerifiedBuild=0)
    for k in ('displayid', 'armor', 'Material'):
        if k in spec:
            row[k] = spec[k]
    for n in range(1, 11):
        row[f'stat_type{n}'] = 0
        row[f'stat_value{n}'] = 0
    for n, (st, v) in enumerate(spec['stats'].items(), 1):
        row[f'stat_type{n}'] = STAT[st]
        row[f'stat_value{n}'] = v
    row['StatsCount'] = len(spec['stats'])
    for n in range(1, 6):
        row[f'spellid_{n}'] = 0
        row[f'spelltrigger_{n}'] = 0
    return row


def build(plan):
    """SQL for one zone plan. Owned rows: DELETE by the zone's ID ranges, then INSERT."""
    s = plan['slot']
    e0, e1 = ENTRY_BASE + s * 100, ENTRY_BASE + s * 100 + 99
    g0, g1 = GUID_BASE + s * 100, GUID_BASE + s * 100 + 99
    if g1 >= SPAWN_ID_MAX:
        raise ValueError(f'guid {g1} >= 0xFFFFFF: AzerothCore halts at boot (TCE00007)')
    p0, p1 = POOL_BASE + s * 20, POOL_BASE + s * 20 + 19
    q0, q1 = QUEST_BASE + s * QUEST_STRIDE, QUEST_BASE + s * QUEST_STRIDE + QUEST_STRIDE - 1
    i0, i1 = plan['items_first'], plan['items_first'] + ITEM_STRIDE - 1
    out = [f"-- ACF-244 Rare Spawn Generator: {plan['zone_name']} (zone {plan['zone']}, slot {s})\n"
           f"-- GENERATED by `zep world rare build` from zpaks/zep-rares/plans/{_slug(plan)}.json - edit the plan, not this file.\n"
           f"-- Owned ranges: entries {e0}-{e1}, guids {g0}-{g1}, pools {p0}-{p1}, quests {q0}-{q1}, items {i0}-{i1}.\n\n"]
    a = out.append

    a("-- Stock rare elites in the zone -> rank 4 rare (Zeppelin has no open-world elites), named_solo_fight multipliers\n")
    for e in plan['demote']:
        a(f"UPDATE `creature_template` SET `rank` = 4, `HealthModifier` = {RARE_HEALTH}, `DamageModifier` = {RARE_DAMAGE} "
          f"WHERE `entry` = {e};\n")
    a('\n-- Clean the zone\'s owned ranges\n')
    for tbl, col in (('creature_template', 'entry'), ('creature_template_model', 'CreatureID'),
                     ('creature_template_addon', 'entry'), ('creature_template_spell', 'CreatureID'),
                     ('creature_template_resistance', 'CreatureID'), ('creature_template_movement', 'CreatureId'),
                     ('creature_equip_template', 'CreatureID'), ('creature_text', 'CreatureID'),
                     ('creature_questitem', 'CreatureEntry'), ('creature_loot_template', 'Entry'),
                     ('creature_onkill_reputation', 'creature_id')):
        a(f"DELETE FROM `{tbl}` WHERE `{col}` BETWEEN {e0} AND {e1};\n")
    a(f"DELETE FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` BETWEEN {e0} AND {e1};\n")
    a(f"DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 1 AND `SourceGroup` BETWEEN {e0} AND {e1};\n")
    a(f"DELETE FROM `creature` WHERE `guid` BETWEEN {g0} AND {g1};\n")
    a(f"DELETE FROM `creature_addon` WHERE `guid` BETWEEN {g0} AND {g1};\n")
    a(f"DELETE FROM `waypoint_data` WHERE `id` BETWEEN {g0 * 10} AND {g1 * 10 + 9};\n")
    a(f"DELETE FROM `pool_creature` WHERE `pool_entry` BETWEEN {p0} AND {p1} OR `guid` BETWEEN {g0} AND {g1};\n")
    l0, l1 = LEGACY_GUID_BASE + s * 100, LEGACY_GUID_BASE + s * 100 + 99   # pilot rows above 0xFFFFFF (TCE00007)
    a(f"DELETE FROM `creature` WHERE `guid` BETWEEN {l0} AND {l1};\n")
    a(f"DELETE FROM `creature_addon` WHERE `guid` BETWEEN {l0} AND {l1};\n")
    a(f"DELETE FROM `waypoint_data` WHERE `id` BETWEEN {l0 * 10} AND {l1 * 10 + 9};\n")
    a(f"DELETE FROM `pool_creature` WHERE `guid` BETWEEN {l0} AND {l1};\n")
    a(f"DELETE FROM `pool_template` WHERE `entry` BETWEEN {p0} AND {p1};\n")
    a(f"DELETE FROM `pool_pool` WHERE `pool_id` BETWEEN {p0} AND {p1} OR `mother_pool` BETWEEN {p0} AND {p1};\n")
    a(f"DELETE FROM `item_template` WHERE `entry` BETWEEN {i0} AND {i1};\n")
    a(f"DELETE FROM `creature_loot_template` WHERE `Item` BETWEEN {i0} AND {i1};\n")
    a(f"DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 1 AND `SourceEntry` BETWEEN {i0} AND {i1};\n")
    for tbl in ('quest_template', 'quest_template_addon', 'quest_request_items', 'quest_offer_reward'):
        a(f"DELETE FROM `{tbl}` WHERE `ID` BETWEEN {q0} AND {q1};\n")
    a(f"DELETE FROM `creature_questender` WHERE `quest` BETWEEN {q0} AND {q1};\n")
    a(f"DELETE FROM `quest_poi` WHERE `QuestID` BETWEEN {q0} AND {q1};\n")
    a(f"DELETE FROM `quest_poi_points` WHERE `QuestID` BETWEEN {q0} AND {q1};\n")

    area = _area_table()
    reader = MapHeightReader(DATA_MAPS, cache_size=64)
    for i, r in enumerate(plan['rares']):
        I = ids(plan, i)
        e, src = I['entry'], r['source']
        a(f"\n-- ======== {r['name']} ({e}): {r['shape']} rare from {src}\n")
        t = _rows('creature_template', f'entry = {src}')[0]
        t.update(entry=e, name=r['name'], subname=r.get('subname') or None, minlevel=r['level'], maxlevel=r['level'],
                 rank=4, HealthModifier=RARE_HEALTH, DamageModifier=RARE_DAMAGE, lootid=e,
                 KillCredit1=t['KillCredit1'] if t['KillCredit1'] != '0' else src,
                 MovementType=2 if r['shape'] == 'roaming' else t['MovementType'], VerifiedBuild=0)
        a(_insert_set('creature_template', t))
        model = _rows('creature_template_model', f'CreatureID = {src} ORDER BY Idx')[0]
        model.update(CreatureID=e, Idx=0, Probability=1, VerifiedBuild=0,
                     DisplayScale=display_scale(src, r.get('display'), r.get('size', RARE_SIZE)))
        if r.get('display'):
            model['CreatureDisplayID'] = r['display']
        a(_insert_values('creature_template_model', [model]))
        for tbl, col in (('creature_template_addon', 'entry'), ('creature_template_spell', 'CreatureID'),
                         ('creature_template_resistance', 'CreatureID'), ('creature_template_movement', 'CreatureId'),
                         ('creature_equip_template', 'CreatureID'), ('creature_text', 'CreatureID'),
                         ('creature_questitem', 'CreatureEntry'), ('creature_onkill_reputation', 'creature_id')):
            rows = _rows(tbl, f'`{col}` = {src}')
            for x in rows:
                x[col] = e
            a(_insert_values(tbl, rows))
        sai = _rows('smart_scripts', f'source_type = 0 AND entryorguid = {src}')
        for x in sai:
            x['entryorguid'] = e
        a(_insert_values('smart_scripts', sai))

        # loot: the source's table, plus the rare's own drops
        loot = _rows('creature_loot_template', f'Entry = {t_lootid(src)}')
        for x in loot:
            x['Entry'] = e
        own = _trophy_loot(e, r, I)
        grp = max([int(x['GroupId']) for x in loot] + [0]) + 1
        ch = gear_chances(e)
        own += [dict(Entry=e, Item=I[k], Reference=0, Chance=ch[k], QuestRequired=0, LootMode=1, GroupId=grp,
                     MinCount=1, MaxCount=1, Comment=f"{r['name']} - {r[k]['name']}") for k in ('green', 'blue')]
        for x in own:
            x['Comment'] = x['Comment'][:255]
        a(_insert_values('creature_loot_template', loot + own))
        a(_trophy_conditions(e, r, I))

        # items
        a(_trophy_items(r, I))
        a(_insert_set('item_template', _item(r['green']['base'], I['green'], r['green'], 2)))
        a(_insert_set('item_template', _item(r['blue']['base'], I['blue'], r['blue'], 3)))

        a(_trophy_quests(plan, r, I))

        # spawns
        def spawn(guid, x, y, z, o, move):
            aid = reader.get_area(plan['map'], x, y)
            return dict(guid=guid, id=e, map=plan['map'], zoneId=top_zone(area, aid), areaId=aid, spawnMask=1,
                        phaseMask=1, equipment_id=1 if _rows('creature_equip_template', f'CreatureID = {src}') else 0,
                        position_x=x, position_y=y, position_z=z, orientation=o, spawntimesecs=ZONE_RESPAWN,
                        wander_distance=5 if move == 1 else 0, currentwaypoint=0, curhealth=1, curmana=0,
                        MovementType=move, npcflag=0, unit_flags=0, dynamicflags=0, ScriptName='', VerifiedBuild=0,
                        CreateObject=0, Comment=f"ACF-244 rare {r['name']}")
        if r['shape'] == 'camp':
            rows = [spawn(I['guid'] + j, *pt[:3], pt[3] if len(pt) > 3 else 0, 1) for j, pt in enumerate(r['points'])]
            a(_insert_values('creature', rows))
            a(_insert_values('pool_template', [dict(entry=I['pool'], max_limit=1,
                                                    description=f"ACF-244 rare {r['name']} ({plan['zone_name']})")]))
            a(_insert_values('pool_creature', [dict(guid=x['guid'], pool_entry=I['pool'], chance=0,
                                                    description=f"ACF-244 {r['name']} point {j + 1}")
                                               for j, x in enumerate(rows)]))
        else:
            g, path = I['guid'], r['path']
            a(_insert_values('creature', [spawn(g, *path[0][:3], 0, 2)]))
            a(_insert_values('pool_template', [dict(entry=I['pool'], max_limit=1,
                                                    description=f"ACF-244 rare {r['name']} ({plan['zone_name']})")]))
            a(_insert_values('pool_creature', [dict(guid=g, pool_entry=I['pool'], chance=0,
                                                    description=f"ACF-244 {r['name']} patrol")]))
            a(_insert_values('creature_addon', [dict(guid=g, path_id=g * 10, mount=0, bytes1=0, bytes2=0, emote=0,
                                                     visibilityDistanceType=0, auras='', Comment='ACF-244 patrol')]))
            a(_insert_values('waypoint_data', [dict(id=g * 10, point=k + 1, position_x=p[0], position_y=p[1],
                                                    position_z=p[2], orientation=None, velocity=0, delay=0,
                                                    smoothTransition=0, move_type=0, action=0, action_chance=100,
                                                    wpguid=0, Comment=None) for k, p in enumerate(path)]))

    for j, st in enumerate(plan.get('stock_trophies', [])):
        I = stock_ids(plan, j)
        _, name, lvl = _q(f"SELECT entry, name, maxlevel FROM creature_template WHERE entry = {st['entry']}")[0]
        r = dict(st, name=name, level=int(lvl))
        lid = I['lootid']
        sharers = int(_q(f"SELECT COUNT(*) FROM creature_template WHERE lootid = {lid}")[0][0]) if lid else 0
        if not lid or sharers != 1:
            raise ValueError(f"stock rare {st['entry']} {r['name']}: lootid {lid} is "
                             f"{'unset' if not lid else f'shared by {sharers} templates'} - its trophy would drop elsewhere")
        a(f"\n-- ======== stock rare {r['name']} ({st['entry']}): quest starter + unique green/blue in its own loot table {lid}\n")
        loot = _trophy_loot(lid, r, I) if st.get('trophy') else []
        gear = [(k, q) for k, q in (('green', 2), ('blue', 3)) if st.get(k) and 'own' not in st[k]]
        owned = [k for k in ('green', 'blue') if st.get(k) and 'own' in st[k]]
        # the gear group: next free group of the stock table, ignoring our rows and the rare's own items
        skip = ','.join(str(I[k]) for k in owned) or '0'
        grp = int(_q(f"SELECT IFNULL(MAX(GroupId), 0) AS g FROM creature_loot_template WHERE Entry = {lid} "
                     f"AND Item NOT BETWEEN {i0} AND {i1} AND Item NOT IN ({skip})")[0][0]) + 1
        ch = gear_chances(st['entry'])
        loot += [dict(Entry=lid, Item=I[k], Reference=0, Chance=ch[k], QuestRequired=0, LootMode=1, GroupId=grp,
                      MinCount=1, MaxCount=1, Comment=f"{r['name']} - {st[k]['name']}"[:255]) for k, q in gear]
        a(_insert_values('creature_loot_template', loot))
        for k in owned:   # a stock unique item joins the same green-or-blue group at the standard odds
            a(f"UPDATE `creature_loot_template` SET `Chance` = {ch[k]}, `GroupId` = {grp} "
              f"WHERE `Entry` = {lid} AND `Item` = {I[k]};\n")
        if st.get('trophy'):
            a(_trophy_conditions(lid, r, I))
            a(_trophy_items(r, I))
        for k, q in gear:
            a(_insert_set('item_template', _item(st[k]['base'], I[k], st[k], q)))
        if st.get('trophy'):
            a(_trophy_quests(plan, r, I))
    a(_zone_pool(plan, p0))
    return ''.join(out)


def _zone_pool(plan, p0):
    """One rare alive per zone (core ZepRares): every rare's pool is a child of the zone pool (max_limit 1). A stock
    rare gets a one-spawn pool of its own; every zone rare respawns ZONE_RESPAWN s after a kill."""
    if len(plan['rares']) > STOCK_POOL_OFF or len(plan.get('stock_trophies', [])) > ZONE_POOL_OFF - STOCK_POOL_OFF:
        raise ValueError('pool block full: at most 10 generated and 9 stock rares per zone')
    out = [f"\n-- ======== zone event: one rare alive in {plan['zone_name']} at a time, the next one 5 min after a kill\n"]
    zp = p0 + ZONE_POOL_OFF
    out.append(_insert_values('pool_template', [dict(entry=zp, max_limit=1,
                                                     description=f"ZEPRARE {plan['zone']} {plan['zone_name']} rare zone (ACF-244)")]))
    kids = [(ids(plan, i)['pool'], r['name']) for i, r in enumerate(plan['rares'])]
    stock_guids = []
    for j, st in enumerate(plan.get('stock_trophies', [])):
        pid = p0 + STOCK_POOL_OFF + j
        guids = [int(g[0]) for g in _q(f"SELECT guid FROM creature WHERE id = {st['entry']} ORDER BY guid")]
        if not guids:
            raise ValueError(f"stock rare {st['entry']} has no spawn")
        other = _q(f"SELECT guid, pool_entry FROM pool_creature WHERE guid IN ({','.join(map(str, guids))}) "
                   f"AND pool_entry NOT BETWEEN {p0} AND {p0 + 19}")
        if other:
            raise ValueError(f"stock rare {st['entry']} spawn already pooled elsewhere: {other}")
        name = _q(f"SELECT entry, name FROM creature_template WHERE entry = {st['entry']}")[0][1]
        out.append(_insert_values('pool_template', [dict(entry=pid, max_limit=1,
                                                         description=f"ACF-244 stock rare {name} ({plan['zone_name']})")]))
        out.append(_insert_values('pool_creature', [dict(guid=g, pool_entry=pid, chance=0,
                                                         description=f"ACF-244 {name}") for g in guids]))
        kids.append((pid, name))
        stock_guids += guids
    out.append(_insert_values('pool_pool', [dict(pool_id=pid, mother_pool=zp, chance=0,
                                                 description=f"ACF-244 {name} in the {plan['zone_name']} rare zone")
                                            for pid, name in kids]))
    if stock_guids:
        out.append(f"UPDATE `creature` SET `spawntimesecs` = {ZONE_RESPAWN} WHERE `guid` IN ({', '.join(map(str, stock_guids))});\n")
    return ''.join(out)


def gear_chances(entry):
    """Drop odds of a rare's gear: ONE of green or blue per kill (same loot group, chances sum to 100).
    Blue = 15.0-25.0 % to one decimal, fixed per creature entry (noise, but stable across rebuilds); green = the rest."""
    import random
    blue = random.Random(f'rare-blue:{entry}').randint(150, 250) / 10
    return dict(green=round(100 - blue, 1), blue=blue)


def _trophy_loot(lootid, r, I):
    return [dict(Entry=lootid, Item=I['trophy'][sd], Reference=0, Chance=100, QuestRequired=0, LootMode=1, GroupId=0,
                 MinCount=1, MaxCount=1, Comment=f"{r['name']} - quest starter ({sd})"[:255]) for sd in 'AH']


def _trophy_conditions(lootid, r, I):
    return _insert_values('conditions', [dict(
        SourceTypeOrReferenceId=1, SourceGroup=lootid, SourceEntry=I['trophy'][sd], SourceId=0, ElseGroup=0,
        ConditionTypeOrReference=6, ConditionTarget=0, ConditionValue1=TEAM[sd], ConditionValue2=0,
        ConditionValue3=0, NegativeCondition=0, ErrorType=0, ErrorTextId=0, ScriptName='',
        Comment=f"ACF-244 {r['name']}: {'Alliance' if sd == 'A' else 'Horde'} quest starter") for sd in 'AH'])


def _trophy_items(r, I):
    out = []
    for sd in 'AH':
        it = _rows('item_template', f'entry = {TROPHY_TEMPLATE}')[0]
        it.update(entry=I['trophy'][sd], name=r['trophy']['name'], displayid=r['trophy']['display'],
                  startquest=I['quest'][sd], ItemLevel=r['level'], RequiredLevel=0,
                  description=r['trophy'].get('description', ''), VerifiedBuild=0,
                  # FlagsExtra 1/2 = ITEM_FLAG2_FACTION_HORDE/ALLIANCE: the template (5877) is a
                  # Horde starter, and loot hides an item flagged for the other faction - copied
                  # as-is, no Alliance player ever saw an Alliance starter. Set it per side.
                  FlagsExtra=(int(it['FlagsExtra']) & ~3) | (2 if sd == 'A' else 1))
        out.append(_insert_set('item_template', it))
    return ''.join(out)


def _trophy_quests(plan, r, I):
    """One quest per side, started by the side's trophy, ended at the side's hub."""
    out = []
    a = out.append
    for sd in 'AH':
        q, hub, qid = r['quests'][sd], plan['hubs'][sd][r['quests'][sd]['ender_key']], I['quest'][sd]
        rw = plan['reward']
        a(_insert_set('quest_template', dict(
            ID=qid, QuestType=2, QuestLevel=r['level'], MinLevel=max(1, r['level'] - 5), QuestSortID=plan['zone'],
            QuestInfoID=0, SuggestedGroupNum=0, RewardXPDifficulty=rw['xp_difficulty'], RewardMoney=rw['money'],
            Flags=0, AllowableRaces=RACES[sd], RequiredItemId1=I['trophy'][sd], RequiredItemCount1=1,
            RewardFactionID1=REP[sd], RewardFactionValue1=rw['rep_value'], LogTitle=q['title'],
            LogDescription=q['objectives'], QuestDescription=q['details'], AreaDescription='',
            QuestCompletionLog=f"Return to {hub['name']} at {hub['place']}.", ObjectiveText1='',
            ObjectiveText2='', ObjectiveText3='', ObjectiveText4='', VerifiedBuild=0)))
        a(_insert_values('quest_template_addon', [dict(ID=qid, MaxLevel=0, AllowableClasses=0, SourceSpellID=0,
                                                       PrevQuestID=0, NextQuestID=0, ExclusiveGroup=0,
                                                       SpecialFlags=0)]))
        a(_insert_values('quest_request_items', [dict(ID=qid, EmoteOnComplete=1, EmoteOnIncomplete=1,
                                                      CompletionText=q['request'], VerifiedBuild=0)]))
        a(_insert_values('quest_offer_reward', [dict(ID=qid, Emote1=1, Emote2=0, Emote3=0, Emote4=0,
                                                     EmoteDelay1=0, EmoteDelay2=0, EmoteDelay3=0, EmoteDelay4=0,
                                                     RewardText=q['offer'], VerifiedBuild=0)]))
        a(_insert_values('creature_questender', [dict(id=hub['npc'], quest=qid)]))
        a(_insert_values('quest_poi', [dict(QuestID=qid, id=0, ObjectiveIndex=-1, MapID=plan['map'],
                                            WorldMapAreaId=plan['world_map_area'], Floor=0, Priority=0, Flags=1,
                                            VerifiedBuild=0)]))
        a(_insert_values('quest_poi_points', [dict(QuestID=qid, Idx1=0, Idx2=0, X=round(hub['x']),
                                                   Y=round(hub['y']), VerifiedBuild=0)]))

    return ''.join(out)


def t_lootid(entry):
    return int(_q(f"SELECT lootid FROM creature_template WHERE entry = {entry}")[0][0])


def _slug(plan):
    return plan['zone_name'].lower().replace(' ', '_').replace("'", '')


def plan_path(zone_name):
    return ZPAK / 'plans' / (zone_name.lower().replace(' ', '_').replace("'", '') + '.json')


def sql_path(plan):
    return ZPAK / 'sql' / f"zz_[F-244]_rares_{_slug(plan)}.sql"
