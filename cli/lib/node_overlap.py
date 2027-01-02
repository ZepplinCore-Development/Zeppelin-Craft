"""Gathering nodes (herbs / ore) placed inside ADT doodad M2s.

For every herb or mining-node spawn, the M2 doodads placed (MDDF) on the live ADT tile and its
neighbours are moved into model space and tested against the node:

  render     the M2's first skin view (what the player sees). INSIDE = the node centre is enclosed by
             the mesh (horizontal ray parity); CLIP = render triangles pass within the node radius.
  collision  the M2 bounding mesh (vmaps). COLL = only collision passes within the node radius.
             Tree collision meshes are open shells, so they are never used for an inside test.

Verified against the real client (I-485): Briarthorn 213471 inside BarrensTree02's root ring.

Files resolve in client load order: enabled zpaks' parsed-assets (highest patch letter, then
zpak priority, first) and then the STOCK client MPQs (patch-3 .. common).

MDDF -> world (same maths as the vmap extractor):
    v_internal = Rz(rot.y) * Ry(rot.x) * Rx(rot.z) * (scale * v_model)
    world      = (17066.666 - adt.z, 17066.666 - adt.x, adt.y) + (-vx, -vy, vz)
"""
import json
import math
import re
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

CRAFT = Path(__file__).resolve().parents[2]
ZPAKS = CRAFT / 'zpaks'
TILE = 533.33333
MAP_HALF = 17066.666015625
STOCK_MPQS = ('patch-3', 'patch-2', 'patch', 'lichking', 'expansion', 'common-2', 'common')

# node footprint: (centre height above spawn z, radius)
# node footprint: (centre height above spawn z, CLIP radius). Calibrated in F-219 (I-485): an ore vein
# 0.58 yd from a rock looks fine, 0.04 yd is half-buried.
NODE_SHAPE = {'herb': (0.4, 0.25), 'ore': (0.6, 0.35)}


# --------------------------------------------------------------------------
# client file resolution
# --------------------------------------------------------------------------
class ClientFiles:
    def __init__(self, stock_root: Path):
        roots = []
        for z in ZPAKS.iterdir():
            pa = z / 'mpq' / 'parsed-assets'
            try:
                j = json.loads((z / 'zpak.json').read_text())
            except (OSError, ValueError):
                continue
            cp = j.get('client_patch')
            letter = cp if isinstance(cp, str) else (cp or {}).get('patch')
            if not j.get('enabled', True) or not letter or not pa.is_dir():
                continue
            roots.append((letter.upper(), int(j.get('priority') or 0), pa))
        # PATCH-Z beats PATCH-O; same letter: higher priority wins
        roots.sort(key=lambda r: (len(r[0]), r[0], r[1]), reverse=True)
        self.roots = [r[2] for r in roots] + [stock_root / m for m in STOCK_MPQS if (stock_root / m).is_dir()]
        self.root_names = [str(r) for r in self.roots]
        self._dirs: Dict[Tuple[int, str], Dict[str, Path]] = {}

    def _listing(self, i: int, rel_dir: str) -> Dict[str, Path]:
        """Case-insensitive directory listing of roots[i]/rel_dir (cached)."""
        key = (i, rel_dir)
        if key in self._dirs:
            return self._dirs[key]
        # an extracted archive can hold both World/ and world/: search every folder that matches, not the first one
        dirs = [self.roots[i]]
        for part in [p for p in rel_dir.split('/') if p]:
            nxt = []
            for cur in dirs:
                try:
                    nxt += [c for c in cur.iterdir() if c.name.upper() == part and c.is_dir()]
                except OSError:
                    pass
            dirs = nxt
        out: Dict[str, Path] = {}
        for cur in dirs:
            try:
                for c in cur.iterdir():
                    if c.is_file():
                        out.setdefault(c.name.upper(), c)
            except OSError:
                pass
        self._dirs[key] = out
        return out

    def find(self, rel: str) -> Optional[Path]:
        rel = rel.upper().replace('\\', '/')
        d, _, name = rel.rpartition('/')
        for i in range(len(self.roots)):
            p = self._listing(i, d).get(name)
            if p is not None:
                return p
        return None


# --------------------------------------------------------------------------
# geometry
# --------------------------------------------------------------------------
class ModelGeo:
    """Collision + render triangles of one M2 (model space), as (n,3,3) float arrays."""

    def __init__(self, data: bytes, skin: Optional[bytes]):
        self.coll = None
        self.render = None      # opaque (blend 0) render triangles: trunks, rocks
        self.foliage = None     # alpha-key (blend 1) render triangles: leaf cards
        self.radius = 0.0
        if data[:4] != b'MD20':
            return
        bb = struct.unpack_from('<6f', data, 0xA0)
        self.radius = max(math.hypot(bb[0], bb[1]), math.hypot(bb[3], bb[4]), struct.unpack_from('<f', data, 0xB8)[0])
        n_ci, o_ci, n_cv, o_cv = struct.unpack_from('<IIII', data, 0xD8)
        if n_ci >= 3 and n_cv:
            v = np.frombuffer(data, '<f4', n_cv * 3, o_cv).reshape(-1, 3)
            idx = np.frombuffer(data, '<u2', n_ci - n_ci % 3, o_ci).reshape(-1, 3)
            if idx.max() < len(v):
                self.coll = v[idx].astype(np.float64)
        if skin and skin[:4] == b'SKIN':
            n_v, o_v, n_i, o_i = struct.unpack_from('<IIII', skin, 4)
            n_mv, o_mv = struct.unpack_from('<II', data, 0x3C)
            mv = np.frombuffer(data, np.dtype([('p', '<f4', 3), ('r', 'V36')]), n_mv, o_mv)['p']
            lut = np.frombuffer(skin, '<u2', n_v, o_v)
            tri = np.frombuffer(skin, '<u2', n_i, o_i)
            if len(tri) and tri.max() < len(lut) and lut.max() < len(mv):
                for attr, modes in (('render', (0,)), ('foliage', (1,))):
                    keep = self._index_mask(data, skin, n_i, modes)
                    t = tri[keep][: (int(keep.sum()) // 3) * 3]
                    if len(t):
                        setattr(self, attr, mv[lut[t]].reshape(-1, 3, 3).astype(np.float64))

    @staticmethod
    def _index_mask(data: bytes, skin: bytes, n_i: int, modes) -> np.ndarray:
        """Skin index mask of the submeshes drawn with a material whose blend mode is in `modes`.
        0 = opaque, 1 = alpha key (leaf cards); 2+ = blended / additive (fog, lightning, waterfalls)."""
        n_mat, o_mat = struct.unpack_from('<II', data, 0x70)
        blend = [struct.unpack_from('<HH', data, o_mat + 4 * k)[1] for k in range(n_mat)]
        n_sub, o_sub, n_bat, o_bat = struct.unpack_from('<IIII', skin, 0x1C)
        solid = set()
        for k in range(n_bat):
            sub, mat = struct.unpack_from('<H', skin, o_bat + 24 * k + 4)[0], \
                struct.unpack_from('<H', skin, o_bat + 24 * k + 10)[0]      # materialIndex (12 = layer)
            if mat < len(blend) and blend[mat] in modes:
                solid.add(sub)
        keep = np.zeros(n_i, bool)
        for s in solid:
            if s >= n_sub:
                continue
            level, _, _, i_start, i_count = struct.unpack_from('<HHHHH', skin, o_sub + 48 * s + 2)
            start = i_start + (level << 16)
            keep[start:start + i_count] = True
        return keep


def _point_tri_dist(p: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Distance from point p (3,) to each triangle t (n,3,3) (Ericson, vectorised)."""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    d1 = (ab * ap).sum(1); d2 = (ac * ap).sum(1)
    bp = p - b; d3 = (ab * bp).sum(1); d4 = (ac * bp).sum(1)
    cp = p - c; d5 = (ab * cp).sum(1); d6 = (ac * cp).sum(1)
    vc = d1 * d4 - d3 * d2; vb = d5 * d2 - d1 * d6; va = d3 * d6 - d5 * d4
    q = np.empty_like(a)
    with np.errstate(divide='ignore', invalid='ignore'):
        den = va + vb + vc
        v = np.where(den != 0, vb / den, 0); w = np.where(den != 0, vc / den, 0)
        q[:] = a + ab * v[:, None] + ac * w[:, None]
        # edge / vertex regions
        m = (d1 <= 0) & (d2 <= 0); q[m] = a[m]
        m = (d3 >= 0) & (d4 <= d3); q[m] = b[m]
        m = (d6 >= 0) & (d5 <= d6); q[m] = c[m]
        m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
        s = d1 / (d1 - d3); q[m] = (a + ab * s[:, None])[m]
        m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
        s = d2 / (d2 - d6); q[m] = (a + ac * s[:, None])[m]
        m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0)
        s = (d4 - d3) / ((d4 - d3) + (d5 - d6)); q[m] = (b + (c - b) * s[:, None])[m]
    return np.sqrt(((p - q) ** 2).sum(1))


def _inside(p: np.ndarray, t: np.ndarray) -> bool:
    """Horizontal ray parity: inside when at least 3 of 4 horizontal rays cross the mesh an odd
    number of times. Horizontal rays tolerate trunks/rocks that are open at top and bottom;
    leaf cards and shells rarely give odd counts in 3 directions."""
    band = t[(t[:, :, 2].min(1) <= p[2]) & (t[:, :, 2].max(1) >= p[2])]
    if len(band) == 0:
        return False
    e1 = band[:, 1] - band[:, 0]; e2 = band[:, 2] - band[:, 0]
    votes = 0
    for d in (np.array([1.0, 0.013, 0.0]), np.array([-0.011, 1.0, 0.0]),
              np.array([-1.0, -0.017, 0.0]), np.array([0.019, -1.0, 0.0])):
        h = np.cross(d, e2); det = (e1 * h).sum(1)
        with np.errstate(divide='ignore', invalid='ignore'):
            f = 1.0 / det; s = p - band[:, 0]
            u = f * (s * h).sum(1); qv = np.cross(s, e1)
            v = f * (qv * d).sum(1); tt = f * (qv * e2).sum(1)
        hit = (np.abs(det) > 1e-9) & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1e-6)
        votes += int(hit.sum()) % 2
    return votes >= 3


def _rot(rx: float, ry: float, rz: float) -> np.ndarray:
    def rot(axis, deg):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        if axis == 'x': return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        if axis == 'y': return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return rot('z', ry) @ rot('y', rx) @ rot('x', rz)


FLIP = np.diag([-1.0, -1.0, 1.0])


# --------------------------------------------------------------------------
# ADT doodads
# --------------------------------------------------------------------------
def read_mddf(data: bytes) -> List[dict]:
    chunks = {}
    off = 0
    while off + 8 <= len(data):
        magic = data[off:off + 4][::-1].decode('latin1')
        size = struct.unpack_from('<I', data, off + 4)[0]
        chunks.setdefault(magic, data[off + 8:off + 8 + size])
        off += 8 + size
    mmdx, mmid, mddf = chunks.get('MMDX', b''), chunks.get('MMID', b''), chunks.get('MDDF', b'')
    offs = struct.unpack('<%dI' % (len(mmid) // 4), mmid)
    out = []
    for k in range(len(mddf) // 36):
        mid, uid, px, py, pz, rx, ry, rz, sc, fl = struct.unpack_from('<2I6f2H', mddf, k * 36)
        if mid >= len(offs):
            continue
        o = offs[mid]
        name = mmdx[o:mmdx.index(b'\0', o)].decode('latin1')
        out.append({'name': re.sub(r'\.MD[XL]$', '.M2', name.upper().replace('\\', '/')),
                    'uid': uid, 'pos': (MAP_HALF - pz, MAP_HALF - px, py),
                    'rot': (rx, ry, rz), 'scale': sc / 1024.0})
    return out


def tile_files(files: ClientFiles, map_dirs: Dict[int, str], fallback: Dict[int, int],
               m: int, tx: int, ty: int) -> Tuple[Optional[Path], Optional[Path]]:
    """(root ADT, object ADT) the client draws for tile (tx, ty) of map m.

    A terrain-swap map (fallback = {swap map id: base map id}, lib.node_phase) only ships the tiles
    it changes; the client keeps the base map's tile everywhere else. Swap tiles are Cata SPLIT
    files: heights / holes / water in the root, MDDF / MODF in `<tile>_obj0.adt`. A stock tile has
    everything in the root, so the object file is the root itself."""
    for mm in (m, fallback.get(m)):
        d = map_dirs.get(mm) if mm is not None else None
        p = files.find(f'WORLD/MAPS/{d}/{d}_{tx}_{ty}.ADT') if d else None
        if p:
            return p, files.find(f'WORLD/MAPS/{d}/{d}_{tx}_{ty}_OBJ0.ADT') or p
    return None, None


class Detector:
    def __init__(self, files: ClientFiles, map_dirs: Dict[int, str], fallback: Optional[Dict[int, int]] = None):
        self.f = files
        self.map_dirs = map_dirs
        self.fallback = fallback or {}      # swap map id -> base map id (tiles the swap does not ship)
        self.tiles: Dict[Tuple[int, int, int], List[dict]] = {}
        self.tile_src: Dict[Tuple[int, int, int], str] = {}
        self.models: Dict[str, Optional[ModelGeo]] = {}

    def tile(self, m: int, tx: int, ty: int) -> List[dict]:
        key = (m, tx, ty)
        if key not in self.tiles:
            _, p = tile_files(self.f, self.map_dirs, self.fallback, m, tx, ty)
            self.tiles[key] = read_mddf(p.read_bytes()) if p else []
            self.tile_src[key] = str(p) if p else ''
            for dd in self.tiles[key]:
                g = self.model(dd['name'])
                dd['reach'] = (g.radius if g else 0) * dd['scale']
                if g is not None:
                    dd['R'] = FLIP @ _rot(*dd['rot']) * dd['scale']
                    dd['Rinv'] = np.linalg.inv(dd['R'])
        return self.tiles[key]

    def model(self, name: str) -> Optional[ModelGeo]:
        if name not in self.models:
            p = self.f.find(name)
            g = None
            if p:
                sk = self.f.find(name[:-3] + '00.SKIN')
                try:
                    g = ModelGeo(p.read_bytes(), sk.read_bytes() if sk else None)
                except (struct.error, ValueError, IndexError):
                    g = None
            self.models[name] = g
        return self.models[name]

    def check(self, m: int, x: float, y: float, z: float, kind: str) -> List[dict]:
        """Doodads clipping a node. Classes, worst first:
        INSIDE  node centre enclosed by the render mesh (horizontal ray parity): in a trunk, rock or a
                root ring; dist = clearance to the nearest wall
        CLIP    render triangles within the node radius of the centre
        FOLIAGE alpha-key leaf cards within the node radius (herb tucked into a bush)
        COLL    only the collision mesh within the node radius (invisible wall at the node)"""
        h, r = NODE_SHAPE[kind]
        tx, ty = int(32 - y / TILE), int(32 - x / TILE)
        hits, seen = [], set()
        for ax in (tx - 1, tx, tx + 1):
            for ay in (ty - 1, ty, ty + 1):
                for dd in self.tile(m, ax, ay):
                    if 'R' not in dd or dd['uid'] in seen:
                        continue
                    dx, dy = x - dd['pos'][0], y - dd['pos'][1]
                    if dx * dx + dy * dy > (dd['reach'] + r + 1) ** 2:
                        continue
                    seen.add(dd['uid'])
                    g = self.models[dd['name']]
                    p = dd['Rinv'] @ np.array([dx, dy, z + h - dd['pos'][2]])
                    res = None
                    if g.render is not None:
                        dist = float(_point_tri_dist(p, g.render).min()) * dd['scale']
                        if _inside(p, g.render):
                            res = ('INSIDE', dist)
                        elif dist < r:
                            res = ('CLIP', dist)
                    if res is None and g.foliage is not None:
                        dist = float(_point_tri_dist(p, g.foliage).min()) * dd['scale']
                        if dist < r:
                            res = ('FOLIAGE', dist)
                    if res is None and g.coll is not None:
                        dist = float(_point_tri_dist(p, g.coll).min()) * dd['scale']
                        if dist < r:
                            res = ('COLL', dist)
                    if res:
                        hits.append({'class': res[0], 'dist': round(res[1], 2), 'model': dd['name'],
                                     'uid': dd['uid'], 'dpos': tuple(round(v, 2) for v in dd['pos']),
                                     'tile': self.tile_src[(m, ax, ay)]})
        order = {'INSIDE': 0, 'CLIP': 1, 'FOLIAGE': 2, 'COLL': 3}
        return sorted(hits, key=lambda hh: (order[hh['class']], hh['dist']))
