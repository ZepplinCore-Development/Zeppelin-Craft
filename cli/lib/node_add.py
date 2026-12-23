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
"""
import math

from lib.node_relocate import mesh_probe

RINGS = (3.0, 4.5, 6.0)
FLOOR_DROP = 0.35
GO_GAP = 2.5
NPC_GAP = 2.0
NODE_GAP = 10.0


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
