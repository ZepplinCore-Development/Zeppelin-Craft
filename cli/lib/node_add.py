"""New gathering-node spots on a cave / WMO floor (zep world terrain nodes-add, ACF-170).

Spots come from the navmesh around ANCHOR spawns (creatures standing on the floor you want: miners,
slaves, guards of the mine), so they land where players walk and never in rock:

  - candidate = anchor xy + ring (RINGS yd x 16 bearings); the nearest navmesh poly (any slope,
    mmap_query raw columns) must lie within 0.3 yd across and 2 yd up/down of the anchor floor.
  - z = navmesh z - FLOOR_DROP: the navmesh sits ~0.4 yd over a cave floor (Gilneas slave mine,
    median of 37 NPC spawns 0.38); a vein's pivot is at its base.
  - kept when no gameobject is within GO_GAP, no creature spawn within NPC_GAP, no other herb / ore
    node within NODE_GAP, and the node detector (doodads + ground classes, every terrain view)
    finds nothing there.
  - picks spread out: each next pick is the candidate farthest from every node already there
    (existing herb / ore nodes and earlier picks), and at least SPACING yd from the picks.
WMO walls are not in the detector (it only reads ADT doodads), so the navmesh is the guard against
rock: a navmesh poly exists only where a player can stand. Shoot the result with nodes-shot.

Wall mode (nodes-add --wall, ACI-557) places ore veins the way a mine is dressed: on the DRAWN cave
floor, against a cave wall, never out in a cavern or on a walkway. Candidates come from the
rendered WMO mesh (lib.wmo_mesh: group triangles + the WMO's doodads), not from the navmesh:
  - a WALL_GRID yd grid round the anchors; every drawn floor under each grid point (nz >= 0.5),
    within WALL_REACH yd (3D) of an anchor spawn;
  - z = that drawn floor (the navmesh floats 0.4-2 yd over it: 7590203 hung 1.35 yd up);
  - headroom: the first drawn triangle overhead >= HEADROOM yd up (inside the cave, not in a crack);
  - flat footprint: the floor 0.8 yd round the spot within FOOT_DZ yd of it (no ledge, no overhang);
  - the floor under the spot and round it is ROCK: a WMO triangle with a --rock texture. Timber,
    planks and posts are WMO triangles too, rails / coal / boulders are doodads: none of them count;
  - nothing that is not rock within CLUTTER yd (rails, posts, planks, coal piles);
  - a wall: the nearest steep drawn triangle at WALL_H yd up is WALL_MIN-WALL_MAX yd away, it is
    rock, and it is a WALL: on that bearing and WALL_SIDE to each side, rock is the first thing hit
    at every height of WALL_UP under the roof within WALL_FAR yd (+ 1 over 4 yd up): it rises to the
    roof or 7 yd, so a boulder, however big, or a ledge edge fails. The
    wall runs on: WALL_RUN yd to the left and right along it, rock is still within WALL_FAR + 1 yd
    at the top height (a free-standing pillar or boulder in a cavern fails);
  - level ground in front: APPROACH yd out from the wall and to both sides the floor is rock and
    changes <= STEP yd per yard (not on top of a boulder, on a ledge or in a crack);
  - the bearing opposite is open >= OPEN_MIN yd (the vein does not block a passage);
  - walkable: a navmesh poly within 1.5 yd across and -0.5 .. +2.5 yd of the floor, and a COMPLETE
    navmesh path from the nearest anchor spawn.
"""
import math

from lib.node_relocate import mesh_probe

RINGS = (3.0, 4.5, 6.0)
FLOOR_DROP = 0.35
GO_GAP = 2.5
NPC_GAP = 2.0
NODE_GAP = 10.0

WALL_GRID = 1.0
WALL_REACH = 45.0
HEADROOM = 3.0
FOOT_DZ = 0.5
WALL_H = 0.8
WALL_MIN, WALL_MAX = 0.9, 1.8
OPEN_MIN = 4.0
WALL_UP = (0.8, 1.6, 2.5, 4.0, 5.5, 7.0)     # those under the roof
WALL_FAR = 3.0
WALL_SIDE = math.radians(22.5)
CLUTTER = 2.5
WALL_RUN = (1.5, 3.0)
APPROACH = 4
SIDE_LEVEL = 2
STEP = 0.45


def candidates(anchors, m):
    """[(x, y, z)] floor spots around anchor spawns [(x, y, z)]."""
    pts = []
    for ax, ay, az in anchors:
        for r in RINGS:
            for i in range(16):
                a = 2 * math.pi * i / 16
                pts.append((ax + r * math.cos(a), ay + r * math.sin(a), az))
    mesh = mesh_probe([(m, x, y, z + 0.5) for x, y, z in pts])
    out = []
    for (x, y, z), mp in zip(pts, mesh):
        if mp is None or math.hypot(mp[1] - x, mp[2] - y) > 0.3 or abs(mp[3] - z) > 2.0:
            continue
        out.append((x, y, mp[3] - FLOOR_DROP))
    return out


def _wall_at(wm, x, y, z, k0, n):
    """Rock is the first thing hit on bearing index k0 of n, within WALL_FAR + 1 yd."""
    _, d, rock = wm.hits(x, y, z, n)[k0]
    return rock and d <= WALL_FAR + 1.0


def _level(wm, x, y, f, bx, by, n):
    """The floor n yd out along (bx, by) is rock and never changes more than STEP yd per yard."""
    for i in range(1, n + 1):
        g, rock = wm.floor_rock(x + bx * i, y + by * i, f, up=1.0)
        if g is None or not rock or abs(g - f) > STEP:
            return False
        f = g
    return True


def _reachable(spots, anchors, m):
    """Spots with a COMPLETE navmesh path from the nearest anchor spawn."""
    import subprocess

    from lib.node_relocate import MMAP, MMAPS
    if not spots:
        return []
    inp = []
    for x, y, z in spots:
        a = min(anchors, key=lambda a: (a[0] - x) ** 2 + (a[1] - y) ** 2 + (a[2] - z) ** 2)
        inp.append(f'PATH {m} {a[0]:.3f} {a[1]:.3f} {a[2]:.3f} {x:.3f} {y:.3f} {z + 0.5:.3f}')
    res = subprocess.run([str(MMAP), MMAPS], input='\n'.join(inp) + '\nQUIT\n', capture_output=True,
                         text=True, timeout=600)
    ans = [ln for ln in res.stdout.split('\n') if ln.startswith('PATH ')]
    if len(ans) != len(spots):
        raise RuntimeError(f'mmap_query answered {len(ans)} of {len(spots)} PATH queries')
    return [s for s, ln in zip(spots, ans) if ln.startswith('PATH COMPLETE')]


def wall_candidates(anchors, m, wm, log=None):
    """[(x, y, z)] drawn-floor spots against a cave wall round anchor spawns (wall mode).
    wm: lib.wmo_mesh.WmoMesh over the cave, built with its rock textures."""
    xs, ys = [a[0] for a in anchors], [a[1] for a in anchors]
    ztop = float(wm.t[:, :, 2].max()) + 1 if len(wm.t) else 0
    raw = []
    gx = min(xs) - WALL_REACH
    while gx <= max(xs) + WALL_REACH:
        gy = min(ys) - WALL_REACH
        while gy <= max(ys) + WALL_REACH:
            if any((gx - a[0]) ** 2 + (gy - a[1]) ** 2 <= WALL_REACH ** 2 for a in anchors):
                z = ztop
                for _ in range(8):                       # every storey under this xy
                    f = wm.floor(gx, gy, z, up=0)
                    if f is None:
                        break
                    if any((gx - a[0]) ** 2 + (gy - a[1]) ** 2 + (f - a[2]) ** 2 <= WALL_REACH ** 2
                           for a in anchors):
                        raw.append((gx, gy, f))
                    z = f - 0.3
            gy += WALL_GRID
        gx += WALL_GRID
    keep = []
    for x, y, f in raw:
        c = wm.ceiling(x, y, f + 0.1)
        if c is None or c < HEADROOM:
            continue
        if not wm.floor_rock(x, y, f, up=0.1)[1] or wm.clutter(x, y, f, CLUTTER) < CLUTTER:
            continue
        foot = [wm.floor_rock(x + 0.8 * math.cos(a), y + 0.8 * math.sin(a), f, up=1.0)
                for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
        if any(v is not None and (v < f - FOOT_DZ or not rk) for v, rk in foot) or all(v is None for v, _ in foot):
            continue
        w = wm.hits(x, y, f + WALL_H)
        k0 = min(range(len(w)), key=lambda i: w[i][1])
        a0, d0, rk0 = w[k0]
        if not rk0 or not WALL_MIN <= d0 <= WALL_MAX:
            continue
        side = round(WALL_SIDE / (2 * math.pi / len(w)))
        ups = [h for h in WALL_UP if h < c - 0.4]
        if not all(rk and d <= WALL_FAR + (h > 4)
                   for h in ups for rw in [w if h == WALL_H else wm.hits(x, y, f + h)]
                   for _, d, rk in [rw[(k0 + j) % len(w)] for j in (-side, 0, side)]):
            continue
        ux, uy = math.cos(a0), math.sin(a0)
        if not all(_wall_at(wm, x - s * uy * r, y + s * ux * r, f + min(4.0, ups[-1]), k0, len(w))
                   for r in WALL_RUN for s in (-1, 1)):
            continue
        if not all(_level(wm, x, y, f, bx, by, n)
                   for bx, by, n in ((-ux, -uy, APPROACH), (-uy, ux, SIDE_LEVEL), (uy, -ux, SIDE_LEVEL))):
            continue
        opp = min(range(len(w)), key=lambda i: abs(math.remainder(w[i][0] - a0 - math.pi, 2 * math.pi)))
        if w[opp][1] < OPEN_MIN:
            continue
        keep.append((x, y, f))
    mesh = mesh_probe([(m, x, y, f + 0.5) for x, y, f in keep])
    out = [(x, y, f) for (x, y, f), mp in zip(keep, mesh)
           if mp is not None and math.hypot(mp[1] - x, mp[2] - y) <= 1.5 and -0.5 <= mp[3] - f <= 2.5]
    walk = len(out)
    out = _reachable(out, anchors, m)
    if log:
        log(f"wall mode: {len(raw)} drawn floor points, {len(keep)} against a wall, {walk} walkable, "
            f"{len(out)} reached from the anchors")
    return out


def pick(cands, count, spacing, nodes, gos, npcs, ok):
    """Spread count spots out of cands. nodes / gos / npcs: [(x, y)] to keep NODE_GAP / GO_GAP /
    NPC_GAP from; ok(x, y, z) -> bool = the detector finds nothing there."""
    def d2(a, b):
        return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
    pool = [c for c in cands
            if all(d2(c, g) >= GO_GAP ** 2 for g in gos) and all(d2(c, n) >= NPC_GAP ** 2 for n in npcs)
            and all(d2(c, n) >= NODE_GAP ** 2 for n in nodes)]
    picks = []
    while len(picks) < count and pool:
        ref = nodes + [(p[0], p[1]) for p in picks]
        pool.sort(key=lambda c: -min((d2(c, r) for r in ref), default=1e12))
        for c in pool:
            if all(d2(c, p) >= spacing ** 2 for p in picks) and ok(*c):
                picks.append(c)
                break
        else:
            break
        pool = [c for c in pool if d2(c, picks[-1]) >= spacing ** 2]
    return picks


def assign(origins, picks):
    """picks reordered so picks[i] goes to origins[i] [(x, y)] with the least total xy distance
    (exact up to 8 groups, greedy nearest pair beyond): nodes-add --move keeps each node near home."""
    import itertools

    def d(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])
    if len(origins) <= 8:
        best = min(itertools.permutations(range(len(picks)), len(origins)),
                   key=lambda pm: sum(d(o, picks[j]) for o, j in zip(origins, pm)))
        return [picks[j] for j in best]
    out, free = [None] * len(origins), set(range(len(picks)))
    for i, j in sorted(((i, j) for i in range(len(origins)) for j in free), key=lambda ij: d(origins[ij[0]], picks[ij[1]])):
        if out[i] is None and j in free:
            out[i] = picks[j]
            free.discard(j)
    return out
