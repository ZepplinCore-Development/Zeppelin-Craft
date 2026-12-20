"""ACF-248 Encounter Journal fallback zone art: an aerial picture of a zone, 256 x 128, where retail has no card
(or its card shows the zone after Cataclysm: journal_zones.RENDER_OVER_RETAIL).

The journal's zone buttons and zone header show Interface\\ZepJournal\\Zone-<Name>.blp (journal_zones.art_key) when
the file is in zep-options source-assets; `zep build journal-art` renders them OFFLINE with `zep model scene --still`
(our map files and spawns, Light.dbc at noon; no client) and writes them here (source- and parsed-assets: an
uncompressed BLP keeps its byte size, so parse-build would keep a stale copy). BLPs are git-ignored like every zpak
BLP: run the command again on a fresh tree.

View per zone (viewpoints()): the anchor is the zone's flight master nearest the middle of its world map (a capital's
is skipped; no flight master = the map middle), the camera looks at it from `distance` yd back, `pitch` degrees up,
facing the map middle. cli/data/journal_zone_views.json overrides, keyed by zone name:
    {"Ashenvale": {"at": "x y z", "map": 1, "facing": 1.2, "pitch": 38, "distance": 320}}
Why offline: the live client cannot fly headlessly (movement keys never arrive) and its camera collides with
buildings and trees, so its shots were close-ups (2026-12-20).
Picture: 1024 x 512 render, scaled to 256 x 128 (the journal draws the top 118 rows), uncompressed BGRA, no mips.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from lib import journal_zones as jz

CRAFT = Path(__file__).resolve().parents[2]
ZPAK = CRAFT / 'zpaks' / 'zep-options'
VIEWS = CRAFT / 'cli' / 'data' / 'journal_zone_views.json'
DATA_LUA = ZPAK / 'mpq' / 'source-assets' / 'Interface' / 'FrameXML' / 'ZepJournalData.lua'
DEFAULT = {'pitch': 32.0, 'distance': 180.0}


def zones() -> list:
    """The journal's zones (name, zone id, map) as the last `zep build journal` wrote them."""
    out = []
    for m in re.finditer(r'\{ map = (\d+), name = "((?:[^"\\]|\\.)*)"[^\n]*?, zone = (\d+)', DATA_LUA.read_text()):
        out.append({'map': int(m.group(1)), 'name': m.group(2).replace('\\"', '"').replace("\\'", "'"),
                    'zone': int(m.group(3))})
    return out


def viewpoints(names=()) -> list:
    from lib import journal, rare as rl
    from lib.terrain_reader import MapHeightReader
    want = [z for z in zones() if not names or z['name'].lower() in {n.lower() for n in names}]
    over = json.loads(VIEWS.read_text()) if VIEWS.exists() else {}
    db = journal._Db()
    area = {r['id']: (r['zone_id'], r['name_enus']) for r in db.d("SELECT id, zone_id, name_enus FROM areatable")}
    wma = {r['area_id']: r for r in db.d("SELECT area_id, loc_left, loc_right, loc_top, loc_bottom FROM worldmaparea "
                                         "WHERE area_id > 0")}
    reader = MapHeightReader(rl.DATA_MAPS, cache_size=128)
    maps = {z['map'] for z in want} or {0}
    fms = {}
    for r in db.w(f"SELECT c.map, c.position_x x, c.position_y y, c.position_z z FROM creature c JOIN creature_template t "
                  f"ON t.entry = c.id WHERE (t.npcflag & 8192) AND (c.phaseMask & 1) AND c.map IN "
                  f"({','.join(map(str, maps))})"):
        zid = rl.top_zone(area, reader.get_area(r['map'], r['x'], r['y']))
        if zid not in jz.FOLD:                         # a capital's flight master would show the city, not the zone
            fms.setdefault(zid, []).append(r)
    out = []
    for z in want:
        v = dict(DEFAULT, name=z['name'], key=jz.art_key(z['name']), map=z['map'])
        w = wma.get(z['zone'])
        cx = cy = None
        if w:
            cx = (float(w['loc_top']) + float(w['loc_bottom'])) / 2
            cy = (float(w['loc_left']) + float(w['loc_right'])) / 2
        o = over.get(z['name'], {})
        if 'at' in o:
            v['x'], v['y'], v['z'] = (float(t) for t in o['at'].split())
        elif fms.get(z['zone']) and cx is not None:
            f = min(fms[z['zone']], key=lambda r: (r['x'] - cx) ** 2 + (r['y'] - cy) ** 2)
            v['x'], v['y'], v['z'] = f['x'], f['y'], f['z']
        elif cx is not None:
            h = reader.get_height(z['map'], cx, cy)
            v['x'], v['y'], v['z'] = cx, cy, h if h > -10000 else 100.0
        else:
            continue
        if 'facing' not in v:
            if cx is not None and math.hypot(cx - v['x'], cy - v['y']) > 60:
                v['facing'] = math.atan2(cy - v['y'], cx - v['x']) % (2 * math.pi)
            else:
                v['facing'] = 0.0
        v.update({k: o[k] for k in ('map', 'facing', 'pitch', 'distance') if k in o})
        if 'pitch' not in o:                           # turn, then steepen, until the camera clears the hills
            base_f, tries = v['facing'], []
            for turn in ((0.0,) if 'facing' in o else (0.0, math.pi / 2, -math.pi / 2, math.pi)):
                v['facing'] = (base_f + turn) % (2 * math.pi)
                tries.append((_clear_pitch(reader, v), turn != 0, v['facing']))
                if tries[-1][0] <= 40:
                    break
            p_, _, v['facing'] = min(tries)
            v['pitch'] = p_
        out.append(v)
    return out


def _clear_pitch(reader, v, margin=12.0) -> float:
    """The lowest pitch (from v['pitch'] up to 60) whose camera ray, from the anchor back `distance` yd against the
    facing, stays `margin` yd above the terrain over its outer two thirds (a hill behind a town put the camera
    inside it: Badlands)."""
    dx, dy = -math.cos(v['facing']), -math.sin(v['facing'])
    p = v['pitch']
    while p < 60:
        ok = True
        for t in (0.33, 0.5, 0.67, 0.83, 1.0):
            d = v['distance'] * t
            h = reader.get_height(v['map'], v['x'] + dx * d * math.cos(math.radians(p)),
                                  v['y'] + dy * d * math.cos(math.radians(p)))
            if h > -10000 and h + margin > v['z'] + d * math.sin(math.radians(p)):
                ok = False
                break
        if ok:
            return round(p, 1)
        p += 4
    return 60.0


def card(png: Path) -> Image.Image:
    """A render (2:1) -> 256 x 128."""
    im = Image.open(png).convert('RGB')
    w, h = im.size
    ch = min(h, w // 2)
    im = im.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch)).resize((256, 128), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=1, percent=50, threshold=2))


def write(key: str, img: Image.Image) -> Path:
    """BLP2 uncompressed BGRA, no mips, into source- and parsed-assets."""
    import struct
    a = np.asarray(img.convert('RGBA'))[..., [2, 1, 0, 3]].tobytes()
    w, h = img.size
    hdr = bytearray(b'BLP2' + struct.pack('<I', 1) + bytes([3, 8, 8, 0]) + struct.pack('<II', w, h))
    hdr += struct.pack('<16I', 148 + 1024, *([0] * 15)) + struct.pack('<16I', len(a), *([0] * 15)) + bytes(1024)
    src = ZPAK / 'mpq' / 'source-assets' / jz.ART_DIR / f'{key}.blp'
    parsed = ZPAK / 'mpq' / 'parsed-assets' / jz.ART_DIR.upper() / f'{key.upper()}.BLP'
    for p in (src, parsed):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(bytes(hdr) + a)
    return src
