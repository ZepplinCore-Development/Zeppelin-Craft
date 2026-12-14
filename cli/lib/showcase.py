"""Showcase posts (ACF-247) for a new quest hub or place: a static card PNG (title, blurb, givers/quests or
features, zone map with the spot) as the embed image, then the scene fly-by WebM as a message right under it.
post_video (scene + card in one WebM) was tried and posted once (2026-12-14); Justin prefers them split.

One JSON spec per showcase in cli/data/showcases/<key>.json - the template every future hub or
place reuses. The video is `zep model scene` (lib.scene_offline, offline, no restart); the card is
a Discord embed built from the spec plus the live world DB (quest givers, quests, levels, side).

Spec fields:
  key        file name and queue id (showcase-<key>); footer text 'Showcase <key>' (WoWChat matches on it)
  type       'hub' (quest hub: quest givers + quests listed) or 'place' (a new location: features listed)
  name       embed title                       zone / where   'Thousand Needles' / 'Windbreak Canyon'
  side       'Alliance' | 'Horde' | ''         blurb          2-3 sentences, players' view, no spoilers
  npcs       quest giver entries (hub)         quests         ids; [] = every quest the npcs start
  features   ['line', ...] (place: what is there to see or use)
  issue      tracker of the content (ACI-/ACF-); the post rule: queue only content tested in ACF-219
  camera     {map, at:[x,y,z], facing, distance, pitch, turn, slide, seconds, time, width, height}
"""
from __future__ import annotations

import json
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
SPEC_DIR = CRAFT / 'cli' / 'data' / 'showcases'
OUT_DIR = CRAFT.parent / 'quest-renders' / 'showcases'
COLOUR = {'Alliance': 0x1E5AA8, 'Horde': 0xB30000, '': 0xFFD100}
CAMERA = dict(map=1, facing=0.0, distance=18, pitch=16, turn=40, slide=6, seconds=4, time='12:00',
              width=1280, height=720)


def spec_path(key: str) -> Path:
    return SPEC_DIR / f'{key}.json'


def load(key: str) -> dict:
    p = spec_path(key)
    if not p.exists():
        have = sorted(x.stem for x in SPEC_DIR.glob('*.json'))
        raise ValueError(f'no showcase {key!r} ({p}); have: {have}')
    s = json.loads(p.read_text())
    s['camera'] = {**CAMERA, **s.get('camera', {})}
    return s


def save(s: dict):
    SPEC_DIR.mkdir(parents=True, exist_ok=True)
    spec_path(s['key']).write_text(json.dumps(s, indent=1, ensure_ascii=False) + '\n')


def _q(sql):
    from lib import quest_render as qr
    return qr._dicts(sql)


def npc_spawn_centre(entries) -> tuple[int, list[float]]:
    rows = _q(f"SELECT map, position_x x, position_y y, position_z z FROM creature WHERE id IN "
              f"({','.join(str(int(e)) for e in entries)})")
    if not rows:
        raise ValueError(f'no spawns for {list(entries)}')
    n = len(rows)
    return int(rows[0]['map']), [round(sum(float(r[k]) for r in rows) / n, 1) for k in 'xyz']


def init(key: str, kind: str, name: str, npcs=(), at=None, map_id=None, **kw) -> dict:
    """A new spec: camera at the givers' spawns unless `at` is given; zone and side from their quests."""
    from lib import quest_render as qr
    s = dict(key=key, type=kind, name=name, zone='', where='', side='', blurb='', npcs=list(npcs), quests=[],
             features=[], issue='', camera=dict(CAMERA))
    s.update({k: v for k, v in kw.items() if v})
    if npcs and not at:
        map_id, at = npc_spawn_centre(npcs)
    if at:
        s['camera'].update(map=int(map_id if map_id is not None else 1), at=list(at))
    qs = quests(s)
    if qs:
        d = qr.quest_data(qs[0]['id'])
        s['zone'] = s['zone'] or d['zone']
        s['side'] = s['side'] or d['side']
    save(s)
    return s


def quests(s: dict) -> list[dict]:
    """[{id, title, level, min, giver}] in level order: the spec's ids, else every quest its npcs start."""
    if s.get('quests'):
        where = f"q.ID IN ({','.join(str(int(i)) for i in s['quests'])})"
    elif s.get('npcs'):
        where = f"q.ID IN (SELECT quest FROM creature_queststarter WHERE id IN ({','.join(str(int(n)) for n in s['npcs'])}))"
    else:
        return []
    rows = _q(f"SELECT q.ID, q.LogTitle, q.QuestLevel, q.MinLevel, "
              f"(SELECT t.name FROM creature_queststarter c JOIN creature_template t ON t.entry = c.id "
              f" WHERE c.quest = q.ID LIMIT 1) giver FROM quest_template q WHERE {where}")
    from lib.quest_render import _unescape
    out = [dict(id=int(r['ID']), title=_unescape(r['LogTitle']), level=int(r['QuestLevel']), min=int(r['MinLevel']),
                giver=r['giver'] or '') for r in rows]
    return sorted(out, key=lambda r: (r['level'], r['id']))


def givers(s: dict) -> list[str]:
    if not s.get('npcs'):
        return []
    rows = _q(f"SELECT entry, name, subname FROM creature_template WHERE entry IN "
              f"({','.join(str(int(n)) for n in s['npcs'])})")
    by = {int(r['entry']): r for r in rows}
    return [by[n]['name'] for n in s['npcs'] if n in by]


def video_path(s: dict) -> Path:
    return OUT_DIR / f"{s['key']}.webm"


def render(key: str, log=print, **override) -> Path:
    """The spec's camera move to OUT_DIR/<key>.webm (lib.scene_offline, ~2 min on the iGPU)."""
    from lib import scene_offline as so
    s = load(key)
    c = {**s['camera'], **{k: v for k, v in override.items() if v is not None}}
    if 'at' not in c:
        raise ValueError(f'{key}: camera.at is not set')
    out = video_path(s)
    rep = so.render(int(c['map']), tuple(c['at']), out, facing=c['facing'], distance=c['distance'],
                    pitch_deg=c['pitch'], turn_deg=c['turn'], slide=c['slide'], seconds=c['seconds'], fps=24,
                    bounce=False, light_time=c['time'], width=c['width'], height=c['height'], max_mb=VIDEO_MB,
                    log=log)
    ld = rep['load']
    log(f"{out}: {ld['frames']} frames, loaded {ld['load_s']:.0f} s, drawn {ld['render_s']:.0f} s, "
        f"{out.stat().st_size / 1e6:.1f} MB")
    return out


UPLOAD_MB = 9.5        # Discord bot uploads: 10 MB a message
VIDEO_MB = 6.0         # the scene render; the card PNG (~2.5-3 MB) shares the message


def payload(key: str) -> tuple[dict, Path, list[Path]]:
    """(Discord message, card PNG, [scene WebM]): the static card is the embed image (title, footer
    'Showcase <key>' = WoWChat's guard); the scene video follows as a SECOND MESSAGE straight after - in one
    message Discord draws attachments above the embed, so the video would sit over the card. Card rebuilt when the spec or this code is newer; both fit UPLOAD_MB."""
    s = load(key)
    vid = video_path(s)
    if not vid.exists():
        raise ValueError(f'{key}: no video yet - zep world showcase render {key}')
    png = OUT_DIR / f'{key}_card.png'
    if not png.exists() or png.stat().st_mtime < max(Path(__file__).stat().st_mtime, spec_path(key).stat().st_mtime):
        card(key)
    mb = (png.stat().st_size + vid.stat().st_size) / 1e6
    if mb > UPLOAD_MB:
        raise ValueError(f'{key}: card + video = {mb:.1f} MB, over the {UPLOAD_MB} MB Discord budget '
                         f'(zep world showcase render {key} renders to {VIDEO_MB} MB)')
    zone = s.get('zone') or ''
    if s['type'] == 'hub':
        heading = f'**New quest hub in {zone}**' if zone else '**New quest hub**'
    else:
        heading = f'**Now open in {zone}: {s["name"]}**' if zone else f'**Now open: {s["name"]}**'
    qs = quests(s)
    meta = [', '.join(x for x in (s.get('where'), zone) if x)]
    if s.get('side'):
        meta.append(s['side'])
    if qs:
        lo, hi = min(q['min'] or q['level'] for q in qs), max(q['level'] for q in qs)
        meta.append(f'levels {lo}-{hi}' if lo != hi else f'level {hi}')
    embed = {'title': s['name'], 'description': ' · '.join(x for x in meta if x),
             'color': COLOUR.get(s.get('side', ''), 0xFFD100), 'image': {'url': f'attachment://{png.name}'},
             'footer': {'text': f"Showcase {s['key']}"}}
    return {'content': heading, 'embeds': [embed]}, png, [vid]


def text_preview(key: str) -> str:
    p, png, extra = payload(key)
    e = p['embeds'][0]
    return '\n'.join([p['content'], f"| {e['title']}", f"| {e['description']}",
                      f'| [card: {png.name}, {png.stat().st_size / 1e6:.1f} MB]',
                      f"| -- {e['footer']['text']}"] + [f'[video: {v.name}, {v.stat().st_size / 1e6:.1f} MB]' for v in extra])


# --------------------------------------------------------------------------- card (PNG)
SIDE_RGB = {'Alliance': (60, 140, 255), 'Horde': (230, 50, 40), '': (255, 209, 0)}


def _wma(s: dict, qs: list[dict]):
    """quest_render.map_data for the showcase: the zone's world map, every listed quest's POI areas and
    givers. None without map art."""
    from lib import quest_render as qr
    m = None
    for q in qs:
        d = qr.map_data(q['id'], qr._dicts(f"SELECT QuestSortID FROM quest_template WHERE ID = {q['id']}")[0])
        if d is None:
            continue
        if m is None:
            m = d
        elif d['dir'] == m['dir']:
            m['polys'] += d['polys']
            m['spots'] += [sp for sp in d['spots'] if sp not in m['spots']]
    if m is None and s.get('zone'):
        r = qr._dbc(f"SELECT w.id FROM worldmaparea w JOIN areatable a ON a.id = w.area_id "
                    f"WHERE a.name_enus = '{s['zone'].replace(chr(39), chr(39) * 2)}' LIMIT 1")
        if r:
            a = qr._dbc(f"SELECT * FROM worldmaparea WHERE id = {int(r[0]['id'])}")[0]
            ov = qr._dbc(f"SELECT texture_name, texture_width, texture_height, offset_x, offset_y FROM worldmapoverlay "
                         f"WHERE map_area_id = {int(r[0]['id'])}")
            m = dict(dir=a['area_name'], left=float(a['loc_left']), right=float(a['loc_right']), top=float(a['loc_top']),
                     bottom=float(a['loc_bottom']), overlays=ov, polys=[], spots=[])
    return m


def _map_panel(s: dict, qs: list[dict], width: int):
    """World map at card width with the hub/place marked in its side's colour; no legend."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    m = _wma(s, qs)
    if m is None:
        return None
    m['spots'], m['polys'] = [], []                             # the card marks the hub only, no quest areas
    img = qr.draw_map(m)
    if img is None:
        return None
    S, W, H = qr.SCALE, img.width, img.height
    col = SIDE_RGB.get(s.get('side', ''), qr.GOLD)
    x0, y0 = s['camera']['at'][:2]
    hx = (m['left'] - y0) / (m['left'] - m['right']) * W
    hy = (m['top'] - x0) / (m['top'] - m['bottom']) * H
    d = ImageDraw.Draw(img)
    d.ellipse([hx - 22, hy - 22, hx + 22, hy + 22], outline=(0, 0, 0, 255), width=9)
    d.ellipse([hx - 22, hy - 22, hx + 22, hy + 22], outline=col + (255,), width=5)
    d.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], fill=col + (255,), outline=(0, 0, 0, 255), width=2)
    return img.convert('RGB').resize((width, round(H * width / W)), Image.LANCZOS)


def card(key: str) -> Path:
    """The showcase card PNG (OUT_DIR/<key>_card.png), in the quest/rare card style (the scene itself is the
    WebM posted beside it): title, where/side/levels, blurb, quest givers + quest list or features, and the zone map with the spot marked
    (no quest areas, no quest panels: the card ends at the map)."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    s = load(key)
    S = qr.SCALE
    W = 380 * S * 2 + 16 * S
    pad = 16 * S
    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731
    qs = quests(s)

    head = Image.new('RGB', (W, 2000 * S), qr.PANEL)
    d = ImageDraw.Draw(head)
    col = SIDE_RGB.get(s.get('side', ''), qr.GOLD)
    y = pad
    kind = 'New quest hub' if s['type'] == 'hub' else 'Now open'
    d.text((pad, y), kind.upper(), font=font(10), fill=col)
    y += 20 * S
    d.text((pad, y), s['name'], font=font(24), fill=qr.GOLD)
    y += 36 * S
    meta = [', '.join(x for x in (s.get('where'), s.get('zone')) if x)]
    if s.get('side'):
        meta.append(s['side'])
    if qs:
        lo, hi = min(q['min'] or q['level'] for q in qs), max(q['level'] for q in qs)
        meta.append(f'Levels {lo}-{hi}' if lo != hi else f'Level {hi}')
    d.text((pad, y), '  -  '.join(x for x in meta if x), font=font(12), fill=qr.TEXT)
    y += 26 * S
    for line in qr._wrap(d, s.get('blurb', ''), font(12), W - 2 * pad):
        d.text((pad, y), line, font=font(12), fill=qr.GREY)
        y += 19 * S
    cols = []
    g = givers(s)
    if g:
        cols.append(('Quest givers' if len(g) > 1 else 'Quest giver', g))
    if qs:
        cols.append((f'Quests ({len(qs)})', [f"[{q['level']}]  {q['title']}" for q in qs]))
    if s.get('features'):
        cols = cols + [("What's there", s['features'])]
    if cols:
        y += 14 * S
        cw = (W - 2 * pad) // len(cols) if len(cols) < 3 else (W - 2 * pad) // 2
        ys = []
        for n, (title, lines) in enumerate(cols):
            x = pad + (n % 2) * cw if len(cols) >= 3 else pad + n * cw
            yy = y if n < 2 else max(ys) + 14 * S
            d.text((x, yy), title, font=font(15), fill=qr.GOLD)
            yy += 26 * S
            for ln in lines:
                for k, w in enumerate(qr._wrap(d, ln, font(12), (cw if len(cols) > 1 and title != "What's there" or len(cols) < 3 else W - 2 * pad) - 24 * S)):
                    if k == 0 and title == "What's there":
                        d.ellipse([x + 2 * S, yy + 6 * S, x + 8 * S, yy + 12 * S], fill=col)
                    d.text((x + (16 * S if title == "What's there" else 0), yy), w, font=font(12), fill=qr.TEXT)
                    yy += 20 * S
            ys.append(yy)
        y = max(ys)
    head = head.crop((0, 0, W, y + pad))

    parts = [head]
    mp = _map_panel(s, qs, W)
    if mp is not None:
        parts.append(mp)
    gap = 12 * S
    out = Image.new('RGB', (W, sum(p.height for p in parts) + gap * (len(parts) - 1)), qr.BOX)
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + gap
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    f = OUT_DIR / f'{key}_card.png'
    out.save(f)
    return f


# --------------------------------------------------------------------------- one-file post (scene + card in a WebM)
POST_W = 1280


def post_video(key: str, log=print) -> Path:
    """OUT_DIR/<key>_post.webm: ONE video holding the whole post - the scene playing in the top section
    (the render, 1280x720) and the card (title, blurb, givers/quests or features, map) static beneath it.
    VP8 spends almost nothing on the unchanging card, so the budget goes to the scene; the paused first frame
    is Discord's thumbnail, so the whole card shows before play."""
    import subprocess
    import tempfile
    from PIL import Image
    from lib import scene_offline as so
    s = load(key)
    vid = video_path(s)
    if not vid.exists():
        raise ValueError(f'{key}: no scene video yet - zep world showcase render {key}')
    cardimg = Image.open(card(key)).convert('RGB')
    cardimg = cardimg.resize((POST_W, round(cardimg.height * POST_W / cardimg.width)), Image.LANCZOS)
    out = OUT_DIR / f'{key}_post.webm'
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([str(so.FFMPEG), '-loglevel', 'error', '-y', '-i', str(vid), '-c:v', 'png', '-f', 'image2',
                        f'{td}/s%04d.png'], check=True)
        scenes = sorted(Path(td).glob('s*.png'))
        sw, sh = Image.open(scenes[0]).size
        sh = round(sh * POST_W / sw)
        H = sh + cardimg.height
        H += H % 2                                   # yuv420p needs even sides
        frames = []
        for n, f in enumerate(scenes):
            fr = Image.new('RGB', (POST_W, H), (20, 20, 20))
            fr.paste(Image.open(f).convert('RGB').resize((POST_W, sh), Image.LANCZOS), (0, 0))
            fr.paste(cardimg, (0, sh))
            p = Path(td) / f'p{n:04d}.png'
            fr.save(p)
            frames.append(p)
        info = so.write_webm(frames, out, fps=24, max_mb=UPLOAD_MB)
    log(f"{out}: {info['frames']} frames {info['width']}x{info['height']}, {info['kbps']} kbit/s, "
        f"{out.stat().st_size / 1e6:.1f} MB")
    return out
