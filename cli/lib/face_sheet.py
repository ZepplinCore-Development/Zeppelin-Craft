"""Character-creator faces for a feature card (ACT-243): an offline sheet of labelled heads, no game client.

An announcement spec lists them under "sheets"; `zep world announce faces KEY` renders each to its file, and the spec's
"shots" show that file like any other picture:
  "sheets": [{"file": "/abs/out.png", "race": 7, "cols": 4,
              "tiles": [{"sex": 0, "skin": 21, "face": 0, "hair": 1, "hair_colour": 2, "mark": 1,
                         "features": {"0": 3, "1": 10, "2": 8}, "label": "Cultist"}]}]
  skin      CharSections colour (refused unless its live row is playable: flag 0x1)
  hair      hair style (CharHairGeosets variation)      hair_colour  CharSections section 3 colour
  mark      Face Markings value (base_section 6)
  body      Body Markings value (base_section 7); widen the view with half / centre to show the chest and arms
  eye       eye colour (base_section 5 type; left out = the eyes painted on the face, which the creator may not offer)
  features  split facial features: {slot: choice index} of Zeppelin/CharCustomizations.txt (0 = none)
  yaw / centre / half / x   head turn in degrees (20) / camera height and half height / sideways shift in yards
            (default: from the model top)

The textures and geosets are the live DBC's and the shipped HD model's; the body stands in the first frame of Stand
(the females' rest pose has closed eyes). Head and chest shots only (the body has a gap below the waist): no armour, no eye glow. Whether a
sub-race offers a skin, eye or marking is glue data (CHAR_CREATE_SUBRACES, CHAR_CREATE_MARK_GATES in
CharacterCreate.lua): check it by hand.
Faces and hair rows are not checked either: flag 0x4 in charsections = death knights only (their faces have painted
glowing eyes), a hair row without 0x1 (flag 18) has no creator flag. Pick rows with 0x1 and without 0x4.
"""
import importlib
import os
import sys
from pathlib import Path

CRAFT = Path(__file__).resolve().parents[2]
SKINS = CRAFT / 'Scripts' / 'Character Skins'
CUSTOM = CRAFT / 'zpaks' / 'zep-skin-expansion' / 'mpq' / 'source-assets' / 'Zeppelin' / 'CharCustomizations.txt'
PARSED = CRAFT / 'zpaks' / 'zep-hd-curated' / 'mpq' / 'parsed-assets'
TILE, OVERSAMPLE = 400, 3
BARE = {401, 501, 701, 702, 802, 902, 1002, 1102, 1202, 1301, 1502}          # the undressed body and its ears
STAND = 0


def choices(race: int, sex: int) -> dict:
    """{slot: [(geoset, piece or None), ...]} in creator order."""
    out: dict = {}
    for line in CUSTOM.read_text().splitlines():
        w = line.split()
        if w[:3] == ['choice', str(race), str(sex)]:
            tex = next((int(x[4:]) for x in w[5:] if x.startswith('tex=')), None)
            out.setdefault(int(w[3]), []).append((int(w[4]), tex))
    return out


def _renderer(race: int, sex: int):
    """facial_render for one race and sex (it reads both from the environment at import), posed in Stand."""
    import numpy as np
    from lib.rider import bone_matrices
    if str(SKINS) not in sys.path:
        sys.path.insert(0, str(SKINS))
    os.environ['ZR'], os.environ['ZS'] = str(race), str(sex)
    sys.modules.pop('facial_render', None)
    r = importlib.import_module('facial_render')
    find, shipped = r.files.find, r.sp.FileResolver([PARSED], ('creature',))          # pack textures ship from parsed-assets only
    r.files.find = lambda path: find(path) or shipped.find(path)
    mats = np.array(bone_matrices(r.m, STAND), np.float32)
    w = r.raw[:, 12:16].astype(np.float32)
    w /= np.maximum(w.sum(1, keepdims=True), 1)
    M = (mats[r.raw[:, 16:20]] * w[..., None, None]).sum(1)
    r.POS = np.einsum('nij,nj->ni', M[:, :3, :3], r.POS) + M[:, :3, 3]
    r.NRM = np.einsum('nij,nj->ni', M[:, :3, :3], r.NRM)
    return r


def _tile(r, t: dict):
    import numpy as np
    from PIL import Image
    skin, sex = int(t['skin']), r.SEX
    row = r.query(f'SELECT flags FROM charsections WHERE race={r.RACE} AND gender={sex} AND base_section=0 '
                  f'AND color_index={skin} ORDER BY id DESC LIMIT 1')
    if not row or not int(row[0]['flags']) & 1:
        raise ValueError(f'race {r.RACE} sex {sex}: skin colour {skin} is not playable')
    style = int(t.get('hair', 0))
    hair = r.query(f'SELECT geoset FROM charhairgeosets WHERE race={r.RACE} AND gender={sex} AND variation={style}')
    if not hair:
        raise ValueError(f'race {r.RACE} sex {sex}: no hair style {style}')
    colour = int(t.get('hair_colour', 0))
    canvas, extra = r.sp.bake(r.files, r.query, r.RACE, sex, skin, int(t.get('face', 0)), (int(t.get('mark', 0)), int(t.get('body', 0)), 0))
    if t.get('eye') is not None:
        eyes = r.section_rows(5, int(t['eye']), 0)
        if not eyes:
            raise ValueError(f'race {r.RACE} sex {sex}: no eye colour {t["eye"]}')
        r.put_face(canvas, eyes)
    geosets, offered = BARE | {int(hair[0]['geoset'])}, choices(r.RACE, sex)
    for slot, n in t.get('features', {}).items():
        geoset, piece = offered[int(slot)][int(n)]
        geosets.add(geoset)
        if piece is not None:
            r.put_face(canvas, r.section_rows(10, piece, colour))
    r.set_hair(colour, style)
    arr = lambda im: np.asarray(im.convert('RGBA')).astype(np.float32) / 255  # noqa: E731
    top = float(r.POS[:, 2].max())
    half = float(t.get('half', 0.3))
    box = (float(t.get('x', 0)), float(t.get('centre', top - half)), half)
    im = r.render(geosets, arr(canvas), arr(extra) if extra else None, float(t.get('yaw', 20)), TILE * OVERSAMPLE, box)
    return im.resize((TILE, TILE), Image.LANCZOS)


def render(sheet: dict) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    tiles, cols, made = sheet['tiles'], int(sheet.get('cols', 4)), {}
    for sex in sorted({int(t['sex']) for t in tiles}):
        r = _renderer(int(sheet['race']), sex)
        made.update({n: _tile(r, t) for n, t in enumerate(tiles) if int(t['sex']) == sex})
    bar, font = 40 if any(t.get('label') for t in tiles) else 0, ImageFont.truetype(str(qr.FONT), 24)
    out = Image.new('RGB', (cols * TILE, -(-len(tiles) // cols) * (TILE + bar)), qr.PANEL)
    d = ImageDraw.Draw(out)
    for n, t in enumerate(tiles):
        x, y = n % cols * TILE, n // cols * (TILE + bar)
        out.paste(made[n], (x, y))
        d.text((x + TILE // 2, y + TILE + bar // 2), t.get('label', ''), font=font, fill=qr.TEXT, anchor='mm')
    f = Path(sheet['file'])
    f.parent.mkdir(parents=True, exist_ok=True)
    out.save(f, optimize=True)
    return f
