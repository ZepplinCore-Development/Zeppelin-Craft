"""ACI-520 / ACF-075: minimap tracking icon atlas for the x64 client.

Builds Interface\\Minimap\\ZepTrackingIcons.blp (256x128, 8x4 cells of 32 px) and the
tracking-menu icon Interface\\Minimap\\Tracking\\Rare.blp into zep-options (PATCH-A).

Cell numbers are fixed by the client (WoW/Source/Ui/MinimapFrame.cpp, ZEP_ICON_*):
  0 herbs, 1 minerals, 2 treasure, 3 fish, 4 gas cloud, 5 rare, 6 mailbox,
  8 + n = town tracking type n of CGMinimapFrame::s_trackingTypes (0 Repair .. 12 Banker).
Moving a cell here without the client (or the reverse) draws the wrong icon.

Style (one set): every icon is trimmed and fitted to the same box, gets the same dark
outline and soft shadow; drawn icons also get light from the top-left. Town icons are the
stock tracking-menu art (Interface\\Minimap\\Tracking\\*.blp) put through the same finish.
"""
from __future__ import annotations

import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lib.wardrobe.blp import read_blp

PROJECT = Path(__file__).resolve().parents[3]
STOCK = PROJECT / 'Zeppelin-Tools' / 'Asset Library' / 'STOCK' / 'files'
STOCK_TRACKING = STOCK / 'locale-enUS' / 'Interface' / 'Minimap' / 'TRACKING'
RAID_SKULL = STOCK / 'enUS' / 'locale-enUS' / 'Interface' / 'TARGETINGFRAME' / 'UI-RaidTargetingIcon_8.blp'
ZPAK_ASSETS = Path(__file__).resolve().parents[2] / 'zpaks' / 'zep-options' / 'mpq' / 'source-assets'
ATLAS_REL = Path('Interface') / 'Minimap' / 'ZepTrackingIcons.blp'
RARE_MENU_REL = Path('Interface') / 'Minimap' / 'Tracking' / 'Rare.blp'

W = 256          # working size of one cell
BOX = 224        # fitted icon size inside the cell (28 of 32 px)
OUTLINE = 14     # ~1.75 px at 32 px
SHADOW = 10      # shadow offset

# s_trackingTypes order, type 1 entries only (index n -> cell 8 + n)
TOWN = ['Repair', 'Food', 'Poisons', 'Ammunition', 'Reagents', 'Innkeeper', 'FlightMaster',
        'StableMaster', 'BattleMaster', 'Class', 'Profession', 'Auctioneer', 'Banker']


def _canvas():
    im = Image.new('RGBA', (W, W))
    return im, ImageDraw.Draw(im)


def _herb():
    im, d = _canvas()
    d.line([(128, 236), (128, 120)], fill=(60, 120, 35, 255), width=18)
    d.ellipse((40, 120, 124, 176), fill=(95, 185, 60, 255))
    d.ellipse((132, 120, 216, 176), fill=(95, 185, 60, 255))
    d.ellipse((54, 150, 122, 206), fill=(75, 160, 50, 255))
    d.ellipse((134, 150, 202, 206), fill=(75, 160, 50, 255))
    for a in range(0, 360, 72):
        x = 128 + 46 * math.cos(math.radians(a - 90))
        y = 86 + 46 * math.sin(math.radians(a - 90))
        d.ellipse((x - 34, y - 34, x + 34, y + 34), fill=(250, 215, 90, 255))
    d.ellipse((104, 62, 152, 110), fill=(235, 140, 45, 255))
    return im


def _ore():
    im, d = _canvas()
    d.polygon([(30, 170), (62, 62), (150, 30), (226, 92), (214, 196), (118, 228)], fill=(125, 115, 105, 255))
    d.polygon([(62, 62), (150, 30), (132, 116), (70, 132)], fill=(165, 155, 145, 255))
    d.polygon([(132, 116), (226, 92), (214, 196)], fill=(100, 92, 85, 255))
    for x, y, r in [(118, 150, 20), (168, 128, 16), (156, 182, 18), (82, 168, 14), (104, 98, 12)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 135, 55, 255))
    return im


def _fish():
    im, d = _canvas()
    d.polygon([(170, 128), (236, 70), (222, 128), (236, 186)], fill=(55, 125, 205, 255))
    d.ellipse((20, 62, 190, 194), fill=(85, 165, 230, 255))
    d.pieslice((60, 40, 150, 130), 200, 340, fill=(55, 125, 205, 255))
    d.ellipse((50, 104, 76, 130), fill=(245, 245, 245, 255))
    d.ellipse((58, 110, 72, 124), fill=(15, 20, 35, 255))
    return im


def _chest():
    im, d = _canvas()
    d.rectangle((24, 110, 232, 222), fill=(135, 80, 38, 255))
    d.chord((24, 40, 232, 180), 180, 360, fill=(160, 98, 45, 255))
    d.rectangle((24, 108, 232, 112), fill=(160, 98, 45, 255))
    for x in (24, 212):
        d.rectangle((x, 60, x + 20, 222), fill=(240, 195, 70, 255))
    d.rectangle((24, 118, 232, 136), fill=(240, 195, 70, 255))
    d.rectangle((110, 118, 146, 168), fill=(250, 215, 90, 255))
    d.ellipse((121, 136, 135, 150), fill=(40, 25, 10, 255))
    return im


def _gas():
    """Puffy cloud: a flat-bottomed cumulus, a lighter top puff and a swirl, so it reads
    as gas and not as a blob."""
    im, d = _canvas()
    base, light, dark = (160, 105, 215, 255), (205, 165, 245, 255), (115, 70, 170, 255)
    d.rounded_rectangle((26, 132, 230, 206), 37, fill=base)
    for x, y, r in [(78, 132, 46), (132, 98, 60), (186, 128, 44)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=base)
    for x, y, r in [(118, 84, 30), (70, 124, 22)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=light)
    d.arc((92, 130, 172, 194), 200, 520, fill=dark, width=12)
    d.arc((116, 148, 150, 178), 20, 300, fill=dark, width=10)
    return im


def _shade(g: Image.Image) -> Image.Image:
    a = np.asarray(g, dtype=np.float32)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    lum = 1.18 - 0.36 * (xx + yy) / (2 * W)
    a[..., :3] = np.clip(a[..., :3] * lum[..., None], 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _finish(g: Image.Image, light: bool) -> Image.Image:
    g = g.convert('RGBA')
    g = g.crop(g.getbbox())
    s = BOX / max(g.size)
    g = g.resize((max(1, round(g.width * s)), max(1, round(g.height * s))), Image.LANCZOS)
    c = Image.new('RGBA', (W, W))
    c.alpha_composite(g, ((W - g.width) // 2, (W - g.height) // 2))
    g = _shade(c) if light else c
    a = g.split()[3].point(lambda v: 255 if v > 40 else 0)
    ol = a.filter(ImageFilter.MaxFilter(2 * OUTLINE + 1))
    out = Image.new('RGBA', (W, W))
    shadow = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    shadow.putalpha(ol.point(lambda v: v * 140 // 255))
    out.alpha_composite(shadow.transform((W, W), Image.AFFINE, (1, 0, -SHADOW, 0, 1, -SHADOW)))
    border = Image.new('RGBA', (W, W), (18, 12, 8, 255))
    border.putalpha(ol)
    out.alpha_composite(border)
    out.alpha_composite(g)
    return out


def _cell(img: Image.Image) -> Image.Image:
    return img.resize((32, 32), Image.LANCZOS)


def icons() -> dict[int, Image.Image]:
    """Cell number -> 32x32 RGBA icon."""
    cells = {
        0: _finish(_herb(), True),
        1: _finish(_ore(), True),
        2: _finish(_chest(), True),
        3: _finish(_fish(), True),
        4: _finish(_gas(), True),
        5: _finish(read_blp(RAID_SKULL), False),
        6: _finish(read_blp(STOCK_TRACKING / 'Mailbox.blp'), False),
    }
    for n, name in enumerate(TOWN):
        cells[8 + n] = _finish(read_blp(STOCK_TRACKING / f'{name}.blp'), False)
    return {k: _cell(v) for k, v in cells.items()}


def atlas(cells: dict[int, Image.Image]) -> Image.Image:
    im = Image.new('RGBA', (256, 128))
    for k, v in cells.items():
        im.alpha_composite(v, ((k & 7) * 32, (k >> 3) * 32))
    return im


def write_blp_argb(img: Image.Image, path: Path) -> None:
    """BLP2, uncompressed BGRA (compression 3, alpha 8) with a full mip chain: small UI art
    stays sharp (DXT blocks smear a 32 px icon)."""
    img = img.convert('RGBA')
    w, h = img.size
    levels, lw, lh = [], w, h
    while True:
        im = img if (lw, lh) == (w, h) else img.resize((lw, lh), Image.LANCZOS)
        levels.append(np.asarray(im)[..., [2, 1, 0, 3]].tobytes())
        if lw == 1 and lh == 1 or len(levels) == 16:
            break
        lw, lh = max(1, lw // 2), max(1, lh // 2)
    hdr = bytearray(b'BLP2' + struct.pack('<I', 1) + bytes([3, 8, 8, 1]) + struct.pack('<II', w, h))
    offs, sizes, o = [], [], 148 + 1024
    for lv in levels:
        offs.append(o)
        sizes.append(len(lv))
        o += len(lv)
    offs += [0] * (16 - len(offs))
    sizes += [0] * (16 - len(sizes))
    hdr += struct.pack('<16I', *offs) + struct.pack('<16I', *sizes) + bytes(1024)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(hdr) + b''.join(levels))


def build(out_root: Path = ZPAK_ASSETS, preview: Path | None = None) -> dict:
    cells = icons()
    sheet = atlas(cells)
    atlas_path = out_root / ATLAS_REL
    menu_path = out_root / RARE_MENU_REL
    write_blp_argb(sheet, atlas_path)
    write_blp_argb(cells[5], menu_path)
    if preview:
        bg = Image.new('RGBA', (256 * 3, 128 * 3), (40, 60, 40, 255))
        bg.alpha_composite(sheet.resize((256 * 3, 128 * 3), Image.NEAREST))
        bg.convert('RGB').save(preview)
    return {'atlas': atlas_path, 'menu': menu_path, 'cells': sorted(cells)}
