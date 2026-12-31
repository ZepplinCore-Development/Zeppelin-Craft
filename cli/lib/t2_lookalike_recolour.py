"""
ACI-676: priest, paladin, druid and warrior Tier 2 look-alike textures for the appletrey HD meshes.

Paladin and druid: no pack has these two colours in the layout of the shipped mesh in stock's colours: Project Reforged's paladin
art belongs to another mesh, and its "OutlandRed" druid shoulder is brown. Both are recoloured from the appletrey
file of the normal colour, which is the layout the mesh was painted for.

- Paladin OutlandGold: orange gold -> yellow gold, red enamel -> green.
- Druid OutlandRed: brown fur -> red, gold -> copper. Fur and gold share a hue, so the metal and horn parts are
  given as shapes (METAL_*, in thousandths of the texture).

Priest: Project Reforged's colours fit the mesh and match stock, but its recolouring clipped along the painted
edges (single black, pure red, yellow and white pixels). `repair` finds pixels that jump out of their
surroundings where the shipped normal colour does not, and fills them from neighbours that look alike in the
normal colour. The alpha channel comes from the normal colour too.

Warrior: Project Reforged's normal colour is black and orange and its purple has grey trim, while the NPCs wearing them
have stock's body colours. All are recoloured from the appletrey Wrath art (its "Black" file):
- normal and Alt: lighter lavender plates, gold, green glow.
- OutlandGreen: green plates, bronze trim, blue glow; the helmet's gold brow is green.
- OutlandPurple: violet plates, crimson trim, cyan glow, cool steel; the brow is crimson.

    python3 -m cli.lib.t2_lookalike_recolour OUT_DIR
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .wardrobe.blp import read_blp, write_blp_dxt

COMMUNITY = Path(__file__).resolve().parents[3] / 'Zeppelin-Tools/Asset Library/COMMUNITY'
REFORGED = COMMUNITY / 'projectreforged-wotlk-1.5.5/files/PATCH-G/ITEM/OBJECTCOMPONENTS'
PACK = (COMMUNITY / 'appletrey-2026-07-27/files/PATCH-Z/Item/ObjectComponents')
METAL_POLYGONS = [
    [(97, 165), (105, 125), (135, 106), (185, 105), (225, 116), (264, 160), (289, 232), (235, 264), (185, 257), (130, 227)],
    [(78, 455), (110, 423), (160, 413), (205, 420), (252, 455), (297, 530), (240, 564), (180, 557), (110, 522)],
    [(60, 783), (110, 779), (200, 794), (290, 833), (347, 885), (275, 912), (235, 915), (190, 1000), (0, 1000), (70, 820)],
    [(638, 295), (668, 238), (862, 288), (862, 480), (710, 462)],
    [(508, 690), (528, 600), (590, 546), (660, 528), (740, 548), (802, 640), (787, 762), (730, 802), (578, 800)],
]
METAL_ELLIPSES = [(797, 142, 97, 134), (843, 718, 54, 54), (650, 898, 132, 97)]   # centre x, y, radius x, y

# Warrior texture: skull and claws (bone, not trim) and the helmet's brow, in thousandths of the texture
WARRIOR_BONE = [[(0, 0), (485, 0), (485, 230), (400, 450), (0, 450)], [(485, 0), (858, 0), (858, 420), (700, 260), (560, 90), (485, 90)],
                [(0, 660), (110, 660), (240, 890), (240, 1000), (0, 1000)]]
WRATH = {'Shoulder': 'Shoulder_Plate_RaidWarrior_B_01Black.blp', 'Head': 'HELM_PLATE_RAIDWARRIOR_B_01BLACK.BLP'}
WARRIOR_BROW = [[(95, 410), (270, 330), (440, 395), (440, 590), (330, 590), (210, 640), (105, 790)],      # front and back inset
                [(440, 605), (565, 605), (565, 790), (490, 940), (305, 925), (425, 790)]]


def _shape(img, polygons):
    mask = Image.new('L', img.size, 0)
    for poly in polygons:
        ImageDraw.Draw(mask).polygon([(x * img.width / 1000, y * img.height / 1000) for x, y in poly], fill=255)
    return np.asarray(mask.filter(ImageFilter.GaussianBlur(1))).astype(float) / 255


def _hsv(img):
    a = np.asarray(img.convert('RGB').convert('HSV')).astype(float)
    return a[..., 0] * 360 / 255, a[..., 1] / 255, a[..., 2] / 255


def _rgb(hue, sat, val):
    h = np.broadcast_to(np.asarray(hue, float), val.shape)
    k = lambda n: (n + h / 60) % 6
    f = lambda n: val - val * sat * np.clip(np.minimum(k(n), 4 - k(n)), 0, 1)
    return np.stack([f(5), f(3), f(1)], -1) * 255


def _finish(img, layers):
    """Blend (rgb, weight) layers over the picture; the alpha channel stays."""
    a = np.asarray(img.convert('RGBA')).astype(float)
    rgb = a[..., :3]
    for new, w in layers:
        rgb = rgb * (1 - w[..., None]) + new * w[..., None]
    return Image.fromarray(np.dstack([rgb, a[..., 3]]).clip(0, 255).astype('uint8'), 'RGBA')


def paladin_gold(img):
    hue, sat, val = _hsv(img)
    signed = (hue + 180) % 360 - 180
    red = np.clip((20 - np.abs(signed)) / 8, 0, 1) * np.clip((sat - 0.4) / 0.2, 0, 1)
    gold = np.clip((signed - 14) / 8, 0, 1) * np.clip((70 - signed) / 8, 0, 1) * np.clip((sat - 0.12) / 0.15, 0, 1)
    return _finish(img, [
        (_rgb(49, np.clip(sat * 1.3, 0, 0.92), np.clip(val * 1.05, 0, 1)), gold),
        (_rgb(82, np.clip(sat * 0.95, 0, 1), np.clip(val * 1.2, 0, 1)), red)])


def druid_red(img):
    hue, sat, val = _hsv(img)
    mask = Image.new('L', img.size, 0)
    d, s = ImageDraw.Draw(mask), img.width / 1000
    for poly in METAL_POLYGONS:
        d.polygon([(x * s, y * s) for x, y in poly], fill=255)
    for x, y, rx, ry in METAL_ELLIPSES:
        d.ellipse([(x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s], fill=255)
    metal = np.asarray(mask.filter(ImageFilter.GaussianBlur(1))).astype(float) / 255
    warm = np.clip((sat - 0.1) / 0.15, 0, 1) * (hue < 75)
    return _finish(img, [
        (_rgb(9, np.clip(sat * 1.02, 0, 0.78), np.clip(val * 1.2, 0, 1)), (1 - metal) * warm),
        (_rgb(np.clip(hue - 13, 0, 360), sat, np.clip(val * 1.03, 0, 1)), metal * warm)])


def warrior(img, colour, helmet):
    hue, sat, val = _hsv(img)
    blue = np.clip((hue - 195) / 15, 0, 1) * np.clip((325 - hue) / 15, 0, 1) * np.clip((sat - 0.12) / 0.12, 0, 1)
    glow = np.clip((hue - 62) / 8, 0, 1) * np.clip((170 - hue) / 10, 0, 1) * np.clip((sat - 0.45) / 0.15, 0, 1)
    warm = np.clip((62 - hue) / 8, 0, 1) * np.clip((sat - 0.15) / 0.15, 0, 1)
    bone = 0 if helmet else _shape(img, WARRIOR_BONE)
    trim = warm * (1 - bone)
    brow = trim * _shape(img, WARRIOR_BROW) if helmet else 0 * trim
    if colour == 'normal':
        return _finish(img, [(_rgb(240, np.clip(sat * 0.95, 0, 0.6), np.clip(val * 1.2, 0, 1)), blue)])
    if colour == 'green':
        return _finish(img, [
            (_rgb(155, np.clip(sat * 1.45, 0, 0.8), np.clip(val * 0.95, 0, 1)), blue),
            (_rgb(27, np.clip(sat * 0.9, 0, 0.62), np.clip(val * 0.95, 0, 1)), trim),
            (_rgb(158, np.clip(sat * 0.85, 0, 0.6), np.clip(val * 0.95, 0, 1)), brow),
            (_rgb(217, np.clip(sat * 0.85, 0, 1), val), glow)])
    steel = np.clip((0.2 - sat) / 0.1, 0, 1) if helmet else np.maximum(np.clip((0.2 - sat) / 0.1, 0, 1), bone)
    steel = steel * (1 - glow)
    return _finish(img, [
        (_rgb(222, 0.16, np.clip(val * 1.05, 0, 1)), steel),
        (_rgb(268, np.clip(sat * 1.5, 0, 0.85), np.clip(val * 1.0, 0, 1)), blue),
        (_rgb(340, np.clip(sat * 1.25, 0, 0.9), val * 0.8), trim),
        (_rgb(187, np.clip(sat * 0.9, 0, 1), val), glow)])


def repair(img, normal, rounds=2):
    """Fill clipped pixels of a pack's recolour, guided by the shipped normal colour (same layout)."""
    a = np.asarray(img.convert('RGB')).astype(float)
    guide = normal.convert('RGBA').resize(img.size, Image.BICUBIC)
    b = np.asarray(guide).astype(float)
    near = [(dy, dx) for dy in range(-3, 4) for dx in range(-3, 4) if (dy, dx) != (0, 0)]
    for _ in range(rounds):
        jump = [np.abs(p - np.asarray(Image.fromarray(p.clip(0, 255).astype('uint8')).filter(ImageFilter.MedianFilter(7)))
                       .astype(float)).max(2) for p in (a, b[..., :3])]
        bad = (jump[0] > 45) & (jump[0] > 1.8 * jump[1] + 15)
        bad |= (a.max(2) < 12) & (b[..., :3].max(2) > 70)
        total, weight = np.zeros_like(a), np.zeros(bad.shape)
        for dy, dx in near:
            sa, sb, ok = (np.roll(p, (dy, dx), (0, 1)) for p in (a, b[..., :3], ~bad))
            w = ok * np.exp(-((sb - b[..., :3]) ** 2).sum(2) / 800 - (dy * dy + dx * dx) / 8) + ok * 1e-9
            total += sa * w[..., None]
            weight += w
        fill = bad & (weight > 0)
        cells = int(img.width * 0.455)                     # glow and particle cells start here: leave them
        fill[:, cells:] = False
        a[fill] = total[fill] / weight[fill][:, None]
    return Image.fromarray(np.dstack([a, b[..., 3]]).clip(0, 255).astype('uint8'), 'RGBA')


def build(out_dir) -> list:
    done = []

    def save(img, name):
        out = Path(out_dir) / name
        out.parent.mkdir(parents=True, exist_ok=True)
        write_blp_dxt(img, out, 'DXT5')
        done.append(out)

    save(paladin_gold(read_blp(PACK / 'Shoulder/shoulder_plate_raidpaladin_b_01.blp')),
         'SHOULDER/SHOULDER_PLATE_RAIDPALADIN_B_01OUTLANDGOLD.BLP')
    save(druid_red(read_blp(PACK / 'Shoulder/shoulder_leather_raiddruid_b_01.blp')),
         'SHOULDER/SHOULDER_LEATHER_RAIDDRUID_B_01OUTLANDRED.BLP')
    for part, folder, stem, colours in (('SHOULDER', 'Shoulder', 'Shoulder_Robe_RaidPriest_B_01', ('OutlandFusha', 'OutlandRed')),
                                        ('Head', 'Head', 'Helm_Robe_RaidPriest_B_01', ('OutlandFusha', 'OutlandRed', 'ALT'))):
        normal = read_blp(PACK / folder / f'{stem.lower()}.blp')
        for colour in colours:
            save(repair(read_blp(REFORGED / part / f'{stem}{colour}.blp'), normal), f'{part}/{stem}{colour}.BLP'.upper())
    for folder, stem in (('Shoulder', 'Shoulder_Plate_RaidWarrior_B_01'), ('Head', 'Helm_Plate_RaidWarrior_B_01')):
        wrath = read_blp(PACK / folder / WRATH[folder])
        looks = [('', 'normal'), ('OutlandGreen', 'green'), ('OutlandPurple', 'purple')] + [('Alt', 'normal')] * (folder == 'Head')
        for suffix, colour in looks:
            save(warrior(wrath, colour, folder == 'Head'), f'{folder}/{stem}{suffix}.BLP'.upper())
    return done


if __name__ == '__main__':
    print(*build(sys.argv[1]), sep='\n')
