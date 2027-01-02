"""Deterministic WMO / doodad placement into WotLK ADT tiles (F-011B).

ADT binaries are gitignored, so a Noggit edit leaves nothing reviewable in the
repo. This module applies placements from a tracked JSON recipe instead, the
same way `model_transforms.json` handles M2 edits (F-203): the recipe carries
the base and result sha256 so a build can prove it replayed onto the file it
was authored against.

Coordinate spaces
-----------------
MODF/MDDF positions are in the ADT placement space; MCNK header positions are
plain world coordinates. The two are related by::

    world_x = 17066.666 - adt_z
    world_y = 17066.666 - adt_x
    world_z = adt_y

Note the sign flip: converting a bounding box swaps min and max on X and Y.
"""

import hashlib
import json
import math
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

MAP_HALF = 17066.666015625
CHUNK_SIZE = 533.33333 / 16.0

# MHDR is 16 uint32 offsets; these are the ones that point at a chunk.
MHDR_FIELDS = ['flags', 'mcin', 'mtex', 'mmdx', 'mmid', 'mwmo', 'mwid',
               'mddf', 'modf', 'mfbo', 'mh2o', 'mtxf', 'u1', 'u2', 'u3', 'u4']
MHDR_CHUNK_FOR_FIELD = {
    'mcin': 'MCIN', 'mtex': 'MTEX', 'mmdx': 'MMDX', 'mmid': 'MMID',
    'mwmo': 'MWMO', 'mwid': 'MWID', 'mddf': 'MDDF', 'modf': 'MODF',
    'mfbo': 'MFBO', 'mh2o': 'MH2O', 'mtxf': 'MTXF',
}


def world_from_adt(pos: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (MAP_HALF - pos[2], MAP_HALF - pos[0], pos[1])


def adt_from_world(pos: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (MAP_HALF - pos[1], pos[2], MAP_HALF - pos[0])


def world_box_from_adt_extents(ext) -> Tuple[float, float, float, float]:
    """(min_x, min_y, max_x, max_y) in world space from a MODF extents sextet."""
    lo = world_from_adt((ext[0], ext[1], ext[2]))
    hi = world_from_adt((ext[3], ext[4], ext[5]))
    return (min(lo[0], hi[0]), min(lo[1], hi[1]),
            max(lo[0], hi[0]), max(lo[1], hi[1]))


class AdtFile:
    """An ADT parsed into ordered top-level chunks, mutable and re-serialisable."""

    def __init__(self, data: bytes):
        self.chunks: List[List] = []          # [magic, payload bytearray]
        off = 0
        while off + 8 <= len(data):
            magic = data[off:off + 4][::-1].decode('latin1')
            size = struct.unpack_from('<I', data, off + 4)[0]
            if off + 8 + size > len(data):
                raise ValueError(f"{magic} at {off} runs past end of file")
            self.chunks.append([magic, bytearray(data[off + 8:off + 8 + size])])
            off += 8 + size
        if off != len(data):
            raise ValueError("trailing bytes after last chunk")

    # -- chunk access ------------------------------------------------------
    def first(self, magic: str) -> Optional[bytearray]:
        for m, payload in self.chunks:
            if m == magic:
                return payload
        return None

    def index_of(self, magic: str) -> Optional[int]:
        for i, (m, _) in enumerate(self.chunks):
            if m == magic:
                return i
        return None

    def mcnks(self) -> List[bytearray]:
        return [p for m, p in self.chunks if m == 'MCNK']

    # -- name tables -------------------------------------------------------
    def _names(self, magic: str) -> List[str]:
        payload = self.first(magic)
        if payload is None:
            return []
        return [s.decode('latin1') for s in bytes(payload).split(b'\0') if s]

    def _add_name(self, str_magic: str, id_magic: str, name: str) -> int:
        """Return the index into the *ID* table for `name`, appending if absent.

        Existing names are resolved through the ID table rather than by
        splitting the string block: a padded string block would otherwise make
        the split-index disagree with the real nameId.
        """
        strs = self.first(str_magic)
        ids = self.first(id_magic)
        if strs is None or ids is None:
            raise ValueError(f"{str_magic}/{id_magic} missing from tile")
        upper = name.upper()
        for i in range(len(ids) // 4):
            at = struct.unpack_from('<I', ids, i * 4)[0]
            end = bytes(strs).find(b'\0', at)
            existing = bytes(strs[at:end if end >= 0 else len(strs)]).decode('latin1')
            if existing.upper() == upper:
                return i
        offset = len(strs)
        strs.extend(name.encode('latin1') + b'\0')
        ids.extend(struct.pack('<I', offset))
        return len(ids) // 4 - 1

    # -- placements --------------------------------------------------------
    def add_wmo(self, model: str, adt_pos, rot, extents, *, uid: int,
                flags: int = 0, doodad_set: int = 0, name_set: int = 0,
                scale: int = 1024) -> int:
        name_id = self._add_name('MWMO', 'MWID', model)
        modf = self.first('MODF')
        if modf is None:
            raise ValueError('MODF missing from tile')
        index = len(modf) // 64
        modf.extend(struct.pack('<II3f3f6f4H', name_id, uid,
                                *adt_pos, *rot, *extents,
                                flags, doodad_set, name_set, scale))
        return index

    def add_doodad(self, model: str, adt_pos, rot, *, uid: int,
                   scale: int = 1024, flags: int = 0) -> int:
        name_id = self._add_name('MMDX', 'MMID', model)
        mddf = self.first('MDDF')
        if mddf is None:
            raise ValueError('MDDF missing from tile')
        index = len(mddf) // 36
        mddf.extend(struct.pack('<II3f3f2H', name_id, uid,
                                *adt_pos, *rot, scale, flags))
        return index

    # -- MCNK references ---------------------------------------------------
    def _mcnk_cell(self, payload: bytearray) -> Tuple[float, float, float, float]:
        """World bounds (min_x, min_y, max_x, max_y) of one MCNK cell."""
        px, py, _ = struct.unpack_from('<3f', payload, 0x68)
        return (px - CHUNK_SIZE, py - CHUNK_SIZE, px, py)

    def add_refs(self, wmo_boxes: List[Tuple[int, Tuple[float, float, float, float]]],
                 doodad_points: List[Tuple[int, Tuple[float, float], float]]) -> Dict:
        """Append MODF/MDDF indices to the MCRF list of every chunk they touch.

        New entries were appended, so existing indices keep their meaning and
        only the counts and the MCRF payload change.
        """
        stats = {'chunks_touched': 0, 'wmo_refs': 0, 'doodad_refs': 0}
        for payload in self.mcnks():
            cx0, cy0, cx1, cy1 = self._mcnk_cell(payload)
            new_doodads = [i for i, (x, y), r in doodad_points
                           if cx0 - r <= x <= cx1 + r and cy0 - r <= y <= cy1 + r]
            new_wmos = [i for i, (bx0, by0, bx1, by1) in wmo_boxes
                        if bx0 <= cx1 and bx1 >= cx0 and by0 <= cy1 and by1 >= cy0]
            if not new_doodads and not new_wmos:
                continue
            self._insert_refs(payload, new_doodads, new_wmos)
            stats['chunks_touched'] += 1
            stats['wmo_refs'] += len(new_wmos)
            stats['doodad_refs'] += len(new_doodads)
        return stats

    @staticmethod
    def _insert_refs(payload: bytearray, new_doodads: List[int], new_wmos: List[int]):
        n_doodad, ofs_refs, n_wmo = (struct.unpack_from('<I', payload, 0x10)[0],
                                     struct.unpack_from('<I', payload, 0x20)[0],
                                     struct.unpack_from('<I', payload, 0x38)[0])
        if ofs_refs == 0:
            raise ValueError('MCNK has no MCRF sub-chunk')
        # ofs_refs is relative to the MCNK chunk magic, so subtract the 8-byte
        # header to index into the payload, then skip MCRF's own header.
        mcrf_hdr = ofs_refs - 8
        if bytes(payload[mcrf_hdr:mcrf_hdr + 4])[::-1] != b'MCRF':
            raise ValueError('ofsRefs does not point at MCRF')
        old_size = struct.unpack_from('<I', payload, mcrf_hdr + 4)[0]
        data_at = mcrf_hdr + 8
        doodads = payload[data_at:data_at + n_doodad * 4]
        wmos = payload[data_at + n_doodad * 4:data_at + (n_doodad + n_wmo) * 4]
        doodads += b''.join(struct.pack('<I', i) for i in new_doodads)
        wmos += b''.join(struct.pack('<I', i) for i in new_wmos)
        new_block = doodads + wmos
        delta = len(new_block) - old_size

        payload[data_at:data_at + old_size] = new_block
        struct.pack_into('<I', payload, mcrf_hdr + 4, len(new_block))
        struct.pack_into('<I', payload, 0x10, n_doodad + len(new_doodads))
        struct.pack_into('<I', payload, 0x38, n_wmo + len(new_wmos))

        # Everything stored after MCRF moves. MCVT/MCNR/MCLY precede it.
        for hdr_off in (0x24, 0x2C, 0x58, 0x60, 0x74, 0x78):  # alpha shadow mcse mclq mccv mclv
            val = struct.unpack_from('<I', payload, hdr_off)[0]
            if val > ofs_refs:
                struct.pack_into('<I', payload, hdr_off, val + delta)

    def find_doodad(self, uid: int) -> Optional[int]:
        mddf = self.first('MDDF')
        if mddf is None:
            return None
        for i in range(len(mddf) // 36):
            if struct.unpack_from('<I', mddf, i * 36 + 4)[0] == uid:
                return i
        return None

    def move_doodad(self, index: int, adt_pos, rot, scale: Optional[int] = None
                    ) -> Tuple[Tuple[float, float], Tuple[float, float]]:
        """Rewrite one MDDF entry in place. Returns (old_world_xy, new_world_xy)."""
        mddf = self.first('MDDF')
        at = index * 36
        old = struct.unpack_from('<3f', mddf, at + 8)
        old_scale = struct.unpack_from('<H', mddf, at + 32)[0]
        struct.pack_into('<3f3f2H', mddf, at + 8, *adt_pos, *rot,
                         old_scale if scale is None else scale,
                         struct.unpack_from('<H', mddf, at + 34)[0])
        ow = world_from_adt(old)
        nw = world_from_adt(adt_pos)
        return ((ow[0], ow[1]), (nw[0], nw[1]))

    def delete_doodad(self, index: int) -> int:
        """Remove one MDDF entry and re-index every chunk's MCRF doodad list.

        MCRF stores MDDF *indices*, so every reference above the removed entry
        shifts down by one; references to the entry itself are dropped. The
        model name stays in MMDX/MMID (harmless: unused names are never loaded).
        Returns the number of MCRF references dropped.
        """
        mddf = self.first('MDDF')
        del mddf[index * 36:(index + 1) * 36]
        dropped = 0
        for payload in self.mcnks():
            n_doodad = struct.unpack_from('<I', payload, 0x10)[0]
            ofs_refs = struct.unpack_from('<I', payload, 0x20)[0]
            if ofs_refs == 0 or n_doodad == 0:
                continue
            data_at = ofs_refs - 8 + 8
            refs = [struct.unpack_from('<I', payload, data_at + i * 4)[0] for i in range(n_doodad)]
            if index in refs:
                self._drop_doodad_ref(payload, index)
                dropped += 1
                refs.remove(index)
            for i, r in enumerate(refs):
                if r > index:
                    struct.pack_into('<I', payload, data_at + i * 4, r - 1)
        return dropped

    def retarget_doodad_refs(self, index: int, old_xy, new_xy, radius: float) -> Dict:
        """Move a doodad's MCRF references from the cells it left to the ones it entered."""
        stats = {'refs_added': 0, 'refs_removed': 0}
        for payload in self.mcnks():
            cx0, cy0, cx1, cy1 = self._mcnk_cell(payload)

            def touches(xy):
                return (cx0 - radius <= xy[0] <= cx1 + radius
                        and cy0 - radius <= xy[1] <= cy1 + radius)

            was, now = touches(old_xy), touches(new_xy)
            if was == now:
                continue
            if now:
                self._insert_refs(payload, [index], [])
                stats['refs_added'] += 1
            else:
                self._drop_doodad_ref(payload, index)
                stats['refs_removed'] += 1
        return stats

    @staticmethod
    def _drop_doodad_ref(payload: bytearray, index: int):
        n_doodad = struct.unpack_from('<I', payload, 0x10)[0]
        ofs_refs = struct.unpack_from('<I', payload, 0x20)[0]
        n_wmo = struct.unpack_from('<I', payload, 0x38)[0]
        if ofs_refs == 0:
            return
        mcrf_hdr = ofs_refs - 8
        old_size = struct.unpack_from('<I', payload, mcrf_hdr + 4)[0]
        data_at = mcrf_hdr + 8
        doodads = [struct.unpack_from('<I', payload, data_at + i * 4)[0]
                   for i in range(n_doodad)]
        if index not in doodads:
            return
        doodads.remove(index)
        wmos = payload[data_at + n_doodad * 4:data_at + (n_doodad + n_wmo) * 4]
        new_block = b''.join(struct.pack('<I', i) for i in doodads) + bytes(wmos)
        delta = len(new_block) - old_size
        payload[data_at:data_at + old_size] = new_block
        struct.pack_into('<I', payload, mcrf_hdr + 4, len(new_block))
        struct.pack_into('<I', payload, 0x10, len(doodads))
        for hdr_off in (0x24, 0x2C, 0x58, 0x60, 0x74, 0x78):
            val = struct.unpack_from('<I', payload, hdr_off)[0]
            if val > ofs_refs:
                struct.pack_into('<I', payload, hdr_off, val + delta)

    # -- terrain -----------------------------------------------------------
    # MCVT is 145 floats relative to the MCNK header z: 9 outer then 8 inner
    # vertices per row, rows stepping -x, columns stepping -y from the MCNK
    # header position (the cell's max corner). MCNR is 145 x int8[3] =
    # (nx, ny, nz) * 127 in that same frame. Its size field says 435 and
    # does not count the 13 padding bytes after it, so both are located
    # through the header offsets (0x14 / 0x18), which count from the MCNK magic.
    def _terrain_vertices(self):
        """Yield (payload, mcvt_off, mcnr_off, i, world_x, world_y, abs_z) per vertex."""
        step = CHUNK_SIZE / 8.0
        for payload in self.mcnks():
            px, py, pz = struct.unpack_from('<3f', payload, 0x68)
            # header offsets point at the sub-chunk's magic, counted from the MCNK
            # magic; the payload starts 8 bytes later and the data 8 bytes after that
            mcvt = struct.unpack_from('<I', payload, 0x14)[0]
            mcnr = struct.unpack_from('<I', payload, 0x18)[0]
            for i in range(145):
                row, col = divmod(i, 17)
                if col < 9:
                    fx, fy = row, col
                else:
                    fx, fy = row + 0.5, col - 9 + 0.5
                h = struct.unpack_from('<f', payload, mcvt + i * 4)[0]
                yield payload, mcvt, mcnr, i, px - fx * step, py - fy * step, pz + h

    def height_at(self, x: float, y: float) -> Optional[float]:
        """Ground height at world (x, y), bilinear on the outer vertex grid."""
        step = CHUNK_SIZE / 8.0
        for payload in self.mcnks():
            px, py, pz = struct.unpack_from('<3f', payload, 0x68)
            fx, fy = (px - x) / step, (py - y) / step
            if 0 <= fx <= 8 and 0 <= fy <= 8:
                mcvt = struct.unpack_from('<I', payload, 0x14)[0]
                r, c = min(int(fx), 7), min(int(fy), 7)
                tx, ty = fx - r, fy - c

                def hh(rr, cc):
                    return struct.unpack_from('<f', payload, mcvt + (rr * 17 + cc) * 4)[0]
                return pz + (hh(r, c) * (1 - tx) * (1 - ty) + hh(r + 1, c) * tx * (1 - ty)
                             + hh(r, c + 1) * (1 - tx) * ty + hh(r + 1, c + 1) * tx * ty)
        return None

    def raise_terrain(self, center, z: float, inner: float, outer: float) -> Dict:
        """Raise ground to `z` within `inner` yards of `center` (world x, y),
        blending back to the original height by `outer`. Never lowers.
        Doodads (MDDF) standing in the area ride up by the ground's rise
        under them, so nothing is buried."""
        cx, cy = center
        mddf = self.first('MDDF')
        carry = []
        for k in range(len(mddf) // 36 if mddf is not None else 0):
            wx, wy, wz = world_from_adt(struct.unpack_from('<3f', mddf, k * 36 + 8))
            if math.hypot(wx - cx, wy - cy) < outer:
                carry.append((k, wx, wy, self.height_at(wx, wy)))
        raised, top = 0, 0.0
        for payload, mcvt, _, i, x, y, h in list(self._terrain_vertices()):
            d = math.hypot(x - cx, y - cy)
            if d >= outer or h >= z:
                continue
            w = 1.0 if d <= inner else _smoothstep((outer - d) / (outer - inner))
            new = h + (z - h) * w
            if new - h < 1e-4:
                continue
            pz = struct.unpack_from('<f', payload, 0x70)[0]
            struct.pack_into('<f', payload, mcvt + i * 4, new - pz)
            raised += 1
            top = max(top, new - h)
        carried = []
        for k, wx, wy, before in carry:
            rise = self.height_at(wx, wy) - before
            if rise > 1e-4:
                off = k * 36 + 8 + 4          # adt_pos.y is world z
                struct.pack_into('<f', mddf, off, struct.unpack_from('<f', mddf, off)[0] + rise)
                carried.append((struct.unpack_from('<I', mddf, k * 36 + 4)[0], round(rise, 3)))
        return {'vertices_raised': raised, 'max_raise': round(top, 3), 'doodads_carried': carried}

    def find_wmo(self, uid: int) -> Optional[Tuple]:
        """(adt_pos, rot) of the MODF entry with this uid, or None."""
        modf = self.first('MODF')
        for k in range(len(modf) // 64 if modf is not None else 0):
            if struct.unpack_from('<I', modf, k * 64 + 4)[0] == uid:
                return (struct.unpack_from('<3f', modf, k * 64 + 8),
                        struct.unpack_from('<3f', modf, k * 64 + 20))
        return None

    def _terrain_triangle(self, x: float, y: float):
        """Ground height at world (x, y) on the client's own triangulation, plus
        the three vertices under it as (payload, mcvt_off, index).

        Each quad of outer vertices is cut into four triangles around its inner
        (centre) vertex. Bilinear `height_at` is up to a few cm off near the
        centre vertex; this is what the client's viewer ray hits (I-417)."""
        step = CHUNK_SIZE / 8.0
        for payload in self.mcnks():
            px, py, pz = struct.unpack_from('<3f', payload, 0x68)
            fx, fy = (px - x) / step, (py - y) / step
            if not (0 <= fx <= 8 and 0 <= fy <= 8):
                continue
            mcvt = struct.unpack_from('<I', payload, 0x14)[0]
            r, c = min(int(fx), 7), min(int(fy), 7)
            dr, dc = fx - r, fy - c
            corner = {'tl': (0, 0, r * 17 + c), 'tr': (0, 1, r * 17 + c + 1),
                      'bl': (1, 0, (r + 1) * 17 + c), 'br': (1, 1, (r + 1) * 17 + c + 1)}
            mid = (0.5, 0.5, r * 17 + 9 + c)
            if dc <= dr and dc <= 1 - dr:
                tri = (corner['tl'], corner['bl'], mid)
            elif dc >= dr and dc >= 1 - dr:
                tri = (corner['tr'], corner['br'], mid)
            elif dr < dc:
                tri = (corner['tl'], corner['tr'], mid)
            else:
                tri = (corner['bl'], corner['br'], mid)
            (r1, c1, i1), (r2, c2, i2), (r3, c3, i3) = tri
            den = (c2 - c3) * (r1 - r3) + (r3 - r2) * (c1 - c3)
            l1 = ((c2 - c3) * (dr - r3) + (r3 - r2) * (dc - c3)) / den
            l2 = ((c3 - c1) * (dr - r3) + (r1 - r3) * (dc - c3)) / den
            hz = [struct.unpack_from('<f', payload, mcvt + i * 4)[0] for i in (i1, i2, i3)]
            h = pz + l1 * hz[0] + l2 * hz[1] + (1 - l1 - l2) * hz[2]
            return h, [(payload, mcvt, i1), (payload, mcvt, i2), (payload, mcvt, i3)]
        return None, []

    def clear_under_wmo(self, uid: int, floor_tris: List, clearance: float,
                        sample_step: float = 0.25, clamp: bool = False,
                        keep: Optional[List] = None, cliff_depth: float = 0.0) -> Dict:
        """Lower the ground wherever it stands closer than `clearance` below the
        floor of the placed WMO `uid`. Never raises.

        `floor_tris` are the WMO's floor triangles in model space. The client
        puts the camera inside a WMO group only when a ray cast down from it
        hits one of that group's triangles before the terrain
        (CMap::LocateViewerMapObjs), and the server picks indoor/outdoor the
        same way, so terrain poking through a floor makes the building vanish
        from inside (I-370, I-417). Every point on a `sample_step` grid under
        the floor is checked on the client's terrain triangulation; the three
        vertices under a failing point drop by the shortfall, repeated until
        none fail. Only the overlap is dug: ground outside the footprint moves
        only through vertices it shares with a failing triangle.
        `clamp` is for a hillside that runs through the room, tens of yards
        above the floor: a failing point then pulls each of its three vertices
        down to just below the floor there, not by the whole shortfall, which
        would dig the low side of the slope as deep as the high side stood up
        (ACI-378). `keep` lists world (x, y) vertices that stay as they are, for
        ground seen from the sky (a plateau behind the back wall); the slope
        then stands in the last yards of the room instead of a pit outside.
        `cliff_depth` puts the lowered vertices beside one that stays above the
        floor that many yards below it: the steeper slope crosses the room's
        height further out, behind the wall. Check what lies below (caves).
        Doodads (MDDF) over lowered ground ride down with it."""
        found = self.find_wmo(uid)
        if found is None:
            raise ValueError(f"no WMO with uid {uid} in tile")
        adt_pos, rot = found
        if abs(rot[0]) > 1e-3 or abs(rot[2]) > 1e-3:
            raise ValueError(f"WMO uid {uid} is tilted {rot}; clear_under_wmo handles yaw only")
        ox, oy, oz = world_from_adt(adt_pos)
        phi = math.radians(rot[1] - 180.0)
        cs, sn = math.cos(phi), math.sin(phi)

        def to_world(v):
            return (ox + v[0] * cs - v[1] * sn, oy + v[0] * sn + v[1] * cs, oz + v[2])

        tris = [tuple(to_world(v) for v in t) for t in floor_tris]
        # spatial hash: 1 yd buckets -> triangles whose xy box covers them
        buckets: Dict[Tuple[int, int], List[int]] = {}
        for n, t in enumerate(tris):
            for bx in range(math.floor(min(p[0] for p in t)), math.floor(max(p[0] for p in t)) + 1):
                for by in range(math.floor(min(p[1] for p in t)), math.floor(max(p[1] for p in t)) + 1):
                    buckets.setdefault((bx, by), []).append(n)

        def floor_z(x, y):
            best = None
            for n in buckets.get((math.floor(x), math.floor(y)), ()):
                a, b, c = tris[n]
                den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                if abs(den) < 1e-9:
                    continue
                l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / den
                l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / den
                if min(l1, l2, 1 - l1 - l2) < -1e-6:
                    continue
                z = l1 * a[2] + l2 * b[2] + (1 - l1 - l2) * c[2]
                best = z if best is None else min(best, z)   # a camera under stairs looks down at the lowest
            return best

        xs = [p[0] for t in tris for p in t]
        ys = [p[1] for t in tris for p in t]
        samples = []
        x = min(xs)
        while x <= max(xs):
            y = min(ys)
            while y <= max(ys):
                fz = floor_z(x, y)
                if fz is not None and self._terrain_triangle(x, y)[0] is not None:
                    samples.append((x, y, fz))
                y += sample_step
            x += sample_step

        mddf = self.first('MDDF')
        pad = CHUNK_SIZE / 8.0
        box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
        carry = []
        for k in range(len(mddf) // 36 if mddf is not None else 0):
            wx, wy, _ = world_from_adt(struct.unpack_from('<3f', mddf, k * 36 + 8))
            before = self._terrain_triangle(wx, wy)[0]
            if box[0] <= wx <= box[2] and box[1] <= wy <= box[3] and before is not None:
                carry.append((k, wx, wy, before))

        # Neighbouring MCNKs (and tiles) each store their own copy of a shared edge vertex.
        # Key every copy by its global lattice position so they all move together; lowering
        # one copy alone cracks the ground at the chunk border.
        copies: Dict[Tuple[int, int], List] = {}
        key_of: Dict[Tuple[int, int], Tuple[int, int]] = {}
        for payload, mcvt, _, i, vx, vy, _ in self._terrain_vertices():
            key = _lattice_key(vx, vy)
            copies.setdefault(key, []).append((payload, mcvt, i, vx, vy))
            key_of[(id(payload), i)] = key

        kept = {_lattice_key(vx, vy) for vx, vy in keep or ()}
        if kept - copies.keys():
            raise ValueError(f"uid {uid}: {len(kept - copies.keys())} keep points are no ground vertex of this tile")
        lowered: Dict[Tuple[int, int], float] = {}
        for _ in range(20):
            drop: Dict[Tuple[int, int], float] = {}
            for sx, sy, fz in samples:
                h, verts = self._terrain_triangle(sx, sy)
                short = h - (fz - clearance)
                if short <= 1e-4:
                    continue
                for payload, mcvt, i in verts:
                    key = key_of[(id(payload), i)]
                    if key in kept:
                        continue
                    need = short
                    if clamp:
                        vz = (struct.unpack_from('<f', payload, 0x70)[0]
                              + struct.unpack_from('<f', payload, mcvt + i * 4)[0])
                        need = vz - (fz - clearance)
                        if need <= 1e-4:
                            continue
                    drop[key] = max(drop.get(key, 0.0), need)
            if not drop:
                break
            for key, short in drop.items():
                for payload, mcvt, i, _, _ in copies[key]:
                    at = mcvt + i * 4
                    struct.pack_into('<f', payload, at, struct.unpack_from('<f', payload, at)[0] - short)
                lowered[key] = lowered.get(key, 0.0) + short
        else:
            raise ValueError(f"uid {uid}: terrain still above the floor after 20 passes")

        if cliff_depth:
            low = min(fz for _, _, fz in samples)
            deep = low - cliff_depth
            tall = set()
            for key in copies.keys() - lowered.keys():
                payload, mcvt, i = copies[key][0][:3]
                if (struct.unpack_from('<f', payload, 0x70)[0]
                        + struct.unpack_from('<f', payload, mcvt + i * 4)[0]) > low:
                    tall.add(key)
            for key in list(lowered):
                near = [(key[0] + i, key[1] + j) for i in (-1, 1) for j in (-1, 1)]
                if key[0] % 2 == 0:               # outer vertices also share an edge with the next outer ones
                    near += [(key[0] + i, key[1] + j) for i, j in ((2, 0), (-2, 0), (0, 2), (0, -2))]
                if tall.isdisjoint(near):
                    continue
                for payload, mcvt, i, _, _ in copies[key]:
                    pz = struct.unpack_from('<f', payload, 0x70)[0]
                    h = struct.unpack_from('<f', payload, mcvt + i * 4)[0]
                    struct.pack_into('<f', payload, mcvt + i * 4, min(h, deep - pz))
                lowered[key] += max(0.0, pz + h - deep)

        gap = min((fz - self._terrain_triangle(sx, sy)[0] for sx, sy, fz in samples), default=None)
        carried = []
        for k, wx, wy, before in carry:
            fall = before - self._terrain_triangle(wx, wy)[0]
            if fall > 1e-4:
                off = k * 36 + 8 + 4          # adt_pos.y is world z
                struct.pack_into('<f', mddf, off, struct.unpack_from('<f', mddf, off)[0] - fall)
                carried.append((struct.unpack_from('<I', mddf, k * 36 + 4)[0], round(fall, 3)))
        edge, moved_xy = 0, []
        for key in lowered:
            vx, vy = copies[key][0][3], copies[key][0][4]
            moved_xy.append((vx, vy))
            tile_x, tile_y = (MAP_HALF - vx) / (CHUNK_SIZE * 16), (MAP_HALF - vy) / (CHUNK_SIZE * 16)
            if min(abs(tile_x - round(tile_x)), abs(tile_y - round(tile_y))) < 1e-3:
                edge += 1
        return {'vertices_lowered': len(lowered),
                'max_lower': round(max(lowered.values(), default=0.0), 3),
                'samples': len(samples), 'min_gap_after': gap and round(gap, 3),
                'tile_edge_vertices_lowered': edge, 'doodads_carried': carried,
                'moved_xy': moved_xy,
                'center': ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2),
                'radius': math.hypot(box[2] - box[0], box[3] - box[1]) / 2}

    def recompute_normals(self, center, radius: float) -> int:
        """Rewrite MCNR for every vertex within `radius` of `center` from the
        current heights, by central differences across chunk borders."""
        step = CHUNK_SIZE / 8.0
        grid = {}
        verts = list(self._terrain_vertices())
        for _, _, _, _, x, y, h in verts:
            grid[(round(x / step * 2), round(y / step * 2))] = h
        cx, cy = center

        def at(kx, ky):
            return grid.get((kx, ky))

        n = 0
        for payload, _, mcnr, i, x, y, h in verts:
            if math.hypot(x - cx, y - cy) > radius:
                continue
            kx, ky = round(x / step * 2), round(y / step * 2)

            def slope(k0, k1, dk):
                hi, lo = at(k0 + dk[0], k1 + dk[1]), at(k0 - dk[0], k1 - dk[1])
                if hi is not None and lo is not None:
                    return (hi - lo) / (2 * step)
                if hi is not None:
                    return (hi - h) / step
                if lo is not None:
                    return (h - lo) / step
                return 0.0

            # neighbours one full vertex step away (2 half-steps) on the same lattice
            dhdx = slope(kx, ky, (2, 0))
            dhdy = slope(kx, ky, (0, 2))
            vec = (-dhdx, -dhdy, 1.0)
            ln = math.sqrt(sum(c * c for c in vec))
            struct.pack_into('<3b', payload, mcnr + i * 3,
                             *(max(-127, min(127, round(c / ln * 127))) for c in vec))
            n += 1
        return n

    # -- ground effect doodads --------------------------------------------
    def set_no_effect_doodad(self, chunk_index: int, mask_hex: str) -> str:
        """Write one MCNK's `noEffectDoodad` mask (header 0x50, 8 bytes).

        It is an 8x8 bit grid over the chunk's cells; a set bit suppresses the
        ground-effect clutter (grass, pebbles) the texture layers would scatter
        there. Byte index steps -x from the chunk's header position, bit index
        steps -y. Blizzard sets it under their buildings, so the donor tile's
        own mask is the right value to port with a building.
        """
        mask = bytes.fromhex(mask_hex)
        if len(mask) != 8:
            raise ValueError(f"noEffectDoodad mask must be 8 bytes, got {len(mask)}")
        chunks = self.mcnks()
        if not 0 <= chunk_index < len(chunks):
            raise ValueError(f"chunk index {chunk_index} out of range")
        payload = chunks[chunk_index]
        before = bytes(payload[0x50:0x58])
        payload[0x50:0x58] = mask
        return f"chunk {chunk_index} noEffectDoodad {before.hex()} -> {mask_hex}"

    def texture_layers(self) -> List[List[Tuple[str, int, int]]]:
        """Per MCNK, its MCLY layers as (texture path, flags, effectId)."""
        return [self.texture_layers_of(i) for i in range(len(self.mcnks()))]

    def set_layer_effect(self, chunk_index: int, layer: int, texture: str, old: int, new: int) -> str:
        """Set one MCLY layer's ground-effect id (GroundEffectTexture.dbc row) (ACI-568).

        Refuses unless the layer still has `texture` and effect `old`, so a recipe made for
        another revision of the tile cannot write onto the wrong layer."""
        payload = self.mcnks()[chunk_index]
        n = struct.unpack_from('<I', payload, 0x0C)[0]
        if not 0 <= layer < n:
            raise ValueError(f"chunk {chunk_index} has {n} layers, no layer {layer}")
        tex, _, eff = self.texture_layers_of(chunk_index)[layer]
        if tex.lower().replace('\\', '/') != texture.lower().replace('\\', '/') or eff != old:
            raise ValueError(f"chunk {chunk_index} layer {layer} is {tex} effect {eff}, recipe expects "
                             f"{texture} effect {old}")
        at = struct.unpack_from('<I', payload, 0x1C)[0] + layer * 16 + 12
        struct.pack_into('<i', payload, at, new)
        return f"chunk {chunk_index} layer {layer} effect {old} -> {new}"

    def texture_layers_of(self, chunk_index: int) -> List[Tuple[str, int, int]]:
        tex = self._names('MTEX')
        payload = self.mcnks()[chunk_index]
        n = struct.unpack_from('<I', payload, 0x0C)[0]
        at = struct.unpack_from('<I', payload, 0x1C)[0]
        out = []
        for k in range(n):
            tid, flags, _, eff = struct.unpack_from('<IIIi', payload, at + k * 16)
            out.append((tex[tid] if tid < len(tex) else f'#{tid}', flags, eff))
        return out

    # -- serialise ---------------------------------------------------------
    def to_bytes(self) -> bytes:
        # First pass: chunk offsets with final sizes.
        offsets = {}
        mcnk_offsets = []
        pos = 0
        for magic, payload in self.chunks:
            if magic == 'MCNK':
                mcnk_offsets.append((pos, len(payload) + 8))
            else:
                offsets.setdefault(magic, pos)
            pos += 8 + len(payload)

        mcin = self.first('MCIN')
        if mcin is not None:
            if len(mcin) != 256 * 16:
                raise ValueError('MCIN is not 256 entries')
            for i, (off, size) in enumerate(mcnk_offsets):
                struct.pack_into('<II', mcin, i * 16, off, size)

        mhdr = self.first('MHDR')
        if mhdr is not None:
            mhdr_base = offsets['MHDR'] + 8
            vals = list(struct.unpack_from('<16I', mhdr, 0))
            for i, field in enumerate(MHDR_FIELDS):
                chunk = MHDR_CHUNK_FOR_FIELD.get(field)
                if chunk is None or vals[i] == 0:
                    continue
                if chunk not in offsets:
                    raise ValueError(f'MHDR points at missing {chunk}')
                vals[i] = offsets[chunk] - mhdr_base
            struct.pack_into('<16I', mhdr, 0, *vals)

        out = bytearray()
        for magic, payload in self.chunks:
            out += magic.encode('latin1')[::-1]
            out += struct.pack('<I', len(payload))
            out += payload
        return bytes(out)


def _lattice_key(x: float, y: float) -> Tuple[int, int]:
    """Global half-step lattice index of a terrain vertex (outer and inner share it)."""
    step = CHUNK_SIZE / 8.0
    return (round(x / step * 2), round(y / step * 2))


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def apply_recipe(adt_path: Path, entry: Dict, *, strict: bool = True) -> Tuple[bytes, Dict]:
    """Apply one recipe entry to one ADT. Returns (new_bytes, stats)."""
    original = adt_path.read_bytes()
    base = sha256(original)
    if entry.get('base_sha256') and base != entry['base_sha256']:
        if base == entry.get('result_sha256'):
            return original, {'skipped': 'already applied'}
        msg = (f"{adt_path.name}: base sha256 {base[:16]} does not match recipe "
               f"{entry['base_sha256'][:16]}")
        if strict:
            raise ValueError(msg)

    adt = AdtFile(original)
    wmo_boxes, doodad_points = [], []

    for w in entry.get('wmo', []):
        idx = adt.add_wmo(w['model'], w['adt_pos'], w['rot'], w['extents'],
                          uid=w['uid'], flags=w.get('flags', 0),
                          doodad_set=w.get('doodad_set', 0),
                          name_set=w.get('name_set', 0),
                          scale=w.get('scale', 1024))
        wmo_boxes.append((idx, world_box_from_adt_extents(w['extents'])))

    for dd in entry.get('doodad', []):
        idx = adt.add_doodad(dd['model'], dd['adt_pos'], dd['rot'], uid=dd['uid'],
                             scale=dd.get('scale', 1024), flags=dd.get('flags', 0))
        wx, wy, _ = world_from_adt(dd['adt_pos'])
        doodad_points.append((idx, (wx, wy), dd.get('radius', 8.0)))

    moved = 0
    for mv in entry.get('move_doodad', []):
        idx = adt.find_doodad(mv['uid'])
        if idx is None:
            raise ValueError(f"no doodad with uid {mv['uid']} in {adt_path.name}")
        old_xy, new_xy = adt.move_doodad(idx, mv['adt_pos'], mv['rot'], mv.get('scale'))
        adt.retarget_doodad_refs(idx, old_xy, new_xy, mv.get('radius', 8.0))
        moved += 1

    stats = adt.add_refs(wmo_boxes, doodad_points)
    stats['doodads_moved'] = moved

    # delete_doodad: [{uid, note}] removes a placed doodad (ACI-515). A doodad that crosses a tile
    # edge is stored in each tile under the same uid, so list it in every tile's entry.
    deleted = 0
    for dl in entry.get('delete_doodad', []):
        idx = adt.find_doodad(dl['uid'])
        if idx is None:
            raise ValueError(f"no doodad with uid {dl['uid']} in {adt_path.name}")
        adt.delete_doodad(idx)
        deleted += 1
    stats['doodads_deleted'] = deleted

    # doodad_refs: list an existing doodad in more chunks' MCRF. The client only collides with
    # doodads its chunk lists (CMapChunk::CreateRefs), so a doodad listed only near its origin has
    # no collision in the rest of its footprint (ACI-496). `zep world terrain refs` writes these.
    linked = 0
    for dr in entry.get('doodad_refs', []):
        from .adt_refs import add_doodad_refs
        linked += add_doodad_refs(adt, dr['uid'], dr['chunks'])
    stats['doodad_refs_added'] = linked

    raised = 0
    for tr in entry.get('terrain_raise', []):
        r = adt.raise_terrain(tr['center'], tr['z'], tr['inner_radius'], tr['outer_radius'])
        adt.recompute_normals(tr['center'], tr['outer_radius'] + CHUNK_SIZE / 4)
        raised += r['vertices_raised']
        stats.setdefault('doodads_carried', []).extend(r['doodads_carried'])
    stats['terrain_vertices_raised'] = raised

    for cl in entry.get('terrain_clear_wmo', []):
        floor = load_wmo_floor(cl['floor'])
        r = adt.clear_under_wmo(cl['uid'], floor, cl.get('clearance', 0.25),
                                clamp=cl.get('clamp', False), keep=cl.get('keep'),
                                cliff_depth=cl.get('cliff_depth', 0.0))
        if cl.get('seam_tiles'):
            # A WMO across a tile border is cleared once per tile, and each tile only sees its own
            # triangles, so the shared border row would end up at two heights (a crack). Clear the
            # neighbour the same way and take the lower height on every shared vertex: lowering
            # only adds clearance, and both tiles land on the same min, whichever is applied first.
            root = next(q for q in adt_path.parents if q.name == 'parsed-assets')
            mine: Dict[Tuple[int, int], List] = {}
            for payload, mcvt, _, i, x, y, h in adt._terrain_vertices():
                mine.setdefault(_lattice_key(x, y), []).append((payload, mcvt, i, x, y, h))
            for rel in cl['seam_tiles']:
                other = AdtFile((root / rel).read_bytes())
                other.clear_under_wmo(cl['uid'], floor, cl.get('clearance', 0.25),
                                      clamp=cl.get('clamp', False), keep=cl.get('keep'),
                                      cliff_depth=cl.get('cliff_depth', 0.0))
                for _, _, _, _, x, y, h in other._terrain_vertices():
                    for payload, mcvt, i, mx, my, mh in mine.get(_lattice_key(x, y), ()):
                        if h < mh - 1e-6:
                            pz = struct.unpack_from('<f', payload, 0x70)[0]
                            struct.pack_into('<f', payload, mcvt + i * 4, h - pz)
                            r['moved_xy'].append((mx, my))
        # only the lowered vertices and their lattice neighbours get new normals; the rest keep
        # Blizzard's baked ones (a blanket rewrite shifts lighting across the whole radius)
        for xy in r['moved_xy']:
            adt.recompute_normals(xy, CHUNK_SIZE / 8.0 * 1.5)
        stats.setdefault('terrain_cleared', []).append(
            {k: v for k, v in r.items() if k not in ('center', 'radius', 'moved_xy')} | {'uid': cl['uid']})
        stats.setdefault('doodads_carried', []).extend(r['doodads_carried'])

    masks = []
    for gd in entry.get('no_effect_doodads', []):
        masks.append(adt.set_no_effect_doodad(gd['chunk_index'], gd['mask']))
    stats['ground_effect_masks'] = masks
    effects = []
    for le in entry.get('layer_effects', []):
        effects.append(adt.set_layer_effect(le['chunk'], le['layer'], le['texture'], le['from'], le['to']))
    stats['layer_effects'] = effects
    out = adt.to_bytes()
    stats.update({'wmos_added': len(wmo_boxes), 'doodads_added': len(doodad_points),
                  'base_sha256': base, 'result_sha256': sha256(out),
                  'size_delta': len(out) - len(original)})
    return out, stats


def load_wmo_floor(cfg: Dict) -> List[Tuple]:
    """Floor triangles, in model space, from the WMO group files a
    `terrain_clear_wmo` step names.

    cfg: {"zpak": <zpak shipping the WMO>, "groups": {<parsed-assets path>: <sha256>},
          "max_z": <model-space z cap, keeps upper storeys out>, "min_nz": 0.5}
    A triangle counts when its normal points up (nz >= min_nz) and it lies
    wholly below max_z. Each group file is pinned by sha256: if the pack
    changes, the recipe stops instead of digging to the wrong floor."""
    root = Path(__file__).resolve().parents[2] / 'zpaks' / cfg['zpak'] / 'mpq' / 'parsed-assets'
    max_z, min_nz = cfg.get('max_z', 1e9), cfg.get('min_nz', 0.5)
    tris = []
    for rel, want in cfg['groups'].items():
        data = (root / rel).read_bytes()
        if sha256(data) != want:
            raise ValueError(f"{rel}: sha256 {sha256(data)[:16]} does not match recipe {want[:16]}")
        if data[12:16] != b'PGOM':
            raise ValueError(f"{rel}: not a WMO group file")
        off, end, sub = 12 + 8 + 68, len(data), {}
        while off + 8 <= end:
            magic = data[off:off + 4][::-1]
            size = struct.unpack_from('<I', data, off + 4)[0]
            sub.setdefault(magic, (off + 8, size))
            off += 8 + size
        vofs, vsize = sub[b'MOVT']
        iofs, isize = sub[b'MOVI']
        verts = [struct.unpack_from('<3f', data, vofs + k * 12) for k in range(vsize // 12)]
        idx = struct.unpack_from(f'<{isize // 2}H', data, iofs)
        for k in range(0, len(idx) - 2, 3):
            a, b, c = verts[idx[k]], verts[idx[k + 1]], verts[idx[k + 2]]
            if max(a[2], b[2], c[2]) > max_z:
                continue
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
            if ln > 1e-9 and n[2] / ln >= min_nz:
                tris.append((a, b, c))
    return tris


def apply_wdt_recipe(wdt_path: Path, entry: Dict, *, strict: bool = True) -> Tuple[bytes, Dict]:
    """Apply one recipe entry to one WDT (MPHD header flags). Returns (new_bytes, stats).

    MPHD flag 0x8 tells the client each chunk's MCRF doodad list is sorted by size category;
    CullDoodadsExterior then stops at the first doodad below the chunk's fade level and skips the
    rest of the chunk. Any model swap breaks that order, so it is cleared here (I-119).
    """
    original = wdt_path.read_bytes()
    base = sha256(original)
    if entry.get('base_sha256') and base != entry['base_sha256']:
        if base == entry.get('result_sha256'):
            return original, {'skipped': 'already applied'}
        msg = (f"{wdt_path.name}: base sha256 {base[:16]} does not match recipe "
               f"{entry['base_sha256'][:16]}")
        if strict:
            raise ValueError(msg)

    data = bytearray(original)
    pos = 0
    while pos + 8 <= len(data):
        magic = bytes(data[pos:pos + 4][::-1]).decode('latin1')
        size = struct.unpack_from('<I', data, pos + 4)[0]
        if magic == 'MPHD':
            break
        pos += 8 + size
    else:
        raise ValueError(f'{wdt_path.name}: no MPHD chunk')

    old_flags = struct.unpack_from('<I', data, pos + 8)[0]
    flags = (old_flags & ~entry.get('mphd_flags_clear', 0)) | entry.get('mphd_flags_set', 0)
    struct.pack_into('<I', data, pos + 8, flags)
    out = bytes(data)
    return out, {'old_flags': old_flags, 'flags': flags,
                 'base_sha256': base, 'result_sha256': sha256(out)}


def load_recipe(path: Path) -> Dict:
    return json.loads(Path(path).read_text())
