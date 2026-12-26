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
            modifiers applied (with: [] = the plain numbers). A spec needs shots or panels.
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
    if not s['shots'] and not s['panels']:
        raise ValueError(f'{p}: needs shots or panels')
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
                 [Path(sh['file']).stat().st_mtime for sh in s['shots']])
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
        y += 14 * S
        d.text((pad, y), 'How it works', font=font(19), fill=qr.GOLD)
        y += 32 * S
    for p in points:
        for k, w in enumerate(qr._wrap(d, p, font(16), W - 2 * pad - 20 * S)):
            if k == 0:
                d.ellipse([pad + 2 * S, y + 7 * S, pad + 9 * S, y + 14 * S], fill=ACCENT)
            d.text((pad + 20 * S, y), w, font=font(16), fill=qr.TEXT)
            y += 23 * S
        y += 4 * S
    parts = [head.crop((0, 0, W, y + pad))]

    if s['panels']:
        from lib import spell_card
        for pn in s['panels']:
            if pn.get('items'):
                parts.append(items_panel(pn, W))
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
