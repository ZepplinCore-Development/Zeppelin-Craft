#!/usr/bin/env python3
"""Quest POI polygons from creature spawns (F-094).

Prints quest_poi_points rows: one convex hull per spawn cluster, padded
--pad yd all round (lib.quest_poi_area.area) and cut down to <= 12 points (the
client crashes #132 on more, see the Quests guidance note).

Usage (from Zeppelin-Craft):
  python3 Scripts/F-094/quest_poi_hull.py 3782,3784 [--map 1] [--eps 250]
          [--pad 40] [--min 3] [--box x0 x1 y0 y1] [--phase 8]
  python3 Scripts/F-094/quest_poi_hull.py - --point -2416 1732 --pad 25
          (no spawn query: a blob round one spot - a single NPC, a GO, a summon point)

A cluster of 1-2 spawns (or a --point) gets an irregular blob of radius ~--pad,
never a bare point: one-point POIs draw as squares on quest cards and as a
dot on the map (ACI-505).
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cli"))
from lib.quest_poi_area import area  # noqa: E402  one padding/decimation rule for every POI tool


def query(sql):
    out = subprocess.run([sys.executable, "-m", "cli.zep", "world", "sql", "query", sql],
                         capture_output=True, text=True, check=True).stdout
    lines = [l for l in out.splitlines() if l.strip()]
    return [l.split("\t") for l in lines[1:]]


def clusters(pts, eps):
    """Single-link clustering: points closer than eps share a cluster."""
    left = set(range(len(pts)))
    groups = []
    while left:
        seed = left.pop()
        grp, todo = [seed], [seed]
        while todo:
            i = todo.pop()
            near = [j for j in left if math.dist(pts[i], pts[j]) <= eps]
            for j in near:
                left.discard(j)
                grp.append(j)
                todo.append(j)
        groups.append([pts[i] for i in grp])
    return groups


def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def blob(g, r, n):
    """Organic ring round 1-2 points: radius wobbles +-25% so it reads as an area, not a circle."""
    cx = sum(p[0] for p in g) / len(g)
    cy = sum(p[1] for p in g) / len(g)
    ext = max([math.dist((cx, cy), p) for p in g] + [0.0])
    seed = (round(cx) * 7 + round(cy) * 13) % 360
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1 + 0.17 * math.sin(2 * t + math.radians(seed)) + 0.08 * math.cos(3 * t + math.radians(seed * 2))
        out.append((cx + math.cos(t) * (r + ext) * k, cy + math.sin(t) * (r + ext) * k))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entries")
    ap.add_argument("--map", type=int, default=1)
    ap.add_argument("--eps", type=float, default=250)
    ap.add_argument("--pad", type=float, default=40)
    ap.add_argument("--min", type=int, default=3, help="drop clusters smaller than this")
    ap.add_argument("--max-points", type=int, default=12)
    ap.add_argument("--phase", type=int, default=1,
                    help="phaseMask bits the spawns must share (Gilneas quest areas are phase 8)")
    ap.add_argument("--box", type=float, nargs=4, metavar=("X0", "X1", "Y0", "Y1"))
    ap.add_argument("--point", type=float, nargs=2, action="append", metavar=("X", "Y"),
                    help="use this spot instead of querying spawns (repeatable; entries may be '-')")
    a = ap.parse_args()

    if a.point:
        pts = [tuple(p) for p in a.point]
        groups = clusters(pts, a.eps)
        for gi, g in enumerate(groups):
            ring = blob(g, a.pad, min(9, a.max_points))
            print(f"-- blob {gi}: {len(g)} point(s), {len(ring)} points")
            print("    " + ",\n    ".join(f"(@QUESTID, {{IDX}}, {i}, {round(x)}, {round(y)}, 0)"
                                           for i, (x, y) in enumerate(ring)))
        return
    where = f"map = {a.map} AND id IN ({a.entries}) AND phaseMask & {a.phase}"
    if a.box:
        where += f" AND position_x BETWEEN {a.box[0]} AND {a.box[1]} AND position_y BETWEEN {a.box[2]} AND {a.box[3]}"
    rows = query(f"SELECT position_x, position_y FROM creature WHERE {where}")
    pts = [(float(x), float(y)) for x, y in rows]
    groups = sorted(clusters(pts, a.eps), key=len, reverse=True)
    print(f"-- {len(pts)} spawns, {len(groups)} clusters: {[len(g) for g in groups]}")
    for gi, g in enumerate([g for g in groups if len(g) >= a.min]):
        # Minkowski pad (an octagon round every spawn, hulled): the old radial push from the centroid
        # left a long thin cluster (a shoreline) only a few yards wide (ACF-243, quest 91264)
        ring = (area(g, a.pad, a.max_points) if len(g) >= 3
                else blob(g, a.pad, min(9, a.max_points)))
        cx = sum(p[0] for p in g) / len(g)
        cy = sum(p[1] for p in g) / len(g)
        print(f"-- group {gi}: {len(g)} spawns, centre {cx:.0f} {cy:.0f}, {len(ring)} points")
        print("    " + ",\n    ".join(f"(@QUESTID, {{IDX}}, {i}, {round(x)}, {round(y)}, 0)"
                                       for i, (x, y) in enumerate(ring)))


if __name__ == "__main__":
    main()
