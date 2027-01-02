"""
Textured offline renders of 3D unit portraits (I-490): what PlayerModel:SetCamera(0) shows in game, without the
client.

Follows the x64 client (wowdecomp source, WowClient64 v67+) step by step:
  pose        Stand variation 0 at time 0: ZepPortraitAdvance (patch 0170) restarts Stand there and stops the clock
              (lib.portrait_camera.stand_pose, the same pose portrait-fix frames)
  camera      CSimpleModel::SetCameraByIndex(0) + the I-442 rule: slot 0, unless slot 0 is a type-1 (character
              info) camera and the camera lookup's id 0 is valid, then that one. Position/target = base + the
              camera tracks' Stand t=0 value (an animated camera, tigernohair, is taken at that frame)
  projection  CCamera::SetupWorldProjection: the M2 fov is DIAGONAL, fovy = fov / sqrt(aspect^2 + 1)
              (GxuXformCreateProjection_SG), aspect = frame width / height; up = +Z turned by the roll track;
              triangles are clipped at the camera's near plane
  geosets     CreatureDisplayInfo.creature_geoset_data: 0 = every geoset; nibble k = group k+1, value v = geoset
              (k+1)*100+v, a variant the mesh lacks draws nothing for that group; a 0 nibble leaves its group whole
  batches     skin 00. A material-layer follower that shares batch[i - layer]'s material is never drawn; a batch
              whose texture weight or colour alpha is 0 at Stand t=0 is not drawn; a transparency-lookup index
              past the table draws at 1.0
  textures    type 0 = the file named in the M2; 11-13 = the display's texture_variation_1..3 (in the model's
              folder). A palettised BLP with alpha depth 0 is opaque
  blending    material mode -> GX blend by M2Scene.cpp s_blendModes[0] = {0, 1, 2, 10, 3, 4, 5}: 0 opaque, 1 alpha
              key at 224/255 x alpha (128/255 for models in Zeppelin\\M2AlphaKey.txt: the client's default
              m2AlphaKey 1), 2 alpha, 3 NoAlphaAdd, 4 Add (x alpha), 5 Mod, 6 Mod2x - NOT the raw mode numbers; material flags 0x1 unlit,
              0x4 two-sided, 0x10 no depth write; translucent batches after opaque ones, by priority plane

Not drawn: particles and ribbons (none has spawned at the freeze), attached models (weapons, helmets),
texture animation, a batch's second texture (environment maps). Lighting is an approximation (ambient plus one
light from above the viewer): judge framing and textures from these renders, not shading.
Character-model displays (extended display info): the NPC's baked body, hair, facial-hair and ear geosets and hair
colour are drawn (character_look); worn helmets, shoulders and capes are not (attached models), so a helmet that
hides hair still shows the hair. Judge framing from them.
"""

from __future__ import annotations

import io
import math
import re
import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from lib import portrait_camera as pc

STOCK_ALPHA_REF = 224 / 255
RETAIL_ALPHA_REF = 128 / 255
BG = (0.10, 0.12, 0.30)          # the portrait-sheet backdrop: renders compare 1:1 with its tiles
MISSING = (1.0, 0.0, 1.0)        # a texture that could not be read draws magenta (and is reported)
SUPERSAMPLE = 3

Reader = Callable[[str], Optional[bytes]]


@dataclass
class RenderInfo:
    camera_index: Optional[int] = None
    fov: float = 0.0
    aspect: float = 1.0
    batches: int = 0
    drawn: int = 0
    textures: Dict[str, str] = field(default_factory=dict)   # texture path -> 'ok' | 'missing' | 'error: ...'
    notes: List[str] = field(default_factory=list)

    @property
    def missing(self) -> List[str]:
        return [k for k, v in self.textures.items() if v != 'ok']


# --------------------------------------------------------------------------------------------- M2 / skin data

def _u(fmt, d, o):
    return struct.unpack_from(fmt, d, o)


def stand_sequence(d) -> Optional[int]:
    """Index of Stand variation 0 as the client plays it: the animation lookup's entry for id 0, then its
    variationNext chain (+60)."""
    ns, os_ = _u('<II', d, 0x1C)
    nl, ol = _u('<II', d, 0x24)
    k = _u('<h', d, ol)[0] if nl else -1
    seen = []
    while 0 <= k < ns and k not in seen:
        seen.append(k)
        sid, var = _u('<HH', d, os_ + pc.SEQ_STRIDE * k)
        if sid == 0 and var == 0:
            return k
        k = _u('<h', d, os_ + pc.SEQ_STRIDE * k + 60)[0]
    for i in range(ns):
        if _u('<HH', d, os_ + pc.SEQ_STRIDE * i) == (0, 0):
            return i
    return None


class Track:
    """M2Track (v264, 20 bytes) values at Stand t=0: the first key of the sequence's (or global sequence's) list."""

    def __init__(self, d, seq: Optional[int], ext: Optional[bytes]):
        self.d, self.seq, self.ext = d, seq, ext
        ns, os_ = _u('<II', d, 0x1C)
        self.internal = seq is not None and bool(_u('<I', d, os_ + pc.SEQ_STRIDE * seq + 12)[0] & 0x20)

    def first(self, at: int, fmt: str):
        d = self.d
        _interp, gs = _u('<Hh', d, at)
        _nts, _ots, nv, ov = _u('<IIII', d, at + 4)
        if gs < 0 and self.seq is None:
            return None
        idx = 0 if gs >= 0 else self.seq
        if idx >= nv:
            return None
        n2, o2 = _u('<II', d, ov + 8 * idx)
        if not n2:
            return None
        src = d
        if gs < 0 and not self.internal:
            if self.ext is None:
                return None
            src = memoryview(self.ext)
        try:
            return _u(fmt, src, o2)
        except struct.error:
            return None


def portrait_camera_index(d) -> Optional[int]:
    """The camera CSimpleModel::SetCameraByIndex(0) uses (I-442 rule)."""
    nc, oc = _u('<II', d, 0x110)
    nl, ol = _u('<II', d, 0x118)
    if not nc:
        return None
    t0 = _u('<I', d, oc)[0]
    if t0 == 1 and nl:
        k = _u('<H', d, ol)[0]
        if k != 0xFFFF and k < nc:
            return k
    return 0


@dataclass
class View:
    pos: np.ndarray
    f: np.ndarray
    r: np.ndarray
    u: np.ndarray
    near: float
    tx: float
    ty: float


def camera_view(d, tr: Track, index: int, aspect: float, override=None) -> Tuple[View, float]:
    """(view, fov) of camera `index` at Stand t=0. override = portrait_camera.Camera to use instead (a candidate)."""
    ver = _u('<I', d, 4)[0]
    nc, oc = _u('<II', d, 0x110)
    c = oc + index * (100 if ver <= 264 else 116)
    roll = 0.0
    if override is not None:
        pos, tgt, fov, near = np.array(override.pos), np.array(override.target), override.fov, override.near
    elif ver <= 264:
        _t, fov, _far, near = _u('<Ifff', d, c)
        pos = np.array(_u('<3f', d, c + 36), float)
        tgt = np.array(_u('<3f', d, c + 68), float)
        dp = tr.first(c + 16, '<3f')       # spline keys: value, in tangent, out tangent
        dt = tr.first(c + 48, '<3f')
        rl = tr.first(c + 80, '<f')
        pos = pos + (np.array(dp) if dp else 0)
        tgt = tgt + (np.array(dt) if dt else 0)
        roll = rl[0] if rl else 0.0
    else:
        _t, _far, near = _u('<Iff', d, c)
        pos = np.array(_u('<3f', d, c + 32), float)
        tgt = np.array(_u('<3f', d, c + 64), float)
        fov = pc._track_first_float(d, c + 96) or pc.DEFAULT_FOV
    f = (tgt - pos) / (np.linalg.norm(tgt - pos) or 1.0)
    up = np.array([0.0, -math.sin(roll), math.cos(roll)])   # CCamera up with m_rotation 0
    r = np.cross(f, up)
    r /= (np.linalg.norm(r) or 1.0)
    u = np.cross(r, f)
    fovy = fov / math.sqrt(aspect * aspect + 1.0)
    ty = math.tan(fovy / 2)
    return View(pos, f, r, u, max(near, 1e-4), ty * aspect, ty), fov


def skin_data(skin: bytes):
    ni, oi, nt, ot = _u('<IIII', skin, 4)
    ns, os_ = _u('<II', skin, 28)
    nb, ob = _u('<II', skin, 36)
    idx = np.frombuffer(skin, '<u2', ni, oi).astype(np.int64)
    tri = np.frombuffer(skin, '<u2', nt, ot).astype(np.int64)
    subs = []
    for i in range(ns):
        sid, lvl, _vs, _vc, ist, icnt = _u('<6H', skin, os_ + 48 * i)
        subs.append((sid, ist + (lvl << 16), icnt))
    batches = []
    for i in range(nb):
        b = ob + 24 * i
        flags, prio = _u('<Bb', skin, b)
        sub, = _u('<H', skin, b + 4)
        color, = _u('<h', skin, b + 8)
        mat, layer, tcount, tcombo, tcoord, wcombo = _u('<6H', skin, b + 10)
        batches.append(dict(flags=flags, prio=prio, sub=sub, color=color, mat=mat, layer=layer, tcount=tcount,
                            tcombo=tcombo, tcoord=tcoord, wcombo=wcombo))
    return idx, tri, subs, batches


def geoset_filter(data: int, sub_ids: List[int]) -> Callable[[int], bool]:
    """Which submesh ids a creature display draws (memory reference_creature_geoset_data_semantics)."""
    if not data:
        return lambda sid: True
    want = {}
    for k in range(8):
        v = (data >> (4 * k)) & 0xF
        if v:
            want[k + 1] = (k + 1) * 100 + v
    return lambda sid: (sid // 100) not in want or sid == want[sid // 100]


def character_geoset_filter(sub_ids: List[int]) -> Callable[[int], bool]:
    """A player model with no customisation: skin 0, the first hairstyle (lowest id 1..99 present), and each
    other group's 1 (x01: facial hair / ears / bare hands, feet, legs ...). Drawing every submesh shows every
    hairstyle at once. 21xx = the body of a cut character (ACF-230G gnomes), which always draws."""
    hair = min((i for i in sub_ids if 0 < i < 100), default=None)
    return lambda sid: sid == 0 or sid == hair or (sid >= 100 and sid % 100 == 1) or sid // 100 == 21


def character_look(extra_id: int) -> dict:
    """CreatureDisplayInfoExtra -> dict(geosets = {group: submesh id}, tex = {M2 texture type: path}) for render()."""
    from lib.display_reach import _q

    def path(x):
        return (x or '').replace('\\\\', '/').replace('\\', '/').lower()
    e = _q(f"SELECT race, gender, skin_color, hair_style, hair_color, facial_hair, texture "
           f"FROM creaturedisplayinfoextra WHERE id = {int(extra_id)}", dbc=True)
    if not e:
        raise LookupError(f'extended display info {extra_id}: no row')
    race, sex, skin, hair, hcol, facial = (int(x or 0) for x in e[0][:6])
    who = f'race = {race} AND gender = {sex}'
    h = _q(f"SELECT id, geoset FROM charhairgeosets WHERE {who} AND variation = {hair}", dbc=True)
    f = _q(f"SELECT race, geoset_1, geoset_2, geoset_3 FROM characterfacialhairstyles WHERE {who} "
           f"AND variation_id = {facial}", dbc=True)
    sk = _q(f"SELECT id, texture_1, texture_2 FROM charsections WHERE {who} AND base_section = 0 "
            f"AND color_index = {skin} ORDER BY id DESC LIMIT 1", dbc=True)
    ht = _q(f"SELECT id, texture_1 FROM charsections WHERE {who} AND base_section = 3 AND type = {hair} "
            f"AND color_index = {hcol} ORDER BY id DESC LIMIT 1", dbc=True)
    f = [int(x or 0) for x in f[0][1:]] if f else [0, 0, 0]
    bake = path(e[0][6])
    return dict(geosets={0: int(h[0][1]) if h else 1, 1: 100 + max(f[0], 1), 3: 300 + max(f[1], 1),
                         2: 200 + max(f[2], 1), 7: 702},
                tex={1: 'textures/bakednpctextures/' + bake if bake else path(sk[0][1]) if sk else '',
                     6: path(ht[0][1]) if ht else '', 8: path(sk[0][2]) if sk else ''})


def load_blp(data: bytes) -> np.ndarray:
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    if data[:4] == b'BLP2' and data[8] == 1 and data[9] == 0:   # palettised, alpha depth 0: the client draws opaque
        im = im.convert('RGB')
    return np.asarray(im.convert('RGBA'), np.float32) / 255.0


def sample(tex: np.ndarray, u: np.ndarray, v: np.ndarray, wrap_u: bool, wrap_v: bool) -> np.ndarray:
    """Bilinear sample, (n, 4)."""
    h, w = tex.shape[:2]
    x = u * w - 0.5
    y = v * h - 0.5
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = (x - x0)[:, None].astype(np.float32)
    fy = (y - y0)[:, None].astype(np.float32)

    def ix(a, n, wrap):
        return np.mod(a, n) if wrap else np.clip(a, 0, n - 1)
    xa, xb = ix(x0, w, wrap_u), ix(x0 + 1, w, wrap_u)
    ya, yb = ix(y0, h, wrap_v), ix(y0 + 1, h, wrap_v)
    top = tex[ya, xa] * (1 - fx) + tex[ya, xb] * fx
    bot = tex[yb, xa] * (1 - fx) + tex[yb, xb] * fx
    return top * (1 - fy) + bot * fy


# --------------------------------------------------------------------------------------------- rasteriser

class Target:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.color = np.empty((h, w, 3), np.float32)
        self.color[:] = BG
        self.depth = np.full((h, w), np.inf, np.float32)
        self.cover = np.zeros((h, w), np.float32)


def _clip_near(P: np.ndarray, A: np.ndarray, near: float):
    """Clip a triangle (camera-space points (3, 3) with z = depth, attributes (3, k)) at z >= near -> list of
    triangles."""
    poly = list(zip(P, A))
    out = []
    for i in range(len(poly)):
        (p, a), (q, b) = poly[i], poly[(i + 1) % len(poly)]
        pin, qin = p[2] >= near, q[2] >= near
        if pin:
            out.append((p, a))
        if pin != qin:
            t = (near - p[2]) / (q[2] - p[2])
            out.append((p + (q - p) * t, a + (b - a) * t))
    return [(np.array([out[0][0], out[k][0], out[k + 1][0]]), np.array([out[0][1], out[k][1], out[k + 1][1]]))
            for k in range(1, len(out) - 1)]


def draw_batch(tg: Target, view: View, P: np.ndarray, attrs: np.ndarray, tris: np.ndarray, tex: Optional[np.ndarray],
               wrap: Tuple[bool, bool], mode: int, alpha: float, rgb: np.ndarray, unlit: bool, two_sided: bool,
               zwrite: bool, alpha_ref: float):
    """P = camera-space points (n, 3) (x right, y up, z depth); attrs = (n, 3): u, v, light."""
    W, H = tg.w, tg.h
    for t in tris:
        Pt, At = P[t], attrs[t]
        if (Pt[:, 2] < view.near).all():
            continue
        parts = [(Pt, At)] if (Pt[:, 2] >= view.near).all() else _clip_near(Pt, At, view.near)
        for Q, B in parts:
            if not np.isfinite(Q).all():        # a degenerate bone matrix (inf/NaN vertex): the GPU drops it too
                continue
            z = Q[:, 2]
            sx = (Q[:, 0] / (z * view.tx) + 1) * 0.5 * W
            sy = (1 - Q[:, 1] / (z * view.ty)) * 0.5 * H
            if not (np.isfinite(sx).all() and np.isfinite(sy).all()):
                continue                        # degenerate bone: vertex projects to infinity, the GPU drops it
            area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
            if abs(area) < 1e-9:
                continue
            if not two_sided and area > 0:      # the M2 front face winds clockwise on screen (y down)
                continue
            x0, x1 = max(int(math.floor(sx.min())), 0), min(int(math.ceil(sx.max())), W - 1)
            y0, y1 = max(int(math.floor(sy.min())), 0), min(int(math.ceil(sy.max())), H - 1)
            if x0 > x1 or y0 > y1:
                continue
            xs = np.arange(x0, x1 + 1, dtype=np.float64) + 0.5
            ys = np.arange(y0, y1 + 1, dtype=np.float64)[:, None] + 0.5
            w0 = ((sx[1] - xs) * (sy[2] - ys) - (sx[2] - xs) * (sy[1] - ys)) / area
            w1 = ((sx[2] - xs) * (sy[0] - ys) - (sx[0] - xs) * (sy[2] - ys)) / area
            w2 = 1 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not inside.any():
                continue
            iz = 1 / z
            izp = w0 * iz[0] + w1 * iz[1] + w2 * iz[2]
            depth = 1 / izp
            m = inside & (depth < tg.depth[y0:y1 + 1, x0:x1 + 1])
            if not m.any():
                continue
            yy, xx = np.nonzero(m)
            a0, a1, a2 = w0[m] * iz[0] / izp[m], w1[m] * iz[1] / izp[m], w2[m] * iz[2] / izp[m]
            att = a0[:, None] * B[0] + a1[:, None] * B[1] + a2[:, None] * B[2]
            if tex is not None:
                s = sample(tex, att[:, 0], att[:, 1], *wrap)
            else:
                s = np.tile(np.array([*MISSING, 1.0], np.float32), (len(yy), 1))
            col = s[:, :3] * rgb[None, :]
            if not unlit:
                col = col * att[:, 2:3]
            a = s[:, 3] * alpha
            gy, gx = yy + y0, xx + x0
            if mode in (0, 1):
                keep = np.ones(len(a), bool) if mode == 0 else a >= alpha_ref * alpha
                gy, gx, col, dep = gy[keep], gx[keep], col[keep], depth[m][keep]
                tg.color[gy, gx] = np.clip(col, 0, 1)
                tg.cover[gy, gx] = 1
                if zwrite:
                    tg.depth[gy, gx] = dep
                continue
            dst = tg.color[gy, gx]
            # material mode -> GX blend (M2Scene.cpp s_blendModes[0] = {0, 1, 2, 10, 3, 4, 5}):
            # 3 NoAlphaAdd (one, one), 4 Add (srcAlpha, one), 5 Mod (dstColor, zero), 6 Mod2x (dstColor, srcColor)
            if mode == 3:
                out = dst + col
            elif mode == 4:
                out = dst + col * a[:, None]
            elif mode == 5:
                out = dst * col
            elif mode == 6:
                out = dst * col * 2
            else:
                out = col * a[:, None] + dst * (1 - a[:, None])
            tg.color[gy, gx] = np.clip(out, 0, 1)
            tg.cover[gy, gx] = np.maximum(tg.cover[gy, gx], np.clip(a, 0, 1))
            if zwrite and mode == 2:
                tg.depth[gy, gx] = np.where(a > 0.99, depth[m], tg.depth[gy, gx])


# --------------------------------------------------------------------------------------------- render

def render(m2: bytes, skin: bytes, read: Reader, model_path: str, skins: List[str], geoset_data: int = 0,
           size: Tuple[int, int] = (120, 120), anim_loader=None, retail_alpha_key: bool = False,
           camera=None, ss: int = SUPERSAMPLE, look: Optional[dict] = None):
    """(PIL RGB image, RenderInfo). model_path = the client path (lower case, '/'); skins = the display's three
    texture variation names (file names without extension, in the model's folder; '' = none).
    look = character_look() of a character-model display.
    camera = a portrait_camera.Camera to look through instead of the file's (a candidate fix)."""
    from PIL import Image
    d = pc._body(m2)
    info = RenderInfo()
    seq = stand_sequence(d)
    ext = None
    if seq is not None:
        ns, os_ = _u('<II', d, 0x1C)
        if not _u('<I', d, os_ + pc.SEQ_STRIDE * seq + 12)[0] & 0x20 and anim_loader:
            ext = anim_loader(0, _u('<H', d, os_ + pc.SEQ_STRIDE * seq + 2)[0])
    tr = Track(d, seq, ext)
    ci = portrait_camera_index(d)
    if ci is None and camera is None:
        info.notes.append('no camera: the client draws nothing')
        return Image.new('RGB', size, tuple(int(c * 255) for c in BG)), info
    W, H = size[0] * ss, size[1] * ss
    info.aspect = size[0] / size[1]
    view, info.fov = camera_view(d, tr, ci or 0, info.aspect, override=camera)
    info.camera_index = None if camera is not None else ci

    pose = pc.stand_pose(m2, anim_loader, t=0.0)
    if pose.note:
        info.notes.append(pose.note)
    nv, ov = _u('<II', d, 0x3C)
    vt = np.dtype([('p', '<f4', 3), ('w', 'u1', 4), ('b', 'u1', 4), ('n', '<f4', 3), ('uv', '<f4', 2), ('uv2', '<f4', 2)])
    V = np.frombuffer(bytes(d[ov:ov + 48 * nv]), vt)
    pos = np.array(pose.verts, np.float64)
    nb = len(pose.mats)
    mats = np.array(pose.mats, np.float64) if nb else np.zeros((0, 4, 4))
    w = V['w'].astype(np.float64)
    bi = V['b'].astype(np.int64)
    tot = w.sum(1)
    valid = (tot > 0) & np.all((bi < nb) | (w == 0), axis=1)
    nrm = V['n'].astype(np.float64)
    if nb:
        R = np.zeros((nv, 3, 3))
        for k in range(4):
            sel = valid & (w[:, k] > 0)
            R[sel] += mats[np.clip(bi[sel, k], 0, nb - 1), :3, :3] * (w[sel, k] / tot[sel])[:, None, None]
        nrm = np.where(valid[:, None], np.einsum('nij,nj->ni', R, nrm), nrm)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)

    rel = pos - view.pos
    P = np.stack([rel @ view.r, rel @ view.u, rel @ view.f], 1)
    L = -view.f * 0.75 + view.u * 0.55 - view.r * 0.35
    L /= np.linalg.norm(L)
    light = np.clip(0.45 + 0.75 * np.clip(nrm @ L, 0, None), 0, 1.25)

    # texture table
    ntx, otx = _u('<II', d, 0x50)
    folder = model_path.rsplit('/', 1)[0] + '/' if '/' in model_path else ''
    textures = []
    for i in range(ntx):
        ttype, tflags, nn, on = _u('<IIII', d, otx + 16 * i)
        name = bytes(d[on:on + nn]).split(b'\0')[0].decode('latin-1').replace('\\', '/').lower() if nn else ''
        if ttype == 0:
            path = name
        elif 11 <= ttype <= 13:
            s = skins[ttype - 11] if ttype - 11 < len(skins) else ''
            path = (folder + s + '.blp') if s else ''
        elif look and look['tex'].get(ttype):
            path = look['tex'][ttype]
        else:
            path = ''
            info.notes.append(f'texture {i}: type {ttype} (character texture) not drawn')
        textures.append((path, bool(tflags & 1), bool(tflags & 2)))
    cache: Dict[str, Optional[np.ndarray]] = {}

    def tex_of(path):
        if not path:
            return None
        if path not in cache:
            data = read(path)
            if data is None:
                cache[path] = None
                info.textures[path] = 'missing'
            else:
                try:
                    cache[path] = load_blp(data)
                    info.textures[path] = 'ok'
                except Exception as e:   # noqa: BLE001 - reported, drawn magenta
                    cache[path] = None
                    info.textures[path] = f'error: {e}'
        return cache[path]

    def lookup(off, k):
        n, o = _u('<II', d, off)
        return _u('<H', d, o + 2 * k)[0] if k < n else None

    nmat, omat = _u('<II', d, 0x70)
    ncol, ocol = _u('<II', d, 0x48)
    nw, ow = _u('<II', d, 0x58)
    idx, tri, subs, batches = skin_data(skin)
    show = (character_geoset_filter([s[0] for s in subs]) if model_path.lower().startswith('character/')
            else geoset_filter(geoset_data, [s[0] for s in subs]))
    if look:
        show = lambda sid: sid == 0 or sid // 100 == 21 or sid == (    # noqa: E731
            look['geosets'].get(sid // 100, sid // 100 * 100 + 1))
    info.batches = len(batches)
    order = []
    for i, b in enumerate(batches):
        if b['sub'] >= len(subs) or not show(subs[b['sub']][0]):
            continue
        if b['layer'] > 0 and i - b['layer'] >= 0 and batches[i - b['layer']]['mat'] == b['mat']:
            continue
        mflags, mode = _u('<HH', d, omat + 4 * b['mat']) if b['mat'] < nmat else (0, 0)
        alpha, rgb = 1.0, np.ones(3, np.float32)
        wi = lookup(0x90, b['wcombo'])
        if wi is not None and wi < nw:
            v = tr.first(ow + 20 * wi, '<h')
            if v is not None:
                alpha *= max(v[0], 0) / 32767
        if 0 <= b['color'] < ncol:
            cv = tr.first(ocol + 40 * b['color'], '<3f')
            av = tr.first(ocol + 40 * b['color'] + 20, '<h')
            if cv is not None:
                rgb = np.array(cv, np.float32)
            if av is not None:
                alpha *= max(av[0], 0) / 32767
        if alpha <= 0:
            continue
        order.append((0 if mode in (0, 1) else 1, b['prio'] if mode not in (0, 1) else 0, i, b, mflags, mode, alpha, rgb))
    order.sort(key=lambda o: (o[0], o[1], o[2]))

    tg = Target(W, H)
    alpha_ref = RETAIL_ALPHA_REF if retail_alpha_key else STOCK_ALPHA_REF
    for _pass, _prio, i, b, mflags, mode, alpha, rgb in order:
        _sid, ist, icnt = subs[b['sub']]
        t = idx[tri[ist:ist + icnt]].reshape(-1, 3)
        tl = lookup(0x80, b['tcombo'])
        path, wu, wv = textures[tl] if tl is not None and tl < len(textures) else ('', True, True)
        tex = tex_of(path)
        if tex is None and not path:
            tex = np.ones((1, 1, 4), np.float32) * 0.6
        uvk = lookup(0x88, b['tcoord'])
        uv = V['uv2'] if uvk == 1 else V['uv']
        attrs = np.concatenate([uv.astype(np.float64), light[:, None]], 1)
        draw_batch(tg, view, P, attrs, t, tex, (wu, wv), mode, alpha, rgb, bool(mflags & 1), bool(mflags & 4),
                   not mflags & 0x10, alpha_ref)
        info.drawn += 1
    img = Image.fromarray((np.clip(tg.color, 0, 1) * 255).astype(np.uint8), 'RGB')
    if ss > 1:
        img = img.resize(size, Image.LANCZOS)
    return img, info


# --------------------------------------------------------------------------------------------- shipped files

class Files:
    """Files as the client loads them: enabled zpaks' parsed-assets in patch order (later wins), then STOCK.
    Only files the served MPQ of the zpak's letter really packs count (`_winning_m2_files(shipped=True)`)."""

    def __init__(self, overlay: Optional[Path] = None):
        """overlay = a folder of files at their client paths (any case; `portrait-fix --out`) that win over
        everything: candidate fixes render without a build."""
        from commands.model import _winning_m2_files
        self.win = _winning_m2_files(('.m2', '.skin', '.anim', '.blp', '.txt'), shipped=True)
        self.overlay: Dict[str, Path] = {}
        if overlay:
            for f in Path(overlay).rglob('*'):
                if f.is_file():
                    self.overlay[f.relative_to(overlay).as_posix().lower()] = f
        self._alpha = None

    def path(self, logical: str) -> Optional[Path]:
        from lib.model_sources import stock_asset
        k = logical.replace('\\', '/').lower()
        if k in self.overlay:
            return self.overlay[k]
        if k in self.win:
            return self.win[k][1]
        return stock_asset(k)

    def source(self, logical: str) -> str:
        k = logical.replace('\\', '/').lower()
        if k in self.overlay:
            return 'overlay'
        return self.win[k][0] if k in self.win else 'STOCK'

    def read(self, logical: str) -> Optional[bytes]:
        p = self.path(logical)
        return p.read_bytes() if p else None

    def retail_alpha_key(self, model_path: str) -> bool:
        if self._alpha is None:
            data = self.read('zeppelin/m2alphakey.txt') or b''
            self._alpha = {ln.strip().replace('\\', '/').lower() for ln in data.decode('latin-1').splitlines()
                           if ln.strip() and not ln.startswith('#')}
        return model_path.lower() in self._alpha


def display_row(display_id: int) -> dict:
    from lib.display_reach import _q
    r = _q(f"SELECT d.id, m.model_path, d.texture_variation_1, d.texture_variation_2, d.texture_variation_3, "
           f"d.creature_geoset_data, d.extended_display_info_id FROM creaturedisplayinfo d "
           f"JOIN creaturemodeldata m ON m.id = d.model_id WHERE d.id = {int(display_id)}", dbc=True)
    if not r:
        raise LookupError(f'display {display_id}: no CreatureDisplayInfo row')
    r = r[0]
    model = r[1].replace('\\\\', '/').replace('\\', '/').lower()
    model = re.sub(r'\.md[xl]$', '.m2', model)
    return dict(id=int(r[0]), model=model, skins=[(x or '').lower() for x in r[2:5]],
                geoset=int(r[5] or 0), extra=int(r[6] or 0))


def displays_for_model(model: str) -> List[int]:
    """CreatureDisplayInfo ids drawing `model` (lowest first)."""
    from lib.display_reach import _q
    want = model.replace('\\', '/').lower()
    ids = []
    for mid, path in _q('SELECT id, model_path FROM creaturemodeldata', dbc=True):
        p = re.sub(r'\.md[xl]$', '.m2', path.replace('\\\\', '/').replace('\\', '/').lower())
        if p == want:
            ids.append(int(mid))
    if not ids:
        return []
    rows = _q(f"SELECT id FROM creaturedisplayinfo WHERE model_id IN ({','.join(map(str, ids))}) "
              f"AND (extended_display_info_id IS NULL OR extended_display_info_id = 0) ORDER BY id", dbc=True)
    return [int(r[0]) for r in rows]


def render_display(files: Files, display_id: Optional[int] = None, model: Optional[str] = None,
                   size=(120, 120), m2_override: Optional[bytes] = None, camera=None):
    """Render a creature display (or a model path, through its lowest display for skins).
    m2_override = candidate M2 bytes (a portrait-fix output) drawn in place of the shipped file."""
    if display_id is None:
        ids = displays_for_model(model)
        row = display_row(ids[0]) if ids else dict(id=None, model=model.lower(), skins=['', '', ''], geoset=0, extra=0)
    else:
        row = display_row(display_id)
    mp = row['model']
    m2 = m2_override if m2_override is not None else files.read(mp)
    if m2 is None:
        raise LookupError(f'{mp}: not found in the zpaks or STOCK')
    skin = files.read(mp[:-3] + '00.skin')
    if skin is None:
        raise LookupError(f'{mp}: no 00.skin')
    img, info = render(m2, skin, files.read, mp, row['skins'], row['geoset'], size,
                       anim_loader=lambda a, v: files.read(re.sub(r'\.m2$', f'{a:04d}-{v:02d}.anim', mp)),
                       retail_alpha_key=files.retail_alpha_key(mp), camera=camera,
                       look=character_look(row['extra']) if row['extra'] else None)
    return img, info, row


def coverage(img, bg=BG, tol: int = 18) -> np.ndarray:
    """Model pixels of a tile on the BG backdrop (a client portrait-sheet crop or a render): bool (h, w)."""
    a = np.asarray(img.convert('RGB'), np.int16)
    ref = np.array([round(c * 255) for c in bg], np.int16)
    return np.abs(a - ref).max(2) > tol


def iou(a: np.ndarray, b: np.ndarray) -> float:
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0
