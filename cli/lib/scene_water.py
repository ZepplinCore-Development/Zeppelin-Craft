"""ACF-247: water for the offline scene renderer (lib.scene_offline / `zep model scene`).

The prebuilt viewer engine parses MH2O but never draws a liquid: its liquid materials come from
m_api->databaseHandler, which the web build leaves null (emscripten_port/src/main.cpp), so
LiquidMaterialManager::getLiquidMaterial returns nothing. Rather than rebuild the wasm, the scene page
draws the water itself (cli/assets/modelviewer/water.js), into the engine's own scene framebuffer against
its depth buffer, with the engine's camera matrices.

This module builds what the page draws: every liquid instance in the tiles round the scene as a triangle
mesh in world coordinates, with the water depth at each vertex (surface - terrain, from MCVT), its kind
(water / ocean / magma / slime) and texture name pattern, plus the zone's water colours and alphas
(Light.dbc: LightIntBand 14-17 ocean/river close/far; LightParams water/ocean shallow/deep alpha).

3.3.5 MH2O (one per root ADT): 256 x {ofsInstances, layerCount, ofsAttributes}; an instance (24 bytes)
= liquidType u16, LVF u16, minHeight f32, maxHeight f32, xOffset, yOffset, width, height u8,
ofsExistsBitmap u32, ofsVertexData u32 (offsets from the MH2O data start). LVF 0 = height + depth,
1 = height + uv, 2 = depth only (flat at minHeight), 3 = height + uv + depth; no vertex data = flat.
Chunk vertex (row r, column c) sits at world (posX - r*UNIT, posY - c*UNIT), pos from the MCNK header.
"""
from __future__ import annotations

import struct

from lib import adt_split

UNIT = adt_split.CHUNK / 8           # one liquid cell = one terrain cell (4.17 yd)


def _q(sql):
    from lib.display_reach import _q as q
    return q(sql, dbc=True)


def liquid_types() -> dict[int, dict]:
    """LiquidType.dbc -> {id: {kind, tex}}: kind water|ocean|magma|slime, tex = the surface texture pattern."""
    out = {}
    for r in _q("SELECT id, name, type, texture_1, texture_6 FROM liquidtype"):
        lid, name, typ = int(r[0]), str(r[1]), int(r[2])
        kind = {2: 'magma', 3: 'slime'}.get(typ, 'ocean' if 'ocean' in name.lower() else 'water')
        tex = (r[4] if kind == 'ocean' else r[3]) or r[3] or ''
        out[lid] = dict(kind=kind, tex=str(tex).replace('\\\\', '/').replace('\\', '/').lower())
    return out


def _mcnks(root: bytes):
    """[(index, posX, posY, posZ, heights 9x9 outer grid or None)] for the root ADT's 256 MCNKs."""
    out = []
    for tag, p, body in adt_split._chunks(root):
        if tag != 'MCNK':
            continue
        h = body[:128]
        ix, iy = struct.unpack_from('<II', h, 4)
        ofs_h = struct.unpack_from('<I', h, 0x14)[0]
        px, py, pz = struct.unpack_from('<3f', h, 0x68)
        mcnk = root[p:p + 8 + len(body)]
        hv = adt_split._sub(mcnk, ofs_h)
        heights = None
        if hv and hv[0] == 'MCVT' and len(hv[1]) >= 145 * 4:
            v = struct.unpack_from('<145f', hv[1])
            heights = [[pz + v[r * 17 + c] for c in range(9)] for r in range(9)]
        out.append((iy * 16 + ix, px, py, pz, heights))
    return out


def tile_liquids(root: bytes, types: dict) -> list[dict]:
    """Liquid meshes of one root ADT: [{kind, tex, pos [x,y,z,depth]*, idx [i]*}] one per liquid kind."""
    top = {tag: (p, body) for tag, p, body in adt_split._chunks(root)}
    if 'MH2O' not in top:
        return []
    m = top['MH2O'][1]
    chunks = {c[0]: c for c in _mcnks(root)}
    meshes: dict[str, dict] = {}
    for i in range(256):
        ofs_inst, n_layers, _ = struct.unpack_from('<3I', m, i * 12)
        if not n_layers or not ofs_inst or i not in chunks:
            continue
        _, px, py, pz, th = chunks[i]
        for L in range(n_layers):
            lt, lvf, hmin, hmax, xo, yo, w, hh, ofs_ex, ofs_v = struct.unpack_from('<HHffBBBBII', m, ofs_inst + 24 * L)
            if not w or not hh:
                continue
            t = types.get(lt) or dict(kind='water', tex='xtextures/river/lake_a.%d.blp')
            nv = (w + 1) * (hh + 1)
            heights = None
            if ofs_v and lvf in (0, 1, 3):
                heights = struct.unpack_from(f'<{nv}f', m, ofs_v)
            bits = None
            if ofs_ex:
                nb = (w * hh + 7) // 8
                bits = int.from_bytes(m[ofs_ex:ofs_ex + nb], 'little')
            mesh = meshes.setdefault(t['kind'], dict(kind=t['kind'], tex=t['tex'], pos=[], idx=[]))
            base = len(mesh['pos']) // 4
            for vy in range(hh + 1):
                for vx in range(w + 1):
                    z = heights[vy * (w + 1) + vx] if heights else hmin
                    r, c = yo + vy, xo + vx
                    ground = th[r][c] if th else z - 10
                    mesh['pos'] += [round(px - r * UNIT, 3), round(py - c * UNIT, 3), round(z, 3), round(max(0.0, z - ground), 2)]
            for cy in range(hh):
                for cx in range(w):
                    if bits is not None and not (bits >> (cy * w + cx)) & 1:
                        continue
                    a = base + cy * (w + 1) + cx
                    b, d = a + 1, a + w + 1
                    mesh['idx'] += [a, d, b, b, d, d + 1]
    return [v for v in meshes.values() if v['idx']]


def water_colours(L: dict) -> dict:
    """Shader colours from a zone_light result (scene_light.zone_light with water=True)."""
    return {k: L[k] for k in ('river_close', 'river_far', 'ocean_close', 'ocean_far', 'water_alpha', 'ocean_alpha')
            if k in L}


FPS = {'water': 15, 'ocean': 15, 'magma': 8, 'slime': 10}    # surface texture frames a second
SCALE = {'water': 1 / 8.33, 'ocean': 1 / 8.33, 'magma': 1 / 16.67, 'slime': 1 / 8.33}   # texture repeats per yd


def _frames(files, pattern: str) -> list[str]:
    """Client paths of a liquid texture's animation frames ('...%d.blp' -> 1..30 that exist)."""
    if '%d' not in pattern:
        return [pattern] if files.find(pattern) else []
    return [pattern % k for k in range(1, 31) if files.find(pattern % k)]


def payload(files, map_id: int, at: tuple, light: dict | None, tiles: int = 2):
    """(meta dict, {name: bytes}) for water.js: meshes of every tile within `tiles` of `at` (binary: float32
    [x, y, z, depth] * nv then uint32 indices), texture frame URLs, colours per kind and the fog."""
    from lib.scene_offline import map_dir
    mdir = map_dir(map_id)
    tx, _, ty = adt_split.adt_pos(*at)
    tx, ty = int(tx // adt_split.TILE), int(ty // adt_split.TILE)
    types = liquid_types()
    for t in types.values():                   # type rows without an animated texture: the stock surfaces
        if '%d' not in t['tex'] and t['kind'] in ('water', 'ocean'):
            t['tex'] = 'xtextures/ocean/ocean_h.%d.blp' if t['kind'] == 'ocean' else 'xtextures/river/lake_a.%d.blp'
    merged: dict[str, dict] = {}
    for x in range(tx - tiles, tx + tiles + 1):
        for y in range(ty - tiles, ty + tiles + 1):
            root = files.find(f'world/maps/{mdir}/{mdir}_{x}_{y}.adt')
            if not root:
                continue
            for m in tile_liquids(root.read_bytes(), types):
                g = merged.setdefault(m['kind'], dict(kind=m['kind'], tex=m['tex'], pos=[], idx=[]))
                base = len(g['pos']) // 4
                g['pos'] += m['pos']
                g['idx'] += [i + base for i in m['idx']]
    bins, meshes = {}, []
    for n, g in enumerate(merged.values()):
        nv, ni = len(g['pos']) // 4, len(g['idx'])
        bins[f'{n}.bin'] = struct.pack(f'<{len(g["pos"])}f', *g['pos']) + struct.pack(f'<{ni}I', *g['idx'])
        frames = _frames(files, g['tex'])
        meshes.append(dict(kind=g['kind'], bin=f'__water/{n}.bin', nv=nv, ni=ni, fps=FPS[g['kind']],
                           scale=SCALE[g['kind']], tex=[f'__water/tex/{f}.png' for f in frames]))
    L = light or {}
    col = lambda k, d: list(L.get(k, d))   # noqa: E731
    colours = dict(water=dict(close=col('river_close', (0.25, 0.35, 0.4)), far=col('river_far', (0.1, 0.2, 0.3)),
                              alpha=col('water_alpha', (0.5, 1.0))),
                   ocean=dict(close=col('ocean_close', (0.1, 0.3, 0.35)), far=col('ocean_far', (0.0, 0.1, 0.16)),
                              alpha=col('ocean_alpha', (0.75, 1.0))))
    fog = dict(colour=col('fog_colour', (0.5, 0.5, 0.5)), start=float(L.get('fog_start', 600)), end=float(L.get('fog_end', 1000)))
    return dict(meshes=meshes, colours=colours, fog=fog, tile=[tx, ty]), bins


def texture_png(files, rel: str) -> bytes | None:
    """A liquid texture frame as PNG (Pillow reads the BLP)."""
    import io
    from PIL import Image
    f = files.find(rel)
    if not f:
        return None
    b = io.BytesIO()
    Image.open(f).convert('RGBA').save(b, 'PNG')
    return b.getvalue()
