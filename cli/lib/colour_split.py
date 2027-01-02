"""ACI-460: offline renders of where a character model takes SKIN colour and where it takes HAIR colour.

A playable model draws its fur from three places:
  texture type 1  the bake: body skin + face + facial-hair rows (section 2, keyed by HAIR colour) + scalp
  texture type 8  the skin's _Extra (CharSections section 0 texture_2, keyed by SKIN colour)
  texture type 6  the hair texture (section 3 texture_1, keyed by HAIR colour)
The cut between skin- and hair-coloured fur is therefore (a) which batches draw type 6 vs type 8 (a mesh cut,
moved by the zpak's `skin.uv_split` recipe) and (b) where the facial-hair layer's alpha lies on the bake
(a texture cut). This renders both, from the files that ship or from the recipe replayed in memory, so a cut
can be moved and checked without a patch build.

Modes:
  mask  flat colours: red = follows hair colour (type 6 batches, and bake texels the facial-hair / scalp layers
        cover), tan = bake that follows skin colour, blue = _Extra (follows skin colour). The seam is the
        red/tan+blue boundary.
  tex   the real textures for the chosen skin / hair colours (bake composed like the client: skin, face,
        facial hair, scalp, underwear), alpha-tested hair.

Renderer: orthographic, z-buffered, flat Lambert per face, numpy per triangle (~2 s per view at 450 px).
"""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw

CRAFT = Path(__file__).resolve().parents[2]
ZPAKS = CRAFT / 'zpaks'

# race -> (folder, zpak whose model_transforms.json edits the model, texture zpaks in client priority order)
RACES = {
    12: ('Worgen', 'mod-worgoblin', ('zep-skin-expansion', 'mod-worgoblin')),
}
SEXES = ('Male', 'Female')
DEFAULT_GEOSETS = {101, 201, 301, 401, 501, 702, 802, 902, 1002, 1102, 1202, 1301, 1501, 1802}   # no 1703 (DK eye glow)
VIEWS = {'front': (0.0, 0.0), 'three-quarter': (math.pi / 4, 0.0), 'side': (math.pi / 2, 0.0),
         'back': (math.pi, 0.0), 'other-side': (-math.pi / 2, 0.0), 'below': (0.0, -0.5)}

RED, ORANGE, TAN, BLUE, GREY = (220, 40, 40), (240, 120, 30), (230, 190, 140), (70, 120, 230), (130, 130, 130)


# ----------------------------------------------------------------------------- model

def _src(rel: str, zpak: str) -> Path:
    """Case-insensitive file under a zpak's source-assets."""
    root = ZPAKS / zpak / 'mpq' / 'source-assets'
    cur = root
    for part in rel.replace('\\', '/').split('/'):
        hit = next((c for c in cur.iterdir() if c.name.lower() == part.lower()), None) if cur.is_dir() else None
        if hit is None:
            raise FileNotFoundError(f'{rel} not in {root}')
        cur = hit
    return cur


def model_bytes(race: int, sex: int, lod: str = '00', source: str = 'recipe',
                recipe_override: Optional[Dict] = None) -> Tuple[bytes, bytes]:
    """(m2, skin) bytes. source: 'recipe' = source-assets with the zpak's model_transforms.json replayed in memory
    (what the next parse build ships; `recipe_override` replaces entries by key), 'parsed' = the parsed-assets copy
    (what the last build shipped), 'raw' = source-assets untouched."""
    folder, zpak, _ = RACES[race]
    stem = f'{folder}{SEXES[sex]}'
    rel_m2 = f'Character/{folder}/{SEXES[sex]}/{stem}.m2'
    rel_sk = f'Character/{folder}/{SEXES[sex]}/{stem}{lod}.skin'
    if source == 'parsed':
        p = ZPAKS / zpak / 'mpq' / 'parsed-assets'
        return (p / rel_m2.upper()).read_bytes(), (p / rel_sk.upper()).read_bytes()
    m2, sk = _src(rel_m2, zpak).read_bytes(), _src(rel_sk, zpak).read_bytes()
    if source == 'raw':
        return m2, sk
    recipes = json.loads((ZPAKS / zpak / 'model_transforms.json').read_text())
    recipes.update(recipe_override or {})
    from lib.m2_ops import apply_ops_bytes
    from lib.skin_ops import apply_ops_bytes as apply_skin_ops
    r = recipes.get(rel_m2.upper())
    if r and r.get('ops'):
        m2, _ = apply_ops_bytes(m2, r['ops'])
    r = recipes.get(rel_sk.upper())
    if r and r.get('ops'):
        sk, _ = apply_skin_ops(sk, m2, r['ops'])
    return m2, sk


class Model:
    """Vertices + one entry per drawn submesh: (triangles as global vertex ids, texture type, submesh, geoset)."""

    def __init__(self, m2: bytes, skin: bytes):
        from lib.skin_ops import _Skin
        n, o = struct.unpack_from('<II', m2, 0x50)
        self.tex_types = [struct.unpack_from('<I', m2, o + 16 * i)[0] for i in range(n)]
        n, o = struct.unpack_from('<II', m2, 0x80)
        self.lookup = struct.unpack_from(f'<{n}H', m2, o)
        n, o = struct.unpack_from('<II', m2, 0x3C)
        raw = np.frombuffer(m2, dtype=np.uint8, count=48 * n, offset=o).reshape(n, 48)
        self.pos = raw[:, 0:12].copy().view('<f4').reshape(n, 3).astype(float)
        self.uv = raw[:, 32:40].copy().view('<f4').reshape(n, 2).astype(float)
        sk = _Skin(skin)
        look = np.array(sk.lookup)
        n, o = struct.unpack_from('<II', m2, 0x70)
        blends = [struct.unpack_from('<H', m2, o + 4 * i + 2)[0] for i in range(n)]
        self.parts = []
        self.blended = set()                 # submeshes whose base pass is alpha-blended (an overlay, ACI-460)
        seen = set()
        for b in sk.batches:
            sub, combo = struct.unpack_from('<H', b, 4)[0], struct.unpack_from('<H', b, 16)[0]
            if sub in seen:
                continue                     # first batch of a submesh is its base texture
            seen.add(sub)
            s = sk.sub(sub)
            if blends[struct.unpack_from('<H', b, 10)[0]] == 2:
                self.blended.add(sub)
            t = look[np.array(sk.idx[s['istart']:s['istart'] + s['icount']]).reshape(-1, 3)]
            self.parts.append((t, self.tex_types[self.lookup[combo]], sub, s['id']))

    def shown(self, geosets: set) -> List[tuple]:
        return [p for p in self.parts if p[3] == 0 or p[3] in geosets]


def hair_geoset(race: int, sex: int, style: int) -> int:
    r = _rows(f'SELECT geoset FROM charhairgeosets WHERE race={race} AND gender={sex} AND variation={style}')
    return int(r[0][0]) if r else 1


def _rows(sql: str) -> List[List[str]]:
    """DBC rows without the leading id column the query helper needs (it keeps only rows starting with a number)."""
    from lib.display_reach import _q
    return [r[1:] for r in _q(sql.replace('SELECT ', 'SELECT -1 AS k, ', 1), dbc=True)]


# ----------------------------------------------------------------------------- textures

def _resolver(race: int):
    from lib.wardrobe.compositor import FileResolver
    _, _, tz = RACES[race]
    roots = []
    for z in tz:
        roots += [ZPAKS / z / 'mpq' / 'parsed-assets', ZPAKS / z / 'mpq' / 'source-assets']
    return FileResolver(roots)


def _section(race: int, sex: int):
    cache = {}

    def get(base: int, typ: int, colour: int):
        k = (base, typ, colour)
        if k not in cache:
            r = _rows('SELECT texture_1, texture_2, texture_3 FROM charsections WHERE race=%d AND gender=%d AND '
                         'base_section=%d AND type=%d AND color_index=%d ORDER BY id DESC LIMIT 1'
                         % (race, sex, base, typ, colour))
            cache[k] = dict(zip(('texture_1', 'texture_2', 'texture_3'),
                                [('' if c == 'NULL' else c).replace('\\\\', '\\') for c in r[0]])) if r else None
        return cache[k]
    return get


def textures(race: int, sex: int, skin: int, hair: int, face: int = 0, style: int = 0, facial: int = 0,
             facial_paint: bool = True):
    """{'bake': RGBA 512, 'hairmask': float 512x512 (alpha of the hair-colour layers on the bake),
    'extra': RGBA, 'hair': RGBA} for one appearance. facial_paint=False leaves the facial-hair (section 2)
    layer out: what the head looks like if its rows carry no texture. The hair coat (section 11) is included."""
    from lib.wardrobe.blp import read_blp
    from lib.wardrobe.compositor import REGIONS, SCALE, compose
    res, cs = _resolver(race), _section(race, sex)
    if not facial_paint:
        full = cs
        cs = lambda base, typ, colour: None if base == 2 else full(base, typ, colour)  # noqa: E731
    appearance = dict(skin_color=skin, face_type=face, hair_style=style, hair_color=hair, facial_hair=facial)
    bake, _ = compose(appearance, cs, {}, res)
    mask = Image.new('L', bake.size, 0)
    for base, typ, cols in ((2, facial, (('texture_1', 'FaceLower'), ('texture_2', 'FaceUpper'))),
                            (3, style, (('texture_2', 'FaceLower'), ('texture_3', 'FaceUpper')))):
        row = cs(base, typ, hair)
        for col, region in cols:
            p = row and row.get(col) and res.find(row[col])
            if p:
                x, y, w, h = [v * SCALE for v in REGIONS[region]]
                a = read_blp(p).convert('RGBA').resize((w, h)).getchannel('A')
                cur = mask.crop((x, y, x + w, y + h))
                mask.paste(Image.fromarray(np.maximum(np.asarray(cur), np.asarray(a))), (x, y))

    # ACI-460: the hair coat (section 11, type 0, keyed by hair colour) is a full-atlas layer over the skin. Pasted
    # over the finished bake here: its alpha only covers fur no face/underwear layer paints.
    row = cs(11, 0, hair)
    p = row and row.get('texture_1') and res.find(row['texture_1'])
    if p:
        coat = read_blp(p).convert('RGBA').resize(bake.size, Image.NEAREST)
        bake = Image.alpha_composite(bake.convert('RGBA'), coat)
        mask = Image.fromarray(np.maximum(np.asarray(mask), np.asarray(coat.getchannel('A'))))

    def load(path):
        p = path and res.find(path)
        return read_blp(p).convert('RGBA') if p else None
    s0, s3 = cs(0, 0, skin), cs(3, style, hair)
    return {'bake': bake, 'hairmask': np.asarray(mask, float) / 255,
            'extra': load(s0 and s0.get('texture_2')), 'hair': load(s3 and s3.get('texture_1'))}


# ----------------------------------------------------------------------------- render

def _sampler(img):
    if img is None:
        return None
    a = np.asarray(img.convert('RGBA'))
    h, w = a.shape[:2]

    def at(u, v):
        return a[(np.mod(v, 1.0) * h).astype(int).clip(0, h - 1), (np.mod(u, 1.0) * w).astype(int).clip(0, w - 1)]
    return at


def render(model: Model, parts: Sequence[tuple], view: str = 'front', mode: str = 'mask', tex: Optional[Dict] = None,
           size: Tuple[int, int] = (420, 460), region: str = 'head', zoom: float = 0.42,
           highlight: Optional[Callable[[int, np.ndarray], np.ndarray]] = None) -> Image.Image:
    """One view. region 'head' frames the head and shoulders, 'body' the whole model.
    highlight(sub, tri_ids) -> bool array: those triangles draw yellow (a candidate cut)."""
    yaw, pitch = VIEWS[view]
    W, H = size
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    R = np.array([[-sy, cy, 0], [0, 0, 1], [cy, sy, 0]], float)
    P = model.pos @ R.T
    P = np.stack([P[:, 0], P[:, 1] * cp - P[:, 2] * sp, P[:, 1] * sp + P[:, 2] * cp], 1)
    used = np.concatenate([p[0] for p in parts]).ravel()
    lo, hi = P[used].min(0), P[used].max(0)
    if region == 'head':
        z = model.pos[used, 2]
        top, bot = np.percentile(z, 99.8), z.min()
        c3 = np.array([0.0, 0.0, top - zoom * 0.4 * (top - bot)])
        c = R @ c3
        center = np.array([c[0], c[1] * cp - c[2] * sp])
        sc = 0.95 * H / (zoom * (top - bot))
    else:
        center = (lo[:2] + hi[:2]) / 2
        sc = 0.92 * min(W / (hi[0] - lo[0]), H / (hi[1] - lo[1]))
    X = (P[:, 0] - center[0]) * sc + W / 2
    Y = H / 2 - (P[:, 1] - center[1]) * sc
    Z = P[:, 2]
    img = np.full((H, W, 3), 40.0)
    zb = np.full((H, W), -1e9)
    light = np.array([0.3, 0.5, 0.8]) / np.linalg.norm([0.3, 0.5, 0.8])
    samp = {}
    if tex:
        samp = {1: _sampler(tex.get('bake')), 8: _sampler(tex.get('extra')), 6: _sampler(tex.get('hair'))}
        hm = tex.get('hairmask')
    for tris, ttype, sub, gid in sorted(parts, key=lambda p: p[2] in model.blended):
        over = sub in model.blended          # drawn last, on its base's own depth, mixed by the texture's alpha
        hl = highlight(sub, np.arange(len(tris))) if highlight else None
        for i, (a, b, c) in enumerate(tris):
            xs, ys = (X[a], X[b], X[c]), (Y[a], Y[b], Y[c])
            x0, x1 = max(0, int(math.floor(min(xs)))), min(W - 1, int(math.ceil(max(xs))))
            y0, y1 = max(0, int(math.floor(min(ys)))), min(H - 1, int(math.ceil(max(ys))))
            if x1 < x0 or y1 < y0:
                continue
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any():
                continue
            z = w0 * Z[a] + w1 * Z[b] + w2 * Z[c]
            reg = zb[y0:y1 + 1, x0:x1 + 1]
            m &= z > reg - (1e-6 if over else 0)
            if not m.any():
                continue
            u = w0 * model.uv[a, 0] + w1 * model.uv[b, 0] + w2 * model.uv[c, 0]
            v = w0 * model.uv[a, 1] + w1 * model.uv[b, 1] + w2 * model.uv[c, 1]
            nrm = np.cross(P[b] - P[a], P[c] - P[a])
            nn = np.linalg.norm(nrm)
            shade = 0.35 + 0.65 * abs(nrm @ light) / nn if nn > 0 else 1.0
            if hl is not None and hl[i]:
                col = np.broadcast_to(np.array((250, 230, 30), float), u.shape + (3,))
            elif mode == 'tex' and samp.get(ttype) is not None:
                px = samp[ttype](u, v).astype(float)
                if ttype in (6, 8) and not over:
                    m &= px[..., 3] > 127          # alpha-tested fur cards
                col = px[..., :3]
            else:
                base = {6: RED, 8: BLUE, 1: TAN}.get(ttype, GREY)
                col = np.broadcast_to(np.array(base, float), u.shape + (3,)).copy()
                if ttype == 1 and tex is not None and hm is not None:
                    hh, ww = hm.shape
                    k = hm[(np.mod(v, 1) * hh).astype(int).clip(0, hh - 1), (np.mod(u, 1) * ww).astype(int).clip(0, ww - 1)]
                    col = col * (1 - k[..., None]) + np.array(ORANGE, float) * k[..., None]
            if not m.any():
                continue
            if over:
                k = samp[ttype](u, v)[..., 3:].astype(float) / 255 if samp.get(ttype) else 1.0
                here = img[y0:y1 + 1, x0:x1 + 1]
                here[m] = (col * shade * k + here * (1 - k))[m]
                continue
            reg[m] = z[m]
            img[y0:y1 + 1, x0:x1 + 1][m] = (col * shade)[m]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def sheet(tiles: List[Tuple[str, Image.Image]], cols: int = 6) -> Image.Image:
    w, h = tiles[0][1].size
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new('RGB', (w * min(cols, len(tiles)), (h + 18) * rows), (25, 25, 25))
    d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(tiles):
        x, y = (i % cols) * w, (i // cols) * (h + 18)
        d.text((x + 4, y + 3), label, fill=(240, 240, 240))
        out.paste(im, (x, y + 18))
    return out


def legend(mode: str) -> str:
    return ('red = type 6 hair texture (hair colour), orange = bake texels under the facial-hair/scalp layer '
            '(hair colour), tan = bake (skin colour), blue = _Extra (skin colour)') if mode == 'mask' else \
        'real textures'


def run(race: int, sex: int, colours: Sequence[Tuple[int, int]], style: int = 0, face: int = 0,
        sources: Sequence[str] = ('recipe',), views: Sequence[str] = ('front', 'three-quarter', 'other-side', 'back'),
        modes: Sequence[str] = ('mask', 'tex'), zoom: float = 0.22, tile: int = 300,
        texture_hook: Optional[Callable[[Dict], Dict]] = None) -> Image.Image:
    """Sheet: one row per (skin, hair) pair and source; mask views first, then textured views."""
    models = {s: Model(*model_bytes(race, sex, source=s)) for s in sources}
    geosets = DEFAULT_GEOSETS | {hair_geoset(race, sex, style)}
    tiles = []
    for skin, hair in colours:
        tx = textures(race, sex, skin, hair, face=face, style=style)
        if texture_hook:
            tx = texture_hook(tx)
        for src in sources:
            m = models[src]
            for mode in modes:
                for v in views:
                    tiles.append((f'{src} {mode} {v} skin {skin} hair {hair}',
                                  render(m, m.shown(geosets), v, mode, tx, zoom=zoom, size=(tile, tile))))
    return sheet(tiles, cols=len(views) * len(modes))
