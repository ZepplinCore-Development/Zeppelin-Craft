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
DATA_MMAPS = CRAFT.parent / 'data' / 'mmaps'
MMAP_QUERY = CRAFT / 'cli' / 'lib' / 'navmesh_checker' / 'mmap_query'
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
ZONES_POOL0, ZONES_POOL1 = 247000, 247999   # `zep world rare zones` pool block (rare_zones.POOL0/POOL1)
ZONE_RESPAWN = 60         # seconds from a zone rare being looted to the next roll (core Creature::AllLootRemovedFromCorpse, ACI-618);
#                           an unlooted one first waits out Corpse.Decay.RARE (300 s)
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


def scan(zone_id: int, map_id: int, phase: int = 1, sides: str = 'AH'):
    """Mob types spawned in the zone, in any of the phases of the mask `phase` (a phased zone: plan "phase_mask").
    A mob friendly to one of the zone's `sides` is no candidate (Forsaken are fair game in an Alliance-only zone).
    Returns (mobs, stock_rares) as lists of dicts."""
    area = _area_table()
    ft = {int(r[0]): tuple(int(x) for x in r[1:4]) for r in _q(
        "SELECT id, faction_group, friend_group, enemy_group FROM factiontemplate", dbc=True)}

    def friendly_to_players(fac):
        g, fr, _ = ft.get(fac, (0, 0, 0))
        return bool((g | fr) & (1 | (2 if 'A' in sides else 0) | (4 if 'H' in sides else 0)))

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
                f"WHERE c.map = {map_id} AND (c.phaseMask & {int(phase)}) AND e.guid IS NULL"):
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


def phase_mask(plan) -> int:
    """Phases a zone's rares spawn in: plan "phase_mask", default 1. In a PhaseMgr zone (Gilneas) list every phase from
    the first one players may hunt in, because the zone event has ONE live rare for all of them. Pick spots whose ground is
    the same on every terrain swap those phases show."""
    return int(plan.get('phase_mask', 1))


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


SINK_LIMIT = 1.5    # yards a patrol leg may pass under the terrain between two path points


def navmesh_follow(path, map_id, hop=50.0):
    """The patrol as the waypoints the SERVER can walk: every leg replaced by its navmesh path corners,
    then split into hops of at most `hop` yards, z on the navmesh.

    AC pathfinds each waypoint leg (smoothTransition 0) with a short poly budget. A long leg (Sunpelt:
    up to 430 yd, 21 corners) comes back incomplete and the creature walks the straight line through the
    mesas, under the ground (seen in game 2026-12-16). Short hops along the navmesh always path.
    A leg the navmesh cannot join (PARTIAL / NONE) is kept as it is and listed in the return value.
    Every point is settled on the mesh: on a steep leg the straight line between two corners runs many
    yards over or under the slope, so the height there is only a first guess (ACI-607).
    Every leg is then walked as the core walks it (`mmap_query` SMOOTH). A leg that paths COMPLETE can still
    go underground: the core's 4-yd steps get stuck on a mesh corner and it draws a straight line through the
    hill, or they drop to a mesh layer under it (Mournclaw, 2 of 305 legs, ACI-525). Such a leg gets an extra
    point near its middle, moved sideways when needed, until both halves stay on the ground.
    Returns (points, bad legs as (index, yards), loose points with no mesh under or over them,
    legs still underground as (index, yards under))."""
    import subprocess
    reader = MapHeightReader(DATA_MAPS, cache_size=64)
    q = subprocess.Popen([str(MMAP_QUERY), str(DATA_MMAPS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)

    def ask(line):
        q.stdin.write(line + '\n')
        q.stdin.flush()
        return q.stdout.readline().split()

    def mesh_z(x, y, z):
        """Mesh height at x, y nearest to z (None = no mesh there). The query answers with the nearest mesh
        point in 3D, so it is asked again from the ground height and from z +- 6..30 yd, and only an answer
        straight over or under x, y counts. Fields 12-14 are the nearest mesh point; 7-9 move to a flatter
        spot nearby when the slope is over 40 degrees, and a miss (dist -1) echoes the question there."""
        ground = reader.get_height(map_id, x, y)
        near = [z] + ([ground] if ground is not None else [])
        for seeds in (near, [z + s * d for d in (6, 12, 18, 24, 30) for s in (1, -1)]):
            hits = []
            for sz in seeds:
                f = ask(f'{map_id} {x:.2f} {y:.2f} {sz:.2f}')
                if len(f) > 14 and math.dist((x, y), (float(f[12]), float(f[13]))) < 1:
                    hits.append(float(f[14]))
            if hits:
                return min(hits, key=lambda h: abs(h - z))
        return None

    def settle(p):
        h = mesh_z(*p)
        if h is None:
            loose.append(tuple(round(v, 2) for v in p))
        return [round(p[0], 2), round(p[1], 2), round(p[2] if h is None or abs(h - p[2]) <= 1 else h, 2)]

    def sink(a, b):
        """Yards the core's walk from a to b goes under the terrain (0 = on the ground). The core lifts a path
        point to the ground only from 2 yd below it (NormalizePath). A leg with an end in a cave is not judged."""
        ga, gb = reader.get_height(map_id, *a[:2]), reader.get_height(map_id, *b[:2])
        if ga is None or gb is None or a[2] < ga - 3 or b[2] < gb - 3:
            return 0
        worst = 0
        for start in (a, (a[0], a[1], ga) if abs(a[2] - ga) <= 3 else a):   # it arrives at the ground height
            f = ask('SMOOTH %d %s %s %s %s %s %s' % (map_id, *start, *b[:3]))
            pts = [[float(v) for v in f[3 + 3 * j:6 + 3 * j]] for j in range(int(f[2]))]
            for p in pts:
                g = reader.get_height(map_id, *p[:2])
                if g is not None and g - 2 <= p[2] < g:
                    p[2] = g
            for p0, p1 in zip(pts, pts[1:]):
                k = max(1, math.ceil(math.dist(p0[:2], p1[:2])))
                for j in range(k + 1):
                    x, y, z = (p0[m] + (p1[m] - p0[m]) * j / k for m in range(3))
                    g = reader.get_height(map_id, x, y)
                    if g is not None:
                        worst = max(worst, g - z)
        return worst

    def surface(a, b, depth=0):
        """The points to add between a and b so that the walk stays on the ground, or None."""
        if sink(a, b) <= SINK_LIMIT:
            return []
        length = math.dist(a[:2], b[:2])
        if depth > 2 or length < 6:
            return None
        ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        mids = []
        for side in (0, 3, -3, 6, -6, 10, -10):
            for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
                x, y = a[0] + ux * length * t - uy * side, a[1] + uy * length * t + ux * side
                g = reader.get_height(map_id, x, y)
                z = None if g is None else mesh_z(x, y, g)
                if z is None or abs(z - g) > 1.5:
                    continue
                m = [round(x, 2), round(y, 2), round(z, 2)]
                mids.append((max(sink(a, m), sink(m, b)), len(mids), m))
            if mids and min(mids)[0] <= SINK_LIMIT:   # the best spot this far from the line
                return [min(mids)[2]]
        for _, _, m in sorted(mids)[:4]:
            left = surface(a, m, depth + 1)
            right = surface(m, b, depth + 1) if left is not None else None
            if right is not None:
                return left + [m] + right
        return None

    out, bad, loose, sunk, n = [], [], [], [], len(path)
    try:
        for i in range(n):
            a, b = path[i][:3], path[(i + 1) % n][:3]
            if math.dist(a[:2], b[:2]) < 1:   # a repeated point (out-and-back turn): nothing to walk
                if not out or math.dist(a[:2], out[-1][:2]) > 2:
                    out.append(settle(a))
                continue
            f = ask(f'PATH {map_id} {a[0]} {a[1]} {a[2]} {b[0]} {b[1]} {b[2]}')
            corners = [tuple(map(float, f[3 + 3 * j:6 + 3 * j])) for j in range(int(f[2]))] if f[1] != 'NONE' else []
            if f[1] != 'COMPLETE' or len(corners) < 2:
                bad.append((i, round(math.dist(a[:2], b[:2]))))
                corners = [tuple(a), tuple(b)]
            out.append(settle(a))
            for c0, c1 in zip(corners, corners[1:]):
                d = math.dist(c0[:2], c1[:2])
                k = max(1, math.ceil(d / hop))
                for j in range(1, k + 1):
                    t = j / k
                    x, y = c0[0] + (c1[0] - c0[0]) * t, c0[1] + (c1[1] - c0[1]) * t
                    z = c0[2] + (c1[2] - c0[2]) * t
                    if c1 is corners[-1] and j == k:
                        break   # b itself starts the next leg
                    if math.dist((x, y), out[-1][:2]) > 2:
                        out.append(settle((x, y, z)))
        walked = []
        for i, a in enumerate(out):
            b = out[(i + 1) % len(out)]
            more = surface(a, b)
            if more is None:
                sunk.append((i, round(sink(a, b), 1)))
            walked += [a] + (more or [])
        out = walked
    finally:
        q.stdin.write('QUIT\n')
        q.stdin.close()
        q.wait()
    return out, bad, loose, sunk


def guard_risks(path, map_id, faction, level, margin=5.0):
    """Guards that will attack the patrol: [(spawn guid, name, level, nearest yards, their reach)].

    City and outpost guards (FactionTemplate enemy_group & 8 = monsters) attack a rare that walks into their
    aggro range, and a guard 16 levels up kills it (Sunpelt at Freewind Post, ACI-512). Reach = detection
    range + level difference, at most 45 yd, as the core does it. A guard's own waypoints count too."""
    ours = _q(f'SELECT faction_group FROM factiontemplate WHERE id = {int(faction)}', dbc=True)
    if not ours or not int(ours[0][0]) & 8:
        return []
    hate = {int(r[0]) for r in _q('SELECT id FROM factiontemplate WHERE enemy_group & 8', dbc=True)}
    xs, ys = [p[0] for p in path], [p[1] for p in path]
    rows = _q(f"SELECT c.guid, t.name, t.faction, t.maxlevel, t.detection_range, c.position_x, c.position_y, c.position_z, "
              f"c.wander_distance, IFNULL(a.path_id, 0) FROM creature c JOIN creature_template t ON t.entry = c.id "
              f"LEFT JOIN creature_addon a ON a.guid = c.guid WHERE c.map = {int(map_id)} "
              f"AND c.position_x BETWEEN {min(xs) - 100} AND {max(xs) + 100} "
              f"AND c.position_y BETWEEN {min(ys) - 100} AND {max(ys) + 100}")
    out = []
    for r in rows:
        if int(r[2]) not in hate:
            continue
        pts = [tuple(map(float, r[5:8]))]
        if int(r[9]):
            pts += [tuple(map(float, w[1:])) for w in   # _q keeps only rows that start with a whole number
                    _q(f'SELECT point, position_x, position_y, position_z FROM waypoint_data WHERE id = {int(r[9])}')]
        reach = max(5.0, min(45.0, float(r[4]) + int(r[3]) - level))
        near = min(math.dist([a[k] + (b[k] - a[k]) * t / 20 for k in range(3)], p)
                   for a, b in zip(path, path[1:]) for t in range(21) for p in pts) - float(r[8])
        if near < reach + margin:
            out.append((int(r[0]), r[1], int(r[3]), round(near), round(reach)))
    return sorted(out, key=lambda x: x[3])


def camp_risks(points, map_id, faction, level, phase=1, margin=10.0):
    """NPCs that fight a camp rare at its spawn points: [(point number, spawn guid, name, level, yards, reach)].

    guard_risks knows city guards only. This compares the two faction templates both ways (enemy list, friend list,
    enemy_group against faction_group) for every spawn sharing a phase: Crash Survivors killed Old Mirejaw and the
    Haywards Captain Halvard Drowne before a player came (ACI-609). Reach = the larger aggro range of the two, at
    most 45 yd; margin = the rare's 5 yd wander and as much again. Summoned and walking NPCs are not seen here."""
    ft = {int(r[0]): [int(v or 0) for v in r[1:]] for r in _q(
        'SELECT id, faction, faction_group, enemy_group, enemies_1, enemies_2, enemies_3, enemies_4, '
        'friends_1, friends_2, friends_3, friends_4 FROM factiontemplate', dbc=True)}

    def hates(a, b):
        a, b = ft.get(a), ft.get(b)
        if not a or not b:
            return False
        if b[0] and b[0] in a[3:7]:
            return True
        return not (b[0] and b[0] in a[7:11]) and bool(a[2] & b[1])

    xs, ys = [p[0] for p in points], [p[1] for p in points]
    rows = _q(f"SELECT c.guid, t.name, t.faction, t.maxlevel, t.detection_range, c.position_x, c.position_y, c.position_z, "
              f"c.wander_distance FROM creature c JOIN creature_template t ON t.entry = c.id WHERE c.map = {int(map_id)} "
              f"AND (c.phaseMask & {int(phase)}) AND t.type <> 8 AND ((t.unit_flags | c.unit_flags) & 0x02000302) = 0 "
              f"AND (t.flags_extra & 0x80) = 0 "
              f"AND c.position_x BETWEEN {min(xs) - 80} AND {max(xs) + 80} "
              f"AND c.position_y BETWEEN {min(ys) - 80} AND {max(ys) + 80}")
    out = []
    for r in rows:
        theirs, ours = hates(int(r[2]), int(faction)), hates(int(faction), int(r[2]))
        if not theirs and not ours:
            continue
        diff = int(r[3]) - level
        reach = max(5.0, min(45.0, max(float(r[4]) + diff if theirs else 0, 20.0 - diff if ours else 0)))
        for i, p in enumerate(points):
            d = math.dist(p[:3], tuple(map(float, r[5:8]))) - float(r[8])
            if d < reach + margin:
                out.append((i + 1, int(r[0]), r[1], int(r[3]), round(d), round(reach)))
    return sorted(out, key=lambda x: (x[0], x[4]))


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
        mobs = [m for ms in scan(plan['zone'], plan['map'], phase_mask(plan), sides(plan)) for m in ms]
    used = zone_skins([m['entry'] for m in mobs])
    out = []
    for r in plan['rares']:
        r.pop('scale', None)
        r.setdefault('size', RARE_SIZE)
        if not r.get('display'):
            r['display'] = pick_display(r['source'], used)
        out.append((r['key'], r['display']))
    return out


def seed_rares(map_id, mobs, stock, picks, taken=()):
    """New TODO rare rows for picks = [(shape, [source entries])] (first entry = template source), each
    with its camp points or out-and-back patrol and a zone-unique display. `taken` = displays already used
    by the plan's own rares, so two rares of one model never share a skin."""
    by = {m['entry']: m for m in mobs}
    rares = []
    for i, (shape, entries) in enumerate(picks):
        src = by[entries[0]]
        sp = [s for e in entries for s in by[e]['spawns']]
        r = dict(key=src['name'].lower().replace(' ', '_'), source=entries[0], name='TODO', subname='',
                 level=min(src['maxlevel'] + 1, MAX_PLAYER_LEVEL), size=RARE_SIZE, display=None, respawn=4 * 3600, shape=shape,
                 trophy=dict(name='TODO', display=0, description='TODO'),
                 quests={s: dict(ender_key='TODO', title='TODO', details='TODO', objectives='TODO', request='TODO',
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
    for did in taken:
        if did:
            d = _disp(did)
            used.add((d['model'], d['skins']))
    for r in rares:
        r['display'] = pick_display(r['source'], used)
        if r['display']:
            d = _disp(r['display'])
            used.add((d['model'], d['skins']))
    return rares


def plan_add(plan, picks):
    """Append seeded TODO rares for picks to an existing plan (a zone seeded with stock rares only, or one
    that gets more rares later). Refuses a source that already has a rare in the plan."""
    have = {r['source'] for r in plan['rares']}
    dup = [e[0] for _, e in picks if e[0] in have]
    if dup:
        raise ValueError(f'plan already has a rare from {dup}')
    mobs, stock = scan(plan['zone'], plan['map'], phase_mask(plan), sides(plan))
    new = seed_rares(plan['map'], mobs, stock, picks, [r.get('display') for r in plan['rares']])
    plan['rares'] += new
    return new


def plan_init(zone_id, map_id, zone_name, slot, picks, phase=1, side='AH'):
    """Seed a plan from the scan. picks = [(shape, [source entries])]; first entry = template source."""
    mobs, stock = scan(zone_id, map_id, phase, side)
    rares = seed_rares(map_id, mobs, stock, picks)
    own_starter = {int(r[0]) for r in _q(
        "SELECT DISTINCT ct.entry FROM creature_template ct JOIN creature_loot_template l ON l.Entry = ct.lootid "
        "JOIN item_template it ON it.entry = l.Item WHERE it.startquest > 0 AND it.Quality > 0 "
        # a starter of its own: only this creature drops it (Pendant of Myzrael drops from 292 creatures)
        "AND (SELECT COUNT(DISTINCT x.Entry) FROM creature_loot_template x WHERE x.Item = it.entry) = 1 AND ct.entry IN ("
        + ','.join(str(m['entry']) for m in stock or [{'entry': 0}]) + ")")}
    def own_gear(entry, q):
        """An item of quality q that only this creature drops (its own loot table, no reference), or None."""
        r = _q(f"SELECT it.entry FROM creature_template ct JOIN creature_loot_template l ON l.Entry = ct.lootid "
               f"AND l.Reference = 0 JOIN item_template it ON it.entry = l.Item WHERE ct.entry = {entry} AND "
               f"it.Quality = {q} AND it.class IN (2, 4) AND (SELECT COUNT(DISTINCT x.Entry) FROM creature_loot_template x "
               f"WHERE x.Item = it.entry) = 1 AND NOT EXISTS (SELECT 1 FROM reference_loot_template rl WHERE rl.Item = it.entry)")
        ids = sorted({int(x[0]) for x in r})   # several unique items of one quality share the slot (Scale Belly)
        return dict(own=ids[0] if len(ids) == 1 else ids) if ids else dict(base=0, name='TODO', ilvl=0, req=0, stats={})
    stock_rows = [dict(key=m['name'].split()[0].lower().strip("'"), entry=m['entry'],
                       trophy=None if m['entry'] in own_starter else dict(name='TODO', display=0, description=''),
                       quests=None if m['entry'] in own_starter else
                       {s: dict(ender_key='TODO', title='TODO', details='TODO', objectives='TODO',
                                request='TODO', offer='TODO') for s in 'AH'},
                       green=own_gear(m['entry'], 2), blue=own_gear(m['entry'], 3))
                  for m in stock]
    return dict(zone=zone_id, map=map_id, zone_name=zone_name, slot=slot, items_first=85600 + slot * ITEM_STRIDE,
                **({} if side == 'AH' else dict(sides=side)), **({} if phase == 1 else dict(phase_mask=phase)),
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


def _stat_id(name) -> int:
    """Plan stat key -> ItemModType: the same names as `zep world item budget --stats` (str agi int spi sta ap sp
    hit crit haste exp arp mp5 def dodge parry block resil ...) or a numeric id. Price the split with that command."""
    from commands.item import _STAT_ALIASES
    return int(name) if str(name).isdigit() else _STAT_ALIASES[str(name).lower()]
TEAM = {'A': 469, 'H': 67}
RACES = {'A': 3149, 'H': 946}  # incl. goblin / worgen (Quests guidance note)
MAX_PLAYER_LEVEL = 80                # a rare is source max + 1, never above the level cap (no miss penalty)
REP_FALLBACK = {'A': 72, 'H': 76}   # Stormwind / Orgrimmar: only when neither the hub, its NPC nor the plan names one


def _rep_of_npc(npc: int) -> int | None:
    """Reputation faction of a creature: its FactionTemplate's Faction, walked up ParentFactionID until one with a
    reputation_index (a guard's 'Ambient' / 'Horde Generic' template has none -> None)."""
    r = _q(f"SELECT faction FROM creature_template WHERE entry = {int(npc)}")
    if not r:
        return None
    ft = _q(f"SELECT faction FROM factiontemplate WHERE id = {int(r[0][0])}", dbc=True)
    f = int(ft[0][0]) if ft else 0
    for _ in range(4):
        if not f:
            return None
        row = _q(f"SELECT reputation_index, parent_faction_id FROM faction WHERE id = {f}", dbc=True)
        if not row:
            return None
        if int(row[0][0]) >= 0:
            return f
        f = int(row[0][1])
    return None


def quest_rep(plan, sd: str, hub: dict) -> int:
    """Reward reputation of a trophy quest = whom the trophy is handed to:
    1. hub "rep" in the plan (explicit faction id, 0 = none),
    2. the turn-in NPC's own reputation faction (Vereesa -> Silver Covenant, Falfindel -> Darnassus),
    3. plan "rep" {"A": .., "H": ..} - the zone's default for NPCs without one (guards, ambient questgivers),
    4. Stormwind / Orgrimmar."""
    if 'rep' in hub:
        return int(hub['rep'])
    f = _rep_of_npc(hub['npc'])
    if f:
        return f
    return int(plan.get('rep', {}).get(sd) or REP_FALLBACK[sd])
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
        own = g.get('own') if g else None   # an item id, or a list of the rare's stock items that share the slot
        out[k] = (own[0] if isinstance(own, list) else own) if own else it + n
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


GEAR_ROLES = ('caster', 'healer', 'melee', 'tank')


def _budget(inv, ilvl, quality, subclass):
    """Item-library stat budget (cli/lib/item/scaler.py). Outside a quality's fitted ilvl range (blue below ~18-21,
    green above 174) it is NOT clamped: the other quality's curve is used, scaled by the two curves' ratio at the
    edge of the fitted range - so a level-10 blue stays the stock blue:green ratio above a level-10 green."""
    import warnings
    from lib.item import scaler
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        d = scaler.budget_details(inv, ilvl, quality, subclass=subclass)
        if not d['clamped'] or quality not in (2, 3):
            return d['budget']
        other = 5 - quality
        edge = d['ilvl_used']
        o = scaler.budget_details(inv, ilvl, other, subclass=subclass)
        ratio = d['budget'] / scaler.budget_details(inv, edge, other, subclass=subclass)['budget']
        if o['clamped']:   # both curves end before this ilvl: scale linearly from the edge
            return o['budget'] * ratio * ilvl / o['ilvl_used']
        return o['budget'] * ratio


def _stat_picks(spec, quality, ilvl, slot_type, rng):
    """Stat ids for a generated rare item: the class/role primaries of cli/lib/item/data/class_stats.json, then the
    role's secondaries, kept to stats that stock gear of that era and role actually carries (stat_shares.json)."""
    from lib.item import generator as g
    role = spec['role']
    shares = g._stat_shares().get(role, {})
    leaf = (shares.get(slot_type) or shares.get('armor') or {})
    leaf = leaf.get(g._share_era(ilvl)) or leaf.get('all') or {}
    have = {int(k) for k in leaf.get('shares', {})}
    ent = g._class_stat_table()[spec['class']][role]
    prim = [x for x in ent['primary'] if not have or x in have] or list(ent['primary'])
    sec = [x for x in ent['secondary'] if x in have and x not in prim]
    lo, hi = (1, 2) if ilvl < 20 else (2, 3) if ilvl < 60 else (3, 4)   # stock: low-level gear carries 1-2 stats
    n = rng.randint(lo, hi)
    picks = prim[:n]
    rng.shuffle(sec)
    picks += sec[:n - len(picks)]
    return picks, leaf


def _stock_avg(expr, cls, sub, quality, il, inv=None, extra=''):
    """Average of `expr` over stock items of this class/subclass(/slot)/quality within +-2 item levels (widened to +-5,
    then any quality 2-3) - the reference for armor, shield block and weapon DPS, which the item library's linear
    fits (made for heroic/mythic ilvls) overshoot at low level (shield 1,700 armor at ilvl 15; DPS +40 %)."""
    slot = f"AND InventoryType = {inv} " if inv is not None else ''
    for span, q in ((2, f'= {quality}'), (5, f'= {quality}'), (5, 'IN (2, 3)')):
        r = _q(f"SELECT COUNT(*), ROUND(AVG({expr}), 2) FROM item_template WHERE class = {cls} AND subclass = {sub} "
               f"{slot}AND Quality {q} AND entry < 60000 AND ItemLevel BETWEEN {max(1, il - span)} AND {il + span} {extra}")
        if r and int(r[0][0]) >= 3:
            return float(r[0][1])
    return None


def _disenchant(cls, quality, ilvl):
    """DisenchantID / skill of stock items of the same class and quality at the nearest item level."""
    r = _q(f"SELECT DisenchantID, RequiredDisenchantSkill FROM item_template WHERE class = {cls} AND Quality = {quality} "
           f"AND DisenchantID > 0 AND entry < 60000 ORDER BY ABS(CAST(ItemLevel AS SIGNED) - {ilvl}), entry LIMIT 1")
    return (int(r[0][0]), int(r[0][1])) if r else (0, -1)


GEAR_BONDING = 1   # every green / blue of a rare's drop group binds on pickup, kept stock items included (Justin, 2026-12-27)


def _item(base_id, entry, spec, quality):
    """A rare's unique green/blue. The base item gives the kind (class, subclass, slot, look, material, sheath);
    everything that scales comes from the item generator library (`zep world item`): stat budget, stat picks and
    split by role, armor, weapon damage/speed, shield block - plus the stock disenchant for that class/quality/ilvl.
    Plan spec: base, name, ilvl, req, class (warrior..druid), role (caster/healer/melee/tank); optional `stats`
    {name: value} overrides the generated split (any `zep world item budget` stat name).
    Always binds on pickup (GEAR_BONDING)."""
    import random
    from lib.item import scaler, generator as g
    row = _rows('item_template', f'entry = {base_id}')[0]
    il = int(spec['ilvl'])
    row.update(entry=entry, name=spec['name'], Quality=quality, ItemLevel=il, RequiredLevel=spec['req'],
               bonding=GEAR_BONDING, maxcount=0, startquest=0, itemset=0, RandomProperty=0, RandomSuffix=0, description='',
               VerifiedBuild=0)
    for k in ('displayid', 'Material'):
        if k in spec:
            row[k] = spec[k]
    cls, sub, inv = int(row['class']), int(row['subclass']), int(row['InventoryType'])
    role = spec.get('role')
    if not spec.get('stats') and (role not in GEAR_ROLES or not spec.get('class')):
        raise ValueError(f"{spec['name']}: needs class + role (caster/healer/melee/tank) or explicit stats")
    rng = random.Random(f'rare-item:{entry}')
    budget = _budget(inv, il, quality, sub)
    weapon = scaler.compute_weapon_damage(cls, sub, il, role or 'melee')
    if weapon:   # library delay, stock DPS; the budget curves include DPS x DPS_BUDGET_WEIGHT, so take it off
        delay = weapon[2]
        dps = _stock_avg('(dmg_min1 + dmg_max1) / 2 / (delay / 1000)', cls, sub, quality, il, extra='AND delay > 0') \
            or scaler.compute_weapon_dps(cls, sub, il, role or 'melee')
        avg = dps * delay / 1000
        row['dmg_min1'], row['dmg_max1'], row['delay'] = max(1, round(avg * scaler.DMG_SPREAD_LOW)), \
            max(2, round(avg * scaler.DMG_SPREAD_HIGH)), delay
        # low-level curves are noisy: DPS x 5 can eat the whole budget, but stock greens/blues always carry stats
        # floor = what stock weapons of this level actually carry: a one-hander ~ a neck's budget, a two-hander ~ a
        # chest's (stock blue 1H ilvl 18-24: +3..+7 stats; 2H: +10..+13)
        floor = _budget(5 if inv == 17 else 2, il, quality, None)
        budget = min(floor * 1.5, max(floor, budget - dps * scaler.DPS_BUDGET_WEIGHT))   # and at most 1.5x that
    armor = 0
    if cls == 4 and scaler.compute_armor(cls, sub, inv, il) > 0:
        armor = round(_stock_avg('armor', cls, sub, quality, il, inv=inv, extra='AND armor > 0')
                      or scaler.compute_armor(cls, sub, inv, il))
    row['armor'] = spec.get('armor', armor)
    row['block'] = round(_stock_avg('block', cls, sub, quality, il, extra='AND block > 0')
                         or scaler.compute_shield_block(sub, il)) if cls == 4 and sub == 6 else 0
    if spec.get('stats'):
        stats = [(_stat_id(k), int(v)) for k, v in spec['stats'].items()]
    else:
        picks, leaf = _stat_picks(spec, quality, il, 'weapon' if cls == 2 else 'armor', rng)
        stats = scaler.distribute_stats(picks, budget, rng, stat_shares=leaf.get('shares'),
                                        share_caps=leaf.get('caps'), min_value=1)
    for n in range(1, 11):
        row[f'stat_type{n}'] = 0
        row[f'stat_value{n}'] = 0
    for n, (st, v) in enumerate(stats, 1):
        row[f'stat_type{n}'] = int(st)
        row[f'stat_value{n}'] = int(v)
    row['StatsCount'] = len(stats)
    row['DisenchantID'], row['RequiredDisenchantSkill'] = _disenchant(cls, quality, il)
    # price from the stock items of the same class/quality/ilvl (the base item's price is for its own level);
    # stock only (entry < 60000), or every zone built later shifts the prices of the zones built before it
    pr = _q(f"SELECT ROUND(AVG(SellPrice)), ROUND(AVG(BuyPrice)) FROM item_template WHERE class = {cls} AND "
            f"Quality = {quality} AND InventoryType = {inv} AND ItemLevel BETWEEN {il - 2} AND {il + 2} AND SellPrice > 0 "
            f"AND entry < 60000")
    if pr and pr[0][0] not in (None, '', 'NULL'):
        row['SellPrice'], row['BuyPrice'] = int(float(pr[0][0])), int(float(pr[0][1]))
    for k in ('buy', 'sell'):
        if k in spec:
            row['BuyPrice' if k == 'buy' else 'SellPrice'] = spec[k]
    for n in range(1, 6):
        row[f'spellid_{n}'] = 0
        row[f'spelltrigger_{n}'] = 0
    return row


def _ability_rows(entry, r, sai):
    """Plan key `abilities`: SmartAI casts a rare gets on top of its source's rows, for sources with no SAI of their own
    (a melee-only beast would otherwise fight with white hits only and show no abilities in its ACF-248 journal page).
    Each entry: {"spell": id, "first": [min, max] ms, "repeat": [min, max] ms, "target": 2 (victim, default),
    "note": "Rend"}. Rows are UPDATE_IC (0) timers casting at the target with cast flags 0: no COMBAT_MOVE (0x40),
    which on a melee-range spell can root the rare (Creatures guidance). Row ids follow the copied source rows;
    the spell must exist in the server DBC, or SmartAIMgr skips the row at load."""
    out, nxt = [], max([int(x['id']) for x in sai] + [-1]) + 1
    for ab in r.get('abilities') or []:
        f0, f1 = ab.get('first', [3000, 6000])
        r0, r1 = ab['repeat']
        note = ab.get('note') or f"spell {ab['spell']}"
        out.append(dict(entryorguid=entry, source_type=0, id=nxt, link=0, event_type=0, event_phase_mask=0,
                        event_chance=100, event_flags=0, event_param1=f0, event_param2=f1, event_param3=r0,
                        event_param4=r1, event_param5=0, event_param6=0, action_type=11, action_param1=ab['spell'],
                        action_param2=0, action_param3=0, action_param4=0, action_param5=0, action_param6=0,
                        target_type=ab.get('target', 2), target_param1=0, target_param2=0, target_param3=0,
                        target_param4=0, target_x=0, target_y=0, target_z=0, target_o=0,
                        comment=f"{r['name']} - In Combat - Cast {note}"))
        nxt += 1
    return out


# SmartAI actions that cast, or that call an action list which may: 11 CAST, 80 / 87 / 88 action lists, 85 SELF_CAST,
# 86 CROSS_CAST, 134 INVOKER_CAST
SAI_CASTS = {11, 80, 85, 86, 87, 88, 134}
STOCK_SAI_MARK = ' (ACF-244)'   # comment suffix of the script rows build gives a stock rare


def _stock_ability_sql(st, r):
    """Plan key `abilities` on a stock rare (ACI-607): it keeps its template, so build owns only its AIName and script.
    Rows without STOCK_SAI_MARK are the stock script's. They are kept, and ours follow them, as long as none of them
    casts anything (Gravis Slipknot only flees at low health, ACI-652). A stock script that casts is refused, because that
    rare has its abilities already, unless the row says `"keep_casts": true`: then ours are added to the stock casts
    (Shadowclaw only curses, ACI-719). A ScriptName is always refused."""
    e = st['entry']
    stock = [x for x in _rows('smart_scripts', f'source_type = 0 AND entryorguid = {e}')
             if not (x['comment'] or '').endswith(STOCK_SAI_MARK)]
    casts = [x['comment'] for x in stock if int(x['action_type']) in SAI_CASTS]
    script = _rows('creature_template', f'entry = {e}')[0]['ScriptName']
    if script or (casts and not st.get('keep_casts')):
        raise ValueError(f"stock rare {e} {r['name']} already has a script ({script or casts}): leave out plan `abilities`"
                         f"{'' if script else ', or set `keep_casts` to add to it'}")
    rows = _ability_rows(e, r, stock)
    for x in rows:
        x['comment'] += STOCK_SAI_MARK
    ours = f" AND `comment` LIKE '%{STOCK_SAI_MARK}'" if stock else ''
    return (f"DELETE FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` = {e}{ours};\n"
            + _insert_values('smart_scripts', rows))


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
    smart = [st['entry'] for st in plan.get('stock_trophies', []) if st.get('abilities')]
    # plan key `rare_stats` on a stock rare: same multipliers for one whose stock health / damage is a normal mob's (ACI-607)
    # or {"health": x, "damage": y} where a level-appropriate solo player loses to the standard ones (Darkshore, ACI-719)
    own = {st['entry']: st['rare_stats'] for st in plan.get('stock_trophies', []) if st.get('rare_stats')}
    boosted = plan['demote'] + [e for e in own if e not in plan['demote']]
    for e in boosted:
        mult = own[e] if isinstance(own.get(e), dict) else {}
        a(f"UPDATE `creature_template` SET `rank` = 4, `HealthModifier` = {mult.get('health', RARE_HEALTH)}, "
          f"`DamageModifier` = {mult.get('damage', RARE_DAMAGE)}"
          f"{', `AIName` = ' + repr('SmartAI') if e in smart else ''} WHERE `entry` = {e};\n")
    for e in smart:
        if e not in boosted:
            a(f"UPDATE `creature_template` SET `AIName` = 'SmartAI' WHERE `entry` = {e};\n")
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
        if r.get('abilities'):
            t['AIName'] = 'SmartAI'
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
        # plan "drop_sai": the source's script is not wanted on the rare (ambient brawls between spawns, ACI-609)
        sai = [] if r.get('drop_sai') else _rows('smart_scripts', f'source_type = 0 AND entryorguid = {src}')
        for x in sai:
            x['entryorguid'] = e
        sai += _ability_rows(e, r, sai)
        a(_insert_values('smart_scripts', sai))

        # loot: the source's table, plus the rare's own drops
        loot = _rows('creature_loot_template', f'Entry = {t_lootid(src)}')
        for x in loot:
            x['Entry'] = e
        own = _trophy_loot(plan, e, r, I)
        grp = max([int(x['GroupId']) for x in loot] + [0]) + 1
        ch = gear_chances(e, second_quality(r['blue']) == 2)
        own += [dict(Entry=e, Item=I[k], Reference=0, Chance=ch[k], QuestRequired=0, LootMode=1, GroupId=grp,
                     MinCount=1, MaxCount=1, Comment=f"{r['name']} - {r[k]['name']}") for k in ('green', 'blue')]
        for x in own:
            x['Comment'] = x['Comment'][:255]
        a(_insert_values('creature_loot_template', loot + own))
        a(_trophy_conditions(plan, e, r, I))

        # items
        a(_trophy_items(plan, r, I))
        a(_insert_set('item_template', _item(r['green']['base'], I['green'], r['green'], 2)))
        a(_insert_set('item_template', _item(r['blue']['base'], I['blue'], r['blue'], second_quality(r['blue']))))

        a(_trophy_quests(plan, r, I))

        # spawns
        def spawn(guid, x, y, z, o, move):
            aid = reader.get_area(plan['map'], x, y)
            return dict(guid=guid, id=e, map=plan['map'], zoneId=top_zone(area, aid), areaId=aid, spawnMask=1,
                        phaseMask=phase_mask(plan), equipment_id=1 if _rows('creature_equip_template', f'CreatureID = {src}') else 0,
                        position_x=x, position_y=y, position_z=z, orientation=o, spawntimesecs=ZONE_RESPAWN,
                        wander_distance=5 if move == 1 else 0, currentwaypoint=0, curhealth=1, curmana=0,
                        MovementType=move, npcflag=0, unit_flags=0, dynamicflags=0, ScriptName='', VerifiedBuild=0,
                        CreateObject=0, Comment=f"ACF-244 rare {r['name']}")
        if r['shape'] == 'camp':
            rows = [spawn(I['guid'] + j, *pt[:3], pt[3] if len(pt) > 3 else 0, 1) for j, pt in enumerate(r['points'])]
            risks = camp_risks(r['points'], plan['map'], t['faction'], r['level'], phase_mask(plan))
            if risks:
                print(f"  warning: {r['name']}: NPCs near a spawn point fight it (point, guid, name, level, yards, reach): {risks[:5]}")
            a(_insert_values('creature', rows))
            a(_insert_values('pool_template', [dict(entry=I['pool'], max_limit=1,
                                                    description=f"ACF-244 rare {r['name']} ({plan['zone_name']})")]))
            a(_insert_values('pool_creature', [dict(guid=x['guid'], pool_entry=I['pool'], chance=0,
                                                    description=f"ACF-244 {r['name']} point {j + 1}")
                                               for j, x in enumerate(rows)]))
        else:
            g = I['guid']
            path, bad, loose, sunk = navmesh_follow(r['path'], plan.get('map', 1))
            if bad:
                print(f"  warning: {r['name']}: {len(bad)} patrol leg(s) not joined on the navmesh: {bad[:5]}")
            if loose:
                print(f"  warning: {r['name']}: {len(loose)} patrol point(s) with no navmesh there: {loose[:5]}")
            if sunk:
                print(f"  warning: {r['name']}: {len(sunk)} patrol leg(s) walk underground (leg, yards): {sunk[:5]}")
            risks = guard_risks(path, plan.get('map', 1), t['faction'], r['level'])
            if risks:
                print(f"  warning: {r['name']}: patrol walks into guards that attack it (guid, name, level, yards, reach): {risks[:5]}")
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
        if st.get('abilities'):
            a(_stock_ability_sql(st, r))
        loot = _trophy_loot(plan, lid, r, I) if st.get('trophy') else []
        gear = [(k, q) for k, q in (('green', 2), ('blue', 3)) if st.get(k) and 'own' not in st[k]]
        gear = [(k, second_quality(st[k]) if k == 'blue' else q) for k, q in gear]
        two_greens = any(k == 'blue' and q == 2 for k, q in gear)
        owned = [k for k in ('green', 'blue') if st.get(k) and 'own' in st[k]]
        # the gear group: next free group of the stock table, ignoring our rows and the rare's own items
        own_items = {k: [int(x) for x in (st[k]['own'] if isinstance(st[k]['own'], list) else [st[k]['own']])]
                     for k in owned}
        skip = ','.join(str(x) for k in owned for x in own_items[k]) or '0'
        grp = int(_q(f"SELECT IFNULL(MAX(GroupId), 0) AS g FROM creature_loot_template WHERE Entry = {lid} "
                     f"AND Item NOT BETWEEN {i0} AND {i1} AND Item NOT IN ({skip})")[0][0]) + 1
        ch = gear_chances(st['entry'], two_greens)
        loot += [dict(Entry=lid, Item=I[k], Reference=0, Chance=ch[k], QuestRequired=0, LootMode=1, GroupId=grp,
                      MinCount=1, MaxCount=1, Comment=f"{r['name']} - {st[k]['name']}"[:255]) for k, q in gear]
        a(_insert_values('creature_loot_template', loot))
        for k in owned:   # stock unique items join the same green-or-blue group; several share the slot's odds
            share = round(ch[k] / len(own_items[k]), 2)
            for x in own_items[k]:
                a(f"UPDATE `creature_loot_template` SET `Chance` = {share}, `GroupId` = {grp} "
                  f"WHERE `Entry` = {lid} AND `Item` = {x};\n")
                a(f"UPDATE `item_template` SET `bonding` = {GEAR_BONDING} WHERE `entry` = {x};\n")   # binds like the generated ones
        if st.get('trophy'):
            a(_trophy_conditions(plan, lid, r, I))
            a(_trophy_items(plan, r, I))
        for k, q in gear:
            a(_insert_set('item_template', _item(st[k]['base'], I[k], st[k], q)))
        if st.get('trophy'):
            a(_trophy_quests(plan, r, I))
    a(_zone_pool(plan, p0))
    return ''.join(out)


def _zone_pool(plan, p0):
    """The zone event (core ZepRares): every rare's pool is a child of the zone pool; the core keeps a third of them
    alive, 1 to 3, whatever max_limit says. A stock
    rare gets a one-spawn pool of its own; every zone rare respawns ZONE_RESPAWN s after a kill."""
    if len(plan['rares']) > STOCK_POOL_OFF or len(plan.get('stock_trophies', [])) > ZONE_POOL_OFF - STOCK_POOL_OFF:
        raise ValueError('pool block full: at most 10 generated and 9 stock rares per zone')
    out = [f"\n-- ======== zone event in {plan['zone_name']}: the core keeps a third of these rares alive (1 to 3), the next one {ZONE_RESPAWN} s after a looted kill\n"]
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
        # pools of `rare zones` (247000-247999) are not "elsewhere": a zone that gets a plan leaves that survey
        # (planned zones are skipped) and zz_[F-244]_rare_zones.sql, which sorts and runs before this file, deletes
        # the whole block - so the plan takes over a stock-only Rare Hunt zone without pooling a rare twice (ACI-607)
        other = _q(f"SELECT guid, pool_entry FROM pool_creature WHERE guid IN ({','.join(map(str, guids))}) "
                   f"AND pool_entry NOT BETWEEN {p0} AND {p0 + 19} "
                   f"AND pool_entry NOT BETWEEN {ZONES_POOL0} AND {ZONES_POOL1}")
        name = _q(f"SELECT entry, name FROM creature_template WHERE entry = {st['entry']}")[0][1]
        if other:
            # a stock rare already in a stock pool of its own (e.g. Dr. Whitherlimb, AC pool 1114): nest that pool
            # under the zone pool as it is, if every spawn is in it and it holds nothing else (as `rare zones` does)
            sp = {int(o[1]) for o in other}
            own = sp.pop() if len(sp) == 1 and len(other) == len(guids) else None
            if own is not None:
                n_other = int(_q(f"SELECT COUNT(*) FROM pool_creature pc JOIN creature c ON c.guid = pc.guid "
                                 f"WHERE pc.pool_entry = {own} AND c.id <> {st['entry']}")[0][0])
                n_misc = int(_q(f"SELECT (SELECT COUNT(*) FROM pool_gameobject WHERE pool_entry = {own}) + "
                                f"(SELECT COUNT(*) FROM pool_quest WHERE pool_entry = {own}) + "
                                f"(SELECT COUNT(*) FROM pool_pool WHERE (pool_id = {own} AND mother_pool NOT BETWEEN {p0} AND {p0 + 19} "
                                # nested under a `rare zones` pool (Scale Belly 1025 -> 247015): that block is rebuilt
                                f"AND mother_pool NOT BETWEEN {ZONES_POOL0} AND {ZONES_POOL1}) "
                                f"OR mother_pool = {own})")[0][0])
                if not n_other and not n_misc:
                    kids.append((own, name))
                    stock_guids += guids
                    continue
            raise ValueError(f"stock rare {st['entry']} spawn already pooled elsewhere (not a one-rare stock pool "
                             f"that can be nested): {other}")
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


BLUE_MIN_ILVL = 18   # first stock blues: ilvl 18 Ragefire Chasm, 19 Deadmines / Wailing Caverns; none at 10-17


def second_quality(spec) -> int:
    """Quality of a rare's second gear piece (plan key `blue`): blue from item level 20, else a second green - a
    low-level rare drops one of two greens, so it never adds blues where the stock power curve has none."""
    return 3 if int(spec['ilvl']) >= BLUE_MIN_ILVL else 2


def gear_chances(entry, two_greens=False):
    """Drop odds of a rare's gear: ONE of green or blue per kill (same loot group, chances sum to 100).
    Blue = 15.0-25.0 % to one decimal, fixed per creature entry (noise, but stable across rebuilds); green = the rest."""
    import random
    if two_greens:   # two greens: a fixed 40-46 / 54-60 % split per rare (one decimal) - never (near) 50/50
        rng = random.Random(f'rare-greens:{entry}')
        first = rng.randint(400, 460) / 10
        first = first if rng.random() < 0.5 else round(100 - first, 1)
        return dict(green=first, blue=round(100 - first, 1))
    blue = random.Random(f'rare-blue:{entry}').randint(150, 250) / 10
    return dict(green=round(100 - blue, 1), blue=blue)


def sides(plan) -> str:
    """The factions a zone's rares serve: plan "sides" = "A" / "H" for a one-faction zone (Azuremyst Isle, Bloodmyst
    Isle = Alliance; Ghostlands = Horde - as Elwynn Forest has no Horde quests), default "AH". A one-side rare drops
    only that side's starter and has only that side's quest; the other side's ids stay reserved and unused."""
    sd = plan.get('sides', 'AH')
    if not sd or set(sd) - set('AH'):
        raise ValueError(f"plan sides {sd!r}: use \"A\", \"H\" or \"AH\"")
    return sd


def _trophy_loot(plan, lootid, r, I):
    return [dict(Entry=lootid, Item=I['trophy'][sd], Reference=0, Chance=100, QuestRequired=0, LootMode=1, GroupId=0,
                 MinCount=1, MaxCount=1, Comment=f"{r['name']} - quest starter ({sd})"[:255]) for sd in sides(plan)]


def _trophy_conditions(plan, lootid, r, I):
    return _insert_values('conditions', [dict(
        SourceTypeOrReferenceId=1, SourceGroup=lootid, SourceEntry=I['trophy'][sd], SourceId=0, ElseGroup=0,
        ConditionTypeOrReference=6, ConditionTarget=0, ConditionValue1=TEAM[sd], ConditionValue2=0,
        ConditionValue3=0, NegativeCondition=0, ErrorType=0, ErrorTextId=0, ScriptName='',
        Comment=f"ACF-244 {r['name']}: {'Alliance' if sd == 'A' else 'Horde'} quest starter") for sd in sides(plan)])


def _trophy_items(plan, r, I):
    out = []
    for sd in sides(plan):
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
    for sd in sides(plan):
        q, hub, qid = r['quests'][sd], plan['hubs'][sd][r['quests'][sd]['ender_key']], I['quest'][sd]
        rw = plan['reward']
        a(_insert_set('quest_template', dict(
            ID=qid, QuestType=2, QuestLevel=r['level'], MinLevel=max(1, r['level'] - 5), QuestSortID=plan['zone'],
            QuestInfoID=0, SuggestedGroupNum=0, RewardXPDifficulty=rw['xp_difficulty'], RewardMoney=rw['money'],
            Flags=0, AllowableRaces=RACES[sd], RequiredItemId1=I['trophy'][sd], RequiredItemCount1=1,
            RewardFactionID1=quest_rep(plan, sd, hub), RewardFactionValue1=rw['rep_value'], LogTitle=q['title'],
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
                                            WorldMapAreaId=hub.get('world_map_area', plan['world_map_area']), Floor=0, Priority=0, Flags=1,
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
