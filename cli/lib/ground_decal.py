"""Flat ground pictures (decals) for boss mechanics: pools, danger rings, burning ground (ACI-569).

A decal is a four-corner M2 whose batch carries flag 0x4: the client projects its texture onto the
terrain and WMO floor under it (CM2SceneRender::DrawBatchProj, +-2 yd in height). Stock spell pools do
the same, but add bright emitters that turn into a white-out when several lie on one spot.

Rules that are easy to miss:
* The client skips projected batches while the CVar projectedTextures is 0 (its default!) unless the
  SPELL has attributes_ex_5 0x40000000 (ALWAYS_SHOW_GROUND_TEXTURE). Always set it on the aura or cast.
* Everything here blends with alpha (2), never additive: stacked copies settle on the texture's own
  colour, they do not add up to white.
* Overlapping pictures at the same depth are drawn in memory-address order (CM2Scene::SortTransparent), so an
  opaque one may cover any other. To change a zone's look, remove the old aura; never add the new picture on top.
* Sizes are real yards: give the SpellVisualEffectName row scale 1 and min = max allowed scale 1, so the
  caster's own scale does not change them.
* The texture needs a transparent border: outside the quad its edge pixels are stretched.

Binaries are gitignored; ground_decals.json in the zpak is the source (`zep build ground-decal`).
"""
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from lib.wardrobe.blp import read_blp, write_blp_dxt

STOCK = Path('Asset Library/STOCK/files')            # under Zeppelin-Tools
QUAD = STOCK / 'common-2/SPELLS/AcidBurn_Black.m2'   # quad + 3 emitters (dropped)
QUAD_SKIN = STOCK / 'common-2/SPELLS/AcidBurn_Black00.skin'
FIRE = STOCK / 'patch/SPELLS/Archimonde_Fire.m2'     # emitter 3 = flame licks (4x4 sheet)
FLAMES = STOCK / 'patch/ITEM/OBJECTCOMPONENTS/WEAPON/FLAMELICKSMALL.BLP'
FIRE_EMITTER = 3
STRIDE = 476                                         # M2ParticleOld, v264
P_TRACKS = {'speed': 0x34, 'speed_var': 0x48, 'spread': 0x5C, 'hrange': 0x70, 'gravity': 0x84, 'life': 0x98,
            'rate': 0xB0, 'length': 0xC8, 'width': 0xDC, 'zsource': 0xF0, 'enabled': 0x1C8}
P_FBLOCKS = {'colour': 0x104, 'alpha': 0x114, 'scale': 0x124, 'head': 0x13C, 'tail': 0x14C}


def _noise(n, cells, seed):
    """Smooth value noise 0..1, n x n."""
    g = np.random.default_rng(seed).random((cells, cells)).astype(np.float32)
    a = np.asarray(Image.fromarray(g, 'F').resize((n, n), Image.BICUBIC))
    return np.clip(a, 0, 1)


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _polar(n, half):
    c = (np.arange(n) + .5) / n * 2 * half - half
    x, y = np.meshgrid(c, c)
    return np.hypot(x, y), np.arctan2(y, x)


def _wobble(ang, seed, amount):
    r = np.random.default_rng(seed)
    return sum(amount / k * np.sin(k * ang + r.uniform(0, 6.28)) for k in (2, 3, 5, 7, 11))


def _rgba(rgb, a):
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 1) * 255]).astype(np.uint8), 'RGBA')


def paint_pool(n, half, radius, seed=1, **_):
    """Black oil: near-opaque body, irregular rim, dull blue-violet sheen so it reads on a dark floor."""
    r, ang = _polar(n, half)
    edge = radius + _wobble(ang, seed, .35)
    a = .93 * (1 - _smooth(r, edge - .22, edge + .06))
    sheen = _smooth(_noise(n, 7, seed + 1) * .6 + _noise(n, 15, seed + 2) * .4, .52, .74)
    hue = _noise(n, 5, seed + 3)[..., None]
    tint = hue * np.array([96, 74, 128]) + (1 - hue) * np.array([58, 96, 118])
    rgb = np.array([9, 8, 11]) + sheen[..., None] * tint * .75
    rim = np.exp(-((r - (edge - .3)) / .11) ** 2)[..., None]
    return _rgba(rgb + rim * np.array([92, 88, 104]), a)


def paint_burning(n, half, radius, seed=1, **_):
    """The same pool on fire: orange veins and rim over a charred, half-transparent body."""
    r, ang = _polar(n, half)
    edge = radius + _wobble(ang, seed, .35)
    inside = 1 - _smooth(r, edge - .35, edge + .06)
    v = np.abs(_noise(n, 11, seed + 5) * .6 + _noise(n, 23, seed + 6) * .4 - .5)
    veins = 1 - _smooth(v, .0, .10)
    rim = np.exp(-((r - (edge - .35)) / .28) ** 2)
    hot = np.clip(veins * .85 + rim, 0, 1)
    h = hot[..., None]
    rgb = (1 - h) * np.array([70, 20, 5]) + h * np.array([255, 128, 22])
    return _rgba(rgb, inside * (.45 + .5 * hot))


def paint_sawring(n, half, radius, teeth=40, **_):
    """Danger ring: a red band of slanted saw teeth whose points end exactly at `radius`, faint red fill."""
    r, ang = _polar(n, half)
    ph = (ang / (2 * math.pi) * teeth) % 1.0
    tip = radius - .75 * ph                          # slanted tooth: full length, then falling back
    band = _smooth(r, radius - 1.35, radius - 1.2) * (1 - _smooth(r, tip - .04, tip + .04))
    line = np.exp(-((r - (radius - 1.3)) / .07) ** 2)
    fill = .10 + .16 * _smooth(r, radius * .35, radius - 1.2)
    fill = fill * (1 - _smooth(r, radius - 1.3, radius - 1.2))
    a = np.maximum(np.maximum(.88 * band, .95 * line), fill)
    k = np.maximum(band * _smooth(r, radius - 1.3, radius), line)[..., None]
    return _rgba((1 - k) * np.array([205, 22, 10]) + k * np.array([255, 110, 40]), a)


PAINT = {'pool': paint_pool, 'burning': paint_burning, 'sawring': paint_sawring}


def flame_sheet(tools):
    """Stock flame licks as an alpha-blended sheet: brightness -> alpha, colour kept orange."""
    im = np.asarray(read_blp(tools / FLAMES)).astype(np.float32)
    lum = im[..., :3].max(axis=2)
    a = np.clip(lum / 200, 0, 1)
    k = (lum / 255)[..., None]
    rgb = (1 - k) * np.array([225, 60, 8]) + k * np.array([255, 178, 60])
    im = Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8), 'RGBA')
    return im.resize((256, 256), Image.LANCZOS)


def _pad(d):
    while len(d) % 16:
        d.append(0)
    return len(d)


def _string(d, s):
    at = _pad(d)
    d += s.encode('latin1') + b'\0'
    return len(s) + 1, at


def _quat(q):
    out = []
    for v in q:
        i = round(v * 32767)
        out.append(i - 32768 if i > 0 else i + 32767)
    return struct.pack('<4h', *out)


def _set_track(d, at, value):
    """Overwrite every key of a float track."""
    n, o = struct.unpack_from('<II', d, at + 12)
    for i in range(n):
        k, p = struct.unpack_from('<II', d, o + 8 * i)
        for j in range(k):
            struct.pack_into('<f', d, p + 4 * j, value)


def _add_flames(d, fire, tex, cfg):
    """Append the donor's flame emitter with every offset moved, then apply the numbers of `cfg`."""
    n, o = struct.unpack_from('<II', fire, 0x128)
    if n != 4:
        raise ValueError(f'fire donor has {n} emitters, expected 4')
    delta = _pad(d)
    d += fire                                         # the emitter's arrays, simplest as one block
    rec = _pad(d)
    d += fire[o + STRIDE * FIRE_EMITTER:o + STRIDE * (FIRE_EMITTER + 1)]

    def move(at):
        c, p = struct.unpack_from('<II', d, at)
        if c:
            struct.pack_into('<I', d, at + 4, p + delta)
        return c, p + delta

    for t in P_TRACKS.values():
        for a in (4, 12):
            c, p = move(rec + t + a)
            for i in range(c):
                move(p + 8 * i)
    for f in P_FBLOCKS.values():
        move(rec + f)
        move(rec + f + 8)
    for a in (0x18, 0x20, 0x1C0):                     # model names, spline points: unused by this emitter
        if struct.unpack_from('<I', d, rec + a)[0] > 1:
            raise ValueError('flame emitter uses a model or a spline')
        struct.pack_into('<II', d, rec + a, 0, 0)
    struct.pack_into('<3f', d, rec + 8, 0, 0, cfg.get('height', .1))
    struct.pack_into('<HH', d, rec + 0x14, 0, tex)
    d[rec + 0x28] = 2                                 # alpha blend: stacks do not add up to white
    for k in ('speed', 'life', 'rate', 'length', 'width'):
        _set_track(d, rec + P_TRACKS[k], cfg[k])
    nv, ov = struct.unpack_from('<II', d, rec + P_FBLOCKS['scale'] + 8)
    for i, s in enumerate(cfg['size']):
        struct.pack_into('<2f', d, ov + 8 * i, s, s)
    if nv != len(cfg['size']):
        raise ValueError(f'size needs {nv} values')
    nv, ov = struct.unpack_from('<II', d, rec + P_FBLOCKS['colour'] + 8)
    for i in range(nv):
        struct.pack_into('<3f', d, ov + 12 * i, 255, 255, 255)
    struct.pack_into('<II', d, 0x128, 1, rec)


def build_m2(tools, name, cfg):
    d = bytearray((tools / QUAD).read_bytes())
    fire = (tools / FIRE).read_bytes()
    if struct.unpack_from('<2I', d, 0x3C) != (4, 896) or struct.unpack_from('<2I', d, 0x50) != (4, 1200):
        raise ValueError('quad donor changed')
    half = cfg['half_size']
    struct.pack_into('<II', d, 0x128, 0, 0)           # donor emitters off
    struct.pack_into('<II', d, 8, *_string(d, name.split('\\')[-1]))
    for i in range(4):                                # keep the donor's corner order and UVs
        x, y = struct.unpack_from('<2f', d, 896 + 48 * i)
        struct.pack_into('<3f', d, 896 + 48 * i, math.copysign(half, x), math.copysign(half, y), 0)
    textures = [name + '.BLP'] + ([cfg['flames']['texture'] + '.BLP'] if 'flames' in cfg else [])
    for i, t in enumerate(textures):
        struct.pack_into('<4I', d, 1200 + 16 * i, 0, 0, *_string(d, t))
    struct.pack_into('<I', d, 0x50, len(textures))
    struct.pack_into('<4H', d, struct.unpack_from('<I', d, 0x84)[0], 0, 0, 0, 0)
    # colour white (the texture carries it), opacity constant (the donor fades out every 31 s)
    _, _, _, _, _, ov = struct.unpack_from('<hhIIII', d, 1088)
    struct.pack_into('<3f', d, struct.unpack_from('<II', d, ov)[1], 1, 1, 1)
    _, _, _, ot, _, ov = struct.unpack_from('<hhIIII', d, 1424)
    struct.pack_into('<hh', d, 1424, 0, -1)
    struct.pack_into('<I', d, ot, 1)
    struct.pack_into('<I', d, ov, 1)
    struct.pack_into('<h', d, struct.unpack_from('<II', d, ov)[1], 32767)
    if cfg.get('spin_seconds'):
        ms = int(cfg['spin_seconds'] * 1000)
        struct.pack_into('<I', d, 320, ms)            # global sequence 0
        steps = 8
        times = _pad(d)
        d += struct.pack(f'<{steps + 1}I', *[ms * i // steps for i in range(steps + 1)])
        keys = _pad(d)
        for i in range(steps + 1):
            h = -math.pi * i / steps
            d += _quat((0, 0, math.sin(h), math.cos(h)))
        inner_t = _pad(d)
        d += struct.pack('<II', steps + 1, times)
        inner_v = _pad(d)
        d += struct.pack('<II', steps + 1, keys)
        struct.pack_into('<hhIIII', d, 400 + 36, 1, 0, 1, inner_t, 1, inner_v)
        struct.pack_into('<I', d, 400 + 4, 0x200)     # bone is transformed
    if 'flames' in cfg:
        _add_flames(d, fire, 1, cfg['flames'])
    r = half * 1.5
    struct.pack_into('<7f', d, 0xA0, -r, -r, -2, r, r, 3, r)
    return bytes(d)


def build_skin(tools, half):
    s = bytearray((tools / QUAD_SKIN).read_bytes())
    ofs = struct.unpack_from('<I', s, 4 + 4 * 7)[0]   # submesh: sort radius
    struct.pack_into('<f', s, ofs + 44, half * 1.415)
    if not s[struct.unpack_from('<I', s, 4 + 4 * 9)[0]] & 4:
        raise ValueError('quad donor batch is not projected')
    return bytes(s)


def run(zpak: Path, tools: Path, preview: Path = None):
    """Build every decal of <zpak>/ground_decals.json into source-assets and parsed-assets."""
    spec = json.loads((zpak / 'ground_decals.json').read_text())
    done, images = [], {}
    for name, cfg in spec['decals'].items():
        tex = dict(cfg['texture'])
        images[name] = PAINT[tex.pop('kind')](tex.pop('pixels', 512), cfg['half_size'], **tex)
        files = {name + '.M2': build_m2(tools, name, cfg), name + '00.SKIN': build_skin(tools, cfg['half_size'])}
        if 'flames' in cfg:
            images[cfg['flames']['texture']] = flame_sheet(tools)
        for root in ('source-assets', 'parsed-assets'):
            for rel, data in files.items():
                p = zpak / 'mpq' / root / rel.replace('\\', '/')
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
        done += list(files)
    for name, im in images.items():
        for root in ('source-assets', 'parsed-assets'):
            write_blp_dxt(im, zpak / 'mpq' / root / (name.replace('\\', '/') + '.BLP'), 'DXT5')
        done.append(name + '.BLP')
        if preview:
            preview.mkdir(parents=True, exist_ok=True)
            im.save(preview / (name.split('\\')[-1] + '.png'))
    return done
