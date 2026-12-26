"""Move gathering nodes out of the doodad models that hide them (I-485), out of the ground, down from
mid-air and back within reach of walkable ground (ground_hits, merged from the F-170 check).

Used by `zep world terrain nodes-fix` (pick new spots, write the SQL) and `nodes-shot` (F-219 shots).

A candidate spot on rings around the node (the spot itself, then 0.5 yd steps out to maxr) is kept when:
  - client ground (ADT triangulation, client load order) exists, slope <= maxslope, and within maxdz of
    the old spot's ground (same level, no cliff hops)
  - no liquid above the ground there (ADT MH2O)
  - not inside a WMO bounding box the old spot was not already in
  - no other gameobject spawn (or spot already picked this run) within GO_GAP yd
  - every doodad's opaque render mesh and collision mesh is at least CLEAR[kind] yd from the node axis
    at several heights, and nothing encloses it
  - no bush leaf cards within LEAF_GAP[kind] yd (I-485: Briarthorn 213369 landed in a bush)
  - no opaque mesh within ROOF yd straight overhead (I-485: Earthroot 206762 landed under a rock ledge)
  - a navmesh polygon under it (mmap_query: horizontal gap <= 0.5, z gap <= 0.6)
  - the node detector finds nothing there in any class (INSIDE, CLIP, FOLIAGE, COLL)
New z = new ground + the old spot's height above its own ground, clamped to [-0.15, 0.1].
The nearest kept spot wins; a node with none is retried with the looser TIERS.

Terrain-swap zones (lib/node_phase.py): a node can be drawn on several grounds. A group may carry
views = [{tmap, nmap, ref}]: every check above runs on each view's ground / doodads / navmesh, the
views' ground must agree within AGREE yd, and ref holds a view's spot to a level (the ground the node
was placed for) instead of the old spot's ground there (a flood's sea floor 500 yd down). Spots picked
in one run only block each other when their phase bits (pmask) overlap. In a swap view, water and the
navmesh on its surface do not excuse FLOAT (_ground_class).
"""
import math
import struct
import subprocess
from pathlib import Path

import numpy as np

from lib.adt_placement import AdtFile, world_box_from_adt_extents
from lib.node_overlap import TILE, _inside, _point_tri_dist

TIERS = ({'maxr': 12, 'maxslope': 30, 'maxdz': 2},
         {'maxr': 12, 'maxslope': 42, 'maxdz': 4},
         {'maxr': 20, 'maxslope': 42, 'maxdz': 6})
GO_GAP = 2.5
CLEAR = {'herb': 0.8, 'ore': 1.2}
HEIGHTS = {'herb': (0.1, 0.4, 0.8, 1.2), 'ore': (0.1, 0.6, 1.2)}
ROOF = 4.0
LEAF_GAP = {'herb': 1.0, 'ore': 0.6}
MMAP = Path(__file__).parent / 'navmesh_checker' / 'mmap_query'
MMAPS = '/workspace/project/data/mmaps'
CHUNK = TILE / 16


def should_move(hit):
    """F-219 calibration (I-485): a herb inside a model at any depth is hidden; ore pokes out of a model
    until it is 1 yd or more inside. CLIP and shallow ore INSIDE stay visible.
    BURIED / FLOAT / UNREACH (ground_hits) always move."""
    if hit['class'] in GROUND_CLASSES:
        return True
    return hit['class'] == 'INSIDE' and (hit['kind'] == 'herb' or hit['dist'] >= 1.0)


# Ground / reach classes (merged F-170 check into the node detector, 2026-12-14).
# The navmesh sits up to ~2 yd ABOVE true ground (Thousand Needles: 95% of on-ground nodes within
# 1.2 yd, max 1.96), so it is only trusted as a floor with NAV_SLACK of give.
GROUND_CLASSES = ('BURIED', 'FLOAT', 'UNREACH', 'HEIGHT')
FOOT = {'herb': 0.5, 'ore': 1.0}          # node footprint radius for the terrain min / max
BURY = {'herb': 1.0, 'ore': 1.0}          # centre this far under the LOWEST footprint terrain = hidden
                                          # (F-219: Silverleaf 0.8 and Purple Lotus 0.45 down still show)
FLOAT_GAP = 0.5                           # centre this far over the HIGHEST footprint terrain = floating
HEIGHT_GAP = 0.3                          # HEIGHT: spawn z this far off the drawn ground at its centre. A Copper
                                          # Vein 0.44 down on flat ground is half its height gone, one 0.61 up
                                          # stands too tall (ACI-557); 38 of 42 ported Gilneas veins are within 0.02
NAV_SLACK = 2.5
UNDERGROUND = 3.0                         # navmesh floor this far under terrain = cave / WMO floor
REACH = 5.5                               # gameobject interaction range from walkable ground
FLY_MAPS = {530, 571}                     # Outland / Northrend: peak nodes are reached by flying, no UNREACH


def mesh_probe(spots):
    """[(map, x, y, z)] -> [(dist3d, mesh_x, mesh_y, mesh_z) or None]: nearest walkable poly of ANY
    slope (mmap_query raw* columns; its mesh* columns skip polys over 40 deg, which put nodes at cliff
    feet 6-20 yd "away"). None = no poly within 5 yd."""
    if not spots:
        return []
    inp = '\n'.join(f'{m} {x:.4f} {y:.4f} {z:.4f}' for m, x, y, z in spots) + '\nQUIT\n'
    res = subprocess.run([str(MMAP), MMAPS], input=inp, capture_output=True, text=True, timeout=3600)
    out = []
    for ln in res.stdout.strip().split('\n'):
        p = ln.split()
        if 10 < len(p) < 15 and float(p[5]) >= 0:     # a no-poly line is 11 columns with dist -1 by design
            raise RuntimeError(f"{MMAP} predates the raw* columns (2026-12-14): rebuild it with "
                               f"{MMAP.parent / 'build.sh'}")
        if len(p) < 15 or float(p[5]) < 0:
            out.append(None)
        else:
            out.append((float(p[11]), float(p[12]), float(p[13]), float(p[14])))
    return out + [None] * (len(spots) - len(out))


def ground_hits(rows, gr):
    """BURIED / FLOAT / UNREACH hits for node rows (dicts: guid map x y z kind), at most one per node.
    dist = depth under ground, height over it, or yards to the nearest walkable ground.

      BURIED  centre under the lowest client terrain in the footprint (client load order, so OA ground),
              or, on a cave / WMO floor (navmesh UNDERGROUND yd below terrain), under that floor by NAV_SLACK
      FLOAT   centre over the highest footprint terrain and no walkable floor within NAV_SLACK under it
      UNREACH no walkable ground within REACH yd - cannot be looted on foot. Disconnected navmesh
              (mesa tops, sealed caves) is not detected.
    """
    mesh = mesh_probe([(r.get('nmap', r['map']), r['x'], r['y'], r['z']) for r in rows])
    hits = []
    for r, mp in zip(rows, mesh):
        hit = _ground_class(r, mp, gr)
        if hit is None and (mp is None or mp[0] > REACH) and r['map'] not in FLY_MAPS \
                and not gr.wet(r.get('tmap', r['map']), r['x'], r['y'], r['z']):
            hit = ('UNREACH', mp[0] if mp else 99.0, 'navmesh')   # under water = swim to it (Stranglekelp)
        if hit:
            hits.append({**r, 'class': hit[0], 'dist': hit[1], 'model': hit[2]})
    return hits


def _ground_class(r, mp, gr):
    """(BURIED | FLOAT, dist, what) or None. BURIED / FLOAT win over UNREACH: they name the cause.
    Ground is the row's terrain view (r['tmap'], lib.node_phase) when it has one."""
    m, x, y, z, kind = r.get('tmap', r['map']), r['x'], r['y'], r['z'], r['kind']
    over = mp is not None and math.hypot(mp[1] - x, mp[2] - y) <= 1.5
    floor = mp[3] if over else None
    fr = FOOT[kind]
    gs = [g for g in (gr.height(m, x + dx * fr, y + dy * fr)
                      for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) if g is not None]
    g0 = gs[0] if gs else None
    indoors = g0 is not None and z < g0 - UNDERGROUND and gr.wmos_at(m, x, y, z)   # mine / cave WMO under terrain
    if any(gr.hole(m, x + dx * fr, y + dy * fr) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))):
        indoors = True                                  # terrain hole: the floor is a WMO
    if indoors or (mp is not None and (g0 is None or mp[3] < g0 - UNDERGROUND)):  # floor well under terrain
        if over and floor - z > NAV_SLACK:
            return ('BURIED', floor - z, 'navmesh floor')
        return None
    if not gs:
        return None
    if z < min(gs) - BURY[kind]:
        return ('BURIED', min(gs) - z, 'terrain')
    # WMO floors / water sit over terrain. Not in a swap view: a node placed for the base ground that
    # hangs in the swap's new sea or flooded chasm is floating whatever the water (Duskhaven, ACI-557).
    # (The navmesh lies on liquid surfaces, so in water it is no floor either.)
    swap = r.get('tmap', r['map']) != r['map']
    if swap and floor is not None and gr.wet(m, x, y, floor - 0.5):
        floor = None
    if z > max(gs) + FLOAT_GAP and (floor is None or z - floor > NAV_SLACK) \
            and not gr.wmos_at(m, x, y, z) and (swap or not gr.wet(m, x, y, z)):
        return ('FLOAT', z - max(gs), 'terrain' if not gr.wet(m, x, y, z) else 'terrain (in water)')
    return None


def height_hits(rows, gr, det):
    """HEIGHT hits: spawn z more than HEIGHT_GAP off the drawn ground at the node's centre, either way.
    The BURIED / FLOAT limits compare with the whole footprint and only find nodes that are hidden or
    hang free; this finds the ones that merely look sunk or too tall. dist is signed (+ = too high).
    Skipped: caves / WMO floors, terrain holes, and nodes resting on (or in) a doodad model."""
    hits = []
    for r in rows:
        m, x, y, z = r.get('tmap', r['map']), r['x'], r['y'], r['z']
        g = gr.height(m, x, y)
        if g is None or not HEIGHT_GAP < abs(z - g) <= UNDERGROUND or gr.hole(m, x, y) or gr.wmos_at(m, x, y, z):
            continue
        if clearance(det, m, x, y, z, r['kind'])[0] < 1.0:
            continue
        hits.append({**r, 'class': 'HEIGHT', 'dist': z - g, 'model': 'terrain'})
    return hits


class Ground:
    """Client ground, WMO boxes and liquid from the ADTs in client load order."""

    def __init__(self, files, dirs, fallback=None):
        self.f, self.dirs, self.cache = files, dirs, {}
        self.fallback = fallback or {}      # swap map id -> base map id (lib.node_phase)

    def adt(self, m, x, y):
        """(root AdtFile, WMO boxes, water) of the tile the client draws at x y on map m. A terrain-swap
        map falls back to the base tile where it ships none; its split tiles keep MODF in _obj0."""
        from lib.node_overlap import tile_files
        tx, ty = int(32 - y / TILE), int(32 - x / TILE)
        k = (m, tx, ty)
        if k not in self.cache:
            p, po = tile_files(self.f, self.dirs, self.fallback, m, tx, ty)
            a = AdtFile(p.read_bytes()) if p else None
            ao = (AdtFile(po.read_bytes()) if po != p else a) if p else None
            self.cache[k] = (a, self._wmos(ao), self._water(a))
        return self.cache[k]

    @staticmethod
    def _wmos(a):
        if a is None:
            return []
        modf = a.first('MODF')
        out = []
        for k in range(len(modf) // 64 if modf else 0):
            uid = struct.unpack_from('<I', modf, k * 64 + 4)[0]
            ext = struct.unpack_from('<6f', modf, k * 64 + 32)     # MODF: id, uid, pos, rot, extents @ 32
            x0, y0, x1, y1 = world_box_from_adt_extents(ext)        # (min_x, min_y, max_x, max_y)
            out.append((uid, x0, x1, y0, y1, min(ext[1], ext[4]), max(ext[1], ext[4])))
        return out

    @staticmethod
    def _water(a):
        if a is None:
            return []
        mh = a.first('MH2O')
        if not mh:
            return []
        out = []
        for ci, mc in enumerate(a.mcnks()):
            off, n, _ = struct.unpack_from('<3I', mh, ci * 12)
            px, py = struct.unpack_from('<2f', mc, 0x68)
            for li in range(n if off else 0):
                _t, _f, _mn, mx, xo, yo, w, h = struct.unpack_from('<HHffBBBB', mh, off + li * 24)
                out.append((px, py, mx, xo, yo, w, h))
        return out

    def height(self, m, x, y):
        a = self.adt(m, x, y)[0]
        return a._terrain_triangle(x, y)[0] if a else None

    def hole(self, m, x, y):
        """True where the ADT cuts a terrain hole (MCNK 0x3C low-res bitmap, 2x2 quads a bit): the client
        draws a WMO floor there (Uldaman dig site, mine mouths), so terrain height means nothing."""
        a = self.adt(m, x, y)[0]
        if a is None:
            return False
        step = CHUNK / 8
        for mc in a.mcnks():
            px, py = struct.unpack_from('<2f', mc, 0x68)
            fx, fy = (px - x) / step, (py - y) / step
            if 0 <= fx <= 8 and 0 <= fy <= 8:
                r, c = min(int(fx), 7), min(int(fy), 7)
                return bool(struct.unpack_from('<H', mc, 0x3C)[0] >> ((r // 2) * 4 + c // 2) & 1)
        return False

    def slope(self, m, x, y, gz):
        hx = (self.height(m, x + 0.5, y) or gz) - (self.height(m, x - 0.5, y) or gz)
        hy = (self.height(m, x, y + 0.5) or gz) - (self.height(m, x, y - 0.5) or gz)
        return math.degrees(math.atan(math.hypot(hx, hy)))

    def wet(self, m, x, y, z):
        step = CHUNK / 8
        for px, py, mx, xo, yo, w, h in self.adt(m, x, y)[2]:
            fx, fy = (px - x) / step, (py - y) / step   # fx = row (world x), fy = col (world y)
            if yo <= fx <= yo + h and xo <= fy <= xo + w and mx > z + 0.05:
                return True
        return False

    def wmos_at(self, m, x, y, z):
        return {u for u, x0, x1, y0, y1, z0, z1 in self.adt(m, x, y)[1]
                if x0 <= x <= x1 and y0 <= y <= y1 and z0 - 1 <= z <= z1}


def _doodads_near(det, m, x, y, pad):
    tx, ty = int(32 - y / TILE), int(32 - x / TILE)
    seen = set()
    for ax in (tx - 1, tx, tx + 1):
        for ay in (ty - 1, ty, ty + 1):
            for dd in det.tile(m, ax, ay):
                if 'R' not in dd or dd['uid'] in seen:
                    continue
                dx, dy = x - dd['pos'][0], y - dd['pos'][1]
                if dx * dx + dy * dy > (dd['reach'] + pad) ** 2:
                    continue
                seen.add(dd['uid'])
                yield dd, dx, dy


def roof(det, m, x, y, z):
    """Distance from z + 0.5 up to the nearest opaque doodad triangle straight overhead (None = open sky)."""
    best = None
    up = np.array([0.0, 0.0, 1.0])
    for dd, dx, dy in _doodads_near(det, m, x, y, 1):
        g = det.models.get(dd['name'])
        if g is None or g.render is None or not len(g.render):
            continue
        o = dd['Rinv'] @ np.array([dx, dy, z + 0.5 - dd['pos'][2]])
        d = dd['Rinv'] @ up
        t = g.render
        e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        h = np.cross(d, e2)
        a = (e1 * h).sum(1)
        ok = np.abs(a) > 1e-12
        f = np.where(ok, 1 / np.where(ok, a, 1), 0)
        s = o - t[:, 0]
        u = f * (s * h).sum(1)
        qq = np.cross(s, e1)
        v = f * (qq @ d)
        tt = f * (qq * e2).sum(1)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0)
        if hit.any():
            hz = float(tt[hit].min()) * float(np.linalg.norm(dd['R'] @ d))
            best = hz if best is None else min(best, hz)
    return best


def clearance(det, m, x, y, z, kind):
    """(min opaque/collision distance from the node axis, enclosed?, leaf cards within LEAF_GAP?)."""
    best, enclosed, leafy = 99.0, False, False
    for dd, dx, dy in _doodads_near(det, m, x, y, 3):
        g = det.models[dd['name']]
        if g is None:
            continue
        for hh in HEIGHTS[kind]:
            p = dd['Rinv'] @ np.array([dx, dy, z + hh - dd['pos'][2]])
            for tris in (g.render, g.coll):
                if tris is not None and len(tris):
                    best = min(best, float(_point_tri_dist(p, tris).min()) * dd['scale'])
            if g.render is not None and len(g.render) and _inside(p, g.render):
                enclosed = True
            if g.foliage is not None and len(g.foliage):
                if float(_point_tri_dist(p, g.foliage).min()) * dd['scale'] < LEAF_GAP[kind]:
                    leafy = True
    return best, enclosed, leafy


def nearest_doodad(det, m, x, y):
    """World (x, y) of the nearest doodad origin, or None."""
    best = None
    for dd, dx, dy in _doodads_near(det, m, x, y, 0):
        d2 = dx * dx + dy * dy
        if best is None or d2 < best[0]:
            best = (d2, dd['pos'][0], dd['pos'][1])
    return best[1:] if best else None


AGREE = 0.4      # yd: a spot shared by several terrain views needs their ground this close (lib.node_phase)


def _views(node):
    """Terrain views a spot must pass: node['views'] = [{tmap, nmap, ref}] (lib.node_phase), else the
    node's own map. ref = ground level the spot is held to (None = the old spot's ground in that view)."""
    return node.get('views') or [{'tmap': node['map'], 'nmap': node['map'], 'ref': None}]


def candidates(det, gr, node, others, tier):
    """Spots passing every check but the navmesh one, nearest first: [x, y, z, r, clear].

    With several terrain views (a spawn seen over two or three swap grounds) a spot must pass every
    check in every view, and the views' ground must agree within AGREE there."""
    (x, y, z), kind = node['old'], node['kind']
    views = []
    for v in _views(node):
        g0 = gr.height(v['tmap'], x, y)
        ref = v.get('ref')
        views.append((v['tmap'], g0 if ref is None else ref, gr.wmos_at(v['tmap'], x, y, z)))
    g0 = gr.height(views[0][0], x, y)
    lift = node.get('lift', z - g0 if g0 is not None else 0.0)
    rej, out, rr = node.setdefault('reject', {}), [], 0.0   # r 0 = straight up / down (BURIED, FLOAT)
    while rr <= tier['maxr']:
        k = 1 if rr == 0 else max(12, int(2 * math.pi * rr / 0.75))
        for i in range(k):
            a = 2 * math.pi * i / k
            cx, cy = x + rr * math.cos(a), y + rr * math.sin(a)
            why = None
            gzs = [gr.height(tm, cx, cy) for tm, _r, _w in views]     # cheap checks first, all views
            if any(gz is None for gz in gzs):
                why = 'noground'
            elif max(gzs) - min(gzs) > AGREE:
                why = 'terrains'
            elif any(ref is not None and abs(gz - ref) > tier['maxdz'] for gz, (_t, ref, _w) in zip(gzs, views)):
                why = 'dz'
            else:
                for gz, (tm, ref, base_wmo) in zip(gzs, views):
                    if gr.slope(tm, cx, cy, gz) > tier['maxslope']:
                        why = 'slope'
                    elif gr.wet(tm, cx, cy, gz):
                        why = 'water'
                    elif gr.wmos_at(tm, cx, cy, gz) - base_wmo:
                        why = 'wmo'
                    if why:
                        break
            if why is None and any((ox - cx) ** 2 + (oy - cy) ** 2 < GO_GAP ** 2 for ox, oy in others):
                why = 'gameobject'
            if why is None:
                nz = max(gzs) + max(-0.15, min(0.1, lift))
                worst = 99.0
                for tm, _ref, _w in views:
                    best, enc, leafy = clearance(det, tm, cx, cy, nz, kind)
                    worst = min(worst, best)
                    if enc or best < CLEAR[kind]:
                        why = 'doodad'
                    elif leafy:
                        why = 'leaves'
                    else:
                        rf = roof(det, tm, cx, cy, nz)
                        if rf is not None and rf < ROOF:
                            why = 'roof'
                    if why:
                        break
            if why:
                rej[why] = rej.get(why, 0) + 1
                continue
            out.append([cx, cy, nz, rr, worst])
        rr += 0.5
    return out


def on_navmesh(spots):
    """[(map, x, y, z)] -> [bool]: a navmesh poly within 0.5 yd across and 0.6 yd up/down."""
    if not spots:
        return []
    inp = '\n'.join(f'{m} {x:.4f} {y:.4f} {z:.4f}' for m, x, y, z in spots) + '\nQUIT\n'
    res = subprocess.run([str(MMAP), MMAPS], input=inp, capture_output=True, text=True, timeout=3600)
    out = []
    for (m, x, y, z), ln in zip(spots, res.stdout.strip().split('\n')):
        p = ln.split()
        out.append(len(p) > 9 and p[4] == 'ON_MESH' and math.hypot(float(p[7]) - x, float(p[8]) - y) <= 0.5
                   and abs(float(p[9]) - z) <= 0.6)
    return out + [False] * (len(spots) - len(out))


def pick_view(det, gr, m, x, y, z, dist=6.0):
    """Camera spot dist yd from the node on open ground, as nearly opposite the nearest doodad as possible.
    Returns (vx, vy, facing)."""
    dd = nearest_doodad(det, m, x, y)
    away = math.atan2(y - dd[1], x - dd[0]) if dd else 0.0
    best = None
    for i in range(16):
        a = 2 * math.pi * i / 16
        vx, vy = x + dist * math.cos(a), y + dist * math.sin(a)
        gz = gr.height(m, vx, vy)
        if gz is None or abs(gz - z) > 2.5:
            continue
        clear, enc, _ = clearance(det, m, vx, vy, gz + 1.0, 'ore')
        if enc or clear < 2.0:
            continue
        score = abs(math.remainder(a - away, 2 * math.pi))
        if best is None or score < best[0]:
            best = (score, a)
    a = best[1] if best else away
    vx, vy = x + dist * math.cos(a), y + dist * math.sin(a)
    return vx, vy, math.atan2(y - vy, x - vx) % (2 * math.pi)


def relocate(det, gr, groups, others_near, log=print):
    """Pick a spot for each group of stacked nodes (dicts: guid map x y z kind; optional views = terrain
    views every spot must pass, pmask = phase bits it is seen in, lift, ids = guids not to avoid).
    others_near(first_node, radius, guid_set) -> [(x, y)] of gameobjects to keep GO_GAP from.
    Spots picked this run only block each other when their phase bits overlap.
    Returns {group index: ([x, y, z, r, clear], tier number)}; groups with no spot are absent."""
    from collections import defaultdict
    picked, result = [], {}
    pending = list(range(len(groups)))

    def clash(h, c):
        pm = h.get('pmask', 0xFFFFFFFF)
        return any(p[0] == h['map'] and p[3] & pm and (p[1] - c[0]) ** 2 + (p[2] - c[1]) ** 2 < GO_GAP ** 2
                   for p in picked)

    for ti, tier in enumerate(TIERS):
        if not pending:
            break
        log(f"  tier {ti + 1} {tier}: {len(pending)} group(s)")
        cands = {}
        for gi in pending:
            h = groups[gi][0]
            ids = {n['guid'] for n in groups[gi]} | set(h.get('ids', ()))
            others = others_near(h, tier['maxr'] + 3, ids)
            node = {'map': h['map'], 'old': (h['x'], h['y'], h['z']), 'kind': h['kind'], 'views': h.get('views')}
            if 'lift' in h:
                node['lift'] = h['lift']
            cands[gi] = candidates(det, gr, node, others, tier)
        flat = [(gi, c, v) for gi, cs in cands.items() for c in cs for v in _views(groups[gi][0])]
        ok = on_navmesh([(v['nmap'], c[0], c[1], c[2]) for gi, c, v in flat])
        nav_bad = defaultdict(set)
        for (gi, c, v), o in zip(flat, ok):
            if not o:
                nav_bad[gi].add(id(c))
        still = []
        for gi in pending:
            h = groups[gi][0]
            for c in sorted(cands[gi], key=lambda c: c[3]):
                if id(c) in nav_bad[gi] or clash(h, c):
                    continue
                if any(det.check(v['tmap'], c[0], c[1], c[2], n['kind'])
                       for n in groups[gi] for v in _views(h)):
                    continue
                picked.append((h['map'], c[0], c[1], h.get('pmask', 0xFFFFFFFF)))
                result[gi] = (c, ti + 1)
                break
            else:
                still.append(gi)
        pending = still
    return result


def group_stacked(nodes):
    """Group nodes on one spot (pool siblings, within 0.5 yd) so they move together."""
    groups = []
    for h in sorted(nodes, key=lambda h: (h['map'], h['guid'])):
        for g in groups:
            if g[0]['map'] == h['map'] and (g[0]['x'] - h['x']) ** 2 + (g[0]['y'] - h['y']) ** 2 < 0.25:
                g.append(h)
                break
        else:
            groups.append([h])
    return groups
