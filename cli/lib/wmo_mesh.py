"""Rendered WMO geometry in world space: cave floors, walls and roofs (ACF-170, ACI-557).

The node detector reads ADT doodads only and nodes-add used to judge a cave floor by the server
navmesh, which floats ~0.4-2 yd over the rendered rock. This module builds the triangles the client
draws for every WMO placed on the tiles round a point:

  - group triangles with a material (MOPY material 0xFF = collision only, not drawn);
  - the M2 doodads of the WMO's default set (0) and of the MODF doodad set (opaque skin
    triangles, lib.node_overlap.ModelGeo): rocks, beams, carts and crates in the mine.

Placement is the ADT convention the doodad detector uses: world = pos + FLIP @ rot(rx, ry, rz) @ p.
WMO doodads are placed inside the WMO by MODD (position, quaternion x y z w, scale).

Queries (all world yards):
  floor(x, y, z, up=1.5)     highest drawn surface facing up under z + up (None = no floor)
  ceiling(x, y, z)           distance from z up to the first drawn triangle (None = open)
  walls(x, y, z, n=16, r=6)  horizontal distance to the first steep drawn triangle per bearing
  hits(x, y, z, n, r)        the same with the rock flag of what is hit
  clutter(x, y, z, r, h)     distance to the nearest drawn triangle that is NOT rock (rails, planks, posts)

Rock: a WMO group triangle whose texture is one of `rock` (file stems, e.g. WALL CEILING FLOOR). Timber
and planks are group triangles too, so "from the WMO, not a doodad" does not mean cave (ACI-557).
`materials` = {texture stem: group triangle count}, to choose them from.
"""
import math
import struct

import numpy as np

from lib.node_overlap import FLIP, MAP_HALF, _rot

TILE = 533.33333
BIN = 4.0


def _chunks(buf, start=0):
    out, off = {}, start
    while off + 8 <= len(buf):
        tag = buf[off:off + 4][::-1].decode('latin1')
        size = struct.unpack_from('<I', buf, off + 4)[0]
        out.setdefault(tag, (off + 8, size))
        off += 8 + size
    return out


def _quat(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def placements(files, map_dirs, fallback, m, x, y):
    """[(wmo name, uid, world pos, rot, doodad set)] of every MODF on the 3x3 tiles round x y."""
    from lib.node_overlap import tile_files
    tx, ty = int(32 - y / TILE), int(32 - x / TILE)
    out, seen = [], set()
    for ax in (tx - 1, tx, tx + 1):
        for ay in (ty - 1, ty, ty + 1):
            _, po = tile_files(files, map_dirs, fallback, m, ax, ay)
            if not po:
                continue
            d = po.read_bytes()
            c = _chunks(d)
            if 'MODF' not in c:
                continue
            mo, ms = c.get('MWMO', (0, 0))
            io, isz = c.get('MWID', (0, 0))
            offs = struct.unpack_from(f'<{isz // 4}I', d, io)
            fo, fs = c['MODF']
            for k in range(fs // 64):
                nid, uid = struct.unpack_from('<II', d, fo + k * 64)
                if uid in seen or nid >= len(offs):
                    continue
                seen.add(uid)
                px, py, pz, rx, ry, rz = struct.unpack_from('<6f', d, fo + k * 64 + 8)
                dset = struct.unpack_from('<H', d, fo + k * 64 + 58)[0]
                s = mo + offs[nid]
                name = d[s:d.index(b'\0', s)].decode('latin1').upper().replace('\\', '/')
                out.append((name, uid, (MAP_HALF - pz, MAP_HALF - px, py), (rx, ry, rz), dset))
    return out


class WmoMesh:
    """Drawn triangles of the WMOs round a point, bucketed on a BIN yd xy grid."""

    def __init__(self, det, map_dirs, fallback, m, x, y, only=None, rock=()):
        """det: lib.node_overlap.Detector (files + M2 cache). only: WMO name substrings to keep.
        rock: texture file stems that are cave rock."""
        tris, rocks, self.names, self.materials = [], [], [], {}
        rock = {r.upper() for r in rock}
        for name, uid, pos, rot, dset in placements(det.f, map_dirs, fallback, m, x, y):
            if only and not any(o.upper() in name for o in only):
                continue
            t, tex = self._wmo(det, name, dset)
            if t is None or not len(t):
                continue
            for k, c in zip(*np.unique(tex[tex != ''], return_counts=True)):
                self.materials[str(k)] = self.materials.get(str(k), 0) + int(c)
            rocks.append(np.isin(tex, list(rock)) if rock else np.zeros(len(t), bool))
            R = FLIP @ _rot(*rot)
            tris.append(t @ R.T + np.array(pos))
            self.names.append((name, uid, len(t)))
        self.t = np.concatenate(tris) if tris else np.zeros((0, 3, 3))
        self.rock = np.concatenate(rocks) if rocks else np.zeros(0, bool)
        e1, e2 = self.t[:, 1] - self.t[:, 0], self.t[:, 2] - self.t[:, 0]
        n = np.cross(e1, e2)
        ln = np.linalg.norm(n, axis=1)
        self.nz = np.where(ln > 1e-12, n[:, 2] / np.where(ln > 1e-12, ln, 1), 0)
        self.bins = {}
        self.lo, self.hi = self.t.min(1), self.t.max(1)
        lo, hi = self.lo[:, :2], self.hi[:, :2]
        for i, (a, b) in enumerate(zip(np.floor(lo / BIN).astype(int), np.floor(hi / BIN).astype(int))):
            for bx in range(a[0], b[0] + 1):
                for by in range(a[1], b[1] + 1):
                    self.bins.setdefault((bx, by), []).append(i)

    @staticmethod
    def _wmo(det, name, dset):
        """(triangles in WMO space, texture stem per triangle; '' = doodad)."""
        root_p = det.f.find(name)
        if not root_p:
            return None, None
        root = root_p.read_bytes()
        c = _chunks(root)
        ngroups = struct.unpack_from('<I', root, c['MOHD'][0] + 4)[0]
        stems = np.full(256, '?', dtype='U64')
        if 'MOMT' in c and 'MOTX' in c:
            for k in range(min(c['MOMT'][1] // 64, 255)):
                s = c['MOTX'][0] + struct.unpack_from('<I', root, c['MOMT'][0] + k * 64 + 12)[0]
                tn = root[s:root.index(b'\0', s)].decode('latin1').upper().replace('\\', '/')
                stems[k] = tn.rsplit('/', 1)[-1].rsplit('.', 1)[0]
        out, tex = [], []
        for g in range(ngroups):
            gp = det.f.find(f'{name[:-4]}_{g:03d}.WMO')
            if not gp:
                continue
            b = gp.read_bytes()
            gc = _chunks(b, 12 + 8 + 68)
            if not all(k in gc for k in ('MOPY', 'MOVT', 'MOVI')):
                continue
            mat = np.frombuffer(b, np.uint8, gc['MOPY'][1], gc['MOPY'][0]).reshape(-1, 2)[:, 1]
            v = np.frombuffer(b, '<f4', gc['MOVT'][1] // 4, gc['MOVT'][0]).reshape(-1, 3)
            idx = np.frombuffer(b, '<u2', gc['MOVI'][1] // 2, gc['MOVI'][0]).reshape(-1, 3)
            mat = mat[:len(idx)]
            idx = idx[:len(mat)][mat != 0xFF]
            out.append(v[idx].astype(np.float64))
            tex.append(stems[mat[mat != 0xFF]])
        # doodads of set 0 + the placement's set
        if 'MODS' in c and 'MODD' in c and 'MODN' in c:
            so, ss = c['MODS']
            sets = [struct.unpack_from('<20sII', root, so + k * 32)[1:] for k in range(ss // 32)]
            want = set()
            for k in {0, dset}:
                if k < len(sets):
                    want.update(range(sets[k][0], sets[k][0] + sets[k][1]))
            no, _ = c['MODN']
            do, ds = c['MODD']
            for k in sorted(want):
                if k >= ds // 40:
                    continue
                ofs, px, py, pz, qx, qy, qz, qw, sc = struct.unpack_from('<I8f', root, do + k * 40)
                s = no + (ofs & 0xFFFFFF)
                mn = root[s:root.index(b'\0', s)].decode('latin1').upper().replace('\\', '/')
                mn = mn[:-4] + '.M2' if mn.endswith(('.MDX', '.MDL')) else mn
                geo = det.model(mn)
                if geo is None or geo.render is None or not len(geo.render):
                    continue
                out.append(geo.render * sc @ _quat(qx, qy, qz, qw).T + np.array([px, py, pz]))
                tex.append(np.full(len(geo.render), '', dtype='U64'))
        return (np.concatenate(out), np.concatenate(tex)) if out else (None, None)

    def _near(self, x, y, r=0.0):
        ids = set()
        for bx in range(int(math.floor((x - r) / BIN)), int(math.floor((x + r) / BIN)) + 1):
            for by in range(int(math.floor((y - r) / BIN)), int(math.floor((y + r) / BIN)) + 1):
                ids.update(self.bins.get((bx, by), ()))
        return np.fromiter(ids, int, len(ids))

    @staticmethod
    def _ray(t, o, d):
        """Hit distances of ray o + s d (s > 0) on triangles t; inf where missed."""
        e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        h = np.cross(d, e2)
        a = (e1 * h).sum(1)
        ok = np.abs(a) > 1e-12
        f = np.where(ok, 1 / np.where(ok, a, 1), 0)
        s = o - t[:, 0]
        u = f * (s * h).sum(1)
        q = np.cross(s, e1)
        v = f * (q @ d)
        tt = f * (q * e2).sum(1)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-6)
        return np.where(hit, tt, np.inf)

    def floor(self, x, y, z, up=1.5):
        """Highest up-facing (nz >= 0.5) drawn surface under z + up, or None."""
        return self.floor_rock(x, y, z, up)[0]

    def floor_rock(self, x, y, z, up=1.5):
        """(floor z or None, is it rock)."""
        ids = self._near(x, y)
        if not len(ids):
            return None, False
        ids = ids[self.nz[ids] >= 0.5]
        if not len(ids):
            return None, False
        d = self._ray(self.t[ids], np.array([x, y, z + up]), np.array([0.0, 0.0, -1.0]))
        j = int(d.argmin())
        k = float(d[j])
        return (z + up - k, bool(self.rock[ids[j]])) if math.isfinite(k) else (None, False)

    def ceiling(self, x, y, z):
        """Distance from z up to the first drawn triangle, or None (open sky)."""
        ids = self._near(x, y)
        if not len(ids):
            return None
        k = float(self._ray(self.t[ids], np.array([x, y, z]), np.array([0.0, 0.0, 1.0])).min())
        return k if math.isfinite(k) else None

    def walls(self, x, y, z, n=16, r=6.0):
        """[(bearing rad, distance)] to the first steep (|nz| < 0.7) drawn triangle per bearing within r."""
        return [(a, k) for a, k, _rock in self.hits(x, y, z, n, r)]

    def hits(self, x, y, z, n=16, r=6.0):
        """[(bearing rad, distance, is rock)] of the first steep drawn triangle per bearing within r."""
        ids = self._near(x, y, r)
        ids = ids[np.abs(self.nz[ids]) < 0.7] if len(ids) else ids
        o = np.array([x, y, z])
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k, rock = math.inf, False
            if len(ids):
                d = self._ray(self.t[ids], o, np.array([math.cos(a), math.sin(a), 0.0]))
                j = int(d.argmin())
                if d[j] <= r:
                    k, rock = float(d[j]), bool(self.rock[ids[j]])
            out.append((a, k, rock))
        return out

    def clutter(self, x, y, z, r=2.5, h=4.0):
        """Distance (triangle bounding box, xy) to the nearest drawn NON-rock triangle between z - 1 and
        z + h, inf beyond r. Flat ones count: rails, planks, coal."""
        ids = self._near(x, y, r)
        if len(ids):
            ids = ids[~self.rock[ids] & (self.lo[ids, 2] < z + h) & (self.hi[ids, 2] > z - 1.0)]
        if not len(ids):
            return math.inf
        p = np.array([x, y])
        g = np.maximum(np.maximum(self.lo[ids, :2] - p, p - self.hi[ids, :2]), 0)
        k = float(np.hypot(g[:, 0], g[:, 1]).min())
        return k if k <= r else math.inf
