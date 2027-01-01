"""ACF-244: Discord cards for generated rares - model-viewer render + loot + quest log panels.

Mob render = the ACF-216 model viewer's pane.html (served by nginx) drawn in headless Chromium with
SwiftShader WebGL, showing what ships: the model option picked in the viewer (choices/layers.json mesh
pick, else stock) wearing the display's own skins, mapped by texture name through
data/v2/customise_tex.json exactly as the picker does. A display with no viewer pane of its own (not used
by any creature before the rare) is fine: the pane comes from the model, the skins from the display.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import math
import os
import subprocess
from pathlib import Path
from urllib.parse import urlencode

from lib.display_reach import _q

CRAFT = Path(__file__).resolve().parents[3]
VIEWER = CRAFT.parent / 'nginx' / 'wow' / 'modelviewer'
VIEWER_URL = os.environ.get('ZEP_VIEWER_URL', 'http://172.17.0.1:8111/modelviewer/')
CHROME = os.environ.get('ZEP_CHROME', str(Path.home() / '.cache/ms-playwright/chromium-1243/chrome-linux64/chrome'))
SHOOT_JS = Path(__file__).with_name('shoot.js')


def _cas_fid(cas):
    return 900000000 + int(cas[:7], 16) % 99000000   # index.html casFid(): the deploy's alloc() ids


def _json(rel):
    return json.loads((VIEWER / rel).read_text())


def _display(did):
    r = _q(f"SELECT d.id, m.model_path, d.texture_variation_1, d.texture_variation_2, d.texture_variation_3, "
           f"d.creature_model_scale, d.model_id, d.extended_display_info_id FROM creaturedisplayinfo d JOIN creaturemodeldata m ON m.id = d.model_id "
           f"WHERE d.id = {did}", dbc=True)[0]
    return dict(id=int(r[0]), model=r[1].replace('\\\\', '/').replace('\\', '/').lower().replace('.mdx', '.m2'),
                skins=[(x or '').lower() for x in r[2:5]], scale=float(r[5]), model_id=int(r[6]),
                extra=int(r[7] or 0))


def _stock_pane(did):
    """The viewer's per-display pane (custom_stock, built from the STOCK DBC: model and items)."""
    import glob
    for f in glob.glob(str(VIEWER / 'data/v2/custom_stock/*.json')):
        d = json.loads(Path(f).read_text())
        if str(did) in d:
            return d[str(did)]
    return None


def _model_pane(model):
    """The pane of the model option that ships: the viewer pick (choices/layers.json mesh), else the
    catalog's current option (no pick = today's winner, i.e. what PATCH-Q ships), else None (stock)."""
    pk = (_json('choices/layers.json').get('mesh') or {}).get(model) or {}
    # a pick names the mesh option + its skin set ('4a265bcdfe58+r16qmg3l'); panes are keyed by the mesh option
    # alone (file_option) - an exact match only missed every such pick and drew stock (crypt fiend 6841, Anub'kesh)
    picks = [o for o in (pk.get('option'), pk.get('file_option'), (pk.get('option') or '').split('+')[0]) if o]
    entries = [a for a in _json('data/v2/assets.json')['assets'] if a.get('path') == model]
    entries += [a for a in _json('data/v2/catalog.json')['stock'] if a.get('path') == model]
    for want in picks or [None]:
        for e in entries:
            for p in e.get('panes', []):
                if p.get('option') == (want or e.get('current')):
                    return p
    return None


_FILE_INDEX = None


def _shipped_file(logical):
    """The file a client would load for a logical path (lower case, '/'): a zpak's parsed-assets copy (the
    highest-priority zpak that has it is not resolved here - any shipped copy beats stock), else the stock
    extract (Asset Library STOCK, patch MPQs first). None when neither has it."""
    global _FILE_INDEX
    if _FILE_INDEX is None:
        import os
        _FILE_INDEX = {}
        stock = CRAFT.parent / 'Zeppelin-Tools' / 'Asset Library' / 'STOCK' / 'files'
        roots = sorted(stock.glob('patch*'), reverse=True) + sorted(stock.glob('common*')) + sorted(stock.glob('*'))
        roots = list(CRAFT.glob('zpaks/*/mpq/parsed-assets')) + roots
        for root in roots:
            for d, _, fs in os.walk(root):
                rel = os.path.relpath(d, root).replace(os.sep, '/').lower()
                for f in fs:
                    _FILE_INDEX.setdefault(f'{rel}/{f.lower()}', Path(d) / f)
    return _FILE_INDEX.get(logical.lower())


def _store(path):
    """Copy a file into the viewer's content store (files/cas, sha1-named as viewer_v2.Store) -> its store name."""
    data = Path(path).read_bytes()
    name = hashlib.sha1(data).hexdigest()[:20] + Path(path).suffix.lower()
    dest = VIEWER / 'files' / 'cas' / name
    if not dest.exists():
        dest.write_bytes(data)
    return name


def _uses_skin_slot(pane, model, k):
    """True when a mesh batch of the pane's model draws display-skin type 11 + k (or the files cannot be read).

    A listed texture is not enough: HD drake2 lists types 11-13 and draws only 11 (Narillasanz 2447, ACI-604)."""
    import struct
    from lib.m2_unique import _texnames
    files = _json(f"data/maps/{pane['map']}.json")
    read = lambda n: (VIEWER / 'files' / 'cas' / files[n]).read_bytes() if files.get(n) else b''  # noqa: E731
    m2, skin = read(model), read(model.replace('.m2', '00.skin'))
    if m2[:4] != b'MD20':
        return True
    types = [t for t, _ in _texnames(m2)]
    if 11 + k not in types or skin[:4] != b'SKIN':
        return 11 + k in types
    n, ofs = struct.unpack_from('<2I', m2, 0x80)   # texture lookup
    lookup = struct.unpack_from(f'<{n}H', m2, ofs)
    n, ofs = struct.unpack_from('<2I', skin, 36)   # batches, 24 bytes each: texture count at 14, first lookup at 16
    for i in range(n):
        cnt, first = struct.unpack_from('<2H', skin, ofs + 24 * i + 14)
        if any(j < len(types) and types[j] == 11 + k for j in lookup[first:first + cnt]):
            return True
    return False


def _map_shipped(ovr, keys):
    """Add the shipped/stock file of every logical path that `ovr` does not map yet."""
    for k in keys:
        if k not in ovr and _shipped_file(k):
            ovr[k] = _store(_shipped_file(k))


def _named_textures(m2):
    """Logical paths of the textures an M2 names itself (type 0)."""
    from lib.m2_unique import _texnames
    return [n for t, n in _texnames(m2) if t == 0 and n] if m2[:4] == b'MD20' else []


def equip_items(entry):
    """pane.html `items` + file-map overrides for a creature's creature_equip_template weapons.

    The HD pane's own file map has no weapons; the files come from any stock display pane that already
    wields the same model (custom_stock items -> its data/maps/<id>.json), passed through `ovr`."""
    import glob
    r = _q(f"SELECT e.CreatureID, e.ItemID1, e.ItemID2 FROM creature_equip_template e WHERE e.CreatureID = {entry} AND e.ID = 1")
    if not r:
        return [], {}
    items, ovr, panes = [], {}, None
    for attach, item in ((1, int(r[0][1])), (2, int(r[0][2]))):
        if not item:
            continue
        it = _q(f"SELECT entry, displayid, InventoryType FROM item_template WHERE entry = {item}")
        if not it:
            continue
        di = _q(f"SELECT id, left_model, left_model_texture FROM itemdisplayinfo WHERE id = {it[0][1]}", dbc=True)
        if not di or len(di[0]) < 3 or not di[0][1]:
            continue
        folder = 'shield' if it[0][2] == '14' else 'weapon'
        m = f"item/objectcomponents/{folder}/{di[0][1].lower().replace('.mdx', '.m2')}"
        tx = f"item/objectcomponents/{folder}/{di[0][2].lower()}.blp"
        if panes is None:
            panes = {}
            for f in glob.glob(str(VIEWER / 'data/v2/custom_stock/*.json')):
                panes.update(json.loads(Path(f).read_text()))
        src = next((pp['map'] for pp in panes.values() for x in pp.get('items', []) if x.get('m') == m), None)
        if src:
            fm = _json(f'data/maps/{src}.json')
            stem = m[:-3]
            ovr.update({k: v for k, v in fm.items() if k == m or k == tx or (k.startswith(stem) and k.endswith('.skin'))})
        # the borrowing pane may wield the same model in another colour (Brrglok's orange fish: only green/blue
        # panes) - a file it does not map comes from the shipped/stock files, else it draws black
        # (a file nobody ships stays unmapped: the pane's 404 then aborts the shot, see shoot())
        _map_shipped(ovr, (m, m[:-3] + '00.skin', tx))
        if m in ovr:   # textures the model itself names (the blade's reflection, armorreflect3.blp)
            _map_shipped(ovr, _named_textures((VIEWER / 'files' / 'cas' / ovr[m]).read_bytes()))
        items.append(dict(a=attach, m=m, t=tx))
    return items, ovr


def pane_url(display_id, object_scale=1.0, entry=None):
    """pane.html URL drawing a creature display as it ships, at display scale x object scale.

    The model comes from OUR DBC (HD packs repoint displays to other models: Galak 9417 is
    centaur2_male_warrior, every model-5083 cat is lion2), never from the viewer's stock-DBC pane."""
    d = _display(display_id)
    model = d['model']
    p = _model_pane(model)
    stock = _stock_pane(display_id)
    # A character-model display (player-race body, CreatureDisplayInfoExtra) gets its whole look from its
    # bake + hair/beard geosets + armor items: only its own per-display pane carries those (tex/mesh/items).
    # The model pane is a sample of some other display - drawn without a bake it renders black (Harb 14426).
    char = bool(d.get('extra')) and stock is not None and stock.get('tex')
    if char:
        p = stock
    if p is None:
        if not stock or stock['model'] != model:
            raise LookupError(f"display {display_id}: no viewer pane for {model} - run `zep model viewer`")
        p = stock
    skins, ovr = list(p['skins']), {}
    packs = sorted(s for s in p.get('sources', []) if s not in ('stock', 'retail'))
    tex = _json('data/v2/customise_tex.json')
    tex = (tex.get('tex', tex)).get(model + '|' + ','.join(packs), [])
    for k, name in enumerate(d['skins']):
        hit = next((cas for n, cas in tex if n.lower() == name), None) if name else None
        if hit:
            skins[k] = _cas_fid(hit)
            ovr[f'fdid/{skins[k]}'] = hit
        elif name and p is not stock:   # not in the viewer's texture list: the shipped file, never a silent black skin
            key = f"{model.rsplit('/', 1)[0]}/{name.replace('.blp', '')}.blp"
            if not _shipped_file(key):
                skins[k] = 0
                if _uses_skin_slot(p, model, k):   # display rows also name skins their model has no slot for (Gravewing's _03)
                    raise LookupError(f'display {display_id}: skin texture {key} is in no zpak and not in the stock files')
                continue
            cas = _store(_shipped_file(key))
            skins[k] = _cas_fid(cas)
            ovr[f'fdid/{skins[k]}'] = cas
    scale = d['scale'] * object_scale
    cam = p.get('camera')
    r = scale   # the pane camera is in the model's unscaled units (= its bbox); /pane scale put mine spider 9829 (0.1) 7x too far
    prm = dict(src='v2', model=model, map=p['map'], skins=','.join(map(str, skins)), scale=round(scale, 3))
    if cam:
        prm['cam'] = ','.join(str(round(v * r, 3)) for v in cam['target'] + [cam['dist']])
    if p.get('mesh'):
        prm['mesh'] = ','.join(map(str, p['mesh']))
        if not model.startswith('character/'):   # creature rule: group 0 always drawn, all variants. On a character
            prm['g0all'] = '1'                   # body group 0 is the hair: every hairstyle at once (Sedrael 17115)
    if char:
        prm['tex'] = ','.join(f'{k}:{v}' for k, v in sorted(p['tex'].items(), key=lambda kv: int(kv[0])))
        if p.get('scalp'):
            prm['scalp'] = '1'
    if entry:
        items, eq_ovr = equip_items(entry)   # the creature's own weapons, never the sample display's
        ovr.update(eq_ovr)
        if char:   # worn armor comes from the display's extra (helm, shoulders...); weapons from the creature
            items = [it for it in (p.get('items') or []) if it.get('a') not in (1, 2)] + list(items or [])
    else:
        items = (stock or {}).get('items') if stock and stock.get('model') == model else p.get('items')
    if items:
        prm['items'] = json.dumps(items, separators=(',', ':'))
    if ovr:
        prm['ovr'] = json.dumps(ovr, separators=(',', ':'))
    return VIEWER_URL + 'pane.html?' + urlencode(prm), dict(model=model, option=p.get('option'), sources=packs,
                                                            skins=d['skins'], mapped=sorted(ovr.values()))


def shoot(jobs, log=print):
    """jobs = [dict(url, out)] -> PNGs via headless Chromium.

    Fails loudly (ACI-522): a file the viewer cannot serve (404), a crashed pane or one still loading writes
    no PNG for that job, and once every job has run a RuntimeError names each bad picture and file."""
    for j in jobs:   # a picture left by an earlier run must not pass for this one
        Path(j['out']).unlink(missing_ok=True)
    jf = Path(jobs[0]['out']).with_suffix('.jobs.json')
    jf.write_text(json.dumps([dict(j, out=str(j['out'])) for j in jobs]))
    try:
        res = subprocess.run(['node', str(SHOOT_JS), CHROME, str(jf)], capture_output=True, text=True,
                             timeout=max(600, 90 * len(jobs)))
    finally:
        jf.unlink(missing_ok=True)
    if res.returncode:
        raise RuntimeError(f'viewer shot failed: {res.stderr[-800:]}')
    done = [json.loads(ln) for ln in res.stdout.splitlines() if ln.startswith('{')]
    bad = [f"{Path(r['out']).name}: {e}" for r in done for e in r['errors']]
    if bad:
        raise RuntimeError('viewer render incomplete, picture not written:\n  ' + '\n  '.join(bad))


def crop_to_model(png, pad=24):
    """Crop a pane shot to the model (pixels that differ from the background corner)."""
    from PIL import Image, ImageChops
    im = Image.open(png).convert('RGB')
    bg = Image.new('RGB', im.size, im.getpixel((2, 2)))
    box = ImageChops.difference(im, bg).convert('L').point(lambda v: 255 if v > 18 else 0).getbbox()
    if not box:
        return im
    x0, y0, x1, y1 = box
    s = max(x1 - x0, y1 - y0) + 2 * pad
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    out = Image.new('RGB', (s, s), im.getpixel((2, 2)))
    # crop only inside the shot: past its edge PIL fills black (the strips on Ithelas/Gravewing/Brrglok, whose
    # models touch the shot's edge); the square's overhang keeps the background colour
    l, t = cx - s // 2, cy - s // 2
    L, T, R, B = max(l, 0), max(t, 0), min(l + s, im.width), min(t + s, im.height)
    out.paste(im.crop((L, T, R, B)), (L - l, T - t))
    return out


def plan_hash(plan, i):
    """Hash of the rare's plan row (generated rares, then stock rares with a trophy: rl.entries order)."""
    rows = plan['rares'] + [st for st in plan.get('stock_trophies', []) if st.get('trophy')]
    return hashlib.md5(json.dumps(rows[i], sort_keys=True).encode()).hexdigest()[:12]


# --------------------------------------------------------------------------- card + Discord

QUALITY = {0: (157, 157, 157), 1: (255, 255, 255), 2: (30, 255, 0), 3: (0, 112, 221), 4: (163, 53, 238), 5: (255, 128, 0),
           6: (230, 204, 128), 7: (230, 204, 128)}
CARDS = Path(os.environ.get('ZEP_QUEST_RENDER_DIR', CRAFT.parent / 'quest-renders')) / 'rares'
MANIFEST = CARDS / 'manifest.json'


def _manifest_update(entry, **fields):
    """Merge fields into one rare's manifest row under a lock, so cards can be drawn in parallel."""
    with open(MANIFEST.with_suffix('.lock'), 'w') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
        man.setdefault(str(entry), {}).update(fields)
        tmp = MANIFEST.with_suffix('.tmp')
        tmp.write_text(json.dumps(man, indent=1))
        tmp.replace(MANIFEST)


def _hours(s):
    h = s / 3600
    return f'{h:g} h' if h >= 1 else f'{s // 60} min'


SLOT = {1: 'Head', 2: 'Neck', 3: 'Shoulder', 4: 'Shirt', 5: 'Chest', 6: 'Waist', 7: 'Legs', 8: 'Feet', 9: 'Wrist',
        10: 'Hands', 11: 'Finger', 12: 'Trinket', 13: 'One-Hand', 14: 'Off Hand', 15: 'Ranged', 16: 'Back',
        17: 'Two-Hand', 19: 'Tabard', 20: 'Chest', 21: 'Main Hand', 22: 'Off Hand', 23: 'Held In Off-hand', 24: 'Projectile'}
AMMO_TYPE = {2: 'Arrow', 3: 'Bullet'}
ARMOR_TYPE = {1: 'Cloth', 2: 'Leather', 3: 'Mail', 4: 'Plate', 6: 'Shield'}
PRIMARY = {3: 'Agility', 4: 'Strength', 5: 'Intellect', 6: 'Spirit', 7: 'Stamina'}
EQUIP = {12: 'Increases defense rating by {}.', 13: 'Increases your dodge rating by {}.',
         14: 'Increases your parry rating by {}.', 15: 'Increases your shield block rating by {}.',
         31: 'Increases your hit rating by {}.', 32: 'Increases your critical strike rating by {}.',
         35: 'Increases your resilience rating by {}.', 36: 'Increases your haste rating by {}.',
         37: 'Increases your expertise rating by {}.', 38: 'Increases attack power by {}.',
         43: 'Restores {} mana per 5 sec.', 44: 'Increases your armor penetration rating by {}.',
         45: 'Increases spell power by {}.', 47: 'Increases spell penetration by {}.', 48: 'Increases the block value of your shield by {}.'}
RESIST = (('holy_res', 'Holy'), ('fire_res', 'Fire'), ('nature_res', 'Nature'), ('frost_res', 'Frost'),
          ('shadow_res', 'Shadow'), ('arcane_res', 'Arcane'))
TT_BG, TT_EDGE, TT_YELLOW, TT_GREEN = (9, 10, 26), (150, 150, 160), (255, 209, 0), (30, 255, 0)


# One type scale for the whole card (pt, x quest_render.SCALE): title, headings/tooltip names, body, small notes.
TYPE = dict(title=26, head=19, body=16, small=16)   # body and notes share 16, the smallest text (owner, 2026-12-14)
LINE = dict(head=32, body=23, small=23)   # line advance per size


def item_tooltip(entry, width=None, effects=()):
    """The item's in-game tooltip (3.3.5 layout) drawn from item_template, at quest_render.SCALE.
    effects: ready-made green spell lines ('Use: ...', from spell_card.item_effects); none are drawn by default."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    S = qr.SCALE
    cols = ['name', 'Quality', 'bonding', 'class', 'subclass', 'InventoryType', 'armor', 'MaxDurability',
            'RequiredLevel', 'ItemLevel', 'SellPrice', 'description', 'startquest', 'dmg_min1', 'dmg_max1', 'delay',
            'Material'] + [f'stat_{k}{n}' for n in range(1, 11) for k in ('type', 'value')] + [c for c, _ in RESIST]
    r = _q(f"SELECT 1 AS zep_row, {', '.join('`%s`' % c for c in cols)} FROM item_template WHERE entry = {int(entry)}")[0]
    r = dict(zip(cols, (list(r[1:]) + [''] * len(cols))[:len(cols)]))
    n = lambda k: int(float(r[k])) if r[k] not in ('', 'NULL', None) else 0  # noqa: E731  (hand-written items leave resist NULL)
    big, f = (ImageFont.truetype(str(qr.FONT), TYPE[k] * S) for k in ('head', 'body'))
    qcol = QUALITY.get(n('Quality'), qr.TEXT)
    lines = [((r['name'], qcol), None, big)]
    if width:   # a fixed-width box wraps a long name onto more lines, as the game does
        probe0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
        room, cur, lines = int(width) - 18 * S, '', []
        for wd in r['name'].split():
            if cur and probe0.textlength(cur + ' ' + wd, font=big) > room:
                lines.append(((cur, qcol), None, big))
                cur = wd
            else:
                cur = (cur + ' ' + wd).strip()
        lines.append(((cur, qcol), None, big))
    W = lambda txt, c=qr.TEXT: lines.append(((txt, c), None, f))  # noqa: E731
    if n('startquest'):
        W('Quest Item' if n('class') == 12 and n('bonding') == 4 else 'Binds when picked up')
        W('This Item Begins a Quest')
    else:
        b = {1: 'Binds when picked up', 2: 'Binds when equipped', 3: 'Binds when used', 4: 'Quest Item'}.get(n('bonding'))
        if b:
            W(b)
    inv = n('InventoryType')
    if inv:
        right = ARMOR_TYPE.get(n('subclass')) if n('class') == 4 and inv not in (2, 11, 12, 16, 4, 19) else \
            AMMO_TYPE.get(n('subclass')) if n('class') == 6 else None
        lines.append(((SLOT.get(inv, ''), qr.TEXT), (right, qr.TEXT) if right else None, f))
    if n('dmg_max1') and n('class') == 6:   # ammo: the client shows the average of the two values, no range and no speed
        W(f"Adds {(n('dmg_min1') + n('dmg_max1')) / 2:g} damage per second")
    elif n('dmg_max1'):
        lines.append(((f"{n('dmg_min1')} - {n('dmg_max1')} Damage", qr.TEXT), (f"Speed {n('delay') / 1000:.2f}", qr.TEXT), f))
        if n('delay'):   # the game's DPS line under the damage line
            W(f"({(n('dmg_min1') + n('dmg_max1')) / 2 / (n('delay') / 1000):.1f} damage per second)")
    if n('armor'):
        W(f"{n('armor')} Armor")
    equip = []
    for k in range(1, 11):
        st, v = n(f'stat_type{k}'), n(f'stat_value{k}')
        if not v:
            continue
        if st in PRIMARY:
            W(f"+{v} {PRIMARY[st]}")
        elif st in EQUIP:
            equip.append('Equip: ' + EQUIP[st].format(v))
    equip += effects
    for c, name in RESIST:
        if n(c):
            W(f"+{n(c)} {name} Resistance")
    if n('MaxDurability'):
        W(f"Durability {n('MaxDurability')} / {n('MaxDurability')}")
    if n('RequiredLevel') > 1:
        W(f"Requires Level {n('RequiredLevel')}")
    if inv:
        W(f"Item Level {n('ItemLevel')}", TT_YELLOW)
    flavour = f'"{r["description"]}"' if r['description'] else ''
    money = n('SellPrice')
    pad, gap = 9 * S, 4 * S
    probe = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    need = max(probe.textlength(a[0], font=fo) + (probe.textlength(b[0], font=fo) + 24 * S if b else 0)
               for a, b, fo in lines)
    w = int(width or max(need + 2 * pad, 200 * S))
    for e in equip:   # "Equip: ..." lines wrap to the box like the flavour text (they never set the width)
        cur = ''
        for wd in e.split():
            if cur and probe.textlength(cur + ' ' + wd, font=f) > w - 2 * pad:
                W(cur, TT_GREEN)
                cur = wd
            else:
                cur = (cur + ' ' + wd).strip()
        W(cur, TT_GREEN)
    if flavour:   # the flavour line wraps to the box; it never sets the width
        cur = ''
        for wd in flavour.split():
            if cur and probe.textlength(cur + ' ' + wd, font=f) > w - 2 * pad:
                W(cur, TT_YELLOW)
                cur = wd
            else:
                cur = (cur + ' ' + wd).strip()
        W(cur, TT_YELLOW)
    # a fixed-width box never overflows: a left/right pair that does not fit (damage + speed) puts the right part on
    # its own line, and any line still too long word-wraps
    room, flowed = w - 2 * pad, []
    for a_, b_, fo in lines:
        if b_ and probe.textlength(a_[0], font=fo) + probe.textlength(b_[0], font=fo) + 12 * S > room:
            parts = [(a_, None), (b_, None)]
        else:
            parts = [(a_, b_)]
        for pa, pb in parts:
            if pb or probe.textlength(pa[0], font=fo) <= room:
                flowed.append((pa, pb, fo))
                continue
            cur = ''
            for wd in pa[0].split():
                if cur and probe.textlength(cur + ' ' + wd, font=fo) > room:
                    flowed.append(((cur, pa[1]), None, fo))
                    cur = wd
                else:
                    cur = (cur + ' ' + wd).strip()
            flowed.append(((cur, pa[1]), None, fo))
    lines = flowed
    h = pad * 2 + sum(fo.size + gap for _, _, fo in lines) + (f.size + gap if money else 0)
    img = Image.new('RGB', (w, h), TT_BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=5 * S, outline=TT_EDGE, width=2 * S)
    y = pad
    for a, b, fo in lines:
        d.text((pad, y), a[0], font=fo, fill=a[1])
        if b:
            d.text((w - pad - probe.textlength(b[0], font=fo), y), b[0], font=fo, fill=b[1])
        y += fo.size + gap
    if money:
        d.text((pad, y), 'Sell Price:', font=f, fill=qr.TEXT)
        x = pad + int(d.textlength('Sell Price: ', font=f))
        for v, col in ((money // 10000, (255, 215, 0)), (money // 100 % 100, (199, 199, 207)), (money % 100, (200, 117, 55))):
            if not v:
                continue
            d.text((x, y), str(v), font=f, fill=qr.TEXT)
            x += int(d.textlength(str(v), font=f)) + 2 * S
            rr_, cy = 4 * S, y + f.size // 2 + 2 * S
            d.ellipse([x, cy - rr_, x + 2 * rr_, cy + rr_], fill=col, outline=(0, 0, 0))
            x += 2 * rr_ + 6 * S
    return img


A_BLUE, H_RED, RARE_MARK = (60, 140, 255), (230, 50, 40), (255, 209, 0)
HUB_R = 15     # turn-in marker radius on the map, px


def hub_marks(hubs):
    """[((x, y), [ring colour, ...])] for the turn-in markers [((x, y), colour), ...]. Two markers closer than
    one radius would hide each other, so they become one between them with both colours (half a ring each)."""
    if len(hubs) == 2 and math.dist(hubs[0][0], hubs[1][0]) < HUB_R:
        (a, ca), (b, cb) = hubs
        return [(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), [ca, cb])]
    return [(p, [c]) for p, c in hubs]


def zone_map(plan, i, width):
    """The zone's world map (quest_render art) with the rare's spawn spots or patrol route and both
    sides' turn-in NPCs, plus a legend on the right. None when the zone has no map art."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    from lib import rare as rl
    _, r, I = rl.entries(plan)[i]
    # the rare's own zone, also when the turn-in stands in another one (Alterac rares, Southshore / Tarren Mill)
    m = qr.map_data(I['quest'][rl.sides(plan)[-1]], {'QuestSortID': plan['zone']}, plan['world_map_area'])
    if not m:
        return None
    m.update(polys=[], spots=[])
    base = qr.draw_map(m)
    if base is None:
        return None
    S = qr.SCALE
    k = 1.0
    img = base.resize((int(qr.MAP_W * k), int(qr.MAP_H * k)), Image.LANCZOS)
    W, H = img.size

    def xy(wx, wy):
        return ((m['left'] - wy) / (m['left'] - m['right']) * W, (m['top'] - wx) / (m['top'] - m['bottom']) * H)
    yd = W / abs(m['left'] - m['right'])           # px per yard
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if r.get('path'):
        pts = [xy(p[0], p[1]) for p in r['path']]
        d.line(pts, fill=(0, 0, 0, 200), width=9, joint='curve')
        d.line(pts, fill=RARE_MARK + (255,), width=5, joint='curve')
        spots = []
    else:
        spots = [xy(p[0], p[1]) for p in r['points']]
        rad = max(60 * yd, 16)
        for x, y in spots:
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=RARE_MARK + (70,), outline=RARE_MARK + (255,), width=3)
    img = img.convert('RGBA')
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(str(qr.FONT), 24)
    for x, y in spots:                              # skull-ish rare marker
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(20, 10, 0), outline=RARE_MARK, width=3)
    hubs, marks = [], []
    for sd, col in [(s_, c_) for s_, c_ in (('A', A_BLUE), ('H', H_RED)) if s_ in rl.sides(plan)]:
        h = plan['hubs'][sd][r['quests'][sd]['ender_key']]
        x, y = xy(h['x'], h['y'])
        x, y = min(max(x, 16), W - 16), min(max(y, 16), H - 16)
        marks.append(((x, y), col))
        hubs.append((sd, col, h))
    for (x, y), cols in hub_marks(marks):
        box = [x - HUB_R, y - HUB_R, x + HUB_R, y + HUB_R]
        d.ellipse(box, fill=(10, 10, 10), outline=cols[0], width=4)
        if len(cols) == 2:                          # Alliance left half, Horde right half
            d.arc(box, -90, 90, fill=cols[1], width=4)
        d.text((x, y + 1), '?', font=f, fill=(255, 209, 0), anchor='mm', stroke_width=1, stroke_fill=(0, 0, 0))
    # legend column
    LW = width - W - 12 * S
    out = Image.new('RGB', (width, H), qr.PANEL)
    out.paste(img.convert('RGB'), (0, 0))
    d = ImageDraw.Draw(out)
    fh, fb, fs = (ImageFont.truetype(str(qr.FONT), TYPE[k] * S) for k in ('head', 'body', 'small'))
    x0, y = W + 16 * S, 14 * S
    d.text((x0, y), 'Where to find it', font=fh, fill=qr.GOLD)
    y += LINE['head'] * S
    d.ellipse([x0, y + 3 * S, x0 + 14 * S, y + 17 * S], fill=(20, 10, 0), outline=RARE_MARK, width=2 * S)
    lines = (['Patrols the yellow route'] if r.get('path')
             else [f"Spawns at one of {len(spots)} spots", '(one at a time)'] if len(spots) > 1
             else ['Spawns at this spot'])
    for n, line in enumerate(lines):
        d.text((x0 + 22 * S, y), line, font=fb if n == 0 else fs, fill=qr.TEXT if n == 0 else qr.GREY)
        y += (LINE['body'] if n == 0 else LINE['small']) * S
    y += 14 * S
    d.text((x0, y), 'Turn in the trophy', font=fh, fill=qr.GOLD)
    y += LINE['head'] * S
    for sd, col, h in hubs:
        d.ellipse([x0, y + 2 * S, x0 + 16 * S, y + 18 * S], fill=(10, 10, 10), outline=col, width=2 * S)
        d.text((x0 + 8 * S, y + 10 * S), '?', font=fs, fill=qr.GOLD, anchor='mm')
        d.text((x0 + 24 * S, y), 'Alliance' if sd == 'A' else 'Horde', font=fb, fill=col)
        y += LINE['body'] * S
        for line in qr._wrap(d, h['name'], fb, LW - 40 * S):
            d.text((x0 + 24 * S, y), line, font=fb, fill=qr.TEXT)
            y += LINE['body'] * S
        y += 10 * S
    return out


def _route_note(r):
    """Movement line under the respawn line: patrol spread from the real route (Heartrazor's stock path
    spans ~100 yd: 'long patrol' was wrong), else several spots / nothing for a fixed one."""
    if r.get('path'):
        pts = r['path']   # spread, not walked length: a short path walked back and forth is still short
        yd = max(math.dist(a[:2], b[:2]) for a in pts for b in pts)
        return 'Roams a long patrol' if yd >= 500 else 'Patrols a short route'
    return 'Turns up at one of several spots' if len(r.get('points') or []) > 1 else ''


def card(plan, i, log=print):
    """Discord card for rare i of a zone plan: model render + drops, item tooltips, zone map (ends at the map;
    the quest logs were dropped 2026-12-14 - the trophy line and map's turn-in NPCs say enough)."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    from lib import rare as rl
    _, r, I = rl.entries(plan)[i]
    S = qr.SCALE
    CARDS.mkdir(parents=True, exist_ok=True)
    shot = CARDS / f"{I['entry']}_model.png"
    m = _q(f"SELECT CreatureID, CreatureDisplayID, DisplayScale FROM creature_template_model "
           f"WHERE CreatureID = {I['entry']} AND Idx = 0")[0]
    url, info = pane_url(int(m[1]), float(m[2]), entry=I['entry'])
    shoot([dict(url=url, out=shot)], log=log)
    model = crop_to_model(shot)

    W = 380 * S * 2 + 16 * S
    top_h = 360 * S
    font = lambda n: ImageFont.truetype(str(qr.FONT), n * S)  # noqa: E731
    img = Image.new('RGB', (W, top_h), qr.PANEL)
    d = ImageDraw.Draw(img)
    m = model.resize((top_h - 16 * S, top_h - 16 * S), Image.LANCZOS)
    img.paste(m, (8 * S, 8 * S))
    x, y = top_h + 8 * S, 16 * S
    d.text((x, y), r['name'], font=font(TYPE['title']), fill=qr.GOLD)
    y += 38 * S
    for line in (f"Level {r['level']} Rare  -  {plan['zone_name']}", r.get('area', ''),

                 _route_note(r)):
        if line:
            d.text((x, y), line, font=font(TYPE['body']), fill=qr.TEXT if y < 60 * S else qr.GREY)
            y += LINE['body'] * S
    y += 10 * S
    d.text((x, y), 'Drops', font=font(TYPE['head']), fill=qr.GOLD)
    y += LINE['head'] * S
    rows = _q("SELECT it.entry, it.name, it.Quality, clt.Chance, it.displayid, it.startquest FROM creature_loot_template clt "
              f"JOIN item_template it ON it.entry = clt.Item WHERE clt.Entry = {I.get('lootid', I['entry'])} AND clt.Reference = 0 "
              f"AND (clt.Item IN ({I['trophy'][rl.sides(plan)[0]]}, {I['green']}, {I['blue']}) "
              # a stock rare can keep a second item of its own in the same one-drop group (Lo'Grosh 2453)
              f"OR (clt.GroupId > 0 AND clt.GroupId = (SELECT b.GroupId FROM creature_loot_template b WHERE b.Entry = clt.Entry "
              f"AND b.Item = {I['blue']} AND b.Reference = 0))) ORDER BY it.Quality DESC, clt.Item")
    for row in rows:
        icon = _q(f"SELECT id, icon_1 FROM itemdisplayinfo WHERE id = {row[4]}", dbc=True)
        ic = qr._icon(icon[0][1] if icon and len(icon[0]) > 1 else None).resize((42 * S, 42 * S))
        img.paste(ic, (x, y))
        d.rectangle([x, y, x + 42 * S - 1, y + 42 * S - 1], outline=QUALITY.get(int(row[2]), qr.TEXT), width=S)
        d.text((x + 50 * S, y), row[1], font=font(TYPE['body']), fill=QUALITY.get(int(row[2]), qr.TEXT))
        note = ('Starts a quest (one for each side)' if len(rl.sides(plan)) == 2 else 'Starts a quest') if int(row[5]) else f"{float(row[3]):g}% chance"
        d.text((x + 50 * S, y + 23 * S), note, font=font(TYPE['small']), fill=qr.GREY)
        y += 50 * S

    # the two gear tooltips at half the card each; the trophy needs none (the drops list says it starts a quest)
    tw = (W - 3 * 12 * S) // 2
    tips = [item_tooltip(e, width=tw) for e in (I['blue'], I['green'])]
    th = max(tp.height for tp in tips)
    band = Image.new('RGB', (W, th + 24 * S), qr.PANEL)
    for k, tp in enumerate(tips):
        band.paste(tp, (12 * S + k * (tw + 12 * S), 12 * S))
    zm = zone_map(plan, i, W)
    if zm is not None:
        nb = Image.new('RGB', (W, band.height + zm.height + 12 * S), qr.PANEL)
        nb.paste(band, (0, 0))
        nb.paste(zm, (0, band.height))
        band = nb
    out = Image.new('RGB', (W, top_h + band.height), qr.BOX)
    out.paste(img, (0, 0))
    out.paste(band, (0, top_h))
    f = CARDS / f"{I['entry']}_{r['key']}.png"
    out.save(f)
    shot.unlink(missing_ok=True)
    _manifest_update(I['entry'], file=str(f), hash=plan_hash(plan, i), model=info)
    return f


def _item_quality(entry):
    r = _q(f"SELECT entry, Quality FROM item_template WHERE entry = {int(entry)}")
    return int(r[0][1]) if r else 3


def _item_name(entry):
    """item_template name (a stock rare's own unique item has no name in the plan)."""
    return _q(f"SELECT entry, name FROM item_template WHERE entry = {int(entry)}")[0][1]


def payload(plan, i, log=print, redraw=False):
    """(Discord message, card PNG) for rare i; re-renders a card whose plan changed (redraw=True: always)."""
    from lib import rare as rl
    _, r, I = rl.entries(plan)[i]
    man = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    ent = man.get(str(I['entry']), {})
    if redraw or ent.get('hash') != plan_hash(plan, i) or not Path(ent.get('file', '')).exists():
        card(plan, i, log=log)
        ent = json.loads(MANIFEST.read_text())[str(I['entry'])]
    png = Path(ent['file'])
    hubs = plan['hubs']
    from lib import rare as rl
    who = ', '.join(f"{'Alliance' if sd == 'A' else 'Horde'}: {hubs[sd][r['quests'][sd]['ender_key']]['name']}"
                    for sd in rl.sides(plan))
    stock = I['entry'] in {st['entry'] for st in plan.get('stock_trophies', [])}
    embed = {'title': r['name'], 'color': 0x0070DD, 'image': {'url': f'attachment://{png.name}'},
             'description': (f"Level {r['level']} rare - {r.get('area', '')}\n"
                             f"{'Now drops' if stock else 'Drops'} **{r['trophy']['name']}**, which starts a trophy quest "
                             f"({who}), " +
                             (f"plus either **{_item_name(I['green'])}** or **{_item_name(I['blue'])}**." if _item_quality(I['blue']) == 2 else
                              f"plus either **{_item_name(I['green'])}** or, more rarely, **{_item_name(I['blue'])}**.")),
             'footer': {'text': f"Rare {I['entry']}"}}
    head = 'Updated rare' if stock else 'New rare'   # stock rare given the standard recipe vs a generated one
    return {'content': f"**{head} in {plan['zone_name']}**", 'embeds': [embed]}, png


def mark_posted(entry, plan, i, at=None, message_id=None):
    _manifest_update(entry, posted=dict(hash=plan_hash(plan, i), message=message_id,
                                        at=at or __import__('time').strftime('%Y-%m-%d %H:%M:%S')))


def post(plan, i, dry_run=False, channel=None, log=print):
    """Post rare i now (one message: heading + embed + card). Normal releases go through `zep world post`."""
    import requests
    from lib import quest_render as qr
    from lib import rare as rl
    _, _, I = rl.entries(plan)[i]
    payload_, png = payload(plan, i, log=log)
    payload_ = dict(payload_)
    r = rl.entries(plan)[i][1]
    if dry_run:
        log(f"{I['entry']}: would post {payload_['content']} / {r['name']} + {png}")
        return False
    bot = qr.bot_target(channel)
    if bot:
        url, headers = f'{qr.DISCORD_API}/channels/{bot[1]}/messages', {'Authorization': f'Bot {bot[0]}'}
    else:
        url, headers = qr.webhook_url(), {}
        payload_['username'] = 'Zeppelin Rares'
    if not url:
        raise RuntimeError('nowhere to post: see `zep world quest post --help` for the bot token / webhook files')
    with png.open('rb') as fh:
        resp = requests.post(url, params={} if bot else {'wait': 'true'}, headers=headers, timeout=30,
                             data={'payload_json': json.dumps(payload_)}, files={'files[0]': (png.name, fh, 'image/png')})
    if resp.status_code >= 300:
        raise RuntimeError(f"rare {I['entry']}: Discord answered {resp.status_code} {resp.text[:200]}")
    mark_posted(I['entry'], plan, i, message_id=resp.json().get('id'))
    log(f"{I['entry']}: posted")
    return True
