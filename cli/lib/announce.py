"""Feature announcements (ACF-244 first): a Discord post for a new GAME FEATURE (a system, not one quest/rare/place).

Post = message text + card. The TEXT is the heading plus ONE opener sentence (user rule 2026-12-16: the card carries
the description; repeating the blurb and bullets in the message is noise). The CARD (embed image) shows what it
looks like in game: title, blurb, the bullets, then real ACF-219 client screenshots with captions.

One JSON spec per announcement in cli/data/announcements/<key>.json:
  key       file name and queue id (announce-<key>); footer 'Announcement <key>' (WoWChat matches on it)
  kicker    small line above the title, e.g. 'New feature'
  title     card + embed title                      meta   one line under the title ('First zone: Thousand Needles')
  blurb     2-3 sentences, players' view            points ['how it works' bullets] - card only; optional (none = no 'How it works' section)
  opener    optional: the ONE sentence the message text carries (default: the blurb's first sentence)
  shots     [{file, crop: [x0, y0, x1, y1] px of the PNG, caption}] - real client shots (ACF-219 Track B, 4K:
            ZEP_CLIENT_RES=3840x2160), stacked under the text, each with its caption
  panels    optional, drawn before the shots: rendered DBC panels (lib/spell_card.py), each
            {family, abilities, also, where} (a hunter pet family: icon, talent tree, ability tooltips,
            'Also knows' chips), {spells} (plain spell tooltips) or {items: [entry, ...], caption} (up to 3 item
            tooltips side by side, read from item_template). An item may be {entry, with: [aura spell ids]}:
            its spell lines are then drawn as the client words them, with those auras' percentage
            modifiers applied (with: [] = the plain numbers). A spec with neither
            shots nor panels draws a text-only card and needs points.
            {tiers: [{entry, points: [1-2 short effects], name}, ...], caption} = an item progression (profession
            tools): per tier a large icon, the item name (from item_template unless name is given) and the points,
            with arrows from tier to tier. No tooltips, so the points are the only place for the effects.
            Up to 4 tiers stand in one row; more are split into even rows (5 = 3 + 2) that run back
            and forth: row 2 reads right to left, row 3 left to right, a short down arrow at each row end.
            {chat: [{type: '.gps', reply: [line, ...]}, ...], caption} = chat commands and the server's answers, drawn
            as a chat box: the typed line in white, the reply in system yellow. Copy the reply from a real run (packet
            bot, player account); cut a long one with a '...' line.
            {item: entry, with: [aura ids]} = the key item of a feature: a large icon beside its own tooltip, spell lines
            included. {icons: [spell id, ...], caption} = large spell icons with the name only, no tooltips (up to 5
            in a row). {heading, points} = a text section with its own heading, for a card whose bullets need more than
            the one 'How it works' list (leave the spec's points out then);
            without points it is only the title of the panel under it. Example azerite_shards.
            {columns: [{image, title, text, items: [entry, ...]}, ...], caption} = 2 to 4 pictures side by side: each a
            picture file (`zep model render` PNG; flat background), a gold title, one grey line of text and the items it gives as icons
            with their names. Example creature_gathering.
            {pairs: [[{spell, race, image}, {spell, race, image}], ...], caption} = faction swaps: Alliance picture,
            two-headed arrow, Horde picture, the race names underneath, two pairs in a row (an odd last pair is centred). Every pair must be a row of
            account_bound_factionchange_spells (auth DB). Pictures: `zep model render` PNGs. Example shared_mounts_pets.
  card      optional {blurb, points}: shorter wording for the CARD (keep the card succinct)
  issue     tracker (ACF-/ACI-), shown top right on the card and after the heading in the text; the post
            rule: announce only what passed its ACF-219 test
"""
from __future__ import annotations

import json
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
SPEC_DIR = CRAFT / 'cli' / 'data' / 'announcements'
OUT_DIR = CRAFT.parent / 'quest-renders' / 'announcements'
COLOUR = 0xFF8000            # rare orange; announcements are side-neutral
ACCENT = (255, 128, 0)
UPLOAD_MB = 9.5


def spec_path(key: str) -> Path:
    return SPEC_DIR / f'{key}.json'


def load(key: str) -> dict:
    p = spec_path(key)
    if not p.exists():
        raise ValueError(f'no announcement {key!r} ({p}); have: {sorted(x.stem for x in SPEC_DIR.glob("*.json"))}')
    s = json.loads(p.read_text())
    for f in ('key', 'title', 'blurb'):
        if f not in s:
            raise ValueError(f'{p}: missing {f!r}')
    s.setdefault('points', [])
    s.setdefault('shots', [])
    s.setdefault('panels', [])
    if not s['shots'] and not s['panels'] and not s['points']:
        raise ValueError(f'{p}: needs shots, panels or points')
    for sh in s['shots']:
        if not Path(sh['file']).exists():
            raise ValueError(f"{key}: shot {sh['file']} not found")
    return s


def opener(s: dict) -> str:
    """The one sentence the message carries: spec 'opener', else the blurb's first sentence."""
    if s.get('opener'):
        return s['opener']
    import re
    return re.split(r'(?<=[.!?])\s+', s['blurb'].strip(), maxsplit=1)[0]


def text(s: dict) -> str:
    """The message content: heading + one opener sentence; the card carries the rest."""
    lines = [f"**{s.get('kicker', 'New feature')}: {s['title']}**" + (f" ({s['issue']})" if s.get('issue') else '')]
    if s.get('meta'):
        lines.append(f"*{s['meta']}*")
    lines += ['', opener(s)]
    return '\n'.join(lines)


def payload(key: str) -> tuple[dict, Path]:
    s = load(key)
    png = OUT_DIR / f'{key}_card.png'
    newest = max([Path(__file__).stat().st_mtime, spec_path(key).stat().st_mtime,
                  *((Path(__file__).parent / f).stat().st_mtime
                    for f in ('spell_card.py', 'quest_render.py', 'rare_render/__init__.py'))] +
                 [Path(sh['file']).stat().st_mtime for sh in s['shots']] +
                 [Path(c['image']).stat().st_mtime for p in s['panels'] for c in p.get('columns', [])] +
                 [Path(m['image']).stat().st_mtime for p in s['panels'] for pair in p.get('pairs', []) for m in pair])
    if not png.exists() or png.stat().st_mtime < newest:
        card(key)
    if png.stat().st_size / 1e6 > UPLOAD_MB:
        raise ValueError(f'{key}: card {png.stat().st_size / 1e6:.1f} MB, over the {UPLOAD_MB} MB Discord budget')
    content = text(s)
    if len(content) > 2000:
        raise ValueError(f'{key}: text {len(content)} characters, over Discord\'s 2000')
    embed = {'title': s['title'], 'color': COLOUR, 'image': {'url': f'attachment://{png.name}'},
             'footer': {'text': f"Announcement {s['key']}"}}
    return {'content': content, 'embeds': [embed]}, png


def items_panel(pn: dict, width: int):
    """Item tooltips side by side, each with its icon (the quest cards' reward strip), under an optional caption."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    from lib import spell_card
    S, items = qr.SCALE, [e if isinstance(e, dict) else {'entry': e} for e in pn['items']]
    ids = [int(e['entry']) for e in items]
    if len(ids) > 3:
        raise ValueError('an items panel holds at most 3 items (the tooltips get too narrow)')
    disp = {int(r['entry']): int(r['displayid'])
            for r in qr._dicts(f'SELECT entry, displayid FROM item_template WHERE entry IN ({qr._ids_sql(ids)})')}
    if missing := [e for e in ids if e not in disp]:
        raise ValueError(f'items panel: no item_template row for {missing}')
    icons = {int(r['id']): r['icon_1'] for r in qr._dbc(
        f'SELECT id, icon_1 FROM itemdisplayinfo WHERE id IN ({qr._ids_sql(disp.values())})')}
    pad, top = 16 * S, 44 * S if pn.get('caption') else 16 * S
    strip = qr.tooltip_strip([(e, qr._icon(icons.get(disp[e]))) for e in ids], width - 2 * pad,
                             [spell_card.item_effects(e['entry'], e['with']) if 'with' in e else () for e in items])
    out = Image.new('RGB', (width, top + strip.height + pad), qr.BOX)
    if pn.get('caption'):
        ImageDraw.Draw(out).text((pad, 10 * S), pn['caption'], font=ImageFont.truetype(str(qr.FONT), 16 * S), fill=qr.GOLD)
    out.paste(strip, (pad, top))
    return out


TIERS_PER_ROW = 4                    # 5 columns are too narrow for "-10% crafting time" on one line


def tiers_panel(pn: dict, width: int):
    """An item progression: per tier a large icon, the item name and 1-2 dot points, arrows from tier to tier.
    Rows run back and forth (odd rows left to right, even rows right to left), so the next row starts directly
    under the end of the last one and a short arrow leads straight down to it."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    S, tiers = qr.SCALE, pn['tiers']
    if len(tiers) < 2:
        raise ValueError('a tiers panel needs at least 2 tiers')
    for t in tiers:
        if not 1 <= len(t.get('points', [])) <= 2:
            raise ValueError(f"tiers panel: item {t['entry']} needs 1 or 2 points")
    ids = {int(t['entry']) for t in tiers}
    rows = {int(r['entry']): r for r in qr._dicts(
        f'SELECT entry, name, Quality, displayid FROM item_template WHERE entry IN ({qr._ids_sql(ids)})')}
    if missing := sorted(ids - rows.keys()):
        raise ValueError(f'tiers panel: no item_template row for {missing}')
    icons = {int(r['id']): r['icon_1'] for r in qr._dbc(
        f"SELECT id, icon_1 FROM itemdisplayinfo WHERE id IN ({qr._ids_sql({int(r['displayid']) for r in rows.values()})})")}
    if missing := sorted(e for e, r in rows.items() if not icons.get(int(r['displayid']))):
        raise ValueError(f'tiers panel: no icon for {missing}')

    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731
    f_name, f_point = font(16), font(15)
    pad, icon, bullet = 16 * S, 72 * S, 13 * S
    name_h, line_h = 21 * S, 20 * S
    n_rows = -(-len(tiers) // TIERS_PER_ROW)
    per_row = -(-len(tiers) // n_rows)
    col = (width - 2 * pad) // per_row
    text_w = col - 14 * S
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))

    def wrap(text, f, w):
        lines = qr._wrap(probe, text, f, w)
        if too_wide := [x for x in lines if probe.textlength(x, font=f) > w]:
            raise ValueError(f'tiers panel: {too_wide[0]!r} is wider than its column')
        return lines

    cells = []
    for t in tiers:
        r = rows[int(t['entry'])]
        cells.append({'icon': qr._icon(icons[int(r['displayid'])]), 'colour': qr.QUALITY.get(int(r['Quality']), qr.TEXT),
                      'name': wrap(t.get('name') or qr._unescape(r['name']), f_name, text_w),
                      'points': [wrap(p, f_point, text_w - bullet) for p in t['points']]})
    grid = [cells[i:i + per_row] for i in range(0, len(cells), per_row)]

    top, turn = (46 if pn.get('caption') else 20) * S, 44 * S        # turn = the space of the row-to-row arrow
    names = [max(len(c['name']) for c in g) * name_h for g in grid]  # points of a row start on one line
    heights = [icon + 8 * S + nh + 6 * S + max(sum(len(p) * line_h + 3 * S for p in c['points']) for c in g)
               for g, nh in zip(grid, names)]
    out = Image.new('RGB', (width, top + sum(heights) + turn * (len(grid) - 1) + pad), qr.BOX)
    d = ImageDraw.Draw(out)
    if pn.get('caption'):
        d.text((pad, 12 * S), pn['caption'], font=font(16), fill=qr.GOLD)

    line, head = 3 * S, 8 * S

    def centre(n, k):
        """Middle of tier k of row n; every second row is filled from the right."""
        return pad + col * (per_row - 1 - k if n % 2 else k) + col // 2

    y = top
    for n, (g, nh, h) in enumerate(zip(grid, names, heights)):
        mid = y + icon // 2
        for k, c in enumerate(g):
            cx = centre(n, k)
            x = cx - icon // 2
            d.rectangle([x - S, y - S, x + icon, y + icon], fill=c['colour'])
            out.paste(c['icon'].resize((icon - 2 * S, icon - 2 * S), Image.LANCZOS), (x + S, y + S))
            ty = y + icon + 8 * S
            for ln in c['name']:
                d.text((cx, ty), ln, font=f_name, fill=c['colour'], anchor='ma')
                ty += name_h
            ty = y + icon + 8 * S + nh + 6 * S
            left = cx - (bullet + max(d.textlength(ln, font=f_point) for p in c['points'] for ln in p)) / 2
            for p in c['points']:
                d.ellipse([left, ty + 6 * S, left + 6 * S, ty + 12 * S], fill=ACCENT)
                for ln in p:
                    d.text((left + bullet, ty), ln, font=f_point, fill=qr.TEXT)
                    ty += line_h
                ty += 3 * S
            if k + 1 < len(g):
                way = -1 if n % 2 else 1
                x0, x1 = cx + way * (icon // 2 + 10 * S), centre(n, k + 1) - way * (icon // 2 + 10 * S)
                d.rectangle([min(x0, x1 - way * head), mid - line // 2, max(x0, x1 - way * head), mid + line // 2], fill=ACCENT)
                d.polygon([(x1, mid), (x1 - way * (head * 3 // 2), mid - head),
                           (x1 - way * (head * 3 // 2), mid + head)], fill=ACCENT)
        if n + 1 < len(grid):
            cx, tip = centre(n + 1, 0), y + h + turn - 6 * S
            d.rectangle([cx - line // 2, y + h + 6 * S, cx + line // 2, tip - head], fill=ACCENT)
            d.polygon([(cx, tip), (cx - head, tip - head * 3 // 2), (cx + head, tip - head * 3 // 2)], fill=ACCENT)
        y += h + turn
    return out


def item_panel(pn: dict, width: int):
    """The key item of a feature: a large icon beside the item's own tooltip, spell lines included."""
    from PIL import Image
    from lib import quest_render as qr
    from lib import spell_card
    from lib.rare_render import item_tooltip
    S, entry = qr.SCALE, int(pn['item'])
    rows = qr._dicts(f'SELECT displayid FROM item_template WHERE entry = {entry}')
    if not rows:
        raise ValueError(f'item panel: no item_template row for {entry}')
    icon = qr._dbc(f"SELECT icon_1 FROM itemdisplayinfo WHERE id = {int(rows[0]['displayid'])}")
    if not icon or not icon[0]['icon_1']:
        raise ValueError(f'item panel: no icon for {entry}')
    pad, size = 16 * S, 112 * S
    tip = item_tooltip(entry, width=width - 3 * pad - size, effects=spell_card.item_effects(entry, pn.get('with', [])))
    out = Image.new('RGB', (width, max(size, tip.height) + 2 * pad), qr.BOX)
    out.paste(spell_card._framed(qr._icon(icon[0]['icon_1']), size), (pad, pad))
    out.paste(tip, (2 * pad + size, pad))
    return out


ICONS_PER_ROW = 5


def icons_panel(pn: dict, width: int):
    """Large spell icons, each with only its name under it."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    from lib import spell_card
    S, ids = qr.SCALE, [int(i) for i in pn['icons']]
    spells = spell_card.load_spells(ids)
    if missing := [i for i in ids if i not in spells]:
        raise ValueError(f'icons panel: no spell row for {missing}')
    font = ImageFont.truetype(str(qr.FONT), 16 * S)
    pad, size, name_h = 16 * S, 72 * S, 21 * S
    n_rows = -(-len(ids) // ICONS_PER_ROW)
    per_row = -(-len(ids) // n_rows)
    col = (width - 2 * pad) // per_row
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    names = [qr._wrap(probe, spells[i]['spell_name_enus'], font, col - 12 * S) for i in ids]
    row_h = size + 8 * S + max(map(len, names)) * name_h + 10 * S
    top = (46 if pn.get('caption') else 16) * S
    out = Image.new('RGB', (width, top + n_rows * row_h + 6 * S), qr.BOX)
    d = ImageDraw.Draw(out)
    if pn.get('caption'):
        d.text((pad, 12 * S), pn['caption'], font=font, fill=qr.GOLD)
    for k, (i, lines) in enumerate(zip(ids, names)):
        cx, y = pad + col * (k % per_row) + col // 2, top + row_h * (k // per_row)
        out.paste(spell_card._framed(qr._icon(spell_card._icon_name(spells[i]['icon'])), size), (cx - size // 2, y))
        for n, ln in enumerate(lines):
            d.text((cx, y + size + 8 * S + n * name_h), ln, font=font, fill=qr.TEXT, anchor='ma')
    return out


def columns_panel(pn: dict, width: int):
    """2 to 4 columns: a picture, a title, a line of text, then items as icon + name (4 columns are too narrow for items)."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    S, cols = qr.SCALE, pn['columns']
    if len(cols) not in (2, 3, 4):
        raise ValueError('columns panel: give 2 to 4 columns')
    if len(cols) == 4 and any(c.get('items') for c in cols):
        raise ValueError('columns panel: 4 columns are too narrow for items')
    ids = {int(e) for c in cols for e in c.get('items', [])}
    rows = {int(r['entry']): r for r in qr._dicts(
        f'SELECT entry, name, Quality, displayid FROM item_template WHERE entry IN ({qr._ids_sql(ids)})')} if ids else {}
    if missing := sorted(ids - rows.keys()):
        raise ValueError(f'columns panel: no item_template row for {missing}')
    icons = {int(r['id']): r['icon_1'] for r in qr._dbc(
        f"SELECT id, icon_1 FROM itemdisplayinfo WHERE id IN ({qr._ids_sql({int(r['displayid']) for r in rows.values()})})")} if ids else {}
    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731
    f_title, f_text = font(19), font(15)
    pad, gap, icon, row_h, line_h = 16 * S, 12 * S, 32 * S, 40 * S, 20 * S
    col = (width - 2 * pad - gap * (len(cols) - 1)) // len(cols)
    pic_h = col
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    texts = [qr._wrap(probe, c.get('text', ''), f_text, col) for c in cols]
    names = {e: qr._wrap(probe, qr._unescape(r['name']), f_text, col - icon - 10 * S) for e, r in rows.items()}
    top = (46 if pn.get('caption') else 16) * S
    items_y = top + pic_h + 10 * S + 28 * S + max(map(len, texts)) * line_h + 10 * S
    out = Image.new('RGB', (width, items_y + max(len(c.get('items', [])) for c in cols) * row_h + 8 * S), qr.BOX)
    d = ImageDraw.Draw(out)
    if pn.get('caption'):
        d.text((pad, 12 * S), pn['caption'], font=font(16), fill=qr.GOLD)
    for k, (c, lines) in enumerate(zip(cols, texts)):
        x = pad + k * (col + gap)
        im = Image.open(c['image']).convert('RGB')
        bg = im.getpixel((0, 0))                                       # a render's own flat background fills the frame
        im.thumbnail((col - 2 * S, pic_h - 2 * S), Image.LANCZOS)        # up to the frame: smoke cut off by the render ends there
        d.rectangle([x, top, x + col - 1, top + pic_h - 1], fill=bg, outline=qr.INNER, width=S)
        out.paste(im, (x + (col - im.width) // 2, top + (pic_h - im.height) // 2))
        y = top + pic_h + 10 * S
        d.text((x, y), c['title'], font=f_title, fill=qr.GOLD)
        y += 28 * S
        for ln in lines:
            d.text((x, y), ln, font=f_text, fill=qr.GREY)
            y += line_h
        y = items_y
        for e in map(int, c.get('items', [])):
            r = rows[e]
            colour = qr.QUALITY.get(int(r['Quality']), qr.TEXT)
            d.rectangle([x, y, x + icon, y + icon], fill=colour)
            out.paste(qr._icon(icons[int(r['displayid'])]).resize((icon - 2 * S + 1, icon - 2 * S + 1), Image.LANCZOS), (x + S, y + S))
            ty = y + icon // 2 - (len(names[e]) - 1) * line_h // 2
            for ln in names[e]:
                d.text((x + icon + 10 * S, ty), ln, font=f_text, fill=colour, anchor='lm')
                ty += line_h
            y += row_h
    return out


PAIRS_PER_ROW = 2
SIDES = (('Alliance', (88, 150, 240)), ('Horde', (226, 74, 62)))


def pairs_panel(pn: dict, width: int):
    """Faction swaps: per pair the Alliance picture, a two-headed arrow and the Horde picture, race names underneath."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    S, pairs = qr.SCALE, pn['pairs']
    swaps = {(int(r['alliance_id']), int(r['horde_id'])) for r in qr._dicts(
        'SELECT alliance_id, horde_id FROM account_bound_factionchange_spells', 'acore_auth')}
    for pair in pairs:
        if len(pair) != 2:
            raise ValueError('pairs panel: a pair is [Alliance mount, Horde mount]')
        if (ids := tuple(int(m['spell']) for m in pair)) not in swaps:
            raise ValueError(f'pairs panel: {ids} is no (Alliance, Horde) row of account_bound_factionchange_spells')
    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731
    f_race, f_side = font(18), font(14)
    pad, gap, arrow = 16 * S, 24 * S, 52 * S                        # gap = between two pairs, arrow = between two pictures
    pic = ((width - 2 * pad - gap * (PAIRS_PER_ROW - 1)) // PAIRS_PER_ROW - arrow) // 2
    top, side_h, row_h = (46 if pn.get('caption') else 14) * S, 24 * S, pic + 40 * S
    n_rows = -(-len(pairs) // PAIRS_PER_ROW)
    short = len(pairs) % PAIRS_PER_ROW if n_rows > 1 else 0         # pairs in a last row that is not full: centred, own side names
    out = Image.new('RGB', (width, top + side_h * (2 if short else 1) + n_rows * row_h + 4 * S), qr.BOX)
    d = ImageDraw.Draw(out)
    if pn.get('caption'):
        d.text((pad, 12 * S), pn['caption'], font=font(16), fill=qr.GOLD)
    line, head = 3 * S, 8 * S
    for n, pair in enumerate(pairs):
        x0 = pad + (n % PAIRS_PER_ROW) * (2 * pic + arrow + gap)
        y = top + side_h + (n // PAIRS_PER_ROW) * row_h
        last = short and n >= len(pairs) - short
        if last:
            x0 += (PAIRS_PER_ROW - short) * (2 * pic + arrow + gap) // 2
            y += side_h
        for k, (m, (side, colour)) in enumerate(zip(pair, SIDES)):
            x = x0 + k * (pic + arrow)
            if n < PAIRS_PER_ROW or last:                              # the side names head the first row's columns
                d.text((x + pic // 2, y - side_h), side, font=f_side, fill=colour, anchor='ma')
            im = Image.open(m['image']).convert('RGB')
            bg = im.getpixel((0, 0))
            im.thumbnail((pic - 2 * S, pic - 2 * S), Image.LANCZOS)
            d.rectangle([x, y, x + pic - 1, y + pic - 1], fill=bg, outline=colour, width=S)
            out.paste(im, (x + (pic - im.width) // 2, y + (pic - im.height) // 2))
            if d.textlength(m['race'], font=f_race) > pic + arrow // 2:
                raise ValueError(f"pairs panel: {m['race']!r} is wider than its picture")
            d.text((x + pic // 2, y + pic + 7 * S), m['race'], font=f_race, fill=qr.TEXT, anchor='ma')
        a, b, mid = x0 + pic + 7 * S, x0 + pic + arrow - 7 * S, y + pic // 2
        d.rectangle([a + head, mid - line // 2, b - head, mid + line // 2], fill=ACCENT)
        for tip, way in ((a, 1), (b, -1)):
            d.polygon([(tip, mid), (tip + way * head * 3 // 2, mid - head), (tip + way * head * 3 // 2, mid + head)], fill=ACCENT)
    return out


def _bullets(d, y: int, heading: str, points, width: int) -> int:
    """A gold heading with its bullets; returns the y under them."""
    from PIL import ImageFont
    from lib import quest_render as qr
    S = qr.SCALE
    font, pad = ImageFont.truetype(str(qr.FONT), 16 * S), 16 * S
    d.text((pad, y), heading, font=ImageFont.truetype(str(qr.FONT), 19 * S), fill=qr.GOLD)
    y += 32 * S
    for p in points:
        for k, w in enumerate(qr._wrap(d, p, font, width - 2 * pad - 20 * S)):
            if k == 0:
                d.ellipse([pad + 2 * S, y + 7 * S, pad + 9 * S, y + 14 * S], fill=ACCENT)
            d.text((pad + 20 * S, y), w, font=font, fill=qr.TEXT)
            y += 23 * S
        y += 4 * S
    return y


def text_panel(pn: dict, width: int):
    """A text section: its own heading and bullets, in the look of 'How it works'."""
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    out = Image.new('RGB', (width, 3000 * S), qr.PANEL)
    y = _bullets(ImageDraw.Draw(out), 14 * S, pn['heading'], pn.get('points', []), width)
    return out.crop((0, 0, width, y + 10 * S))


def chat_panel(pn: dict, width: int):
    """Chat commands with their replies: per command the typed line in an edit box, the server's lines under it."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    S = qr.SCALE
    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731
    f_type, f_line = font(16), font(15)
    pad, inset, line_h, box_h = 16 * S, 12 * S, 21 * S, 30 * S
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    blocks = []
    for e in pn['chat']:
        if not e.get('type') or not e.get('reply'):
            raise ValueError("chat panel: every entry needs 'type' and 'reply'")
        blocks.append((e['type'], [ln for r in e['reply'] for ln in qr._wrap(probe, r, f_line, width - 2 * (pad + inset))]))
    top, gap = (46 if pn.get('caption') else 16) * S, 14 * S
    heights = [box_h + 8 * S + len(lines) * line_h + 10 * S for _, lines in blocks]
    out = Image.new('RGB', (width, top + sum(heights) + gap * (len(blocks) - 1) + pad), qr.BOX)
    d = ImageDraw.Draw(out)
    if pn.get('caption'):
        d.text((pad, 12 * S), pn['caption'], font=f_type, fill=qr.GOLD)
    y = top
    for (typed, lines), h in zip(blocks, heights):
        d.rounded_rectangle([pad, y, width - pad, y + h], 4 * S, fill=(8, 8, 10), outline=qr.INNER, width=S)
        d.line([(pad, y + box_h), (width - pad, y + box_h)], fill=qr.INNER, width=S)
        d.text((pad + inset, y + box_h // 2), typed, font=f_type, fill=(255, 255, 255), anchor='lm')
        ty = y + box_h + 8 * S
        for ln in lines:
            d.text((pad + inset, ty), ln, font=f_line, fill=(255, 255, 0))       # the client's CHAT_MSG_SYSTEM colour
            ty += line_h
        y += h + gap
    return out


def card(key: str) -> Path:
    """OUT_DIR/<key>_card.png in the quest/rare card style: kicker, title, meta, blurb, bullets, then each shot
    cropped, scaled to the card width, with its caption above it."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    s = load(key)
    S = qr.SCALE
    W = 380 * S * 2 + 16 * S
    pad = 16 * S
    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731

    head = Image.new('RGB', (W, 3000 * S), qr.PANEL)
    d = ImageDraw.Draw(head)
    y = pad
    d.text((pad, y), s.get('kicker', 'New feature').upper(), font=font(14), fill=ACCENT)
    if s.get('issue'):                         # the feature id, top right: players can quote it back
        d.text((W - pad, y), s['issue'], font=font(14), fill=qr.GREY, anchor='ra')
    y += 24 * S
    d.text((pad, y), s['title'], font=font(30), fill=qr.GOLD)
    y += 42 * S
    if s.get('meta'):
        d.text((pad, y), s['meta'], font=font(16), fill=qr.TEXT)
        y += 30 * S
    short = s.get('card', {})
    for line in qr._wrap(d, short.get('blurb', s['blurb']), font(16), W - 2 * pad):
        d.text((pad, y), line, font=font(16), fill=qr.GREY)
        y += 23 * S
    points = short.get('points', s['points'])
    if points:                                 # no points = no 'How it works' (the panels carry the facts)
        y = _bullets(d, y + 14 * S, 'How it works', points, W)
    parts = [head.crop((0, 0, W, y + pad))]

    if s['panels']:
        from lib import spell_card
        for pn in s['panels']:
            if pn.get('items'):
                parts.append(items_panel(pn, W))
            elif pn.get('tiers'):
                parts.append(tiers_panel(pn, W))
            elif pn.get('chat'):
                parts.append(chat_panel(pn, W))
            elif pn.get('item'):
                parts.append(item_panel(pn, W))
            elif pn.get('icons'):
                parts.append(icons_panel(pn, W))
            elif pn.get('columns'):
                parts.append(columns_panel(pn, W))
            elif pn.get('pairs'):
                parts.append(pairs_panel(pn, W))
            elif pn.get('heading'):
                parts.append(text_panel(pn, W))
            elif pn.get('family'):
                parts.append(spell_card.family_panel(pn, W))
            else:
                parts.append(spell_card.spells_panel(pn.get('spells', []), W))
    panels_end = len(parts)

    for sh in s['shots']:
        img = Image.open(sh['file']).convert('RGB')
        if sh.get('crop'):
            img = img.crop(tuple(sh['crop']))
        img = img.resize((W, round(img.height * W / img.width)), Image.LANCZOS)
        cap = Image.new('RGB', (W, 40 * S), qr.PANEL)
        ImageDraw.Draw(cap).text((pad, 10 * S), sh.get('caption', ''), font=font(16), fill=qr.GOLD)
        parts += [cap, img]

    gap = 12 * S
    out = Image.new('RGB', (W, sum(p.height for p in parts) + gap * (len(parts) - 1)), qr.BOX)
    y = 0
    for n, p in enumerate(parts):
        out.paste(p, (0, y))
        # a caption sits flush on its shot; gaps only between sections
        y += p.height + (0 if n >= panels_end and (n - panels_end) % 2 == 0 else gap)
    out = out.crop((0, 0, W, y - gap if y > gap else y))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    f = OUT_DIR / f'{key}_card.png'
    out.save(f, optimize=True)
    return f


def text_preview(key: str) -> str:
    p, png = payload(key)
    return f"{p['content']}\n| [card: {png.name}, {png.stat().st_size / 1e6:.1f} MB]\n| -- {p['embeds'][0]['footer']['text']}"
