"""Spell tooltips and hunter pet family panels drawn from the live DBC (ACF-149 announcement card).

`spell_tooltip(sid)` draws a spell the way the 3.3.5 client tooltip shows it: name + rank, cost + range,
cast time + cooldown, then the description with real numbers (talent_export's token resolver, without the
browser's '(+ x% of Attack Power)' suffix, which the game tooltip does not show).

`family_panel(spec)` draws one pet family: its CreatureFamily icon and name, the talent tree it uses
(TalentTab icon + name), its signature abilities as tooltips, and an 'Also knows' row of icon chips.
Panel spec (one entry of an announcement's "panels" list):
    {"family": 52,                         CreatureFamily id
     "abilities": [901001],                spell ids drawn as full tooltips (rank 1; the rank range is noted)
     "also": [17253, 50433],               optional: spell ids drawn as small icon + name chips
     "where": "Wary Mastiffs, Stormglen"}  optional: one line under the tree ('Tame: ...')
Icons resolve like the client (stock MPQ extracts < our PATCH zpaks), via quest_render._icon.
"""
from __future__ import annotations

import struct

TT_BG, TT_EDGE = (9, 10, 26), (150, 150, 160)
WHITE, YELLOW, GREY = (255, 255, 255), (255, 209, 0), (150, 150, 150)
POWER = {0: 'Mana', 1: 'Rage', 2: 'Focus', 3: 'Energy', 6: 'Runic Power'}
TREE_MASK = {0: 1, 1: 2, 2: 4}            # CreatureFamily.pet_talent_type -> TalentTab.creature_family bit

_DATA = None


def _db():
    from lib import journal
    global _DATA
    if _DATA is None:
        _DATA = {'db': journal._Db(), 'spells': {}, 'ctx': {}}
    return _DATA


def _icon_name(path: str) -> str:
    return (path or '').replace('/', '\\').split('\\')[-1]


def _range_yd(raw) -> float:
    """SpellRange max_range_hostile is stored as the float's raw bits in this DBC schema."""
    v = int(raw or 0)
    return struct.unpack('<f', struct.pack('<I', v & 0xFFFFFFFF))[0] if v > 1000 else float(v)


def load_spells(ids) -> dict:
    """Spell rows (+ icon, cast time, range, rank levels) and the token context, cached across calls."""
    from lib import journal, talent_export as te
    import pymysql
    d = _db()
    need = sorted({int(i) for i in ids} - set(d['spells']))
    if need:
        cur = d['db'].dbc.cursor(pymysql.cursors.DictCursor)
        cur.execute(
            f"SELECT s.id, s.spell_name_enus, s.spell_subtext_enus, s.spell_desc_enus, s.spell_tooltip_enus, "
            f"s.spell_desc_variable_id, s.power_type, s.power_cost, s.recovery_time, s.category_recovery_time, "
            f"s.attributes_ex_1, s.range_index, s.base_level, i.name AS icon, c.time AS cast_ms, "
            f"r.max_range_hostile AS range_raw, {te._NUMERIC_COLS} FROM spell s "
            f"LEFT JOIN spellicon i ON i.id = s.spell_icon_id LEFT JOIN spellcasttimes c ON c.id = s.cast_time_index "
            f"LEFT JOIN spellrange r ON r.id = s.range_index WHERE s.id IN ({','.join(map(str, need))})")
        rows = {r['id']: r for r in cur.fetchall()}
        ctx = te.build_spell_ctx(journal._DictCur(cur), rows)
        for c in ctx.values():
            c['scale'] = {}                 # the game tooltip shows plain numbers, no '(+ x% of AP)'
        d['ctx'].update(ctx)
        d['spells'].update(rows)
        cur.close()
    return {i: d['spells'][i] for i in map(int, ids) if i in d['spells']}


def describe(sid: int) -> str:
    from lib import talent_export as te
    r = load_spells([sid])[sid]
    return te.resolve_spell_text(r['spell_desc_enus'] or '', sid, _db()['ctx']) or ''


def rank_levels(sid: int) -> list[int]:
    """base_level of every rank of this spell (same name, same skill line), lowest first."""
    d = _db()
    r = load_spells([sid])[sid]
    rows = d['db'].d(
        "SELECT DISTINCT s.id, s.base_level FROM skilllineability a JOIN spell s ON s.id = a.spell_id "
        "WHERE s.spell_name_enus = %s AND a.skill_line IN (SELECT skill_line FROM skilllineability WHERE spell_id = %s) "
        "ORDER BY s.base_level", (r['spell_name_enus'], sid))
    return [int(x['base_level'] or 0) for x in rows]


def _secs(ms: int) -> str:
    s = ms / 1000
    if s >= 60 and s % 60 == 0:
        return f"{int(s // 60)} min"
    return f"{s:g} sec"


def tooltip_lines(sid: int) -> list[tuple]:
    """[(left, colour, right, colour, size)] as the 3.3.5 spell tooltip lays them out."""
    r = load_spells([sid])[sid]
    rows = [(r['spell_name_enus'], WHITE, r['spell_subtext_enus'] or '', GREY, 'head')]
    cost = f"{r['power_cost']} {POWER.get(r['power_type'], '')}".strip() if r['power_cost'] else ''
    rng = ''
    if r['range_index'] == 2:
        rng = 'Melee Range'
    elif r['range_index'] != 1 and _range_yd(r['range_raw']):
        rng = f"{_range_yd(r['range_raw']):g} yd range"
    if cost:
        rows.append((cost, WHITE, rng, WHITE, 'body'))
    elif rng:                                # no cost: the client puts the range on the left
        rows.append((rng, WHITE, '', WHITE, 'body'))
    ax = int(r['attributes_ex_1'] or 0)
    cast = 'Channeled' if ax & 0x44 else ('Instant' if not r['cast_ms'] else f"{_secs(r['cast_ms'])} cast")
    cd = max(int(r['recovery_time'] or 0), int(r['category_recovery_time'] or 0))
    rows.append((cast, WHITE, f"{_secs(cd)} cooldown" if cd else '', WHITE, 'body'))
    rows.append((describe(sid), YELLOW, '', None, 'wrap'))
    lv = rank_levels(sid)
    if len(lv) > 1:
        rows.append((f"{len(lv)} ranks, learned at pet level " + ', '.join(map(str, lv[:-1])) + f" and {lv[-1]}",
                     GREY, '', None, 'wrap'))
    return rows


def _fonts():
    from PIL import ImageFont
    from lib import quest_render as qr
    S = qr.SCALE
    return {'head': ImageFont.truetype(str(qr.FONT), 19 * S), 'body': ImageFont.truetype(str(qr.FONT), 16 * S),
            'wrap': ImageFont.truetype(str(qr.FONT), 16 * S)}


def spell_tooltip(sid: int, width: int):
    """The tooltip box, `width` px wide (the description wraps to it)."""
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    F = _fonts()
    pad, adv = 10 * S, {'head': 28 * S, 'body': 23 * S, 'wrap': 23 * S}
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    flowed = []
    for left, lc, right, rc, size in tooltip_lines(sid):
        if size == 'wrap':
            for k, line in enumerate(qr._wrap(probe, left, F[size], width - 2 * pad)):
                flowed.append((line, lc, '', None, size, k == 0))
        else:
            flowed.append((left, lc, right, rc, size, True))
    h = pad * 2 + sum(adv[s] for *_, s, _ in flowed) + 6 * S * sum(1 for f in flowed if f[4] == 'wrap' and f[5])
    img = Image.new('RGB', (width, h), TT_BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width - 1, h - 1], outline=TT_EDGE, width=S)
    y = pad
    for left, lc, right, rc, size, first in flowed:
        if size == 'wrap' and first:
            y += 6 * S                       # a gap before the description and the rank note, as in game
        d.text((pad, y), left, font=F[size], fill=lc)
        if right:
            d.text((width - pad, y + (4 * S if size == 'head' else 0)), right, font=F['body'], fill=rc, anchor='ra')
        y += adv[size]
    return img


def _framed(icon, size):
    from PIL import Image
    S = 2
    box = Image.new('RGB', (size, size), (0, 0, 0))
    box.paste(icon.convert('RGB').resize((size - 2 * S, size - 2 * S), Image.LANCZOS), (S, S))
    return box


def family_panel(spec: dict, width: int, header: bool = True):
    """One family: icon + name + talent tree header, ability tooltips (icon left of each), 'Also knows' chips."""
    from PIL import Image
    from lib import quest_render as qr
    S = qr.SCALE
    parts = []
    if header:
        parts.append(_family_header(spec, width))
    _ability_rows(spec, width, parts)
    h = sum(p.height for p in parts) + 8 * S
    out = Image.new('RGB', (width, h + 8 * S), qr.PANEL)
    y = 8 * S
    for p in parts:
        out.paste(p, (0, y))
        y += p.height
    return out


def _family_header(spec: dict, width: int):
    """Family icon, name and talent tree (TalentTab icon + name); 'where' right-aligned on the tree line."""
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    F = _fonts()
    pad = 16 * S
    d0 = _db()['db']
    fam = d0.d("SELECT id, name_enus, icon, pet_talent_type FROM creaturefamily WHERE id = %s", (int(spec['family']),))[0]
    tree = d0.d("SELECT t.name_enus, i.name AS icon FROM talenttab t LEFT JOIN spellicon i ON i.id = t.spell_icon "
                "WHERE t.creature_family = %s", (TREE_MASK.get(int(fam['pet_talent_type']), 0),))
    tree = tree[0] if tree else {'name_enus': '', 'icon': ''}

    # header: family icon, name, tree
    hi = 56 * S
    head = Image.new('RGB', (width, hi + 2 * 8 * S), qr.PANEL)
    d = ImageDraw.Draw(head)
    head.paste(_framed(qr._icon(_icon_name(fam['icon'])), hi), (pad, 8 * S))
    x = pad + hi + 14 * S
    d.text((x, 8 * S), fam['name_enus'], font=_big(), fill=qr.GOLD)
    ti = 22 * S
    ty = 8 * S + 34 * S
    head.paste(_framed(qr._icon(_icon_name(tree['icon'])), ti), (x, ty))
    tree_txt = f"{tree['name_enus']} talent tree"
    d.text((x + ti + 8 * S, ty + 1 * S), tree_txt, font=F['body'], fill=qr.TEXT)
    if spec.get('where'):
        d.text((width - pad, ty + 1 * S), spec['where'], font=F['body'], fill=qr.GREY, anchor='ra')
    return head


def _ability_rows(spec: dict, width: int, parts: list):
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    F = _fonts()
    pad = 16 * S
    # ability tooltips, icon at the top left like a database site
    ic = 40 * S
    for sid in spec.get('abilities', []):
        r = load_spells([sid])[int(sid)]
        tip = spell_tooltip(int(sid), width - 2 * pad - ic - 6 * S)
        row = Image.new('RGB', (width, tip.height + 8 * S), qr.PANEL)
        row.paste(_framed(qr._icon(_icon_name(r['icon'])), ic), (pad, 0))
        row.paste(tip, (pad + ic + 6 * S, 0))
        parts.append(row)

    # 'Also knows' chips
    also = spec.get('also') or []
    if also:
        rows = load_spells(also)
        ci = 26 * S
        row = Image.new('RGB', (width, ci + 12 * S), qr.PANEL)
        d = ImageDraw.Draw(row)
        d.text((pad, 4 * S + 2 * S), 'Also knows', font=F['body'], fill=qr.GREY)
        x = pad + int(d.textlength('Also knows', font=F['body'])) + 14 * S
        for sid in also:
            r = rows[int(sid)]
            row.paste(_framed(qr._icon(_icon_name(r['icon'])), ci), (x, 2 * S))
            x += ci + 6 * S
            d.text((x, 4 * S + 2 * S), r['spell_name_enus'], font=F['body'], fill=qr.TEXT)
            x += int(d.textlength(r['spell_name_enus'], font=F['body'])) + 16 * S
        parts.append(row)


def _big():
    from PIL import ImageFont
    from lib import quest_render as qr
    return ImageFont.truetype(str(qr.FONT), 26 * qr.SCALE)


def spells_panel(ids, width: int):
    """Plain spell tooltips stacked, each with its icon at the top left (no family header)."""
    return family_panel({'family': None, 'abilities': ids}, width, header=False)
