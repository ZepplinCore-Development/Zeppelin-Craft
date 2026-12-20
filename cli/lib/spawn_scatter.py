"""Pick new wandering spawn spots on the navmesh next to existing spawns (ACF-149B Scarlet mastiffs).

Used by `zep world terrain scatter`. Anchors are existing creature spawns in one area (AreaTable name
read from the server .map files, so it works although `creature.zoneId/areaId` are 0 here) that stand
on the ground OUTSIDE: within GROUND_TOL of the terrain heightmap. A spawn on a WMO floor or a roof
fails that, which keeps new spots out of buildings and towers.

A candidate is accepted when:
  - mmap_query puts it ON_MESH with a slope <= MAX_SLOPE (the spot is z-snapped to the navmesh),
  - the navmesh z is within GROUND_TOL of the heightmap (outdoors, not on a WMO),
  - the server can path to it from its anchor (PATH COMPLETE, path <= 2x the straight distance),
  - it is >= min_gap yd from every spot already picked and >= `clear` yd from every existing spawn,
  - at most crowd[1] existing spawns stand within crowd[0] yd (keeps new mobs out of packs and camp crowds;
    ACI-591 measured WPL hostiles: median 9 / p75 15 neighbours within 50 yd, EPL median 4 / p75 15).
Anchors are visited farthest-point first, so the picks spread over the whole area.
"""
import math
import random
import subprocess
from pathlib import Path

from lib.display_reach import _q
from lib.terrain_reader import MapHeightReader, INVALID_HEIGHT

CRAFT = Path(__file__).resolve().parents[2]
DATA_MAPS = CRAFT.parent / 'data' / 'maps'
DATA_MMAPS = CRAFT.parent / 'data' / 'mmaps'
MMAP_QUERY = CRAFT / 'cli' / 'lib' / 'navmesh_checker' / 'mmap_query'

GROUND_TOL = 1.5
MAX_SLOPE = 30.0


def _areas():
    return {int(r[0]): (int(r[1]), r[2]) for r in _q("SELECT id, zone_id, name_enus FROM areatable", dbc=True)}


def area_ids(name: str):
    """Ids of the area called `name` and of every area below it."""
    a = _areas()
    roots = {i for i, (_, n) in a.items() if n.lower() == name.lower()}
    if not roots:
        raise ValueError(f'no AreaTable row named {name!r}')
    out, grew = set(roots), True
    while grew:
        grew = False
        for i, (p, _) in a.items():
            if p in out and i not in out:
                out.add(i)
                grew = True
    return out


def anchors(map_id, area_name, factions=(), entries=(), ignore=None):
    """Existing ground-level spawns of the given factions / entries inside the area."""
    where = [f'c.map = {int(map_id)}']
    if ignore:
        where.append(f'c.guid NOT BETWEEN {int(ignore[0])} AND {int(ignore[1])}')
    if factions:
        where.append('ct.faction IN (%s)' % ','.join(str(int(f)) for f in factions))
    if entries:
        where.append('c.id IN (%s)' % ','.join(str(int(e)) for e in entries))
    rows = _q('SELECT c.guid, c.position_x, c.position_y, c.position_z FROM creature c '
              'JOIN creature_template ct ON ct.entry = c.id WHERE ' + ' AND '.join(where))
    ids = area_ids(area_name)
    hm = MapHeightReader(DATA_MAPS)
    out = []
    for g, x, y, z in rows:
        x, y, z = float(x), float(y), float(z)
        if hm.get_area(map_id, x, y) not in ids:
            continue
        h = hm.get_height(map_id, x, y)
        if h == INVALID_HEIGHT or abs(h - z) > GROUND_TOL:
            continue
        out.append((int(g), x, y, z))
    return out


def _all_spawns(map_id, box, ignore=None):
    x0, y0, x1, y1 = box
    skip = f' AND guid NOT BETWEEN {int(ignore[0])} AND {int(ignore[1])}' if ignore else ''
    # guid first: _q keeps only rows whose first column is an integer (a float x would drop every row)
    return [(float(r[1]), float(r[2])) for r in _q(
        f'SELECT guid, position_x, position_y FROM creature WHERE map = {int(map_id)} AND position_x BETWEEN {x0} AND {x1} '
        f'AND position_y BETWEEN {y0} AND {y1}' + skip)]


def scatter(map_id, area_name, count, factions=(), entries=(), ring=(6.0, 16.0), min_gap=25.0, seed=149,
            avoid=(), clear=3.0, crowd=None, ignore=None):
    """`ignore` = (lo, hi) guid block left out of anchors and spacing: the block being re-placed."""
    """`count` spots [(x, y, z, o, anchor_guid)] in the area; `avoid` = spots picked in an earlier run."""
    anc = anchors(map_id, area_name, factions, entries, ignore)
    if not anc:
        raise ValueError(f'no ground-level anchor spawns in {area_name!r}')
    rng = random.Random(seed)
    xs, ys = [a[1] for a in anc], [a[2] for a in anc]
    pad = ring[1] + (crowd[0] if crowd else 0) + 10
    others = _all_spawns(map_id, (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad), ignore)
    hm = MapHeightReader(DATA_MAPS)
    ids = area_ids(area_name)
    # farthest-point order over the anchors, seeded at a random one
    order = [rng.randrange(len(anc))]
    while len(order) < len(anc):
        order.append(max((i for i in range(len(anc)) if i not in order),
                         key=lambda i: min(math.dist(anc[i][1:3], anc[c][1:3]) for c in order)))
    q = subprocess.Popen([str(MMAP_QUERY), str(DATA_MMAPS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)

    def ask(line):
        q.stdin.write(line + '\n')
        q.stdin.flush()
        return q.stdout.readline().split()

    picked = []
    try:
        for i in order:
            if len(picked) >= count:
                break
            g, ax, ay, az = anc[i]
            for _ in range(60):
                r = rng.uniform(*ring)
                t = rng.uniform(0, 2 * math.pi)
                x, y = ax + r * math.cos(t), ay + r * math.sin(t)
                h = hm.get_height(map_id, x, y)
                if h == INVALID_HEIGHT or hm.get_area(map_id, x, y) not in ids:
                    continue
                f = ask(f'{map_id} {x:.2f} {y:.2f} {h:.2f}')
                if len(f) < 11 or f[4] != 'ON_MESH' or float(f[10]) > MAX_SLOPE:
                    continue
                mx, my, mz = float(f[7]), float(f[8]), float(f[9])
                if abs(hm.get_height(map_id, mx, my) - mz) > GROUND_TOL:
                    continue
                if any(math.dist((mx, my), p[:2]) < min_gap for p in list(picked) + list(avoid)):
                    continue
                if any(math.dist((mx, my), o) < clear for o in others):
                    continue
                if crowd and sum(1 for o in others if math.dist((mx, my), o) <= crowd[0]) > crowd[1]:
                    continue
                p = ask(f'PATH {map_id} {ax:.2f} {ay:.2f} {az:.2f} {mx:.2f} {my:.2f} {mz:.2f}')
                if len(p) < 3 or p[1] != 'COMPLETE':
                    continue
                n = int(p[2])
                pts = [tuple(map(float, p[3 + 3 * j:6 + 3 * j])) for j in range(n)]
                length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
                if length > 2 * max(math.dist((ax, ay), (mx, my)), 1.0):
                    continue
                picked.append((round(mx, 3), round(my, 3), round(mz, 3), round(rng.uniform(0, 2 * math.pi), 3), g))
                break
    finally:
        q.stdin.write('QUIT\n')
        q.stdin.close()
        q.wait()
    return picked
