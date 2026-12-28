"""Quest log renders of new (non-stock) quests, drawn offline from the database, and Discord posts (ACF-243).

No game client: the panel is drawn with PIL in the look of our (ElvUI-skinned) quest log detail
pane - title, objectives, description, rewards with item icons, money and XP - straight from
acore_world + the DBC database. Made for sharing new quests (Discord).

Pipeline
  1. stock baseline  - quest IDs in AzerothCore's base quest_template.sql plus any quest an AC update
                       file inserts. Everything else in quest_template is ours.
  2. fingerprint     - md5 of each custom quest's player-visible rows (quest_template, addon,
                       request/offer text, givers/enders, reward/required item rows).
  3. render          - every custom quest whose fingerprint differs from its last render is drawn
                       to RENDER_DIR/<date>/<id>_<title>.png. `zep world sql changed` runs this.

Sources and rules
  - Font: FRIZQT__.TTF from the client font set in Zeppelin-Tools.
  - Item icons: ItemDisplayInfo.icon_1 -> our zpak INTERFACE/ICONS first, then the stock icon set
    (Zeppelin-Tools/WoW Spell Editor/Interface/Icons, 7670 BLPs; the stock MPQ listfiles do not
    list icons, so they cannot be extracted by name listing); a missing icon draws
    INV_Misc_QuestionMark. Decoded icons are cached in RENDER_DIR/.icons.
  - Money = RewardMoney x Rate.RewardQuestMoney (Configs/worldserver.conf, 3 on 2026-12-12).
  - XP = AC Quest::XPValue for a player AT the quest level: QuestXP.dbc[level].difficulty_<d+1>
    rounded like the core (5/10/25/50 steps), x Rate.XP.Quest. Checked: lvl 20 / difficulty 5 =
    1550, as the real client showed for Strand Chitin.
  - Text tokens: $B newline, $N <name>, $C <class>, $R <race>, $G male:female; -> male/female.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
PROJECT = CRAFT.parent
TOOLS = PROJECT / 'Zeppelin-Tools'
RENDER_DIR = Path(os.environ.get('ZEP_QUEST_RENDER_DIR', PROJECT / 'quest-renders'))
MANIFEST = RENDER_DIR / 'manifest.json'
STOCK_CACHE = RENDER_DIR / '.stock_quest_ids.json'
AC_SQL = PROJECT / 'Zeppelin-Core' / 'data' / 'sql'
FONT = TOOLS / 'whitemane-15595' / 'extracted' / 'Fonts' / 'FRIZQT__.TTF'
STOCK_ICONS = TOOLS / 'WoW Spell Editor' / 'Interface' / 'Icons'
STOCK_FILES = TOOLS / 'Asset Library' / 'STOCK' / 'files'
SCALE = 2                       # drawn at 2x for crisp text in Discord

QUALITY = {0: (157, 157, 157), 1: (255, 255, 255), 2: (30, 255, 0), 3: (0, 112, 221),
           4: (163, 53, 238), 5: (255, 128, 0), 6: (230, 204, 128), 7: (230, 204, 128)}
GOLD = (255, 209, 0)
TEXT = (240, 240, 240)
GREY = (150, 150, 150)
BOX = (20, 20, 20)
PANEL = (26, 26, 28)
EDGE = (0, 0, 0)
INNER = (60, 60, 62)


# --------------------------------------------------------------------------- db
def _run(sql, db='acore_world'):
    from commands.sql import run_mysql_query
    ok, out = run_mysql_query(sql, db)
    if not ok:
        raise RuntimeError(f'database error: {out}')
    lines = [l for l in (out or '').split('\n') if l]
    if not lines:
        return [], []
    return lines[0].split('\t'), [l.split('\t') for l in lines[1:]]


def _q(sql, db='acore_world'):
    return _run(sql, db)[1]


def _dicts(sql, db='acore_world'):
    head, rows = _run(sql, db)
    return [dict(zip(head, r)) for r in rows]


def _dbc(sql):
    """Rows (dicts) from the DBC database via `zep dbc info query`."""
    out = subprocess.run([sys.executable, '-m', 'cli.zep', 'dbc', 'info', 'query', sql], cwd=str(CRAFT),
                         capture_output=True, text=True).stdout
    lines = [l for l in out.split('\n') if l and not l.startswith('Running query')]
    if not lines or lines[0].startswith(('Error', 'Query completed')):
        return []
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:]]


def _ids_sql(ids) -> str:
    return ','.join(str(int(i)) for i in ids) or '0'


def _unescape(s: str) -> str:
    """mysql batch output escapes newlines, tabs and backslashes."""
    if s in (None, 'NULL'):
        return ''
    return s.replace('\\n', '\n').replace('\\t', '\t').replace('\\\\', '\\')


# --------------------------------------------------------------------------- stock baseline
def stock_quest_ids() -> set[int]:
    """Quest IDs AzerothCore ships: the base dump plus quests inserted by AC update files.
    Cached on the files' mtimes (the base dump is 7 MB)."""
    base = AC_SQL / 'base' / 'db_world' / 'quest_template.sql'
    upd_dir = AC_SQL / 'updates' / 'db_world'
    upd = sorted(upd_dir.glob('*.sql')) if upd_dir.exists() else []
    key = f"{base.stat().st_mtime}:{len(upd)}:{max((p.stat().st_mtime for p in upd), default=0)}"
    if STOCK_CACHE.exists():
        c = json.loads(STOCK_CACHE.read_text())
        if c.get('key') == key:
            return set(c['ids'])
    ids = set(int(m) for m in re.findall(r'^\s*\((\d+),', base.read_text(errors='replace'), re.M))
    ins = re.compile(r'INSERT\s+INTO\s+`?quest_template`?\s*(?:\([^)]*\))?\s*VALUES\s*(.*?);', re.I | re.S)
    for p in upd:
        for block in ins.findall(p.read_text(errors='replace')):
            ids.update(int(m) for m in re.findall(r'\(\s*(\d+)\s*,', block))
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    STOCK_CACHE.write_text(json.dumps({'key': key, 'ids': sorted(ids)}))
    return ids


def custom_quests() -> dict[int, dict]:
    """Live quests that are not stock: {id: {title, level}}."""
    stock = stock_quest_ids()
    return {int(r[0]): dict(title=_unescape(r[1]), level=int(r[2]))
            for r in _q("SELECT ID, LogTitle, QuestLevel FROM quest_template") if int(r[0]) not in stock}


def fingerprints(ids) -> dict[int, str]:
    """md5 per quest of every row the quest log shows."""
    ids = list(ids)
    if not ids:
        return {}
    parts = {i: [] for i in ids}
    items = {i: set() for i in ids}
    s = _ids_sql(ids)
    for t, col in [('quest_template', 'ID'), ('quest_template_addon', 'ID'), ('quest_request_items', 'ID'),
                   ('quest_offer_reward', 'ID'), ('creature_queststarter', 'quest'), ('creature_questender', 'quest'),
                   ('gameobject_queststarter', 'quest'), ('gameobject_questender', 'quest')]:
        head, rows = _run(f"SELECT * FROM `{t}` WHERE `{col}` IN ({s})")
        if not rows:
            continue
        k = head.index(col)
        for r in sorted(rows):
            qid = int(r[k])
            parts[qid].append(t + ':' + '\t'.join(c for c, h in zip(r, head) if h != 'VerifiedBuild'))
            if t == 'quest_template':
                for h, c in zip(head, r):
                    if re.match(r'(RewardChoiceItemID|RewardItem|RequiredItemId|ItemDrop|StartItem)\d*$', h) and c not in ('0', ''):
                        items[qid].add(int(c))
    all_items = set().union(*items.values())
    item_rows = {}
    if all_items:
        head, rows = _run(f"SELECT * FROM item_template WHERE entry IN ({_ids_sql(all_items)})")
        for r in rows:
            item_rows[int(r[0])] = '\t'.join(c for c, h in zip(r, head) if h != 'VerifiedBuild')
    return {qid: hashlib.md5('\n'.join(parts[qid] + [item_rows.get(i, f'missing {i}') for i in sorted(items[qid])])
                             .encode()).hexdigest() for qid in ids}


# --------------------------------------------------------------------------- manifest
def load_manifest() -> dict:
    if MANIFEST.exists():
        m = json.loads(MANIFEST.read_text())
        m.pop('pending', None)          # queue of the retired in-client renderer
        m.setdefault('rendered', {})
        return m
    return {'rendered': {}, 'baseline': None}


def save_manifest(m: dict):
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST.with_suffix('.tmp')
    tmp.write_text(json.dumps(m, indent=1, sort_keys=True))
    tmp.replace(MANIFEST)


def diff() -> list[dict]:
    """Every custom quest with its state: rendered (current) / changed (render is stale) /
    new (never rendered) / baseline (existed before the first run; render on request)."""
    m = load_manifest()
    cq = custom_quests()
    fp = fingerprints(cq)
    out = []
    for qid in sorted(cq):
        q = dict(cq[qid], id=qid, hash=fp[qid])
        r = m['rendered'].get(str(qid))
        if r and r['hash'] == fp[qid]:
            q['state'], q['file'] = 'rendered', r.get('file')
        elif r:
            q['state'] = 'changed'
        elif m.get('baseline_ids', {}).get(str(qid)) == fp[qid]:
            q['state'] = 'baseline'
        else:
            q['state'] = 'new'
        out.append(q)
    return out


def render_changed(echo=print) -> dict[int, Path]:
    """Render every new/changed custom quest. The first run ever records all existing custom quests
    as baseline instead (hundreds of generated tool/daily quests)."""
    m = load_manifest()
    rows = diff()
    if m.get('baseline') is None:
        m['baseline'] = int(time.time())
        m['baseline_ids'] = {str(q['id']): q['hash'] for q in rows}
        save_manifest(m)
        echo(f'Quest renders: baseline recorded ({len(rows)} custom quests); '
             f'render them with `zep world quest render IDS`')
        return {}
    todo = [q['id'] for q in rows if q['state'] in ('new', 'changed')]
    return render(todo, echo) if todo else {}


def on_sql_applied(echo):
    """Build hook for `zep world sql changed`. Never raises."""
    try:
        done = render_changed(echo=lambda s: None)
        for qid, png in done.items():
            echo(f'Quest render: {png}')
    except Exception as e:  # a render problem must never fail an SQL apply
        echo(f'Quest renders: skipped ({e})')


# --------------------------------------------------------------------------- data for one quest
def _config_rate(key, default=1.0):
    try:
        for line in (CRAFT / 'Configs' / 'worldserver.conf').read_text(errors='replace').splitlines():
            m = re.match(rf'\s*{re.escape(key)}\s*=\s*([\d.]+)', line)
            if m:
                return float(m.group(1))
    except OSError:
        pass
    return default


def _xp(level, difficulty):
    if level <= 0:
        return 0
    r = _dbc(f"SELECT * FROM questxp WHERE quest_level = {int(level)}")
    if not r:
        return 0
    xp = int(r[0].get(f'difficulty_{difficulty + 1}', 0) or 0)
    if xp <= 100:
        xp = 5 * ((xp + 2) // 5)
    elif xp <= 500:
        xp = 10 * ((xp + 5) // 10)
    elif xp <= 1000:
        xp = 25 * ((xp + 12) // 25)
    else:
        xp = 50 * ((xp + 25) // 50)
    return int(xp * _config_rate('Rate.XP.Quest'))


def _tokens(s: str) -> str:
    s = _unescape(s)
    s = re.sub(r'\$[Bb]', '\n', s)
    s = re.sub(r'\$[Nn]', '<name>', s)
    s = re.sub(r'\$[Cc]', '<class>', s)
    s = re.sub(r'\$[Rr]', '<race>', s)
    s = re.sub(r'\$[Gg]\s*([^:;]*):([^;]*);', r'\1/\2', s)
    return s


def quest_data(qid: int) -> dict:
    rows = _dicts(f"SELECT * FROM quest_template WHERE ID = {int(qid)}")
    if not rows:
        raise RuntimeError(f'quest {qid} not in quest_template')
    q = rows[0]
    item_ids = {int(v) for k, v in q.items()
                if re.match(r'(RewardChoiceItemID|RewardItem|RequiredItemId)\d$', k) and v not in ('0', '')}
    items = {int(r['entry']): r for r in _dicts(
        f"SELECT entry, name, Quality, displayid, InventoryType FROM item_template WHERE entry IN ({_ids_sql(item_ids)})")}
    npc_ids = [int(q[f'RequiredNpcOrGo{i}']) for i in range(1, 5)]
    names = {}
    pos = [n for n in npc_ids if n > 0]
    neg = [-n for n in npc_ids if n < 0]
    if pos:
        names.update({int(r[0]): r[1] for r in _q(f"SELECT entry, name FROM creature_template WHERE entry IN ({_ids_sql(pos)})")})
    if neg:
        names.update({-int(r[0]): r[1] for r in _q(f"SELECT entry, name FROM gameobject_template WHERE entry IN ({_ids_sql(neg)})")})
    icons = {}
    disp = {int(i['displayid']) for i in items.values()}
    if disp:
        icons = {int(r['id']): r['icon_1'] for r in _dbc(f"SELECT id, icon_1 FROM itemdisplayinfo WHERE id IN ({_ids_sql(disp)})")}
    giver = _q(f"SELECT t.name FROM creature_queststarter s JOIN creature_template t ON t.entry = s.id WHERE s.quest = {int(qid)}")
    zone, sort = '', int(q['QuestSortID'])
    if sort > 0:
        r = _dbc(f"SELECT name_enus FROM areatable WHERE id = {sort}")
        zone = r[0]['name_enus'] if r else ''
    elif sort < 0:
        r = _dbc(f"SELECT name_enus FROM questsort WHERE id = {-sort}")
        zone = r[0]['name_enus'] if r else ''
    races = int(q['AllowableRaces'])
    side = 'Horde' if races and not races & 3149 else 'Alliance' if races and not races & 946 else ''
    reps = [int(q[f'RewardFactionID{i}']) for i in range(1, 6)
            if int(q[f'RewardFactionID{i}']) and int(q[f'RewardFactionValue{i}'])]
    rep_names = {}
    if reps:
        rep_names = {int(r['id']): r['name_enus'] for r in _dbc(f"SELECT id, name_enus FROM faction WHERE id IN ({_ids_sql(reps)})")}
    return dict(q=q, items=items, icons=icons, names=names, giver=giver[0][0] if giver else '',
                zone=zone, side=side, reps=[rep_names.get(f, f'#{f}') for f in reps])


_INDEX = None


def asset_index() -> dict[str, Path]:
    """lower-case client path ('interface/worldmap/x/x1.blp') -> file, resolved the way the client
    stacks MPQs: stock locale-enUS < patch-enUS < -2 < -3 < our PATCH-<letter> zpaks (later letter
    wins, higher zpak priority wins inside a letter). Only Interface/Icons and Interface/WorldMap."""
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    roots = [STOCK_FILES / n / 'Interface' for n in ('locale-enUS', 'patch-enUS', 'patch-enUS-2', 'patch-enUS-3')]
    zp = []
    for j in CRAFT.glob('zpaks/*/zpak.json'):
        try:
            m = json.loads(j.read_text())
        except ValueError:
            continue
        cp = m.get('client_patch')
        letter = cp.get('letter') if isinstance(cp, dict) else cp
        root = j.parent / 'mpq' / 'parsed-assets' / 'INTERFACE'
        if m.get('enabled') and letter and root.exists():
            zp.append((str(letter), m.get('priority', 100), root))
    roots += [r for _, _, r in sorted(zp, key=lambda t: (t[0], t[1]))]
    idx = {}
    for root in roots:
        if not root.exists():
            continue
        for sub in root.iterdir():
            if sub.is_dir() and sub.name.lower() in ('icons', 'worldmap'):
                for f in sub.rglob('*'):
                    if f.is_file():
                        idx['interface/' + str(f.relative_to(root)).lower()] = f
    _INDEX = idx
    return idx


def open_blp(path):
    """RGBA PIL image of a BLP file.

    Pillow picks the image mode from the header's alphaDepth but the DXT codec from alphaEncoding.
    A BLP2 that says DXT3/DXT5 (alphaEncoding 1/7) with alphaDepth 0 is decoded as RGBA blocks into
    an RGB image, so every row is read at the wrong stride and the tile comes out as grey/green
    noise (Open Azeroth's Stormwind5.blp, 2026-12-20). The client takes the DXT format from
    alphaEncoding as well, so read such a file as alphaDepth 8 and drop the alpha it never uses."""
    import io
    from PIL import Image
    b = Path(path).read_bytes()
    if b[:4] == b'BLP2' and len(b) > 11 and b[8] == 2 and b[9] == 0 and b[10] in (1, 7):
        im = Image.open(io.BytesIO(b[:9] + bytes([8]) + b[10:])).convert('RGBA')
        im.putalpha(255)
        return im
    return Image.open(io.BytesIO(b)).convert('RGBA')


def _blp(rel):
    """RGBA image of a client file, or None."""
    f = asset_index().get(rel.lower().replace('\\', '/'))
    if not f:
        return None
    try:
        return open_blp(f)
    except Exception:
        return None


def _icon(name):
    """PIL image of an inventory icon by basename (client MPQ stacking; question mark if missing)."""
    from PIL import Image
    name = name or 'INV_Misc_QuestionMark'
    cache = RENDER_DIR / '.icons'
    cache.mkdir(parents=True, exist_ok=True)
    png = cache / f'{name.lower()}.png'
    if png.exists():
        return Image.open(png).convert('RGB')
    im = _blp(f'interface/icons/{name}.blp')
    if im is None and STOCK_ICONS.exists():
        for p in STOCK_ICONS.iterdir():
            if p.name.lower() == f'{name}.blp'.lower():
                try:
                    im = open_blp(p)
                except Exception:
                    pass
                break
    if im is None:
        return _icon('INV_Misc_QuestionMark') if name.lower() != 'inv_misc_questionmark' \
            else Image.new('RGB', (64, 64), (40, 40, 40))
    im = im.convert('RGB')
    im.save(png)
    return im


# --------------------------------------------------------------------------- map
MAP_W, MAP_H = 1002, 668        # visible part of the 4x3 grid of 256 px world map tiles


def map_data(qid: int, q: dict, wma: int = 0) -> dict | None:
    """World map area, POI polygons and giver/ender spots for a quest (None: nothing to draw).
    `wma` = draw this WorldMapArea, not the one of the quest's POI (a rare handed in outside its own zone)."""
    poi = _dicts(f"SELECT id, ObjectiveIndex, MapID, WorldMapAreaId FROM quest_poi WHERE QuestID = {int(qid)} ORDER BY id")
    pts = {}
    for r in _q(f"SELECT Idx1, X, Y FROM quest_poi_points WHERE QuestID = {int(qid)} ORDER BY Idx1, Idx2"):
        pts.setdefault(int(r[0]), []).append((float(r[1]), float(r[2])))
    # the objective's map, not the turn-in's: a hunt in another zone (Steelsnap 1131: turn-in Mulgore,
    # objective Thousand Needles) drew the turn-in map and never showed the area
    obj = [r for r in poi if int(r['ObjectiveIndex']) >= 0]
    wma = int(wma) or (int((obj or poi)[0]['WorldMapAreaId']) if poi else 0)
    if not wma and int(q['QuestSortID']) > 0:
        r = _dbc(f"SELECT id FROM worldmaparea WHERE area_id = {int(q['QuestSortID'])}")
        wma = int(r[0]['id']) if r else 0
    if not wma:
        return None
    a = _dbc(f"SELECT * FROM worldmaparea WHERE id = {wma}")
    if not a:
        return None
    a = a[0]
    spots = []      # (kind, x, y, 'creature 123' | 'gameobject 456'): the source decides a joint !? marker
    for kind, role in (('!', 'queststarter'), ('?', 'questender')):
        for tbl in ('creature', 'gameobject'):
            r = _q(f"SELECT c.position_x, c.position_y, s.id FROM {tbl}_{role} s JOIN {tbl} c ON c.id = s.id "
                   f"WHERE s.quest = {int(qid)} AND c.map = {int(a['map_id'])} ORDER BY c.guid LIMIT 1")
            if r:
                spots.append((kind, float(r[0][0]), float(r[0][1]), f'{tbl} {r[0][2]}'))
                break
    overlays = _dbc(f"SELECT texture_name, texture_width, texture_height, offset_x, offset_y FROM worldmapoverlay "
                    f"WHERE map_area_id = {wma}")
    return dict(dir=a['area_name'], left=float(a['loc_left']), right=float(a['loc_right']),
                top=float(a['loc_top']), bottom=float(a['loc_bottom']), overlays=overlays,
                polys=[(int(r['ObjectiveIndex']), pts.get(int(r['id']), [])) for r in poi
                       if int(r['WorldMapAreaId']) == wma], spots=spots)


JOINT_YD = 15                   # giver and turn-in closer than this (or the same NPC/GO) = one !? marker
POI_FILL = (255, 196, 0)        # quest area: yellow wash ...
POI_RIM = (255, 226, 90)        # ... with a bright soft rim, like the world map blob


def _chaikin(ring, n=4):
    """Corner-cut a closed ring n times: the hull's straight edges and corners become a rounded blob."""
    for _ in range(n):
        out = []
        for i, (x0, y0) in enumerate(ring):
            x1, y1 = ring[(i + 1) % len(ring)]
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        ring = out
    return ring


def poi_layer(size, rings, ss=4):
    """RGBA overlay of quest POI areas (pixel rings, every quest_poi_points vertex) drawn the way the
    world map's blob frame does: the real polygon, rounded, overlapping areas merged into one blob,
    a translucent fill and a bright rim that fades out. Not a bounding box: a box on the card is a box
    in quest_poi_points (fix the data with `zep world quest poi-area`)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    w, h = size
    mask = Image.new('L', (w * ss, h * ss), 0)
    md = ImageDraw.Draw(mask)
    for ring in rings:
        md.polygon([(x * ss, y * ss) for x, y in _chaikin(ring)], fill=255)
    mask = mask.resize(size, Image.LANCZOS)
    m = np.asarray(mask, dtype=np.float32) / 255
    rim = m - np.asarray(mask.filter(ImageFilter.MinFilter(5)), dtype=np.float32) / 255      # ~2 px inside edge
    glow = np.asarray(Image.fromarray((rim * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(4)),
                      dtype=np.float32) / 255
    fill_a = m * 0.30
    rim_a = np.clip(np.maximum(rim * 0.95, glow * 1.4), 0, 1)
    a = rim_a + fill_a * (1 - rim_a)
    t = np.divide(rim_a, a, out=np.zeros_like(a), where=a > 0)[..., None]
    rgb = np.array(POI_FILL, np.float32) * (1 - t) + np.array(POI_RIM, np.float32) * t
    out = np.dstack([rgb, a[..., None] * 255]).clip(0, 255).astype('uint8')
    return Image.fromarray(out, 'RGBA')


def quest_marker(d, x, y, kind, r=13):
    """Quest giver '!' / turn-in '?' badge; kind '!?' = one badge for a quest that starts and ends at
    the same NPC or spot (two side-by-side badges read as two places)."""
    from PIL import ImageFont
    if kind == '!?':
        r += 3
    d.ellipse([x - r, y - r, x + r, y + r], fill=(30, 20, 0, 255), outline=(255, 209, 0, 255), width=3)
    if kind == '!?':
        f = ImageFont.truetype(str(FONT), 20)
        for ch, dx in (('!', -5), ('?', 4)):
            d.text((x + dx, y + 1), ch, font=f, fill=(255, 209, 0), anchor='mm', stroke_width=1, stroke_fill=(0, 0, 0))
    else:
        d.text((x, y + 1), kind, font=ImageFont.truetype(str(FONT), 22), fill=(255, 209, 0), anchor='mm',
               stroke_width=1, stroke_fill=(0, 0, 0))


def draw_map(m: dict):
    """The zone's world map (fully explored: base tiles + every overlay) with the quest's POI areas,
    the giver (!) and the turn-in (?). RGBA image MAP_W x MAP_H, or None without map art."""
    from PIL import Image, ImageDraw
    d0 = m['dir']
    base = Image.new('RGBA', (1024, 768), (0, 0, 0, 255))
    found = 0
    for i in range(12):
        t = _blp(f'interface/worldmap/{d0}/{d0}{i + 1}.blp')
        if t is not None:
            base.paste(t, ((i % 4) * 256, (i // 4) * 256))
            found += 1
    if not found:
        return None
    for o in m['overlays']:
        w, h, ox, oy = (int(o[k]) for k in ('texture_width', 'texture_height', 'offset_x', 'offset_y'))
        cols = -(-w // 256)
        n = 0
        for ty in range(0, h, 256):
            for tx in range(0, w, 256):
                n += 1
                t = _blp(f"interface/worldmap/{d0}/{o['texture_name']}{n}.blp")
                if t is not None:
                    base.alpha_composite(t, (ox + tx, oy + ty))
    img = base.crop((0, 0, MAP_W, MAP_H))

    def xy(wx, wy):
        return ((m['left'] - wy) / (m['left'] - m['right']) * MAP_W,
                (m['top'] - wx) / (m['top'] - m['bottom']) * MAP_H)
    img.alpha_composite(poi_layer(img.size, [[xy(x, y) for x, y in pts] for idx, pts in m['polys']
                                             if idx >= 0 and len(pts) >= 3]))
    d = ImageDraw.Draw(img)
    turnin = [pts[0] for idx, pts in m['polys'] if idx < 0 and pts]
    spots = list(m['spots'])
    if turnin:                          # the POI turn-in point is where the client draws the ?
        src = next((sp[3] for sp in spots if sp[0] == '?'), '')
        spots = [sp for sp in spots if sp[0] != '?'] + [('?', *turnin[0], src)]
    giver = next((sp for sp in spots if sp[0] == '!'), None)
    ender = next((sp for sp in spots if sp[0] == '?'), None)
    if giver and ender and (giver[3] == ender[3] or math.dist(giver[1:3], ender[1:3]) <= JOINT_YD):
        spots = [('!?', *ender[1:])]    # starts and ends at the same NPC/spot: one marker, not two places
    marks = [(sp[0], *xy(sp[1], sp[2])) for sp in spots]
    marks = [mk for mk in marks if 0 <= mk[1] <= MAP_W and 0 <= mk[2] <= MAP_H]   # giver/ender in another zone
    r = 13
    for k, x, y in sorted(marks, key=lambda t: t[0] == '?'):
        if k == '!' and any(abs(x - mx) < 2 * r and abs(y - my) < 2 * r for kk, mx, my in marks if kk == '?'):
            x -= 2 * r + 4              # two different NPCs close together: side by side, not on top
        quest_marker(d, x, y, k, r)
    return img


# --------------------------------------------------------------------------- drawing
def _wrap(draw, text, font, width):
    lines = []
    for para in text.split('\n'):
        if not para.strip():
            lines.append('')
            continue
        cur = ''
        for word in para.split(' '):
            t = (cur + ' ' + word).strip()
            if draw.textlength(t, font=font) <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def draw_quest(data: dict, out: Path) -> Path:
    """Draw one quest panel to `out` (PNG)."""
    from PIL import Image, ImageDraw, ImageFont
    q, S = data['q'], SCALE
    W, pad = 380 * S, 12 * S
    inner = W - 2 * pad
    img = Image.new('RGB', (W, 3000 * S), PANEL)
    d = ImageDraw.Draw(img)

    def font(size):
        return ImageFont.truetype(str(FONT), size * S)
    f_title, f_head, f_body, f_small = font(17), font(15), font(11), font(9)
    y = pad

    def block(txt, f, color, gap=3):
        nonlocal y
        for line in _wrap(d, txt, f, inner):
            d.text((pad, y), line, font=f, fill=color)
            y += f.size + gap * S

    meta = '  -  '.join(x for x in [f"Level {q['QuestLevel']}" if int(q['QuestLevel']) > 0 else '',
                                     data['side'], data['zone'], data['giver']] if x)
    block(meta, f_small, GREY)
    y += 4 * S
    block(_tokens(q['LogTitle']), f_title, GOLD)
    y += 2 * S
    if _unescape(q['LogDescription']):
        block(_tokens(q['LogDescription']), f_body, TEXT)
        y += 6 * S
    for i in range(1, 5):
        n, c = int(q[f'RequiredNpcOrGo{i}']), int(q[f'RequiredNpcOrGoCount{i}'])
        if n and c:
            label = _tokens(q.get(f'ObjectiveText{i}', '')) or (data['names'].get(n, f'#{n}') + (' slain' if n > 0 else ''))
            block(f'{label}: 0/{c}', f_body, GREY)
    for i in range(1, 7):
        it, c = int(q[f'RequiredItemId{i}']), int(q[f'RequiredItemCount{i}'])
        if it and c:
            block(f"{_unescape(data['items'].get(it, {}).get('name', f'#{it}'))}: 0/{c}", f_body, GREY)
    y += 8 * S
    block('Description', f_head, GOLD, gap=6)
    block(_tokens(q['QuestDescription']), f_body, TEXT)
    y += 10 * S

    choices = [(int(q[f'RewardChoiceItemID{i}']), int(q[f'RewardChoiceItemQuantity{i}'])) for i in range(1, 7)]
    choices = [c for c in choices if c[0]]
    fixed = [(int(q[f'RewardItem{i}']), int(q[f'RewardAmount{i}'])) for i in range(1, 5)]
    fixed = [c for c in fixed if c[0]]
    money = max(0, int(int(q['RewardMoney']) * _config_rate('Rate.RewardQuestMoney')))
    xp = _xp(int(q['QuestLevel']), int(q['RewardXPDifficulty']))
    if choices or fixed or money or xp:
        block('Rewards', f_head, GOLD, gap=6)

    def grid(entries):
        nonlocal y
        gap, bh = 6 * S, 36 * S
        bw = (inner - gap) // 2
        for k, (it, cnt) in enumerate(entries):
            row = data['items'].get(it, {})
            qual = int(row.get('Quality', 1) or 1)
            col = QUALITY.get(qual, TEXT)
            x0, y0 = pad + (k % 2) * (bw + gap), y + (k // 2) * (bh + gap)
            d.rectangle([x0, y0, x0 + bw, y0 + bh], fill=BOX, outline=col if qual >= 2 else INNER, width=S)
            ic = _icon(data['icons'].get(int(row.get('displayid', 0) or 0))).resize((bh - 2 * S, bh - 2 * S))
            img.paste(ic, (x0 + S, y0 + S))
            if cnt > 1:
                d.text((x0 + bh - 3 * S, y0 + bh - 3 * S), str(cnt), font=f_small, fill=TEXT, anchor='rd',
                       stroke_width=S, stroke_fill=EDGE)
            lines = _wrap(d, _unescape(row.get('name', f'#{it}')), f_body, bw - bh - 8 * S)[:2]
            ty = y0 + (bh - len(lines) * (f_body.size + 2 * S)) // 2
            for line in lines:
                d.text((x0 + bh + 5 * S, ty), line, font=f_body, fill=col)
                ty += f_body.size + 2 * S
        y += ((len(entries) + 1) // 2) * (bh + gap) + 2 * S

    if choices:
        block('You will be able to choose one of these rewards:', f_body, TEXT)
        y += 2 * S
        grid(choices)
    if fixed:
        block('You will also receive:' if choices else 'You will receive:', f_body, TEXT)
        y += 2 * S
        grid(fixed)

    def value_line(label, draw_value):
        nonlocal y
        d.text((pad, y + 2 * S), label, font=f_body, fill=TEXT)
        draw_value(pad + int(d.textlength(label, font=f_body)) + 14 * S)
        y += f_head.size + 8 * S

    if money:
        def coins(x):
            for v, col in ((money // 10000, (255, 215, 0)), (money // 100 % 100, (199, 199, 207)),
                           (money % 100, (200, 117, 55))):
                if not v:
                    continue
                d.text((x, y), str(v), font=f_head, fill=TEXT)
                x += int(d.textlength(str(v), font=f_head)) + 3 * S
                r, cy = 5 * S, y + f_head.size // 2 + 2 * S
                d.ellipse([x, cy - r, x + 2 * r, cy + r], fill=col, outline=EDGE)
                x += 2 * r + 8 * S
        value_line('You will also receive:' if (choices or fixed) else 'You will receive:', coins)
    if xp:
        value_line('Experience:', lambda x: d.text((x, y), str(xp), font=f_head, fill=TEXT))
    if data['reps']:
        block('Reputation: ' + ', '.join(data['reps']), f_small, GREY)
    y += pad - 3 * S
    body = img.crop((0, 0, W, y))

    def frame(h):
        """The log panel framed, its background run down to height h (the card's full height)."""
        f = Image.new('RGB', (W + 4 * S, h), EDGE)
        f.paste(Image.new('RGB', (W + 2 * S, h - 2 * S), INNER), (S, S))
        f.paste(Image.new('RGB', (W, h - 4 * S), PANEL), (2 * S, 2 * S))
        f.paste(body, (2 * S, 2 * S))
        return f
    framed = frame(y + 4 * S)
    card = framed
    mp = data.get('map')
    tips = reward_tooltips(data)
    if mp is not None or tips:
        gap = 10 * S
        if tips or framed.height <= MAP_H * 1.2:
            mw = MAP_W * 6 // 5
        else:
            mw = int(MAP_W * framed.height / MAP_H)
        mh = mw * MAP_H // MAP_W if mp is not None else 0
        strip = tooltip_strip(tips, mw + 4 * S) if tips else None
        right_h = (mh + 4 * S if mp is not None else 0) + ((gap if mp is not None else 0) + strip.height if strip else 0)
        H = max(framed.height, right_h)
        framed = frame(H)                       # the log runs the card's full height
        card = Image.new('RGB', (framed.width + gap + mw + 4 * S, H), BOX)
        card.paste(framed, (0, 0))
        x0, ty = framed.width + gap, 0
        if mp is not None:
            mpi = mp.convert('RGB').resize((mw, mh), Image.LANCZOS)
            card.paste(Image.new('RGB', (mw + 4 * S, mh + 4 * S), EDGE), (x0, 0))
            card.paste(Image.new('RGB', (mw + 2 * S, mh + 2 * S), INNER), (x0 + S, S))
            card.paste(mpi, (x0 + 2 * S, 2 * S))
            ty = mh + 4 * S + gap
        if strip:
            card.paste(strip, (x0, ty))
    out.parent.mkdir(parents=True, exist_ok=True)
    card.save(out)
    return out


CUSTOM_ITEM_MIN = 56900   # hand-made items: no outside database page, so the render carries their tooltip


def reward_tooltips(data: dict) -> list[tuple[int, object]]:
    """(entry, icon) for each custom equippable reward (choice + fixed), in reward order. Quest items,
    bags of loot and other non-equip rewards get no tooltip (user rule, 2026-12-13)."""
    q = data['q']
    ids = [int(q[f'RewardChoiceItemID{i}']) for i in range(1, 7)] + [int(q[f'RewardItem{i}']) for i in range(1, 5)]
    out = []
    for e in ids:
        row = data['items'].get(e, {})
        if e >= CUSTOM_ITEM_MIN and int(row.get('InventoryType', 0) or 0) and e not in [x for x, _ in out]:
            out.append((e, _icon(data['icons'].get(int(row.get('displayid', 0) or 0)))))
    return out


def tooltip_strip(tips, width, effects=None):
    """The reward tooltips side by side across `width`, each with its icon at the top left
    (as on database sites); the strip is as tall as the tallest tooltip.
    effects: optional list of spell-line lists, one per tip (rare_render.item_tooltip)."""
    from PIL import Image
    from lib.rare_render import item_tooltip
    S = SCALE
    gap, ic = 8 * S, 36 * S
    n = len(tips)
    slot = (width - gap * (n - 1)) // n
    tw = slot - ic - 4 * S
    imgs = [item_tooltip(e, width=tw, effects=fx) for (e, _), fx in zip(tips, effects or [()] * n)]
    h = max(i.height for i in imgs)
    strip = Image.new('RGB', (width, h), BOX)
    for k, ((e, icon), t) in enumerate(zip(tips, imgs)):
        x = k * (slot + gap)
        strip.paste(Image.new('RGB', (ic, ic), EDGE), (x, 0))
        strip.paste(icon.convert('RGB').resize((ic - 2 * S, ic - 2 * S), Image.LANCZOS), (x + S, S))
        strip.paste(t, (x + ic + 4 * S, 0))
    return strip


def _slug(title):
    return re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')[:60]


def render(ids, echo=print, outdir: Path | None = None) -> dict[int, Path]:
    """Draw each quest to outdir (default RENDER_DIR/<date>/) and record it in the manifest."""
    outdir = outdir or RENDER_DIR / time.strftime('%Y-%m-%d')
    done = {}
    for qid in ids:
        data = quest_data(int(qid))
        md = map_data(int(qid), data['q'])
        data['map'] = draw_map(md) if md else None
        title = _unescape(data['q']['LogTitle'])
        done[int(qid)] = draw_quest(data, outdir / f'{qid}_{_slug(title)}.png')
        echo(f'{qid} {title}: {done[int(qid)]}')
    m = load_manifest()
    fp = fingerprints(done)
    for qid, png in done.items():
        m['rendered'][str(qid)] = {'hash': fp[qid], 'file': str(png), 'at': time.strftime('%Y-%m-%d %H:%M:%S')}
    save_manifest(m)
    return done


# --------------------------------------------------------------------------- discord
WEBHOOK_FILE = Path(os.environ.get('ZEP_DISCORD_QUEST_WEBHOOK_FILE', Path.home() / '.config/zep/discord_quests.webhook'))


def webhook_url() -> str | None:
    """Discord channel webhook for quest posts: env ZEP_DISCORD_QUEST_WEBHOOK, else the file
    ~/.config/zep/discord_quests.webhook (one line). Never stored in the repo."""
    url = os.environ.get('ZEP_DISCORD_QUEST_WEBHOOK')
    if not url and WEBHOOK_FILE.exists():
        url = WEBHOOK_FILE.read_text().strip()
    return url or None


BOT_TOKEN_FILE = Path(os.environ.get('ZEP_DISCORD_BOT_TOKEN_FILE', Path.home() / '.config/zep/discord_bot.token'))
CHANNEL_FILE = Path(os.environ.get('ZEP_DISCORD_QUEST_CHANNEL_FILE', Path.home() / '.config/zep/discord_quests.channel'))
DISCORD_API = 'https://discord.com/api/v10'


def bot_target(channel: str | None = None):
    """(token, channel_id) for posting as the WoWChat Discord bot, or None.
    Token: env ZEP_DISCORD_BOT_TOKEN, else ~/.config/zep/discord_bot.token (same token as the WoWChat
    container's TOKEN env; wowchat.conf only says ${?TOKEN}). Channel: argument, else
    ~/.config/zep/discord_quests.channel; a name (with or without #) or a numeric id."""
    import requests
    tok = os.environ.get('ZEP_DISCORD_BOT_TOKEN') or (BOT_TOKEN_FILE.read_text().strip() if BOT_TOKEN_FILE.exists() else '')
    if not tok:
        return None
    channel = (channel or (CHANNEL_FILE.read_text().strip() if CHANNEL_FILE.exists() else '')).lstrip('#')
    if not channel:
        raise RuntimeError(f'bot token found but no channel: pass --channel NAME or write it to {CHANNEL_FILE}')
    if channel.isdigit():
        return tok, channel
    h = {'Authorization': f'Bot {tok}'}
    gs = requests.get(f'{DISCORD_API}/users/@me/guilds', headers=h, timeout=20)
    if gs.status_code == 401:
        raise RuntimeError('Discord refused the bot token (401)')
    gs.raise_for_status()
    for g in gs.json():
        for c in requests.get(f"{DISCORD_API}/guilds/{g['id']}/channels", headers=h, timeout=20).json():
            if c.get('type') in (0, 5) and c.get('name', '').lower() == channel.lower():
                return tok, c['id']
    raise RuntimeError(f'the bot sees no text channel named #{channel}')


def unposted() -> list[int]:
    """Rendered quests whose current render has not been posted yet (baseline quests never count)."""
    m = load_manifest()
    posted = m.get('posted', {})
    return sorted(int(k) for k, r in m['rendered'].items()
                  if posted.get(k, {}).get('hash') != r['hash'] and Path(r.get('file', '')).exists())


def post_payload(qid: int) -> tuple[dict, Path]:
    """Discord webhook message (embed + attached render) for one rendered quest."""
    m = load_manifest()
    r = m['rendered'].get(str(qid))
    if not r or not Path(r.get('file', '')).exists() or fingerprints([qid])[qid] != r['hash']:
        render([qid], echo=lambda s: None)          # never post a stale or missing render
        r = load_manifest()['rendered'][str(qid)]
    data = quest_data(qid)
    q = data['q']
    png = Path(r['file'])
    side = f" ({data['side']})" if data['side'] else ''
    embed = {
        'title': _unescape(q['LogTitle']),
        'description': f"Level {q['QuestLevel']}{side}" + (f" - {data['giver']}" if data['giver'] else '')
                       + (f"\n{_tokens(q['LogDescription'])}" if _unescape(q['LogDescription']) else ''),
        'color': 0xFFD100,
        'image': {'url': f'attachment://{png.name}'},
        'footer': {'text': f'Quest {qid}'},
    }
    heading = f"**New quest in {data['zone']}**" if data['zone'] else '**New quest**'
    return {'username': 'Zeppelin Quests', 'content': heading, 'embeds': [embed]}, png


def mark_posted(ids):
    """Record quests as posted without sending (ported Blizzard quests, test quests)."""
    m = load_manifest()
    for qid in ids:
        r = m['rendered'].get(str(qid))
        if r:
            m.setdefault('posted', {})[str(qid)] = {'hash': r['hash'], 'at': time.strftime('%Y-%m-%d %H:%M:%S'),
                                                     'skipped': True}
    save_manifest(m)


def post(ids, echo=print, dry_run=False, channel=None) -> list[int]:
    """Post quests to Discord, one message each, as the WoWChat bot (token + channel) or through a
    channel webhook; records the posted hash."""
    import requests
    url, headers, bot = None, {}, None
    if not dry_run:
        bot = bot_target(channel)
        if bot:
            url, headers = f'{DISCORD_API}/channels/{bot[1]}/messages', {'Authorization': f'Bot {bot[0]}'}
        else:
            url = webhook_url()
        if not url:
            raise RuntimeError(f'nowhere to post: put the chat bot token in {BOT_TOKEN_FILE} and the channel '
                               f'name in {CHANNEL_FILE}, or a webhook URL in {WEBHOOK_FILE}')
    done = []
    for qid in ids:
        payload, png = post_payload(int(qid))
        if dry_run:
            echo(f"{qid}: would post {payload['content']} / {payload['embeds'][0]['title']} + {png.name}")
            continue
        with png.open('rb') as fh:
            if bot:
                payload = {k: v for k, v in payload.items() if k != 'username'}   # bots post under their own name
            resp = requests.post(url, params={} if bot else {'wait': 'true'}, headers=headers, timeout=30,
                                 data={'payload_json': json.dumps(payload)},
                                 files={'files[0]': (png.name, fh, 'image/png')})
        if resp.status_code >= 300:
            raise RuntimeError(f'quest {qid}: Discord answered {resp.status_code} {resp.text[:200]}')
        m = load_manifest()
        m.setdefault('posted', {})[str(qid)] = {'hash': m['rendered'][str(qid)]['hash'],
                                                 'at': time.strftime('%Y-%m-%d %H:%M:%S')}
        save_manifest(m)
        done.append(int(qid))
        echo(f'{qid}: posted')
    return done
