"""I-485: find the nearest clear ground spot for gathering nodes that sit inside doodad M2s.

python3 relocate.py <guids.txt> <out.json>

Per node, candidate spots on rings around the spawn (0.5 yd steps out to MAXR) are kept when:
  - client ground (ADT triangulation, client load order) exists, slope <= MAXSLOPE, and within
    MAXDZ of the old spot's ground (stay on the same level, no cliff hops)
  - no liquid above the ground there (ADT MH2O)
  - not inside a WMO bounding box the old spot was not already in
  - no other gameobject spawn within GO_GAP yd
  - navmesh polygon under it (mmap_query: horizontal gap <= 0.5, z gap <= 0.6)
  - every doodad's opaque render mesh and collision mesh is at least CLEAR[kind] yd from the
    node axis at several heights, and nothing encloses it
New z = new ground + the old spot's height above its own ground (clamped to [-0.15, 0.1]).
  - no bush leaf cards (alpha-key) within LEAF_GAP[kind] yd up to bush height
  - no opaque mesh (rock ledge, low bough) within ROOF yd straight overhead
The nearest kept spot wins.
"""
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

CRAFT = Path('/workspace/project/Zeppelin-Craft')
sys.path.insert(0, str(CRAFT / 'cli'))
from lib.env import ASSET_LIBRARY_PATH                       # noqa: E402
from lib.node_overlap import (ClientFiles, Detector, TILE, _inside,  # noqa: E402
                              _point_tri_dist)
from lib.adt_placement import AdtFile, world_box_from_adt_extents  # noqa: E402
from commands.sql import run_mysql_query                     # noqa: E402
from commands.terrain import _dbc_query, _tsv                # noqa: E402

import os
MAXR, MAXSLOPE, MAXDZ, GO_GAP = (float(os.environ.get(k, d)) for k, d in
                                 (("MAXR", 12), ("MAXSLOPE", 30), ("MAXDZ", 2), ("GO_GAP", 2.5)))
CLEAR = {'herb': 0.8, 'ore': 1.2}
HEIGHTS = {'herb': (0.1, 0.4, 0.8, 1.2), 'ore': (0.1, 0.6, 1.2)}
ROOF = 4.0  # opaque mesh closer than this straight overhead = rock ledge hiding the node (I-485: 206762)
LEAF_GAP = {'herb': 1.0, 'ore': 0.6}  # bush leaf cards closer than this hide a node (I-485: 213369)
MMAP = CRAFT / 'cli/lib/navmesh_checker/mmap_query'
MMAPS = '/workspace/project/data/mmaps'
CHUNK = TILE / 16


def q(sql, dbc=False):
    return _tsv(_dbc_query(sql) if dbc else run_mysql_query(sql), 'query')


class Ground:
    def __init__(self, files, dirs):
        self.f, self.dirs, self.cache = files, dirs, {}

    def adt(self, m, x, y):
        tx, ty = int(32 - y / TILE), int(32 - x / TILE)
        k = (m, tx, ty)
        if k not in self.cache:
            d = self.dirs[m]
            p = self.f.find(f'WORLD/MAPS/{d}/{d}_{tx}_{ty}.ADT')
            a = AdtFile(p.read_bytes()) if p else None
            self.cache[k] = (a, self._wmos(a), self._water(a))
        return self.cache[k]

    @staticmethod
    def _wmos(a):
        if a is None:
            return []
        modf = a.first('MODF')
        out = []
        for k in range(len(modf) // 64 if modf else 0):
            uid = struct.unpack_from('<I', modf, k * 64 + 4)[0]
            ext = struct.unpack_from('<6f', modf, k * 64 + 40)
            x0, x1, y0, y1 = world_box_from_adt_extents(ext)
            out.append((uid, x0, x1, y0, y1, min(ext[1], ext[4]), max(ext[1], ext[4])))
        return out

    @staticmethod
    def _water(a):
        """[(x_hi, y_hi, max_height, cell rect)] for every MH2O liquid instance."""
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
                b = off + li * 24
                _t, _f, _mn, mx, xo, yo, w, h = struct.unpack_from('<HHffBBBB', mh, b)
                out.append((px, py, mx, xo, yo, w, h))
        return out

    def height(self, m, x, y):
        a = self.adt(m, x, y)[0]
        return a._terrain_triangle(x, y)[0] if a else None

    def wet(self, m, x, y, z):
        step = CHUNK / 8
        for px, py, mx, xo, yo, w, h in self.adt(m, x, y)[2]:
            fx, fy = (px - x) / step, (py - y) / step  # fx = row (world x), fy = col (world y)
            if yo <= fx <= yo + h and xo <= fy <= xo + w and mx > z + 0.05:
                return True
        return False

    def wmos_at(self, m, x, y, z):
        return {u for u, x0, x1, y0, y1, z0, z1 in self.adt(m, x, y)[1]
                if x0 <= x <= x1 and y0 <= y <= y1 and z0 - 1 <= z <= z1}


def roof(det, m, x, y, z):
    """Height above z + 0.5 of the nearest opaque doodad triangle straight overhead (None = open sky)."""
    tx, ty = int(32 - y / TILE), int(32 - x / TILE)
    best = None
    up = np.array([0.0, 0.0, 1.0])
    for ax in (tx - 1, tx, tx + 1):
        for ay in (ty - 1, ty, ty + 1):
            for dd in det.tile(m, ax, ay):
                g = det.models.get(dd['name'])
                if 'R' not in dd or g is None or g.render is None or not len(g.render):
                    continue
                dx, dy = x - dd['pos'][0], y - dd['pos'][1]
                if dx * dx + dy * dy > (dd['reach'] + 1) ** 2:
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
                    hz = float(tt[hit].min())  # d has world length 1 after Rinv only up to scale
                    hz *= float(np.linalg.norm(dd['R'] @ d))
                    best = hz if best is None else min(best, hz)
    return best


def clearance(det, m, x, y, z, kind):
    """(min opaque/collision distance from the node axis, enclosed?, leaf cards within LEAF_GAP)."""
    tx, ty = int(32 - y / TILE), int(32 - x / TILE)
    best, enclosed, leafy = 99.0, False, False
    seen = set()
    for ax in (tx - 1, tx, tx + 1):
        for ay in (ty - 1, ty, ty + 1):
            for dd in det.tile(m, ax, ay):
                if 'R' not in dd or dd['uid'] in seen:
                    continue
                dx, dy = x - dd['pos'][0], y - dd['pos'][1]
                if dx * dx + dy * dy > (dd['reach'] + 3) ** 2:
                    continue
                seen.add(dd['uid'])
                g = det.models[dd['name']]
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


def main(guid_file, out_file):
    guids = [int(s) for s in Path(guid_file).read_text().split()]
    locks = {int(r[0]): ('herb' if r[1] == '2' else 'ore') for r in q(
        "SELECT id, index_1 FROM `lock` WHERE type_1 = 2 AND index_1 IN (2,3)", dbc=True)}
    dirs = {int(r[0]): r[1].upper() for r in q('SELECT ID, Directory FROM map', dbc=True)}
    rows = q("SELECT g.guid, g.id, t.name, t.data0, g.map, g.position_x, g.position_y, g.position_z "
             "FROM gameobject g JOIN gameobject_template t ON t.entry = g.id "
             f"WHERE g.guid IN ({','.join(map(str, guids))})")
    files = ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files')
    det, gr = Detector(files, dirs), Ground(files, dirs)
    # ORIG=<json>: search from these positions (a previous run's 'old', i.e. stock) instead of the live
    # rows, which a previous apply may already have moved; those nodes count at their stock spot.
    orig = {n['guid']: n['old'] for n in json.load(open(os.environ['ORIG']))} if os.environ.get('ORIG') else {}
    rows = [r[:5] + [str(v) for v in orig[int(r[0])]] if int(r[0]) in orig else r for r in rows]

    nodes, batch = [], []
    for guid, gid, name, lock, m, x, y, z in rows:
        guid, m, x, y, z = int(guid), int(m), float(x), float(y), float(z)
        kind = locks[int(lock)]
        g0 = gr.height(m, x, y)
        lift = z - g0 if g0 is not None else 0.0
        others = [(float(a), float(b)) for gg, a, b in q(
            f"SELECT guid, position_x, position_y FROM gameobject WHERE map = {m} AND guid <> {guid} AND "
            f"position_x BETWEEN {x - MAXR - 3} AND {x + MAXR + 3} AND "
            f"position_y BETWEEN {y - MAXR - 3} AND {y + MAXR + 3}") if int(gg) not in orig]
        # other nodes being moved, at their stock spot; pool siblings stacked on this spot move with it
        others += [(o[0], o[1]) for gg, o in orig.items() if gg != guid
                   and abs(o[0] - x) < MAXR + 3 and abs(o[1] - y) < MAXR + 3
                   and (o[0] - x) ** 2 + (o[1] - y) ** 2 > 0.25]
        base_wmo = gr.wmos_at(m, x, y, z)
        n = {'guid': guid, 'entry': int(gid), 'name': name, 'kind': kind, 'map': m,
             'old': [x, y, z], 'ground0': g0, 'lift': lift, 'cands': [], 'reject': {}}
        rr = 1.0
        while rr <= MAXR:
            k = max(12, int(2 * math.pi * rr / 0.75))
            for i in range(k):
                a = 2 * math.pi * i / k
                cx, cy = x + rr * math.cos(a), y + rr * math.sin(a)
                why = None
                gz = gr.height(m, cx, cy)
                if gz is None:
                    why = 'noground'
                elif g0 is not None and abs(gz - g0) > MAXDZ:
                    why = 'dz'
                else:
                    hx = (gr.height(m, cx + 0.5, cy) or gz) - (gr.height(m, cx - 0.5, cy) or gz)
                    hy = (gr.height(m, cx, cy + 0.5) or gz) - (gr.height(m, cx, cy - 0.5) or gz)
                    if math.degrees(math.atan(math.hypot(hx, hy))) > MAXSLOPE:
                        why = 'slope'
                    elif gr.wet(m, cx, cy, gz):
                        why = 'water'
                    elif gr.wmos_at(m, cx, cy, gz) - base_wmo:
                        why = 'wmo'
                    elif any((ox - cx) ** 2 + (oy - cy) ** 2 < GO_GAP ** 2 for ox, oy in others):
                        why = 'gameobject'
                if why:
                    n['reject'][why] = n['reject'].get(why, 0) + 1
                    continue
                nz = gz + max(-0.15, min(0.1, lift))
                best, enc, leafy = clearance(det, m, cx, cy, nz, kind)
                if enc or best < CLEAR[kind]:
                    n['reject']['doodad'] = n['reject'].get('doodad', 0) + 1
                    continue
                if leafy:
                    n['reject']['leaves'] = n['reject'].get('leaves', 0) + 1
                    continue
                rf = roof(det, m, cx, cy, nz)
                if rf is not None and rf < ROOF:
                    n['reject']['roof'] = n['reject'].get('roof', 0) + 1
                    continue
                n['cands'].append([cx, cy, nz, rr, best, leafy])
                batch.append((len(nodes), len(n['cands']) - 1, m, cx, cy, nz))
            rr += 0.5
        nodes.append(n)
        print(f"{guid} {name}: {len(n['cands'])} cand, lift {lift:+.2f}, rejects {n['reject']}", flush=True)

    inp = '\n'.join(f"{m} {cx:.4f} {cy:.4f} {nz:.4f}" for _, _, m, cx, cy, nz in batch) + '\nQUIT\n'
    res = subprocess.run([str(MMAP), MMAPS], input=inp, capture_output=True, text=True, timeout=1800)
    lines = res.stdout.strip().split('\n')
    for (ni, ci, *_), ln in zip(batch, lines):
        p = ln.split()
        c = nodes[ni]['cands'][ci]
        hgap = math.hypot(float(p[7]) - c[0], float(p[8]) - c[1])
        c.append(p[4] == 'ON_MESH' and hgap <= 0.5 and abs(float(p[9]) - c[2]) <= 0.6)
        c.append([round(float(v), 3) for v in p[7:10]])

    for n in nodes:
        ok = [c for c in n['cands'] if c[6]]
        n['n_ok'] = len(ok)
        n['new'] = min(ok, key=lambda c: c[3]) if ok else None
        n.pop('cands')
    Path(out_file).write_text(json.dumps(nodes, indent=1))
    print(f"{sum(1 for n in nodes if n['new'])}/{len(nodes)} placed -> {out_file}")


if __name__ == '__main__':
    main(*sys.argv[1:3])
