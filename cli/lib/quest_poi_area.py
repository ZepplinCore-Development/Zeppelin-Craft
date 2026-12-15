"""Quest POI area from where a creature really is: its spawns plus its waypoint path (zep world quest poi-area).

Rules (Quests guidance note): convex hull padded ~40 yd, at most 12 points per QuestID+Idx1 group
(more crashes the 3.3.5a client with #132 when the map draws it), decimated with Visvalingam-Whyatt.
A roaming target whose POI is a single point (stock Steelsnap, quest 1131) only shows a dot on one
edge of its loop; the hull of its path shows the whole hunting ground.
"""
from __future__ import annotations

import math

from lib.display_reach import _q

MAX_POINTS = 12


def creature_points(entry: int) -> list[tuple[float, float]]:
    """Spawn positions of `entry` plus every point of each spawn's waypoint path (creature_addon.path_id)."""
    pts = [(float(r[1]), float(r[2])) for r in _q(
        f"SELECT guid, position_x, position_y FROM creature WHERE id = {int(entry)}")]
    for r in _q(f"SELECT w.point, w.position_x, w.position_y FROM creature c JOIN creature_addon a ON a.guid = c.guid "
                f"JOIN waypoint_data w ON w.id = a.path_id WHERE c.id = {int(entry)} AND a.path_id > 0"):
        pts.append((float(r[1]), float(r[2])))
    return pts


def hull(pts):
    """Andrew's monotone chain; counter-clockwise, no repeated end point."""
    p = sorted(set(pts))
    if len(p) < 3:
        return p
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])  # noqa: E731
    lo, hi = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _tri(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2


def area(pts, pad=40.0, limit=MAX_POINTS):
    """Padded hull ring of at most `limit` points. One point (or a tiny cluster) becomes an octagon of radius `pad`."""
    if not pts:
        raise ValueError('no points')
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    ring = []
    for x, y in pts:   # pad: ring every point with an octagon, then hull the lot (Minkowski sum, approx.)
        ring += [(x + pad * math.cos(k * math.pi / 4), y + pad * math.sin(k * math.pi / 4)) for k in range(8)]
    ring = hull(ring)
    while len(ring) > limit:
        n = len(ring)
        ring.pop(min(range(n), key=lambda k: _tri(ring[k - 1], ring[k], ring[(k + 1) % n])))
    # decimation only cuts corners inward: push the ring back out so every source point stays inside
    s = 1.0
    for x, y in pts:
        while not _inside((x, y), [(cx + (a - cx) * s, cy + (b - cy) * s) for a, b in ring]):
            s += 0.02
    return [(round(cx + (a - cx) * s), round(cy + (b - cy) * s)) for a, b in ring]


def _inside(p, ring):
    n, ins = len(ring), False
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            ins = not ins
    return ins


def sql(quest: int, idx1: int, ring, note: str) -> str:
    rows = ',\n'.join(f'  ({quest}, {idx1}, {i}, {x}, {y}, 0)' for i, (x, y) in enumerate(ring))
    return (f"-- {note}\n"
            f"DELETE FROM `quest_poi_points` WHERE `QuestID` = {quest} AND `Idx1` = {idx1};\n"
            f"INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES\n{rows};\n")
