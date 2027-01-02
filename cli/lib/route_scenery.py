"""What does a straight-leg route run through, as the PLAYER sees it? (ACI-540)

The navmesh and the vmaps only know collision. A route can pass both and still go through a cart, a
bush or a flower bed the client draws. This module collects every drawn triangle near a route, in
world space, from the files the client loads:

  ADT doodads (MDDF)      opaque + alpha-key triangles of the M2's first skin
  ADT buildings (MODF)    render triangles of every WMO group (collision-only faces left out)
  WMO doodads (MODD)      set 0 + the placement's own set, same M2 triangles

and samples them every `step` yd into points labelled with their object."""
import math
import re
import struct
from typing import Dict, List, Tuple

import numpy as np

from .adt_refs import detector
from .node_overlap import FLIP, MAP_HALF, TILE, Detector, _rot


def _chunks(b: bytes, off: int = 0) -> Dict[str, bytes]:
    out: Dict[str, bytes] = {}
    while off + 8 <= len(b):
        n = struct.unpack_from('<I', b, off + 4)[0]
        out.setdefault(b[off:off + 4][::-1].decode('latin1'), b[off + 8:off + 8 + n])
        off += 8 + n
    return out


def _cstr(b: bytes, o: int) -> str:
    return b[o:b.index(b'\0', o)].decode('latin1').upper().replace('\\', '/')


def _quat(x, y, z, w) -> np.ndarray:
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _model_tris(det: Detector, name: str):
    g = det.model(re.sub(r'\.MD[XL]$', '.M2', name))
    parts = [t for t in (g.render, g.foliage) if t is not None] if g else []
    return np.concatenate(parts) if parts else None


def sample(tris: np.ndarray, step: float) -> np.ndarray:
    """Points on the triangles, at most `step` apart."""
    todo, out = tris, []
    while len(todo):
        e = np.stack([todo[:, 1] - todo[:, 0], todo[:, 2] - todo[:, 1], todo[:, 0] - todo[:, 2]], 1)
        ln = np.linalg.norm(e, axis=2)
        small = ln.max(1) <= step
        out.append(todo[small].mean(1))
        out.append(todo[small].reshape(-1, 3))
        big, k = todo[~small], ln[~small].argmax(1)
        if not len(big):
            break
        i = np.arange(len(big))
        a, b, c = big[i, k], big[i, (k + 1) % 3], big[i, (k + 2) % 3]
        m = (a + b) / 2
        todo = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    return np.concatenate(out) if out else np.zeros((0, 3))


class Scenery:
    """All drawn triangles of map `m` inside a world box (x0, y0, x1, y1)."""

    def __init__(self, m: int, map_dir: str, box: Tuple[float, float, float, float],
                 zlo: float, zhi: float, step: float = 0.25):
        self.det = detector()
        self.box, self.zlo, self.zhi, self.step = box, zlo, zhi, step
        self.names: List[str] = []
        self.pos: List[Tuple[float, float, float]] = []
        self._pts, self._ids, seen = [], [], set()
        x0, y0, x1, y1 = box
        R = 60.0        # an object of a neighbour tile can reach in
        for tx in range(int(32 - (y1 + R) / TILE), int(32 - (y0 - R) / TILE) + 1):
            for ty in range(int(32 - (x1 + R) / TILE), int(32 - (x0 - R) / TILE) + 1):
                p = self.det.f.find(f'WORLD/MAPS/{map_dir}/{map_dir}_{tx}_{ty}.ADT')
                if not p:
                    continue
                c = _chunks(p.read_bytes())
                for kind, names, ids, rec, fn in (('MDDF', 'MMDX', 'MMID', 36, self._doodad),
                                                  ('MODF', 'MWMO', 'MWID', 64, self._wmo)):
                    off = struct.unpack('<%dI' % (len(c.get(ids, b'')) // 4), c.get(ids, b''))
                    b = c.get(kind, b'')
                    for k in range(len(b) // rec):
                        nid, uid, px, py, pz, rx, ry, rz = struct.unpack_from('<2I6f', b, k * rec)
                        if (kind, uid) in seen:
                            continue
                        seen.add((kind, uid))
                        fn(_cstr(c[names], off[nid]), uid, np.array([MAP_HALF - pz, MAP_HALF - px, py]),
                           (rx, ry, rz), b[k * rec + 32:(k + 1) * rec])
        self.points = np.concatenate(self._pts) if self._pts else np.zeros((0, 3))
        self.ids = np.concatenate(self._ids) if self._ids else np.zeros(0, int)

    def _add(self, label: str, pos, tris: np.ndarray):
        x0, y0, x1, y1 = self.box
        lo, hi = tris.min(1), tris.max(1)
        t = tris[(hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 1] > y0) & (lo[:, 1] < y1)
                 & (hi[:, 2] > self.zlo) & (lo[:, 2] < self.zhi)]
        if not len(t):
            return
        p = sample(t, self.step)
        p = p[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1) & (p[:, 2] > self.zlo) & (p[:, 2] < self.zhi)]
        # one point per grid cell: a tree has tens of thousands of small triangles
        p = p[np.unique(np.floor(p / (self.step * 0.8)).astype(np.int64) @ np.array([1, 1 << 20, 1 << 40]), return_index=True)[1]]
        self._pts.append(p)
        self._ids.append(np.full(len(p), len(self.names)))
        self.names.append(label)
        self.pos.append(tuple(round(float(v), 1) for v in pos))

    def _near(self, pos, reach: float) -> bool:
        x0, y0, x1, y1 = self.box
        return x0 - reach < pos[0] < x1 + reach and y0 - reach < pos[1] < y1 + reach

    def _doodad(self, name, uid, pos, rot, tail):
        sc = struct.unpack_from('<H', tail)[0] / 1024.0
        g = self.det.model(re.sub(r'\.MD[XL]$', '.M2', name))
        if g is None or not self._near(pos, g.radius * sc):
            return
        t = _model_tris(self.det, name)
        if t is not None:
            self._add(f"{name.rsplit('/', 1)[-1]} (ADT {uid})", pos, t @ (FLIP @ _rot(*rot) * sc).T + pos)

    def _wmo(self, name, uid, pos, rot, tail):
        dset = struct.unpack_from('<H', tail, 26)[0]
        root = self.det.f.find(name)
        if root is None:
            return
        c = _chunks(root.read_bytes())
        M, short = FLIP @ _rot(*rot), name.rsplit('/', 1)[-1]
        bb = struct.unpack_from('<6f', c['MOHD'], 36)
        if not self._near(pos, max(math.hypot(bb[i], bb[j]) for i in (0, 3) for j in (1, 4))):
            return
        for g in range(struct.unpack_from('<I', c['MOHD'], 4)[0]):
            f = self.det.f.find(f'{name[:-4]}_{g:03d}.WMO')
            if f is None:
                continue
            gc = _chunks(f.read_bytes(), 88)      # MVER 12 + MOGP header 8 + 68; some files carry a wrong MOGP size
            if not gc.get('MOVI'):
                continue
            v = np.frombuffer(gc['MOVT'], '<f4').reshape(-1, 3).astype(float)
            tri = np.frombuffer(gc['MOVI'], '<u2').reshape(-1, 3)
            mat = np.frombuffer(gc['MOPY'], 'u1').reshape(-1, 2)[:len(tri), 1]
            tri = tri[mat != 0xFF]
            if len(tri):
                self._add(f'{short} group {g}', pos, v[tri] @ M.T + pos)
        sets = [struct.unpack_from('<2I', c.get('MODS', b''), i * 32 + 20) for i in range(len(c.get('MODS', b'')) // 32)]
        use = {k for s in {0, dset} if s < len(sets) for k in range(sets[s][0], sum(sets[s]))}
        for k in sorted(use):
            o, x, y, z, qx, qy, qz, qw, sc = struct.unpack_from('<I8f', c['MODD'], k * 40)
            n = _cstr(c['MODN'], o & 0xFFFFFF)
            p = M @ np.array([x, y, z]) + pos
            gm = self.det.model(re.sub(r'\.MD[XL]$', '.M2', n))
            if gm is None or not self._near(p, gm.radius * sc):
                continue
            t = _model_tris(self.det, n)
            if t is not None:
                self._add(f"{n.rsplit('/', 1)[-1]} ({short} doodad {k})", p, t @ (M @ _quat(qx, qy, qz, qw) * sc).T + p)

    def clips(self, route: List[Tuple[float, float, float]], half: float, lo: float, hi: float) -> List[dict]:
        """Objects with drawn points within `half` yd of the route, `lo`..`hi` yd over its line."""
        found: Dict[Tuple[int, int], dict] = {}
        for i, (a, b) in enumerate(zip(route, route[1:])):
            a, b = np.array(a, float), np.array(b, float)
            d = b[:2] - a[:2]
            L2 = float(d @ d) or 1e-9
            box = (self.points[:, 0] > min(a[0], b[0]) - half) & (self.points[:, 0] < max(a[0], b[0]) + half) \
                & (self.points[:, 1] > min(a[1], b[1]) - half) & (self.points[:, 1] < max(a[1], b[1]) + half)
            p, ids = self.points[box], self.ids[box]
            t = np.clip((p[:, :2] - a[:2]) @ d / L2, 0, 1)
            dist = np.linalg.norm(p[:, :2] - (a[:2] + t[:, None] * d), axis=1)
            h = p[:, 2] - (a[2] + t * (b[2] - a[2]))
            ok = (dist < half) & (h > lo) & (h < hi)
            for k in np.unique(ids[ok]):
                s = ok & (ids == k)
                j = np.flatnonzero(s)[dist[s].argmin()]
                found[(i, int(k))] = {'leg': i + 1, 'object': self.names[k], 'pos': self.pos[k],
                                      'dist': round(float(dist[j]), 2),
                                      'at': tuple(round(float(v), 1) for v in p[j]),
                                      'low': round(float(h[s].min()), 2), 'top': round(float(h[s].max()), 2)}
        return list(found.values())
