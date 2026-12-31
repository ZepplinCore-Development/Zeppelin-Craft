"""Spell tooltips and hunter pet family panels drawn from the live DBC (ACF-149 announcement card).

`spell_tooltip(sid)` draws a spell the way the 3.3.5 client tooltip shows it: name + rank, cost + range,
cast time + cooldown, then the description with real numbers (talent_export's token resolver, without the
browser's '(+ x% of Attack Power)' suffix, which the game tooltip does not show).

`family_panel(spec)` draws one pet family: its CreatureFamily icon and name, the talent tree it uses
(TalentTab icon + name), its signature abilities as tooltips, and an 'Also knows' row of icon chips.
Panel spec (one entry of an announcement's "panels" list):
    {"family": 52,                         CreatureFamily id (icon, talent tree, diet from pet_food_mask)
     "model": {"creature": 41561},         optional: model render in a left column ({"display": id} also;
                                           "view": [yaw, pitch, dist] overrides the 3/4-front camera)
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
            f"s.attributes, s.attributes_ex_1, s.range_index, s.base_level, i.name AS icon, c.time AS cast_ms, "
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


# SpellModOp -> the effect indexes whose value it changes (3 = effect 1, 12 = effect 2, 23 = effect 3, 8 = all)
_MOD_EFFECTS = {3: (1,), 12: (2,), 23: (3,), 8: (1, 2, 3)}


def describe_with(sid: int, auras) -> str:
    """describe(sid) for a character that has these aura spells: their percentage spell modifiers (aura 108) on
    effect values are applied the way the server matches them: same spell family (0 = every family), and a
    class mask that overlaps the spell's own (empty mask = the whole family)."""
    from lib import talent_export as te
    d = _db()
    load_spells([sid])
    mask = lambda L: ', '.join(f'effect_spell_class_mask_{L}_{w} AS {L}{w}' for w in (1, 2, 3))  # noqa: E731
    own = d['db'].d('SELECT spell_class_set AS fam, spell_class_mask_1 AS w1, spell_class_mask_2 AS w2, '
                    'spell_class_mask_3 AS w3 FROM spell WHERE id = %s', (int(sid),))[0]
    pct = {1: 0, 2: 0, 3: 0}
    for a in auras:
        row = d['db'].d(f"SELECT spell_class_set AS fam, {mask('a')}, {mask('b')}, {mask('c')}, " + ', '.join(
            f'effect_apply_aura_name_{k} AS aura{k}, effect_misc_value_a_{k} AS op{k}, '
            f'effect_base_points_{k} AS bp{k}, effect_die_sides_{k} AS die{k}' for k in (1, 2, 3))
            + ' FROM spell WHERE id = %s', (int(a),))[0]
        for k, L in ((1, 'a'), (2, 'b'), (3, 'c')):
            words = [int(row[f'{L}{w}'] or 0) for w in (1, 2, 3)]
            if row[f'aura{k}'] != 108 or row['fam'] not in (0, own['fam']) or (
                    any(words) and not any(m & int(own[f'w{w}'] or 0) for w, m in enumerate(words, 1))):
                continue
            for idx in _MOD_EFFECTS.get(row[f'op{k}'], ()):
                pct[idx] += row[f'bp{k}'] + row[f'die{k}']
    ctx = dict(d['ctx'][int(sid)])
    eff = dict(ctx['eff'])
    for idx, p in pct.items():
        if p:
            lo, hi = (round(v * (100 + p) / 100) for v in te._effect_value_range(*eff[idx]))
            eff[idx] = (lo - 1, hi - lo + 1)
    ctx['eff'] = eff
    return te.resolve_spell_text(d['spells'][int(sid)]['spell_desc_enus'] or '', int(sid),
                                 {**d['ctx'], int(sid): ctx}) or ''


def item_effects(entry: int, auras=()) -> list[str]:
    """The item's green spell lines as the client words them (Tooltip.cpp AddItemSpellTriggerLines), with the
    percentage modifiers of `auras` applied. Trigger 0 = 'Use:' + total cooldown, 1 = 'Equip:',
    2 = 'Chance on hit:', other triggers have no prefix. Recipes (trigger 6) are not drawn."""
    from lib import quest_render as qr
    cols = ', '.join(f'{c}_{k}' for k in range(1, 6)
                     for c in ('spellid', 'spelltrigger', 'spellcooldown', 'spellcategorycooldown'))
    r = {k: int(v) for k, v in qr._dicts(f'SELECT {cols} FROM item_template WHERE entry = {int(entry)}')[0].items()}
    out = []
    for k in range(1, 6):
        sid, trig = r[f'spellid_{k}'], r[f'spelltrigger_{k}']
        if sid <= 0 or trig == 6:
            continue
        txt = describe_with(sid, auras)
        if not txt:
            continue
        cd = r[f'spellcooldown_{k}']
        if cd < 0:
            s = load_spells([sid])[sid]
            cd = 0 if r[f'spellcategorycooldown_{k}'] >= 0 else max(int(s['recovery_time'] or 0),
                                                                    int(s['category_recovery_time'] or 0))
        if trig == 0 and cd > 0:
            txt += f" ({_secs(cd).title()} Cooldown)"
        out.append({0: 'Use: ', 1: 'Equip: ', 2: 'Chance on hit: '}.get(trig, '') + txt)
    return out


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


def tooltip_lines(sid: int, level_word: str = 'pet level') -> list[tuple]:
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
    if not int(r['attributes'] or 0) & 0x40:   # passive: the client draws no cast time line (Tooltip.cpp)
        rows.append((cast, WHITE, f"{_secs(cd)} cooldown" if cd else '', WHITE, 'body'))
    rows.append((describe(sid), YELLOW, '', None, 'wrap'))
    lv = rank_levels(sid)
    if len(lv) > 1:
        rows.append((f"{len(lv)} ranks: {level_word} " + ', '.join(map(str, lv)),
                     GREY, '', None, 'wrap'))
    return rows


def _fonts():
    from PIL import ImageFont
    from lib import quest_render as qr
    S = qr.SCALE
    return {'head': ImageFont.truetype(str(qr.FONT), 19 * S), 'body': ImageFont.truetype(str(qr.FONT), 16 * S),
            'wrap': ImageFont.truetype(str(qr.FONT), 16 * S)}


def spell_tooltip(sid: int, width: int, level_word: str = 'pet level'):
    """The tooltip box, `width` px wide (the description wraps to it)."""
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    F = _fonts()
    pad, adv = 10 * S, {'head': 28 * S, 'body': 23 * S, 'wrap': 23 * S}
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    flowed = []
    for left, lc, right, rc, size in tooltip_lines(sid, level_word):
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


DIET = [(1, 'meat'), (2, 'fish'), (4, 'cheese'), (8, 'bread'), (16, 'fungus'), (32, 'fruit'),
        (64, 'raw meat'), (128, 'raw fish')]   # CreatureFamily.pet_food_mask bits (ItemPetFood)


def diet(mask: int) -> str:
    names = [n for b, n in DIET if mask & b]
    if mask & 63 == 63:
        return 'Eats every kind of pet food'
    if not names:
        return ''
    return 'Eats ' + (names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1])


def model_render(model: dict):
    """Model still for a panel: {"creature": entry} (its creature_template_model display, lowest Idx) or
    {"display": id}; optional "view": [yaw, pitch, dist] (pane.html; default yaw 0.785 = 3/4 front).
    Drawn by the ACF-216 viewer pane as it ships (lib.rare_render.pane_url: shipped mesh, display skins),
    cropped to the model; cached by URL under quest-renders/announcements/models/."""
    import hashlib
    from PIL import Image
    from lib import rare_render as rr
    from lib.display_reach import _q
    from lib.announce import OUT_DIR
    entry, scale = model.get('creature'), 1.0
    if entry:
        r = _q(f"SELECT CreatureID, CreatureDisplayID, DisplayScale FROM creature_template_model "
               f"WHERE CreatureID = {int(entry)} ORDER BY Idx LIMIT 1")[0]
        did, scale = int(r[1]), float(r[2] or 1)
    else:
        did = int(model['display'])
    url, _info = rr.pane_url(did, scale, entry=int(entry) if entry else None)
    if model.get('view'):
        url += '&view=' + ','.join(str(v) for v in model['view'])
    out = OUT_DIR / 'models' / f"{did}_{hashlib.md5(url.encode()).hexdigest()[:8]}.png"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        rr.shoot([dict(url=url, out=out)])
        rr.crop_to_model(out, pad=12).save(out)
    return Image.open(out).convert('RGB')


def family_panel(spec: dict, width: int, header: bool = True):
    """One family. With "model": two columns, the model render on the left and the facts on the right
    (talent tree, diet, taming spot, ability tooltips, 'Also knows'); without, the facts take the full width.
    The family's name is the card title, so the panel never repeats it."""
    from PIL import Image
    from lib import quest_render as qr
    S = qr.SCALE
    pad = 16 * S
    model = model_render(spec['model']) if spec.get('model') else None
    left = int(width * 0.38) if model is not None else 0
    col = width - left
    parts = []
    if header and spec.get('family'):
        parts.append(_family_header(spec, col))
    _ability_rows(spec, col, parts)
    h = sum(p.height for p in parts) + 16 * S
    if model is not None:
        h = max(h, left)
    out = Image.new('RGB', (width, h), qr.PANEL)
    if model is not None:
        # fit the model's own extent (not the square crop) into the column box, keeping its aspect
        from PIL import ImageChops
        bgc = model.getpixel((2, 2))
        box = ImageChops.difference(model, Image.new('RGB', model.size, bgc)).convert('L') \
            .point(lambda v: 255 if v > 18 else 0).getbbox() or (0, 0, model.width, model.height)
        m = model.crop(box)
        bw, bh = left - pad, h - 2 * pad
        k = min((bw - 2 * pad) / m.width, (bh - 2 * pad) / m.height)
        m = m.resize((max(1, int(m.width * k)), max(1, int(m.height * k))), Image.LANCZOS)
        bg = Image.new('RGB', (bw, bh), bgc)
        bg.paste(m, ((bw - m.width) // 2, (bh - m.height) // 2))
        out.paste(bg, (pad, pad))
    y = 8 * S if model is None else max(8 * S, (h - sum(p.height for p in parts)) // 2)
    for p in parts:
        out.paste(p, (left, y))
        y += p.height
    return out


def _family_header(spec: dict, width: int):
    """Family icon, then its talent tree (TalentTab icon + name), diet and taming spot, one per line."""
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    F = _fonts()
    pad = 16 * S
    d0 = _db()['db']
    fam = d0.d("SELECT id, name_enus, icon, pet_talent_type, pet_food_mask FROM creaturefamily WHERE id = %s",
               (int(spec['family']),))[0]
    tree = d0.d("SELECT t.name_enus, i.name AS icon FROM talenttab t LEFT JOIN spellicon i ON i.id = t.spell_icon "
                "WHERE t.creature_family = %s", (TREE_MASK.get(int(fam['pet_talent_type']), 0),))
    tree = tree[0] if tree else {'name_enus': '', 'icon': ''}
    lines = [diet(int(fam['pet_food_mask'] or 0)), spec.get('where', '')]
    lines = [x for x in lines if x]
    hi, ti, adv = 56 * S, 22 * S, 27 * S
    h = max(hi, adv * (1 + len(lines))) + 14 * S
    head = Image.new('RGB', (width, h), qr.PANEL)
    d = ImageDraw.Draw(head)
    head.paste(_framed(qr._icon(_icon_name(fam['icon'])), hi), (pad, 4 * S))
    x, y = pad + hi + 14 * S, 4 * S
    head.paste(_framed(qr._icon(_icon_name(tree['icon'])), ti), (x, y + 1 * S))
    d.text((x + ti + 8 * S, y), f"{tree['name_enus']} talent tree", font=F['body'], fill=qr.GOLD)
    for ln in lines:
        y += adv
        d.text((x, y), ln, font=F['body'], fill=qr.TEXT)
    return head


def _ability_rows(spec: dict, width: int, parts: list):
    """Ability tooltips (icon at the top left, as on a database site), then the 'Also knows' chips."""
    from PIL import Image, ImageDraw
    from lib import quest_render as qr
    S = qr.SCALE
    F = _fonts()
    pad = 16 * S
    ic = 40 * S
    for sid in spec.get('abilities', []):
        r = load_spells([sid])[int(sid)]
        tip = spell_tooltip(int(sid), width - 2 * pad - ic - 6 * S,
                            'pet level' if spec.get('family') else 'level')
        row = Image.new('RGB', (width, tip.height + 10 * S), qr.PANEL)
        row.paste(_framed(qr._icon(_icon_name(r['icon'])), ic), (pad, 0))
        row.paste(tip, (pad + ic + 6 * S, 0))
        parts.append(row)
    also = spec.get('also') or []
    if not also:
        return
    rows = load_spells(also)
    ci, gap = 26 * S, 16 * S
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    label = 'Also knows'
    x0 = pad + int(probe.textlength(label, font=F['body'])) + 14 * S
    # chips wrap onto more lines when the column is narrow
    lines, cur, x = [], [], x0
    for sid in also:
        r = rows[int(sid)]
        w = ci + 6 * S + int(probe.textlength(r['spell_name_enus'], font=F['body']))
        if cur and x + w > width - pad:
            lines.append(cur)
            cur, x = [], x0
        cur.append((r, x))
        x += w + gap
    lines.append(cur)
    lh = ci + 8 * S
    row = Image.new('RGB', (width, lh * len(lines) + 4 * S), qr.PANEL)
    d = ImageDraw.Draw(row)
    d.text((pad, 6 * S), label, font=F['body'], fill=qr.GREY)
    for k, line in enumerate(lines):
        for r, x in line:
            y = k * lh + 2 * S
            row.paste(_framed(qr._icon(_icon_name(r['icon'])), ci), (x, y))
            d.text((x + ci + 6 * S, y + 4 * S), r['spell_name_enus'], font=F['body'], fill=qr.TEXT)
    parts.append(row)


def _big():
    from PIL import ImageFont
    from lib import quest_render as qr
    return ImageFont.truetype(str(qr.FONT), 26 * qr.SCALE)


def spells_panel(ids, width: int):
    """Plain spell tooltips stacked, each with its icon at the top left (no family header)."""
    return family_panel({'abilities': ids}, width, header=False)
