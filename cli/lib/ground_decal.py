"""Flat ground pictures (decals) for boss mechanics: pools, danger rings, burning ground, lanes (ACI-569).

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
* `on_top` (yards) sorts a picture that much nearer to the camera: a warning must show over pools (60 = always).
* `half_size` is a square around the caster; `box` [back, front, half width] is a lane along the way he faces.
  A lane turns with the caster: he must not turn while it shows (a cast on himself that counts as positive).
* Sizes are real yards: give the SpellVisualEffectName row scale 1 and min = max allowed scale 1, so the
  caster's own scale does not change them.
* The texture needs a transparent border: outside the quad its edge pixels are stretched.

`countdowns` in the same JSON builds the other warning: a bomb with a running number for a kit's head_effect.
It always faces the camera and starts at `seconds` when the aura lands (the model's own animation, 1 s steps).

Binaries are gitignored; ground_decals.json in the zpak is the source (`zep build ground-decal`).
"""
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lib.wardrobe.blp import read_blp, write_blp_dxt

STOCK = Path('Asset Library/STOCK/files')            # under Zeppelin-Tools
QUAD = STOCK / 'common-2/SPELLS/AcidBurn_Black.m2'   # quad + 3 emitters (dropped)
QUAD_SKIN = STOCK / 'common-2/SPELLS/AcidBurn_Black00.skin'
FIRE = STOCK / 'patch/SPELLS/Archimonde_Fire.m2'     # emitter 3 = flame licks (4x4 sheet)
FLAMES = STOCK / 'patch/ITEM/OBJECTCOMPONENTS/WEAPON/FLAMELICKSMALL.BLP'
FIRE_EMITTER = 3
STRIDE = 476                                         # M2ParticleOld, v264
# the client turns an emitter 90 degrees: 'width' spreads the flames along the model's X (ahead), 'length' along its Y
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


def paint_dashring(n, half, radius, dashes=16, **_):
    """Range marker, not a danger area: a dashed orange line whose outer edge is at `radius`, no fill."""
    r, ang = _polar(n, half)
    ph = np.abs((ang / (2 * math.pi) * dashes) % 1.0 - .5)
    dash = 1 - _smooth(ph, .30, .33)
    a = dash * _smooth(r, radius - .42, radius - .36) * (1 - _smooth(r, radius - .06, radius))
    core = dash * np.exp(-((r - (radius - .21)) / .09) ** 2)
    k = core[..., None]
    return _rgba((1 - k) * np.array([200, 70, 5]) + k * np.array([255, 190, 70]), .95 * a)


def paint_anchorring(n, half, radius, links=30, **_):
    """Danger area: a ring of chain links whose outer edge is at `radius`, faint red fill, an anchor in the middle."""
    r, ang = _polar(n, half)
    inside = 1 - _smooth(r, radius - .1, radius)
    fill = inside * (.16 + .20 * _smooth(r, radius * .3, radius))
    px = n / (2 * half)                               # pixels per yard
    glyph = Image.new('L', (n, n), 0)
    pen, c, u = ImageDraw.Draw(glyph), n / 2, px * radius / 6
    pen.ellipse([c - .55 * u, c - 2.9 * u, c + .55 * u, c - 1.8 * u], outline=255, width=int(.25 * u))   # eye
    pen.rectangle([c - .19 * u, c - 1.9 * u, c + .19 * u, c + 2.3 * u], fill=255)                        # shank
    pen.rectangle([c - 1.2 * u, c - 1.35 * u, c + 1.2 * u, c - 1.0 * u], fill=255)                       # stock
    pen.arc([c - 2.0 * u, c - 1.5 * u, c + 2.0 * u, c + 2.5 * u], 15, 165, fill=255, width=int(.42 * u)) # arms
    for s in (-1, 1):
        x, y = c + s * 1.75 * u, c + 1.0 * u
        pen.polygon([(x - .5 * u, y + .15 * u), (x + .5 * u, y + .15 * u), (x + s * .1 * u, y - .75 * u)], fill=255)
    mark = np.asarray(glyph.filter(ImageFilter.GaussianBlur(px * .03))).astype(np.float32) / 255
    # links: flat ones (an outlined oval) and edge-on ones (a bar) take turns
    ph = (ang / (2 * math.pi) * links) % 1.0
    along, across = (ph - .5) * 2 * math.pi * radius / links, r - (radius - .32)
    pitch = 2 * math.pi * radius / links
    oval = np.hypot(along / (pitch * .52), across / .30)
    flat = _smooth(oval, .50, .60) * (1 - _smooth(oval, .94, 1.02))
    edge = (1 - _smooth(np.abs(across), .06, .10)) * (1 - _smooth(np.abs(along), pitch * .50, pitch * .56))
    even = (np.floor(ang / (2 * math.pi) * links) % 2) == 0
    chain = np.where(even, flat, edge) * (r < radius)
    k = np.maximum(chain, mark)[..., None]
    a = np.maximum(np.maximum(fill, .97 * chain), .80 * mark)
    return _rgba((1 - k) * np.array([205, 22, 10]) + k * np.array([255, 150, 60]), a)


def paint_lane(n, box, start, length, half_width, **_):
    """Danger lane along +X from `start` to `length`: red fill, slanted saw teeth on both edges, chevrons forward."""
    rows, cols = n * 4, n                            # rows run along the lane (v = x), columns across (u = y)
    x = (box[0] + (np.arange(rows) + .5) / rows * (box[1] - box[0]))[:, None]
    y = (-box[2] + (np.arange(cols) + .5) / cols * 2 * box[2])[None, :]
    d = np.abs(y)
    ends = _smooth(x, start, start + .3) * (1 - _smooth(x, length - .3, length))
    tip = half_width - .55 * ((x / 1.6) % 1.0)       # teeth lean forward; their points are the real edge
    band = _smooth(d, half_width - 1.0, half_width - .9) * (1 - _smooth(d, tip - .04, tip + .04))
    line = np.exp(-((d - (half_width - .95)) / .07) ** 2)
    inside = 1 - _smooth(d, half_width - 1.0, half_width - .9)
    ph = ((x + d * .8) / 4.0) % 1.0
    chevron = inside * (1 - _smooth(np.abs(ph - .5), .09, .12))
    a = np.maximum(np.maximum(.88 * band, .95 * line), np.maximum(.55 * chevron, .22 * inside)) * ends
    k = np.maximum(line, .6 * chevron)[..., None] * np.ones((rows, cols, 1))
    return _rgba((1 - k) * np.array([205, 22, 10]) + k * np.array([255, 110, 40]), a)


def paint_returnlane(n, box, start, length, half_width, **_):
    """Lane along +X for something that flies out and comes back: red fill, dashed edges, arrows ahead on one half and back
    on the other."""
    rows, cols = n * 4, n
    x = (box[0] + (np.arange(rows) + .5) / rows * (box[1] - box[0]))[:, None]
    y = (-box[2] + (np.arange(cols) + .5) / cols * 2 * box[2])[None, :]
    d = np.abs(y)
    ends = _smooth(x, start, start + .3) * (1 - _smooth(x, length - .3, length))
    inside = 1 - _smooth(d, half_width - .08, half_width)
    dash = np.abs((x / 1.5) % 1.0 - .5)
    edge = _smooth(d, half_width - .38, half_width - .32) * inside * (1 - _smooth(dash, .34, .38))
    middle = (half_width - .38) / 2
    w = np.abs(d - middle)                           # from the axis of its own row of arrows
    ph = ((np.where(y > 0, x, -x) + w) / 2.5) % 1.0
    arrow = (1 - _smooth(np.abs(ph - .5), .10, .14)) * (1 - _smooth(w, .62, .70))
    a = np.maximum(np.maximum(.95 * edge, .80 * arrow), .26 * inside) * ends
    k = np.maximum(edge, arrow)[..., None] * np.ones((rows, cols, 1))
    return _rgba((1 - k) * np.array([205, 22, 10]) + k * np.array([255, 125, 45]), a)


def paint_molten(n, box, start, length, half_width, seed=1, **_):
    """Molten metal along +X: bright yellow core, orange body, dark crust plates drifting in it, an uneven glowing rim."""
    rows, cols = n * 4, n
    x = (box[0] + (np.arange(rows) + .5) / rows * (box[1] - box[0]))[:, None]
    y = (-box[2] + (np.arange(cols) + .5) / cols * 2 * box[2])[None, :]

    def noise(size, k):                              # cells of `size` yards, square on the ground
        g = np.random.default_rng(seed + k).random((max(4, int((box[1] - box[0]) / size)), max(3, int(2 * box[2] / size))))
        return np.clip(np.asarray(Image.fromarray(g.astype(np.float32), 'F').resize((cols, rows), Image.BICUBIC)), 0, 1)
    edge = half_width - .55 + .6 * noise(1.6, 1)     # never far past the real edge, which is half_width
    d = np.abs(y)
    ends = _smooth(x, start, start + .8) * (1 - _smooth(x, length - 1.2, length))
    inside = (1 - _smooth(d, edge - .2, edge + .05)) * ends
    v = noise(1.5, 2) * .6 + noise(.7, 3) * .4
    crust = _smooth(v, .52, .62) * _smooth(d, .3, half_width * .8)
    core = (1 - _smooth(d, 0, half_width * .75)) * (.6 + .4 * noise(1.1, 4))
    rim = np.exp(-((d - (edge - .3)) / .22) ** 2)
    k = np.clip(core, 0, 1)[..., None]
    rgb = (1 - k) * np.array([238, 92, 10]) + k * np.array([255, 208, 70])
    c = np.clip(crust * (1 - rim), 0, 1)[..., None]
    rgb = (1 - c) * rgb + c * np.array([96, 24, 6])
    r = rim[..., None]
    rgb = (1 - r) * rgb + r * np.array([255, 150, 30])
    return _rgba(rgb, inside * .97)


def _dagger(u, v):
    """Coverage of a 4.8 yd dagger: u along the blade (guard at 0, point at 3.3), v = distance from its axis."""
    width = np.where(u < 2.0, .36, .36 * np.clip((3.3 - u) / 1.3, 0, 1))
    blade = (1 - _smooth(v, width - .05, width + .03)) * (u > 0) * (u < 3.3)
    guard = (1 - _smooth(np.abs(u + .12), .12, .18)) * (1 - _smooth(v, .72, .8))
    grip = (1 - _smooth(v, .13, .19)) * (u > -1.5) * (u < 0)
    return np.maximum(np.maximum(blade, guard), grip)


def paint_ambushring(n, half, radius, knives=8, **_):
    """Danger area: a red ring whose outer edge is at `radius`, faint red fill, daggers that point at the middle."""
    r, ang = _polar(n, half)
    inside = 1 - _smooth(r, radius - .1, radius)
    fill = inside * (.18 + .20 * _smooth(r, radius * .3, radius))
    line = inside * _smooth(r, radius - .34, radius - .22)
    step = 2 * math.pi / knives
    turn = (ang + step / 2) % step - step / 2
    size = radius / 6.4                                    # guard at .74 radius, point at .22
    knife = _dagger((radius * .74 - r * np.cos(turn)) / size, np.abs(r * np.sin(turn)) / size) * inside
    m = np.maximum(line, knife)[..., None]
    a = np.maximum(np.maximum(fill, .95 * line), .85 * knife)
    return _rgba((1 - m) * np.array([205, 22, 10]) + m * np.array([255, 130, 50]), a)


def paint_knifecone(n, box, radius, angle, knives=9, **_):
    """Danger cone along +X, `angle` degrees wide, `radius` yards from its tip at the caster: red fill, bright edges, daggers
    that point outward in a fan. Rows run along X as in paint_lane."""
    x = (box[0] + (np.arange(n) + .5) / n * (box[1] - box[0]))[:, None]
    y = (-box[2] + (np.arange(n) + .5) / n * 2 * box[2])[None, :]
    r, ang = np.hypot(x, y), np.arctan2(y, x)
    half = math.radians(angle) / 2
    side = r * np.sin(np.clip(half - np.abs(ang), -math.pi / 2, math.pi / 2))   # yards inside the nearer straight edge
    depth = np.minimum(side, radius - r)                                         # yards inside the nearest edge
    inside = _smooth(depth, 0, .08)
    line = inside * (1 - _smooth(depth, .22, .34))
    fill = inside * (.18 + .20 * _smooth(r, radius * .2, radius))
    # daggers: blade, guard and grip in their own frame (u outward, v across)
    step = 2 * half / knives
    k = np.clip(np.round((ang + half) / step - .5), 0, knives - 1)
    turn = ang - (-half + step * (k + .5))
    u, v = r * np.cos(turn) - radius * .72, np.abs(r * np.sin(turn))
    knife = _dagger(u, v) * inside
    m = np.maximum(line, knife)[..., None]
    a = np.maximum(np.maximum(fill, .95 * line), .85 * knife)
    return _rgba((1 - m) * np.array([205, 22, 10]) + m * np.array([255, 130, 50]), a)


SEEN_GAIN, SEEN_CHROMA = 1.354, 1.667


def seen(rgb):
    """Texture colour -> colour on the screen. The client shows a ground picture brighter and more saturated than its
    texture; fitted on the first soup pool (152 74 16 came out as 225 95 17)."""
    rgb = np.asarray(rgb, np.float32)
    lum = (rgb @ np.array([.3, .59, .11], np.float32))[..., None]
    return np.clip(SEEN_GAIN * lum + SEEN_CHROMA * (rgb - lum), 0, 255)


def for_screen(rgb):
    """Reverse of `seen`: the texture colour that shows up as `rgb`."""
    rgb = np.asarray(rgb, np.float32)
    lum = (rgb @ np.array([.3, .59, .11], np.float32))[..., None]
    return np.clip(lum / SEEN_GAIN + (rgb - lum) / SEEN_CHROMA, 0, 255)


def paint_stew(n, half, radius, seed=1, **_):
    """Hot stew: glossy brown broth spilled with an uneven edge and splashes, vegetables, bubbles; ends at `radius`.

    Colours here are the ones wanted on the screen (`for_screen` at the end). Keep the broth a dull brown: orange with a
    bright rim reads as lava (ACI-569)."""
    r, ang = _polar(n, half)
    edge = radius - .08 + _wobble(ang, seed, .2) + _wobble(ang * 3, seed + 9, .06)   # the real edge is `radius`
    inside = 1 - _smooth(r, edge - .16, edge + .05)
    v = _noise(n, 9, seed + 1) * .55 + _noise(n, 21, seed + 2) * .45
    k = _smooth(v, .3, .7)[..., None]
    rgb = (1 - k) * np.array([98, 57, 24]) + k * np.array([156, 100, 46])
    swirl = np.abs(np.sin(r * 2.6 + ang * 2 + 5 * _noise(n, 6, seed + 3)))
    s = (.22 * _smooth(swirl, .9, .99))[..., None]
    rgb = (1 - s) * rgb + s * np.array([194, 142, 76])
    # wet shine: thin pale glints along the ripples
    glint = (1 - _smooth(np.abs(_noise(n, 14, seed + 7) - .5), .0, .022)) * _smooth(_noise(n, 8, seed + 8), .5, .7)
    g = (.45 * glint)[..., None]
    rgb = (1 - g) * rgb + g * np.array([226, 204, 168])
    ss = 2
    bits = Image.new('RGBA', (n * ss, n * ss), (0, 0, 0, 0))
    pen, px, rnd = ImageDraw.Draw(bits), n * ss / (2 * half), np.random.default_rng(seed + 4)
    for i in range(110):
        d, a = (radius - .75) * math.sqrt(rnd.random()), rnd.uniform(0, 2 * math.pi)
        cx, cy, turn = half * px + d * px * math.cos(a), half * px + d * px * math.sin(a), rnd.uniform(0, math.pi)
        kind = i % 5

        def blob(w, h, colour, dx=0.0, dy=0.0):
            pts = [(w * math.cos(b), h * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
            pen.polygon([(cx + (dx + x * math.cos(turn) - y * math.sin(turn)) * px,
                          cy + (dy + x * math.sin(turn) + y * math.cos(turn)) * px) for x, y in pts], fill=colour)
        if kind == 0:                                 # carrot slice
            size = rnd.uniform(.13, .19)
            blob(size + .03, size + .02, (96, 34, 6, 255), .03, .03)
            blob(size, size * .9, (255, 132, 20, 255))
            blob(size * .45, size * .4, (255, 186, 84, 255))
        elif kind == 1:                               # potato
            size = rnd.uniform(.16, .25)
            blob(size + .03, size * .75, (96, 40, 10, 255), .03, .03)
            blob(size, size * .7, (240, 208, 130, 255))
        elif kind == 2:                               # herbs
            blob(rnd.uniform(.08, .14), .035, (96, 136, 34, 255))
        elif kind == 3:                               # meat
            size = rnd.uniform(.13, .2)
            blob(size, size * .7, (84, 32, 14, 255))
            blob(size * .6, size * .35, (134, 62, 32, 255), -.02, -.02)
        else:                                         # bubble
            size = rnd.uniform(.05, .13)
            blob(size, size, (206, 168, 116, 230))
            blob(size * .68, size * .68, (126, 80, 42, 255), .01, .01)
    b = np.asarray(bits.resize((n, n), Image.LANCZOS)).astype(np.float32)
    m = (b[..., 3:] / 255)
    rgb = (1 - m) * rgb + m * b[..., :3]
    dark = np.exp(-((r - (edge - .06)) / .1) ** 2)[..., None]                     # the thick lip of the liquid
    rgb = (1 - .7 * dark) * rgb + .7 * dark * np.array([44, 24, 10])
    rim = np.exp(-((r - (edge - .24)) / .07) ** 2) * _smooth(_noise(n, 12, seed + 6), .3, .6)
    c = np.clip(.8 * rim, 0, 1)[..., None]
    rgb = (1 - c) * rgb + c * np.array([212, 166, 108])
    drops = np.zeros((n, n), np.float32)                                          # splashes around it
    x, y = r * np.cos(ang), r * np.sin(ang)
    for _i in range(26):
        a, d, size = rnd.uniform(0, 2 * math.pi), radius + rnd.uniform(.0, .3), rnd.uniform(.05, .13)
        drops = np.maximum(drops, 1 - _smooth(np.hypot(x - d * math.cos(a), y - d * math.sin(a)), size * .75, size))
    return _rgba(for_screen(rgb), np.maximum(inside * .96, drops * .92))


def paint_rotring(n, half, radius, **_):
    """Danger area: a sickly green band of drips whose outer edge is at `radius`, faint fill, a fish skeleton in the middle."""
    r, ang = _polar(n, half)
    inside = 1 - _smooth(r, radius - .08, radius)
    fill = inside * (.18 + .20 * _smooth(r, radius * .3, radius))
    drip = .55 + .28 * np.sin(ang * 23) * np.sin(ang * 9 + 1) + .16 * np.sin(ang * 41 + 2)   # inner edge runs into the ring
    band = inside * _smooth(r, radius - drip - .06, radius - drip + .06)
    line = np.exp(-((r - (radius - .12)) / .07) ** 2)
    px, c = n / (2 * half), n / 2
    glyph = Image.new('L', (n, n), 0)
    pen = ImageDraw.Draw(glyph)

    def at(x, y):
        return c + x * px, c + y * px
    pen.line([at(-1.5, 0), at(1.35, 0)], fill=255, width=int(.17 * px))                              # spine
    for i, h in enumerate((.42, .62, .7, .62, .45)):
        x = -.75 + i * .42
        for s in (-1, 1):
            pen.line([at(x, 0), at(x + .22, s * h)], fill=255, width=int(.13 * px))                  # ribs
    pen.polygon([at(1.25, 0), at(2.05, -.62), at(1.8, 0), at(2.05, .62)], fill=255)                  # tail
    pen.polygon([at(-1.05, -.55), at(-1.05, .55), at(-1.6, .5), at(-2.2, .08), at(-2.2, -.08), at(-1.6, -.5)], fill=255)
    pen.ellipse([*at(-1.74, -.32), *at(-1.46, -.04)], fill=0)                                        # eye
    mark = np.asarray(glyph.filter(ImageFilter.GaussianBlur(px * .03))).astype(np.float32) / 255
    a = np.maximum(np.maximum(fill, .88 * band), np.maximum(.97 * line * inside, .85 * mark))
    k = np.maximum(line, mark)[..., None]
    b = (band * .5)[..., None]
    rgb = (1 - b) * np.array([92, 150, 20]) + b * np.array([120, 190, 30])
    return _rgba(for_screen((1 - k) * rgb + k * np.array([214, 250, 110])), a)


def paint_rotpuddle(n, half, radius, seed=1, **_):
    """Slime under rotten food: dull olive, uneven edge, a few pale bubbles. Harmless, so no rim that reads as a border."""
    r, ang = _polar(n, half)
    edge = radius - .15 + _wobble(ang, seed, .28)
    v = _noise(n, 9, seed + 1) * .6 + _noise(n, 19, seed + 2) * .4
    k = _smooth(v, .3, .7)[..., None]
    rgb = (1 - k) * np.array([52, 60, 18]) + k * np.array([98, 112, 34])
    spots = _smooth(_noise(n, 34, seed + 3), .74, .82)[..., None]
    rgb = (1 - .7 * spots) * rgb + .7 * spots * np.array([164, 174, 84])
    return _rgba(for_screen(rgb), .9 * (1 - _smooth(r, edge - .3, edge + .05)))


def paint_fuse(n, box, length, half_width, **_):
    """A piece of rope fuse along X, centred: twisted strands, black powder shadow, a faint red glow so it is found quickly.
    The twist repeats once per yard, so whole-yard pieces laid end to end join up."""
    rows, cols = n * 4, n
    x = (box[0] + (np.arange(rows) + .5) / rows * (box[1] - box[0]))[:, None]
    y = (-box[2] + (np.arange(cols) + .5) / cols * 2 * box[2])[None, :]
    d = np.abs(y)
    ends = 1 - _smooth(np.abs(x), length / 2 + .03, length / 2 + .07)      # pieces overlap a little, or a thin gap shows at each joint
    rope = 1 - _smooth(d, half_width - .02, half_width + .02)
    twist = .5 + .5 * np.sin(2 * np.pi * (6 * x + 2.2 * y / half_width / 2))
    light = (.55 + .45 * twist) * (1 - .45 * (d / half_width).clip(0, 1) ** 2)
    shadow = .75 * (1 - _smooth(d, half_width, half_width + .1))
    glow = .5 * (1 - _smooth(d, half_width, box[2] - .05))
    k = (light * rope)[..., None]
    g = ((1 - rope) * (1 - shadow / .75))[..., None]
    rgb = (1 - g) * (np.array([30, 16, 8]) + k * np.array([205, 160, 92])) + g * np.array([215, 60, 16])
    return _rgba(for_screen(rgb), np.maximum(np.maximum(.98 * rope, shadow), glow) * ends)


def paint_glow(n, half, radius, **_):
    """Firelight on the ground: a hot yellow middle that fades to orange and out."""
    r, _ang = _polar(n, half)
    v = (1 - _smooth(r, 0, radius))[..., None]
    rgb = (1 - v) * np.array([235, 80, 12]) + v * np.array([255, 225, 130])
    return _rgba(for_screen(rgb), .9 * v[..., 0])


PAINT = {'fuse': paint_fuse, 'glow': paint_glow, 'pool': paint_pool, 'burning': paint_burning, 'sawring': paint_sawring, 'dashring': paint_dashring,
         'anchorring': paint_anchorring, 'knifecone': paint_knifecone, 'ambushring': paint_ambushring, 'lane': paint_lane, 'returnlane': paint_returnlane, 'molten': paint_molten,
         'stew': paint_stew, 'rotring': paint_rotring, 'rotpuddle': paint_rotpuddle}
FONT = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
SHEET = (4, 2)                                       # countdown cells: numbers from `seconds` down, then empty


def countdown_sheet(seconds, cell=256):
    """Black bombs with a lit fuse and the seconds left, one per cell; the last three in red."""
    if seconds > SHEET[0] * SHEET[1] - 1:
        raise ValueError('a countdown holds 7 numbers at most')
    ss = 3
    im = Image.new('RGBA', (cell * SHEET[0] * ss, cell * SHEET[1] * ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype(FONT, int(cell * .56 * ss))
    for i in range(seconds):
        ox, oy = i % SHEET[0] * cell * ss, i // SHEET[0] * cell * ss

        def box(cx, cy, r):
            return [ox + (cx - r) * ss, oy + (cy - r) * ss, ox + (cx + r) * ss, oy + (cy + r) * ss]
        cx, cy, r = cell * .47, cell * .58, cell * .345
        fuse = [(ox + a * cell * ss, oy + b * cell * ss) for a, b in ((.68, .33), (.74, .25), (.80, .20), (.85, .17))]
        dr.line(fuse, fill=(150, 112, 62, 255), width=int(cell * .045 * ss), joint='curve')
        dr.ellipse(box(cell * .855, cell * .165, cell * .062), fill=(255, 120, 20, 255))
        dr.ellipse(box(cell * .855, cell * .165, cell * .034), fill=(255, 240, 150, 255))
        left = seconds - i
        dr.ellipse(box(cx, cy, r + cell * .025), fill=(230, 60, 20, 255) if left <= 3 else (235, 150, 40, 255))
        dr.ellipse(box(cx, cy, r), fill=(20, 19, 24, 255))
        dr.ellipse(box(cx - r * .42, cy - r * .5, r * .16), fill=(92, 92, 108, 255))
        dr.text((ox + cx * ss, oy + (cy + cell * .01) * ss), str(left), font=font, anchor='mm',
                fill=(255, 70, 40, 255) if left <= 3 else (255, 225, 120, 255))
    return im.resize((cell * SHEET[0], cell * SHEET[1]), Image.LANCZOS)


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
    struct.pack_into('<3f', d, rec + 8, cfg.get('forward', 0), 0, cfg.get('height', .1))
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
    x0, x1, half = _box(cfg)
    struct.pack_into('<II', d, 0x128, 0, 0)           # donor emitters off
    struct.pack_into('<II', d, 8, *_string(d, name.split('\\')[-1]))
    for i in range(4):                                # keep the donor's corner order and UVs
        x, y = struct.unpack_from('<2f', d, 896 + 48 * i)
        struct.pack_into('<3f', d, 896 + 48 * i, x1 if x > 0 else x0, math.copysign(half, y), 0)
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
    r = max(half, x1, -x0) * 1.5
    struct.pack_into('<7f', d, 0xA0, -r, -r, -2, r, r, 3, r)
    return bytes(d)


def build_countdown(tools, name, cfg):
    """An upright quad that faces the camera and steps through the cells of `countdown_sheet` once a second."""
    d = bytearray((tools / QUAD).read_bytes())
    seconds, size, height = cfg['seconds'], cfg['size'] / 2, cfg['height']
    struct.pack_into('<II', d, 0x128, 0, 0)
    struct.pack_into('<II', d, 8, *_string(d, name.split('\\')[-1]))
    corners = [(-1, 1, 0, 0), (1, 1, 1, 0), (-1, -1, 0, 1), (1, -1, 1, 1)]   # y, z, u, v seen from +X
    for i, (y, z, u, v) in enumerate(corners):
        at = 896 + 48 * i
        struct.pack_into('<3f', d, at, 0, y * size, height + z * size)
        struct.pack_into('<5f', d, at + 20, 1, 0, 0, u / SHEET[0], v / SHEET[1])
    struct.pack_into('<4I', d, 1200, 0, 0, *_string(d, name + '.BLP'))
    struct.pack_into('<I', d, 0x50, 1)
    struct.pack_into('<4H', d, struct.unpack_from('<I', d, 0x84)[0], 0, 0, 0, 0)
    struct.pack_into('<HH', d, struct.unpack_from('<II', d, 0x70)[1], 0x17, 2)   # unlit, no fog, two-sided, alpha
    _, _, _, _, _, ov = struct.unpack_from('<hhIIII', d, 1088)
    struct.pack_into('<3f', d, struct.unpack_from('<II', d, ov)[1], 1, 1, 1)
    _, _, _, ot, _, ov = struct.unpack_from('<hhIIII', d, 1424)
    struct.pack_into('<hh', d, 1424, 0, -1)
    struct.pack_into('<I', d, ot, 1)
    struct.pack_into('<I', d, ov, 1)
    struct.pack_into('<h', d, struct.unpack_from('<II', d, ov)[1], 32767)
    struct.pack_into('<I', d, 336 + 4, (seconds + 60) * 1000)                    # one long empty tail, no loop
    struct.pack_into('<I', d, 400 + 4, 0x208)                                    # bone 0: billboard, transformed
    struct.pack_into('<3f', d, 400 + 76, 0, 0, height)
    times = _pad(d)
    d += struct.pack(f'<{seconds + 1}I', *[1000 * i for i in range(seconds + 1)])
    keys = _pad(d)
    for i in range(seconds + 1):
        d += struct.pack('<3f', i % SHEET[0] / SHEET[0], i // SHEET[0] / SHEET[1], 0)
    inner_t = _pad(d)
    d += struct.pack('<II', seconds + 1, times)
    inner_v = _pad(d)
    d += struct.pack('<II', seconds + 1, keys)
    rec = _pad(d)
    d += struct.pack('<hhIIII', 0, -1, 1, inner_t, 1, inner_v) + struct.pack('<hhIIII', 0, -1, 0, 0, 0, 0) * 2
    struct.pack_into('<II', d, 0x60, 1, rec)
    struct.pack_into('<h', d, struct.unpack_from('<II', d, 0x98)[1], 0)
    r = height + size * 1.5
    struct.pack_into('<7f', d, 0xA0, -r, -r, 0, r, r, r, r)
    return bytes(d)


def _box(cfg):
    if 'box' in cfg:
        return cfg['box']
    return -cfg['half_size'], cfg['half_size'], cfg['half_size']


def countdown_skin(tools):
    s = bytearray((tools / QUAD_SKIN).read_bytes())
    s[struct.unpack_from('<I', s, 4 + 4 * 9)[0]] = 0  # not projected
    return bytes(s)


def build_skin(tools, cfg):
    s = bytearray((tools / QUAD_SKIN).read_bytes())
    ofs = struct.unpack_from('<I', s, 4 + 4 * 7)[0]   # submesh: sort radius
    x0, x1, half = _box(cfg)
    struct.pack_into('<3f', s, ofs + 32, (x0 + x1) / 2, 0, 0)
    struct.pack_into('<f', s, ofs + 44, math.hypot((x1 - x0) / 2, half) if 'box' in cfg else half * 1.415)
    batch = struct.unpack_from('<I', s, 4 + 4 * 9)[0]
    if not s[batch] & 4:
        raise ValueError('quad donor batch is not projected')
    if cfg.get('on_top'):
        s[batch] |= 1                                 # sort by the point `on_top` yards nearer to the camera
        struct.pack_into('<f', s, ofs + 44, cfg['on_top'])
    return bytes(s)


def _write(zpak, files):
    for root in ('source-assets', 'parsed-assets'):
        for rel, data in files.items():
            p = zpak / 'mpq' / root / rel.replace('\\', '/')
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
    return list(files)


def run(zpak: Path, tools: Path, preview: Path = None):
    """Build every decal of <zpak>/ground_decals.json into source-assets and parsed-assets."""
    spec = json.loads((zpak / 'ground_decals.json').read_text())
    done, images = [], {}
    for name, cfg in spec['decals'].items():
        tex = dict(cfg['texture'])
        images[name] = PAINT[tex.pop('kind')](tex.pop('pixels', 512), cfg.get('box') or cfg['half_size'], **tex)
        files = {name + '.M2': build_m2(tools, name, cfg), name + '00.SKIN': build_skin(tools, cfg)}
        if 'flames' in cfg:
            images[cfg['flames']['texture']] = flame_sheet(tools)
        done += _write(zpak, files)
    for name, cfg in spec.get('countdowns', {}).items():
        images[name] = countdown_sheet(cfg['seconds'])
        done += _write(zpak, {name + '.M2': build_countdown(tools, name, cfg), name + '00.SKIN': countdown_skin(tools)})
    for name, im in images.items():
        for root in ('source-assets', 'parsed-assets'):
            # the client draws a projected picture on every whole triangle its box touches and stretches the texture's edge over
            # the rest, so an edge texel that is not clear in some mip level becomes a line or a tint outside the picture
            write_blp_dxt(im, zpak / 'mpq' / root / (name.replace('\\', '/') + '.BLP'), 'DXT5', clear_border=name in spec['decals'])
        done.append(name + '.BLP')
        if preview:
            preview.mkdir(parents=True, exist_ok=True)
            im.save(preview / (name.split('\\')[-1] + '.png'))
    return done
