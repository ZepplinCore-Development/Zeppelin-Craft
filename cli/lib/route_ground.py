"""Check walking routes against the ground, and refit them (ACI-228, ACF-170).

Used by `zep world terrain route`.

Why: a waypoint route is sent to the client as ONE spline through the points. Between two
points the unit moves in a straight line: no pathfinding, no ground following
(`npc_escortAI::GenerateWaypointArray` -> `EscortMovementGenerator` -> `MovebyPath`). Checking
only the points misses everything between them. A segment whose chord dips under a crest goes
through the hill; one whose chord spans a dip walks on air, and a ramp with too few points does both.

Floor = the server `.map` heightmap (== client `.gps` GroundZ, ACI-228). The heightmap cannot see
WMO decks / bridges. A run of >= DECK_RUN samples where the navmesh lies >= DECK_MIN over the
heightmap with a polygon right at it is reported as "decks" - a HINT only: Recast also bulges
1-1.5 yd over small dips and rocks (Pao'ka route, ACI-228: 6 yd of "deck" on open ground). Only
with use_decks=True (`--decks`, for a route that really crosses a bridge) does the floor there
become navmesh - NAV_BIAS (navmesh sits ~0.3 yd over the ground it covers).

Sources:
  script  script_waypoint (entry)        C++ escorts. Point ids are hard-coded in the script's
                                         WaypointReached switch: densify renumbers, so the C++
                                         cases must be moved to the new ids (printed).
  path    waypoint_data (id)             creature_addon.path_id movers / SAI paths.
  smart   waypoints (entry)              SAI `WP_START` paths.
"""
import math
import subprocess
from pathlib import Path

from lib.terrain_reader import MapHeightReader, INVALID_HEIGHT

NAV_BIAS = 0.3      # navmesh height above the floor it covers
DECK_MIN = 1.0      # navmesh this far over the heightmap, with a poly right below = deck
DECK_DIST = 1.0     # mmap_query nearest-poly distance that counts as "right below"
DECK_RUN = 4        # a deck must hold for this many consecutive samples (yards): a bridge or
                    # road does, the collision of a lone rock / bush doodad on the way does not

SOURCES = {
    'script': ('script_waypoint', 'entry', 'pointid', 'location_x', 'location_y', 'location_z'),
    'path': ('waypoint_data', 'id', 'point', 'position_x', 'position_y', 'position_z'),
    'smart': ('waypoints', 'entry', 'pointid', 'position_x', 'position_y', 'position_z'),
}


class Floor:
    """Floor height at (x, y): heightmap; a navmesh deck above it only with use_decks."""

    def __init__(self, maps_dir: Path, mmaps_dir: Path, mmap_query: Path, map_id: int,
                 use_decks: bool = False):
        self.use_decks = use_decks
        self.reader = MapHeightReader(Path(maps_dir))
        self.mmaps_dir = str(mmaps_dir)
        self.bin = str(mmap_query)
        self.map_id = map_id

    def heights(self, xy):
        """[(floor_z or None, 'MAP'|'DECK')] for a list of (x, y)."""
        hm = [self.reader.get_height(self.map_id, x, y) for x, y in xy]
        nav = self._navmesh(xy, hm)
        hit = [bool(n and h != INVALID_HEIGHT and n[1] <= DECK_DIST and n[0] - h >= DECK_MIN)
               for h, n in zip(hm, nav)]
        deck, i = [False] * len(hit), 0
        while i < len(hit):
            j = i
            while j < len(hit) and hit[j]:
                j += 1
            if j - i >= DECK_RUN:
                deck[i:j] = [True] * (j - i)
            i = max(j, i + 1)
        out = []
        for h, n, d in zip(hm, nav, deck):
            if h == INVALID_HEIGHT:
                out.append((None, 'MAP'))
            elif d:
                out.append((n[0] - NAV_BIAS if self.use_decks else h, 'DECK'))
            else:
                out.append((h, 'MAP'))
        return out

    def _navmesh(self, xy, hm):
        """(mesh_z, dist) of the nearest poly, queried from 2 yd over the heightmap."""
        lines = [f"{self.map_id} {x:.4f} {y:.4f} {(h if h != INVALID_HEIGHT else 0) + 2.0:.4f}"
                 for (x, y), h in zip(xy, hm)]
        try:
            proc = subprocess.run([self.bin, self.mmaps_dir], input='\n'.join(lines + ['QUIT']),
                                  capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired):
            return [None] * len(xy)
        rows = [l.split() for l in proc.stdout.split('\n') if l.startswith(f"{self.map_id} ")]
        if len(rows) != len(xy):          # join by order only when it lines up
            return [None] * len(xy)
        out = []
        for c in rows:
            try:
                out.append((float(c[9]), float(c[5])) if float(c[5]) >= 0 else None)
            except (IndexError, ValueError):
                out.append(None)
        return out


def _samples(a, b, step):
    """Points every `step` yd on a->b, both ends included: [(t, x, y, z)]."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(math.ceil(length / step)))
    return [(i / n, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
             a[2] + (b[2] - a[2]) * i / n) for i in range(n + 1)]


def scan(points, floor: Floor, step=1.0):
    """Per segment: worst height over and under the floor between the two points.

    points: [(id, x, y, z)]. Returns (point_rows, segment_rows):
      point_rows  [(id, z, floor, dz, kind)]
      seg_rows    [(id_a, id_b, length, over, over_at, under, under_at, decks)]
    """
    fl = floor.heights([(p[1], p[2]) for p in points])
    prow = [(p[0], p[3], f, (p[3] - f) if f is not None else None, k)
            for p, (f, k) in zip(points, fl)]
    segs, allxy = [], []
    for a, b in zip(points, points[1:]):
        s = _samples(a[1:], b[1:], step)
        segs.append((a, b, s))
        allxy.extend((x, y) for _, x, y, _ in s)
    allfl = floor.heights(allxy)
    srow, i = [], 0
    for a, b, s in segs:
        length = math.hypot(b[1] - a[1], b[2] - a[2])
        over, under, decks = (0.0, 0.0), (0.0, 0.0), 0
        for (t, _, _, z), (f, k) in zip(s, allfl[i:i + len(s)]):
            if f is None:
                continue
            decks += k == 'DECK'
            d = z - f
            if d > over[0]:
                over = (d, t * length)
            if d < under[0]:
                under = (d, t * length)
        i += len(s)
        srow.append((a[0], b[0], length, over[0], over[1], under[0], under[1], decks))
    return prow, srow


def refit(points, floor: Floor, lift=0.02, tol=0.25, step=1.0, min_len=2.0, densify=True):
    """Put every point on the floor (+lift); with densify, add points until no segment
    strays more than `tol` from the floor.

    points: [(id, x, y, z, extra)]  (extra is carried through for original points)
    Returns [(orig_id or None, x, y, z, extra)]; added points have orig_id None, extra None.
    Points with no floor (off the map) keep their z.
    """
    fl = floor.heights([(p[1], p[2]) for p in points])
    base = [(p[0], p[1], p[2], (f + lift) if f is not None else p[3], p[4])
            for p, (f, _) in zip(points, fl)]
    if not densify:
        return base
    out = [base[0]]
    for a, b in zip(base, base[1:]):
        out.extend(_split(a, b, floor, lift, tol, step, min_len))
    return out


def _split(a, b, floor, lift, tol, step, min_len):
    """Points after `a` up to and including `b`, with ground points inserted where needed."""
    length = math.hypot(b[1] - a[1], b[2] - a[2])
    if length < min_len:
        return [b]
    s = _samples(a[1:4], b[1:4], step)[1:-1]
    if not s:
        return [b]
    fl = floor.heights([(x, y) for _, x, y, _ in s])
    worst, at = 0.0, None
    for (t, x, y, z), (f, _) in zip(s, fl):
        if f is None:
            continue
        d = abs(z - (f + lift))
        if d > worst:
            worst, at = d, (x, y, f + lift)
    if worst <= tol or at is None:
        return [b]
    mid = (None, at[0], at[1], at[2], None)
    return _split(a, mid, floor, lift, tol, step, min_len) + _split(mid, b, floor, lift, tol, step, min_len)


def _catmull(p0, p1, p2, p3, t):
    """Uniform Catmull-Rom point, the same basis as the core's Movement::Spline (and the client)."""
    t2, t3 = t * t, t * t * t
    return tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


def resample_catmull(points, floor: Floor, step=6.0, lift=0.02, keep_over=3.0):
    """Resample a smooth (Catmull-Rom) waypoint path along its own curve, every ~`step` yd, and put
    the points on the floor (ACI-548 Exodus stagecoach).

    A smoothTransition path is ONE Catmull-Rom spline through the nodes; between sparse nodes the
    client draws the curve's z, not the ground, so a ground walker sinks into crests and floats
    over dips. Sampling the curve itself keeps the driven line (corners stay where they were) and
    only adds nodes. The ends are padded by repeating the first/last node, as Movement::Spline does.

    z: floor + lift, except where the curve runs more than `keep_over` yd over the heightmap: a
    WMO deck the heightmap cannot see (a bridge); there the curve z is kept, and the core's own
    UpdateAllowedPositionZ (vmap-aware) seats the node on the deck at run time.

    points: [(id, x, y, z, extra)]. Returns [(orig_id or None, x, y, z, extra)].
    """
    if len(points) < 3:
        return [(p[0], p[1], p[2], p[3], p[4]) for p in points]
    xyz = [p[1:4] for p in points]
    pad = [xyz[0]] + xyz + [xyz[-1]]
    raw = []                                   # (orig_id, x, y, z, extra)
    for i in range(len(xyz) - 1):
        p0, p1, p2, p3 = pad[i], pad[i + 1], pad[i + 2], pad[i + 3]
        fine = [_catmull(p0, p1, p2, p3, k / 50) for k in range(51)]
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(fine, fine[1:]))
        n = max(1, int(math.ceil(length / step)))
        raw.append((points[i][0], *xyz[i], points[i][4]))
        for k in range(1, n):
            raw.append((None, *_catmull(p0, p1, p2, p3, k / n), None))
    raw.append((points[-1][0], *xyz[-1], points[-1][4]))
    fl = floor.heights([(r[1], r[2]) for r in raw])
    out = []
    for r, (f, _k) in zip(raw, fl):
        z = r[3] if f is None or r[3] - f > keep_over else f + lift
        out.append((r[0], r[1], r[2], z, r[4]))
    return out
