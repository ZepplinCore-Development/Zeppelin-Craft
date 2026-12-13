"""ACF-247: split a 3.3.5 (monolithic) ADT into the retail split files the viewer engine loads.

The engine (WebWowViewerCpp) loads five files per tile - root, _tex0, _obj0, _obj1, _lod - and reads the
128-byte MCNK header only in the root (AdtFile::m_mainAdt). In _tex0/_obj0 an MCNK holds sub-chunks only. So:

  _tex0  MVER, MTEX, MTXF?, 256 x MCNK{MCLY, MCSH?, MCAL?}
  _obj0  MVER, MMDX, MMID, MWMO, MWID, MDDF, MODF, 256 x MCNK{MCRD, MCRW}   (MCRF split by the header counts)
  _obj1, _lod  an empty ADT (MVER only): the engine drops a tile if any of its five files is missing

Sub-chunks are found by the MCNK header offsets, never by walking: 3.3.5 MCNR's size field is short of the
data that follows it (435 + 13 bytes), so a walk lands mid-chunk.
"""
from __future__ import annotations

import struct

EMPTY = b'MVER' + struct.pack('<II', 4, 18)


def _chunks(data: bytes):
    p = 0
    while p + 8 <= len(data):
        tag = data[p:p + 4][::-1].decode('latin1')   # stored reversed on disk
        n = struct.unpack_from('<I', data, p + 4)[0]
        yield tag, p, data[p + 8:p + 8 + n]
        p += 8 + n


def _chunk(tag: str, body: bytes) -> bytes:
    return tag[::-1].encode('latin1') + struct.pack('<I', len(body)) + body


def _sub(mcnk: bytes, ofs: int, size: int | None = None) -> tuple[str, bytes] | None:
    """Sub-chunk at header offset ofs (from the MCNK chunk start, its 8-byte header included)."""
    if not ofs or ofs + 8 > len(mcnk):
        return None
    tag = mcnk[ofs:ofs + 4][::-1].decode('latin1')
    n = struct.unpack_from('<I', mcnk, ofs + 4)[0]
    if size is not None:   # MCAL/MCSH: the header's size includes the 8-byte chunk header
        n = max(0, min(n, size - 8)) if size >= 8 else n
    return tag, mcnk[ofs + 8:ofs + 8 + n]


MAP_HALF = 17066.666015625
TILE = 533.33333
CHUNK = TILE / 16


def adt_pos(x: float, y: float, z: float) -> tuple[float, float, float]:
    """World (server) coordinates -> ADT placement coordinates."""
    return MAP_HALF - y, z, MAP_HALF - x


def split(root: bytes, tile: tuple[int, int] | None = None, extra: list[dict] | None = None) -> dict[str, bytes]:
    """{'tex0': bytes, 'obj0': bytes, 'obj1': EMPTY, 'lod': EMPTY} from a 3.3.5 root ADT.

    extra = [{model, x, y, z, o, scale}] world-space M2 spawns (server gameobjects/creatures) added to _obj0 as
    doodads of tile (tx, ty) = the file's _<tx>_<ty>: MMDX/MMID names, MDDF entries (uid 0x7F000000+), and a ref
    in the MCRD of the chunk under each spawn. Yaw: MDDF rot.y = degrees(o) + 180 (lib.adt_placement).
    """
    tex, obj = [_chunk('MVER', struct.pack('<I', 18))], [_chunk('MVER', struct.pack('<I', 18))]
    texc, objc = [], []
    top = {tag: body for tag, _, body in _chunks(root)}
    add_refs: dict[int, list[int]] = {}
    if extra and tile:
        import math
        mmdx, mmid, mddf = bytearray(top.get('MMDX', b'')), bytearray(top.get('MMID', b'')), bytearray(top.get('MDDF', b''))
        names = {}
        for k, d in enumerate(extra):
            if d['model'] not in names:
                names[d['model']] = len(mmid) // 4
                mmid += struct.pack('<I', len(mmdx))
                mmdx += d['model'].encode('latin1') + b'\0'
            ax, ay, az = adt_pos(d['x'], d['y'], d['z'])
            idx = len(mddf) // 36
            mddf += struct.pack('<II3f3fHH', names[d['model']], 0x7F000000 + k, ax, ay, az,
                                0.0, math.degrees(d['o']) + 180.0, 0.0, max(1, min(65535, round(1024 * d.get('scale', 1)))), 0)
            col = min(15, max(0, int((ax - tile[0] * TILE) // CHUNK)))
            row = min(15, max(0, int((az - tile[1] * TILE) // CHUNK)))
            add_refs.setdefault(row * 16 + col, []).append(idx)
        top['MMDX'], top['MMID'], top['MDDF'] = bytes(mmdx), bytes(mmid), bytes(mddf)
    for tag, p, body in _chunks(root):
        if tag in ('MTEX', 'MTXF'):
            tex.append(_chunk(tag, body))
        elif tag in ('MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF'):
            obj.append(_chunk(tag, top[tag]))
        elif tag == 'MCNK':
            mcnk = root[p:p + 8 + len(body)]
            h = body[:128]
            n_layers, n_doodad, = struct.unpack_from('<II', h, 12)
            ofs_layer, ofs_refs, ofs_alpha, size_alpha, ofs_shadow, size_shadow = struct.unpack_from('<6I', h, 28)
            n_mapobj = struct.unpack_from('<I', h, 56)[0]
            t = b''
            ly = _sub(mcnk, ofs_layer)
            if ly and ly[0] == 'MCLY':
                t += _chunk('MCLY', ly[1][:16 * n_layers])
            sh = _sub(mcnk, ofs_shadow, size_shadow) if h[0] & 1 else None   # flag 0x1 = has MCSH
            if sh and sh[0] == 'MCSH':
                t += _chunk('MCSH', sh[1])
            al = _sub(mcnk, ofs_alpha, size_alpha)
            if al and al[0] == 'MCAL':
                t += _chunk('MCAL', al[1])
            texc.append(_chunk('MCNK', t))
            o = b''
            rf = _sub(mcnk, ofs_refs)
            refs = rf[1] if rf and rf[0] == 'MCRF' else b''
            ix, iy = struct.unpack_from('<II', h, 4)
            mine = struct.pack(f'<{len(add_refs.get(iy * 16 + ix, []))}I', *add_refs.get(iy * 16 + ix, []))
            o += _chunk('MCRD', refs[:4 * n_doodad] + mine)
            o += _chunk('MCRW', refs[4 * n_doodad:4 * (n_doodad + n_mapobj)])
            objc.append(_chunk('MCNK', o))
    return dict(tex0=b''.join(tex + texc), obj0=b''.join(obj + objc), obj1=EMPTY, lod=EMPTY)
