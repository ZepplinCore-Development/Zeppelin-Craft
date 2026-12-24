"""ACF-245 / ACI-503 - achievement icons made from a picture of the zone itself.

For zones whose per-zone quest achievement has no usable stock icon (the stock "Explore <zone>" icon is missing or
is no zone picture). `zep build zone-icons` renders each view OFFLINE (`zep model scene --still`: our map files and
spawns, no client), paints the zone's Light.dbc sky into the empty background (the engine draws no sky), crops it square, lays the stock achievement-zone border over it and writes
Interface\\Icons\\<icon>.blp (64 x 64, uncompressed BGRA + mips) into zep-legacy, so it ships in PATCH-Z next to the
DBC rows that name it. BLPs are git-ignored: run the command again on a fresh tree.

cli/data/zone_icons.json, one entry per zone id:
    name, icon (file name), spell_icon (SpellIcon.dbc id, rows in zep-legacy/dbc/[F-245]_spellicon.sql),
    map, at "x y z", facing, distance, pitch, time; optional crop [left, top, size] as shares of the picture width and
    colour (saturation, default 1.25).
lib/loremaster.py reads `spell_icon` from it, so an entry here IS the zone's achievement icon.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

CRAFT = Path(__file__).resolve().parents[2]
VIEWS = CRAFT / 'cli' / 'data' / 'zone_icons.json'
MPQ = CRAFT / 'zpaks' / 'zep-legacy' / 'mpq'
RENDERS = CRAFT.parent / 'quest-renders' / 'zone-icons'
STOCK_ICONS = (CRAFT.parent / 'Zeppelin-Tools' / 'Asset Library' / 'STOCK' / 'files' / 'patch-enUS' / 'Interface'
               / 'ICONS')
SIZE, RENDER = 64, 768
CLEAR = (0x1e, 0x2a, 0x3a)  # pane.html's page colour, seen through where the engine draws nothing


def views() -> dict:
    """{zone id: view}"""
    return {int(k): v for k, v in json.loads(VIEWS.read_text()).items()}


def spell_icons() -> dict:
    """{zone id: SpellIcon.dbc id}"""
    return {z: v['spell_icon'] for z, v in views().items()}


def border() -> tuple[np.ndarray, np.ndarray]:
    """The metal frame every stock Achievement_Zone icon is painted with: (median RGB, weight 0-1). A pixel belongs
    to the frame when it barely differs between the icons."""
    a = np.stack([np.asarray(Image.open(f).convert('RGB'), dtype=np.float32)
                  for f in sorted(STOCK_ICONS.glob('Achievement_Zone_*.blp'))
                  if Image.open(f).size == (SIZE, SIZE)])
    med = np.median(a, axis=0)
    spread = np.median(np.abs(a - med), axis=0).mean(axis=2)
    ring = np.minimum.reduce([*np.indices((SIZE, SIZE)), *(SIZE - 1 - np.indices((SIZE, SIZE)))])
    w = np.clip((26 - spread) / 14, 0, 1) * (ring < 9)
    w[ring < 2] = 1
    return med, w[..., None]


def paint_sky(im: Image.Image, view: dict) -> Image.Image:
    """Replace the engine's flat clear colour with the zone's sky bands (Light.dbc: 5 colours, zenith to horizon, then
    the fog colour), from the top of the picture down to the lowest background pixel."""
    from lib import scene_light
    x, y = (float(t) for t in view['at'].split()[:2])
    light = scene_light.zone_light(view['map'], x, y, view['time'])
    a = np.asarray(im, dtype=np.float32)
    mask = np.abs(a - np.array(CLEAR, dtype=np.float32)).max(axis=2) <= 3
    if not mask.any():
        return im
    rows = np.flatnonzero(mask.mean(axis=1) > 0.02)
    end = max(int(rows.max()) if rows.size else 0, 1)
    bands = np.array([*light['sky'], light['fog_colour']], dtype=np.float32) * 255
    t = np.clip(np.arange(a.shape[0]) / end, 0, 1) * (len(bands) - 1)
    sky = np.stack([np.interp(t, np.arange(len(bands)), bands[:, c]) for c in range(3)], axis=1)[:, None, :]
    return Image.fromarray(np.where(mask[..., None], sky, a).clip(0, 255).astype(np.uint8))


def make_icon(png: Path, view: dict) -> Image.Image:
    im, crop = paint_sky(Image.open(png).convert('RGB'), view), view.get('crop')
    w, h = im.size
    left, top, side = (round(c * w) for c in crop) if crop else ((w - min(w, h)) // 2, (h - min(w, h)) // 2, min(w, h))
    im = im.crop((left, top, left + side, top + side)).resize((SIZE, SIZE), Image.LANCZOS)
    px = np.asarray(im, dtype=np.float32)              # zone fog leaves some pictures flat: stretch the brightness
    lo, hi = np.percentile(px.max(axis=2), (1, 99))
    gain = min(max(215 / max(hi - lo, 1), 1.0), 2.0)
    im = Image.fromarray(((px - lo) * gain + min(lo, 20)).clip(0, 255).astype(np.uint8))
    im = ImageEnhance.Color(im).enhance(view.get('colour', 1.25)).filter(ImageFilter.UnsharpMask(radius=1, percent=70, threshold=2))
    med, weight = border()
    out = np.asarray(im, dtype=np.float32) * (1 - weight) + med * weight
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def write(icon: str, img: Image.Image) -> Path:
    """Source- and parsed-assets (an uncompressed BLP keeps its byte size, so parse-build would keep a stale copy)."""
    from lib.tracking_icons import write_blp_argb
    src = MPQ / 'source-assets' / 'Interface' / 'Icons' / f'{icon}.blp'
    for p in (src, MPQ / 'parsed-assets' / 'INTERFACE' / 'ICONS' / f'{icon.upper()}.BLP'):
        write_blp_argb(img, p)
    return src
