"""Bake a modelled armour set (FBX: body + geometry add-ons) into 3.3.5 body component textures (ACI-121).

The source mesh must wear its body texture in the retail HD character layout (2:1 atlas, components in the left
half); that is the 3.3.5 layout at a higher resolution, so the body part is a straight crop. Chest plates, belts and
gauntlets that are separate geometry are projected onto the body surface: one outward ray per body texel, the
outermost add-on hit wins.
"""
import struct
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, List

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

SIZE = 1024     # output space: the atlas' left half, 512x256 per TorsoUpper (as zep-hd-curated ships)
SS = 2          # supersampling
REGIONS = {     # x0, y0, x1, y1 in output space
    'AU': (0, 0, 512, 256), 'AL': (0, 256, 512, 512), 'HA': (0, 512, 512, 640),
    'TU': (512, 0, 1024, 256), 'TL': (512, 256, 1024, 384), 'LU': (512, 384, 1024, 640),
    'LL': (512, 640, 1024, 896), 'FO': (512, 896, 1024, 1024)}
FOLDERS = {'AU': 'ARMUPPER', 'AL': 'ARMLOWER', 'HA': 'HAND', 'TU': 'TORSOUPPER', 'TL': 'TORSOLOWER',
           'LU': 'LEGUPPER', 'LL': 'LEGLOWER', 'FO': 'FOOT'}

# ray length per region and add-on material: long enough for the piece, short enough to miss the other arm
SETS: Dict[str, dict] = {
    'tomkek-judgment': {
        'archive': 'INCOMING/tomkek-judgment-2023-08/Judgment.zip',     # credit: TomKek (Patreon, 2023-08)
        'fbx': 'Judgment/Judgment.fbx',
        'body': 0, 'chest': 1, 'gloves': 2, 'belt': 5,                  # material slots in the FBX
        'side': -1,                                                     # model side to bake from
        'rays': {'AU': {'chest': 3.5}, 'AL': {'gloves': 7}, 'HA': {'gloves': 7}, 'TU': {'chest': 2.2},
                 'TL': {'chest': 3.5, 'belt': 7}, 'LU': {'belt': 7, 'chest': 3.5}, 'LL': {'belt': 12}},
        'last_row': {'LL': 181},                                        # below the bell: a second, stray hit
        'last_col': {'TU': 224},                                        # armpit: the arm bands hang close to it
        'prefix': 'PLATE_RAIDPALADIN_B_01',
        'schemes': {    # variant -> body, chest, gloves, belt textures
            '': ('Texture_Main/Main_Body_d', 'Texture_Main/Main_ChestAdd_d', 'Texture_Main/Main_Gloves_d',
                 'Texture_Main/Main_Belt_d'),
            'OUTLANDBRONZE': ('Texture Blue/Blue_Body_d', 'Texture Blue/Blue_ChestAdds_d',
                              'Texture Blue/Blue_Gloves_d', 'Texture Blue/Blue_Belt_d'),
            'OUTLANDSILVER': ('Texture_Dark/Dark_Body_d', 'Texture_Dark/Main_ChestAdds_d',
                              'Texture_Dark/Dark_Gloves_d', 'Texture_Dark/Dark_Belt_d')},
        'legs': {'': 'PANT'},                                           # the other variants say ROBE
    }}


# ---- FBX -----------------------------------------------------------------------------------------------------------
def _fbx(b: bytes) -> list:
    big = struct.unpack_from('<I', b, 23)[0] >= 7500
    hs = '<QQQB' if big else '<IIIB'
    hl = struct.calcsize(hs)

    def prop(p):
        t = chr(b[p])
        p += 1
        if t in 'YCIFDL':
            f = '<' + {'Y': 'h', 'C': '?', 'I': 'i', 'F': 'f', 'D': 'd', 'L': 'q'}[t]
            return struct.unpack_from(f, b, p)[0], p + struct.calcsize(f)
        if t in 'SR':
            n = struct.unpack_from('<I', b, p)[0]
            return b[p + 4:p + 4 + n], p + 4 + n
        n, enc, c = struct.unpack_from('<III', b, p)
        d = b[p + 12:p + 12 + c]
        d = zlib.decompress(d) if enc else d
        return np.frombuffer(d, {'f': '<f4', 'd': '<f8', 'l': '<i8', 'i': '<i4', 'b': '?'}[t], n), p + 12 + c

    def node(p):
        end, n, plen, nl = struct.unpack_from(hs, b, p)
        p += hl
        if not end:
            return None, p
        name, q, props, kids = b[p:p + nl].decode(), p + nl, [], []
        body = q + plen
        for _ in range(n):
            v, q = prop(q)
            props.append(v)
        while body < end:
            k, body = node(body)
            if k is None:
                break
            kids.append(k)
        return (name, props, kids), end

    out, p = [], 27
    while True:
        n, p = node(p)
        if n is None:
            return out
        out.append(n)


def load_mesh(data: bytes) -> dict:
    """First mesh of a binary FBX as triangles: pos, nrm (t,3,3), uv (t,3,2; v down), mat (t)."""
    def kid(n, name):
        return next(k for k in n[2] if k[0] == name)
    objects = next(n for n in _fbx(data) if n[0] == 'Objects')
    g = next(n for n in objects[2] if n[0] == 'Geometry' and n[1][2] == b'Mesh')
    verts = kid(g, 'Vertices')[1][0].reshape(-1, 3)
    idx = kid(g, 'PolygonVertexIndex')[1][0]
    uvl = kid(g, 'LayerElementUV')
    uv = kid(uvl, 'UV')[1][0].reshape(-1, 2)[kid(uvl, 'UVIndex')[1][0]] * [1, -1] + [0, 1]
    nrm = kid(kid(g, 'LayerElementNormal'), 'Normals')[1][0].reshape(-1, 3)
    pmat = kid(kid(g, 'LayerElementMaterial'), 'Materials')[1][0]
    tris, mat, s = [], [], 0
    for poly, e in enumerate(np.nonzero(idx < 0)[0]):
        for k in range(s + 1, e):
            tris.append((s, k, k + 1))
            mat.append(pmat[poly])
        s = e + 1
    tris = np.array(tris)
    return {'pos': verts[np.where(idx < 0, ~idx, idx)][tris], 'nrm': nrm[tris], 'uv': uv[tris], 'mat': np.array(mat)}


# ---- projection ----------------------------------------------------------------------------------------------------
def _raster(tri_uv, box):
    x0, y0, x1, y1 = box
    tid = -np.ones((y1 - y0, x1 - x0), int)
    bc = np.zeros(tid.shape + (3,))
    for i, t in enumerate(tri_uv):
        ax, ay = np.maximum(np.floor(t.min(0)).astype(int), (x0, y0))
        bx, by = np.minimum(np.ceil(t.max(0)).astype(int) + 1, (x1, y1))
        a, b, c = t
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if ax >= bx or ay >= by or abs(d) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(ax, bx) + .5, np.arange(ay, by) + .5)
        v = ((gx - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (gy - a[1])) / d
        w = ((b[0] - a[0]) * (gy - a[1]) - (gx - a[0]) * (b[1] - a[1])) / d
        sl = (slice(ay - y0, by - y0), slice(ax - x0, bx - x0))
        ok = (np.minimum(np.minimum(1 - v - w, v), w) >= -0.002) & (tid[sl] < 0)
        tid[sl][ok] = i
        bc[sl][ok] = np.stack([1 - v - w, v, w], -1)[ok]
    return tid, bc


def _project(job):
    """One region: texel coverage, hit material (-1 = body) and hit uv."""
    mesh, region, body, side, rays, back = job
    pos, nrm, mat = mesh['pos'], mesh['nrm'], mesh['mat']
    q = np.nonzero((mat == body) & (pos.mean(1)[:, 1] * side > -0.05) & (mesh['uv'].mean(1)[:, 0] < .505))[0]
    tid, bc = _raster(mesh['uv'][q] * [2 * SIZE * SS, SIZE * SS], [v * SS for v in REGIONS[region]])
    ys, xs = np.nonzero(tid >= 0)
    k, b = q[tid[ys, xs]], bc[ys, xs][..., None]
    o_all, d_all = (pos[k] * b).sum(1), (nrm[k] * b).sum(1)
    d_all /= np.maximum(np.linalg.norm(d_all, axis=1, keepdims=True), 1e-9)
    tree = cKDTree(o_all)
    best, bm, bu = np.full(len(k), -9e9), -np.ones(len(k), int), np.zeros((len(k), 2))
    for m, reach in rays.items():
        for t in np.nonzero(mat == m)[0]:
            a, e1, e2 = pos[t][0], pos[t][1] - pos[t][0], pos[t][2] - pos[t][0]
            fn, c = np.cross(e1, e2), pos[t].mean(0)
            fn = fn if fn @ nrm[t].sum(0) >= 0 else -fn
            ix = np.array(tree.query_ball_point(c, np.linalg.norm(pos[t] - c, axis=1).max() + reach), int)
            if not len(ix):
                continue
            d = d_all[ix]
            pv, tv = np.cross(d, e2), o_all[ix] - a
            det = pv @ e1
            inv = 1 / np.where(np.abs(det) > 1e-9, det, np.inf)
            qv = np.cross(tv, e1)
            u, v, s = (tv * pv).sum(1) * inv, (d * qv).sum(1) * inv, (qv @ e2) * inv
            ok = ((inv != 0) & (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (s > -back) & (s < reach)
                  & (d @ fn > 0) & (s > best[ix]))
            j, u, v = ix[ok], u[ok, None], v[ok, None]
            best[j], bm[j] = s[ok], m
            bu[j] = (1 - u - v) * mesh['uv'][t][0] + u * mesh['uv'][t][1] + v * mesh['uv'][t][2]
    hit, huv = -np.ones(tid.shape, int), np.zeros(tid.shape + (2,))
    hit[ys, xs], huv[ys, xs] = bm, bu
    return region, tid >= 0, hit, huv


def _sample(img: Image.Image, uv):
    a = np.asarray(img, float)
    h, w = a.shape[:2]
    x, y = uv[:, 0] % 1 * w - .5, uv[:, 1] % 1 * h - .5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]

    def at(yy, xx):
        return a[yy % h, xx % w]
    return ((at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx) * (1 - fy)
            + (at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx) * fy)


def _pad_edges(img, cover, region, width=12, gutter=9):
    """Texels no triangle uses near the region border take the nearest used colour, and the dark gutter painted
    between the arm and torso columns of the atlas is covered: both would show as a dark seam down the front."""
    edge = np.zeros_like(cover)
    edge[:, :width] = edge[:, -width:] = edge[:width] = edge[-width:] = True
    dist, (iy, ix) = distance_transform_edt(~cover, return_indices=True)
    m = edge & ~cover & (dist <= width)
    img[m] = img[iy[m], ix[m]]
    if REGIONS[region][0]:
        img[:, :gutter] = img[:, gutter:gutter + 1]
    else:
        img[:, -gutter:] = img[:, -gutter - 1:-gutter]


def _down(a) -> Image.Image:
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return im.resize((im.width // SS, im.height // SS), Image.BOX)


def bake(name: str, library: Path, workers: int = 4) -> Dict[str, Image.Image]:
    """-> {'<FOLDER>TEXTURE/<file>.BLP': RGBA image} for every component of every scheme."""
    import io
    import zipfile
    cfg = SETS[name]
    zf = zipfile.ZipFile(library / cfg['archive'])
    root = cfg['fbx'].rsplit('/', 1)[0] + '/'
    mesh = load_mesh(zf.read(cfg['fbx']))
    jobs = [(mesh, r, cfg['body'], cfg['side'], {cfg[k]: v for k, v in cfg['rays'].get(r, {}).items()}, 0.6)
            for r in REGIONS]
    with ProcessPoolExecutor(workers) as ex:
        hits = {r: rest for r, *rest in ex.map(_project, jobs)}
    for r, row in cfg['last_row'].items():
        hits[r][1][row * SS:] = -1
    for r, col in cfg['last_col'].items():
        hits[r][1][:, col * SS:] = -1
    out: Dict[str, Image.Image] = {}
    for variant, files in cfg['schemes'].items():
        def tex(f):
            return Image.open(io.BytesIO(zf.read(f'{root}{f}.png'))).convert('RGB')
        body = tex(files[0])
        body = body.crop((0, 0, body.width // 2, body.height)).resize((SIZE * SS, SIZE * SS), Image.LANCZOS)
        adds = {cfg[k]: tex(f).resize((1024, 1024), Image.LANCZOS)
                for k, f in zip(('chest', 'gloves', 'belt'), files[1:])}
        full, plain = {}, {}
        for r, (cover, hit, huv) in hits.items():
            img = np.asarray(body.crop([v * SS for v in REGIONS[r]]), float).copy()
            _pad_edges(img, cover, r)
            plain[r] = _down(img)
            for m, im in adds.items():
                k = hit == m
                if k.any():
                    img[k] = _sample(im, huv[k])
            _pad_edges(img, cover, r)
            full[r] = _down(img)
        # the cloth under the gauntlet is only painted on one side: mirror it, below the rune band
        plain['AL'].paste(plain['AL'].crop((0, 122, 256, 256)).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (256, 122))
        legs = cfg['legs'].get(variant, 'ROBE')
        parts = {('AU', 'SLEEVE'): full['AU'], ('AL', 'GLOVE'): full['AL'], ('HA', 'GLOVE'): full['HA'],
                 ('TU', 'CHEST'): full['TU'], ('TL', 'CHEST'): full['TL'], ('LU', legs): full['LU'],
                 ('LL', legs): full['LL'], ('FO', 'BOOT'): full['FO'],
                 ('AL', 'BRACER'): plain['AL']}         # the forearm without the gauntlet
        # belt: the girdle only (top 56 of 256 rows); the hanging scrolls belong to the kilt
        a = _down((np.isin(hits['LU'][1], [cfg['belt']]) * 255)).copy()
        a.paste(0, (0, 56, a.width, a.height))
        belt = full['LU'].convert('RGBA')
        belt.putalpha(a)
        parts['LU', 'BELT'] = belt
        # boot shaft: the source has none (the kilt hides it), so it wears the set's forearm band
        shaft = Image.new('RGBA', (512, 256))
        shaft.paste(plain['AL'].crop((0, 64, 512, 256)), (0, 64))
        parts['LL', 'BOOT'] = shaft
        for (r, slot), im in parts.items():
            out[f'{FOLDERS[r]}TEXTURE/{cfg["prefix"]}{variant}_{slot}_{r}_U.BLP'] = im.convert('RGBA')
    return out


def write_component_blp(im: Image.Image, path: Path) -> None:
    """Palettised BLP2 (encoding 1, 8-bit alpha, full mips): the compositor reads nothing else."""
    a = np.asarray(im).copy()
    if (a[..., 3] == 0).any() and (a[..., 3] > 0).any():        # no dark fringe in the mips
        _, (iy, ix) = distance_transform_edt(a[..., 3] == 0, return_indices=True)
        a[..., :3] = a[iy, ix, :3]
    rgb, alpha = Image.fromarray(a[..., :3]), Image.fromarray(a[..., 3])
    q = rgb.quantize(256, method=Image.Quantize.MEDIANCUT, kmeans=4)
    pal = bytes((q.getpalette() + [0] * 768)[:768])
    q = rgb.quantize(palette=q, dither=Image.Dither.FLOYDSTEINBERG)
    levels: List[bytes] = []
    w, h = im.size
    while True:
        levels.append(q.tobytes() + alpha.tobytes())
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        q = rgb.resize((w, h), Image.BOX).quantize(palette=q, dither=Image.Dither.FLOYDSTEINBERG)
        alpha = Image.fromarray(a[..., 3]).resize((w, h), Image.BOX)
    offs, o = [], 1172
    for lv in levels:
        offs.append(o)
        o += len(lv)
    pad = [0] * (16 - len(levels))
    head = b'BLP2' + struct.pack('<I4B2I', 1, 1, 8, 8, 1, *im.size)
    head += struct.pack('<32I', *offs, *pad, *map(len, levels), *pad)
    head += b''.join(bytes((pal[i + 2], pal[i + 1], pal[i], 0)) for i in range(0, 768, 3))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(head + b''.join(levels))
