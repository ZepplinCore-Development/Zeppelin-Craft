"""F-230 phase 2: retail's newer goblin and worgen skin / fur colours on our Cataclysm-era models.

Retail added goblin skin colours (Shadowlands) and worgen fur colours (Shadowlands, 10.1.5), but paints
them only in the 1024x512 layout of its HD goblin / worgen models. Our models use the classic 512x512
layout, which retail also still ships for the old colours. So each new colour is carried over by fit:

  1. retail HD body atlas of the new colour N, and of each colour k we already offer
  2. k = the colour whose retail HD body is nearest in tone to N
  3. one CIE Lab move from retail HD body k's lit colour to retail HD body N's (lightness scaled, hue shifted
     in proportion to each pixel's lightness)
  4. every CharSections texture of our colour k (body, _Extra, faces of every type, underwear) put
     through that map; only skin/fur-like pixels change, so eyes and DK glow keep their paint (F-230G)

The colours come from ChrCustomizationChoice (retail option "Skin Color" / "Fur Color"); transmog-only
choices and the NPC colours are skipped. Retail DB2 csv is read from wago.tools, textures from the local
CASC store (zep model retail-casc).

Writes zpaks/zep-skin-expansion/dbc/[AUTO,F-230]_charsections_retail.sql (ids from ID_BASE) and the
textures under zpaks/zep-skin-expansion/mpq/source-assets/ (names <stem>_zr<colour>.blp).

  python3 "Scripts/Character Skins/retail_worgoblin_colours.py"
"""
import collections
import importlib.util
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

CRAFT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CRAFT / 'cli'))
sys.path.insert(0, str(CRAFT))
from commands.wardrobe import EXTERNAL_ROOTS  # noqa: E402
from lib import casc_store, retail  # noqa: E402
from lib.wardrobe.compositor import FileResolver  # noqa: E402
from cli.lib.blp_image import decode_blp_rgb  # noqa: E402
from lib.wardrobe.blp import read_blp  # noqa: E402

_ispec = importlib.util.spec_from_file_location('icons', Path(__file__).with_name('subrace_icons.py'))
icons = importlib.util.module_from_spec(_ispec)
_ispec.loader.exec_module(icons)

_spec = importlib.util.spec_from_file_location('gfx', Path(__file__).with_name('gnome_female_extra_skins.py'))
gfx = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gfx)

ZPAK = CRAFT / 'zpaks' / 'zep-skin-expansion'
ASSETS = ZPAK / 'mpq' / 'source-assets'
SQL = ZPAK / 'dbc' / '[AUTO,F-230]_charsections_retail.sql'
OURS = Path('/workspace/project/data/dbc/CharSections.dbc')
ID_BASE = 60000
# our race -> (retail race, {sex: retail customization option})
RACES = {9: (9, {0: 100, 1: 105}), 12: (22, {0: 203, 1: 208})}
LIT_WEIGHT_RACES = {12}    # shift(): hue offset in proportion to lightness (ACI-460); goblins (9) not yet checked
BODY_TARGET = '1'           # ChrModelTextureTarget of the body atlas
COLS = ('id', 'race', 'gender', 'base', 't1', 't2', 't3', 'flags', 'type', 'color')


def load_dbc(path):
    b = Path(path).read_bytes()
    n, _fc, rs, _ss = struct.unpack('<4I', b[4:20])
    st = b[20 + n * rs:]

    def s(o):
        return st[o:st.index(b'\0', o)].decode('latin1')
    return [dict(zip(COLS, (f[0], f[1], f[2], f[3], s(f[4]), s(f[5]), s(f[6]), f[7], f[8], f[9])))
            for f in (struct.unpack_from('<10I', b, 20 + i * rs) for i in range(n))]


def retail_bodies(option):
    """[(order index, body atlas fdid, is_transmog)] for one retail skin / fur option."""
    choices = [c for c in retail._csv('ChrCustomizationChoice') if c['ChrCustomizationOptionID'] == str(option)]
    ids = {c['ID'] for c in choices}
    elems = collections.defaultdict(list)
    for e in retail._csv('ChrCustomizationElement'):
        if e['ChrCustomizationChoiceID'] in ids:
            elems[e['ChrCustomizationChoiceID']].append(e['ChrCustomizationMaterialID'])
    mats = {m['ID']: m for m in retail._csv('ChrCustomizationMaterial')}
    want = {mats[m]['MaterialResourcesID'] for es in elems.values() for m in es
            if m in mats and mats[m]['ChrModelTextureTargetID'] == BODY_TARGET}
    tex = {t['MaterialResourcesID']: int(t['FileDataID']) for t in retail._csv('TextureFileData')
           if t['MaterialResourcesID'] in want}
    out = []
    for c in choices:
        body = [tex[mats[m]['MaterialResourcesID']] for m in elems[c['ID']]
                if m in mats and mats[m]['ChrModelTextureTargetID'] == BODY_TARGET and mats[m]['MaterialResourcesID'] in tex]
        if body:
            out.append((int(c['OrderIndex']), body[0], c['Name_lang'] == 'Transmog'))
    return sorted(out)


def rgb(path):
    return decode_blp_rgb(str(path)).astype(float)


M_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
WHITE = np.array([0.95047, 1.0, 1.08883])


def to_lab(rgb):
    """sRGB 0-255 (... x 3) -> CIE Lab (D65)."""
    c = np.asarray(rgb, np.float64) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = (c @ M_XYZ.T) / WHITE
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def from_lab(lab):
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], axis=-1)
    xyz = np.where(f ** 3 > 0.008856, f ** 3, (f - 16 / 116) / 7.787) * WHITE
    c = xyz @ np.linalg.inv(M_XYZ).T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255, 0, 255)


def lit_lab(px):
    lum = px.mean(axis=1)
    return to_lab(px[lum >= np.median(lum)].mean(axis=0))


def shift(im, src_lab, dst_lab, lit_weight=False):
    """One colour move for every pixel: lightness scaled, hue (a*, b*) shifted by the two retail bodies' difference.
    A fitted RGB map bent the fur's tones apart region by region (torso one colour, legs another: user report)."""
    lab = to_lab(im)
    # the hue offset scales with the pixel's lightness against the lit colour (capped at 1): one full offset on dark fur
    # is a strong cast, and gave our worgen 11 (retail 12, from 03) navy _Extra fur and strands where retail paints
    # them grey (user report: "heaps of blue" on male skin 7). Worgen only (LIT_WEIGHT_RACES) until goblins are checked.
    # A per-lightness-band match against the retail HD
    # atlases was tried and dropped: their black padding and non-fur regions skew the end bands (black and red
    # blotches on female 12 / 21).
    move = dst_lab[1:] - src_lab[1:]
    if lit_weight:
        weight = np.clip(lab[..., :1] / max(src_lab[0], 1), 0, 1)
        # and the source's own hue variation (each pixel's a*/b* off the lit colour) is damped as the move grows:
        # our 01 paints arms, shins and strands teal-grey, which reads as shade under brown but as blue strokes once
        # the body is fox orange (worgen 12 = Gilnean male "Skin 7": user report). Small moves keep it all.
        keep = float(np.clip(1 - np.linalg.norm(move) / 20, 0.35, 1))
        lab[..., 1:] = src_lab[1:] + keep * (lab[..., 1:] - src_lab[1:]) + weight * move
    else:
        lab[..., 1:] += move
    lab[..., 0] *= dst_lab[0] / max(src_lab[0], 1)
    return from_lab(lab)


def keep_map(px):
    """Distance (4-level RGB bins) from any colour to a set of body pixels."""
    g = np.zeros((64, 64, 64), bool)
    g[tuple(np.unique((px // 4).astype(int), axis=0).T)] = True
    d = np.full(g.shape, 99.0)
    d[g] = 0
    cur = g.copy()
    for step in range(1, 12):
        n = cur.copy()
        for ax in range(3):
            n |= np.roll(cur, 1, ax)
            n |= np.roll(cur, -1, ax)
        d[n & ~cur] = step * 4
        cur = n
    return d


def main():
    feats, write_blp = gfx.feats, gfx.write_blp
    ours = load_dbc(OURS)
    files = FileResolver([ASSETS] + [r for r in EXTERNAL_ROOTS if Path(r).resolve() != ASSETS.resolve()])
    rows, nid = [], ID_BASE
    for race, (rrace, options) in RACES.items():
        for g, option in options.items():
            mine = collections.defaultdict(dict)       # colour -> {(base, type): row}, highest id wins
            for r in sorted(ours, key=lambda r: r['id']):
                # not this script's own rows: the server DBC already holds them, and taking them for our colours
                # made a re-run see only one new colour (and its DELETE would have dropped the rest)
                if r['race'] == race and r['gender'] == g and r['base'] in (0, 1, 4) and not ID_BASE <= r['id'] < ID_BASE + 10000:
                    mine[r['color']][(r['base'], r['type'])] = r
            playable = sorted(c for c, rs in mine.items() if (0, 0) in rs and rs[(0, 0)]['flags'] & 1 and (4, 0) in rs)
            bodies = retail_bodies(option)
            by_order = {o: fd for o, fd, _ in bodies}
            known = [k for k in playable if k in by_order and casc_store.path(by_order[k])]
            new = [(o, fd) for o, fd, tm in bodies if not tm and o not in mine and o > max(playable)]
            hd = {k: rgb(casc_store.path(by_order[k])) for k in known}
            colour = max(mine) + 1
            for o, fd in new:
                p = casc_store.path(fd)
                if p is None:
                    print(f'  race {race} g {g}: retail colour {o} fdid {fd} not in the CASC store - skipped')
                    continue
                tgt = rgb(p)
                k = min(known, key=lambda k: np.abs(hd[k].mean((0, 1)) - tgt.mean((0, 1))).sum())
                src_lab, dst_lab = lit_lab(hd[k].reshape(-1, 3)), lit_lab(tgt.reshape(-1, 3))
                err = float(np.linalg.norm(dst_lab - src_lab))
                # the pixels that follow the fit: anything near a colour of our colour k's skin anywhere (body, _Extra,
                # face 0). From the body alone, the arms / hands column and the face (another tone in our atlas) kept
                # the old colour: brown arms on a blue-grey worgen (user report, worgen 6-12 / 10-17)
                skin_px = [rgb(files.find(mine[k][(0, 0)]['t1'])).reshape(-1, 3)]
                for key, col in (((0, 0), 't2'), ((1, 0), 't1'), ((1, 0), 't2'), ((4, 0), 't1'), ((4, 0), 't2')):   # + underwear (thighs)
                    src = mine[k].get(key, {}).get(col)
                    if src and files.find(src):
                        skin_px.append(rgb(files.find(src)).reshape(-1, 3))
                dist = keep_map(np.concatenate(skin_px))
                made = 0
                for (base, typ), r in sorted(mine[k].items()):
                    out = dict(r, color=colour, id=nid)
                    nid += 1
                    for col in ('t1', 't2', 't3'):
                        if not r[col]:
                            continue
                        f = files.find(r[col])
                        if f is None:
                            out[col] = r[col]
                            continue
                        rgba = np.asarray(read_blp(f).convert('RGBA')).astype(float)
                        im = rgb(f)
                        if im.shape[:2] != rgba.shape[:2]:
                            rgba = np.asarray(Image.fromarray(rgba.astype(np.uint8), 'RGBA').resize(im.shape[1::-1])).astype(float)
                        bins = (im // 4).astype(int).clip(0, 63)
                        keep = np.clip(1 - (dist[bins[..., 0], bins[..., 1], bins[..., 2]] - 12) / 24, 0, 1)[..., None]
                        res = keep * shift(im, src_lab, dst_lab, race in LIT_WEIGHT_RACES) + (1 - keep) * im
                        name = r[col][:-4] + f'_zr{colour}.blp'
                        dst = ASSETS / name.replace('\\', '/')
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        if (rgba[..., 3] < 250).any():
                            # a texture with alpha (underwear cloth, an _Extra's cut-outs) keeps it: written opaque, the
                            # colour under its transparent part painted over the thighs (user report: worgen legs)
                            icons.write_blp_rgba(dst, Image.fromarray(np.dstack([np.clip(res, 0, 255), rgba[..., 3]]).astype(np.uint8), 'RGBA'))
                        else:
                            write_blp(str(dst), res)
                        out[col] = name
                        made += 1
                    rows.append(out)
                print(f'race {race} g {g}: retail colour {o} -> our colour {colour} from our {k} '
                      f'(Lab move {err:.1f}, {made} textures)')
                colour += 1

    q = lambda s: "'" + s.replace('\\', '\\\\').replace("'", "''") + "'"
    lines = ['-- F-230 Expanded Character Skin Options: retail goblin / worgen colours on our classic-layout models.',
             '-- GENERATED by Scripts/Character Skins/retail_worgoblin_colours.py - do not edit, re-run the script.',
             f'DELETE FROM charsections WHERE id BETWEEN {ID_BASE} AND {ID_BASE + 9999};']
    if rows:
        lines.append('INSERT INTO charsections (id, race, gender, base_section, texture_1, texture_2, texture_3, '
                     'flags, type, color_index) VALUES')
        lines.append(',\n'.join(f"({r['id']}, {r['race']}, {r['gender']}, {r['base']}, {q(r['t1'])}, {q(r['t2'])}, "
                                f"{q(r['t3'])}, {r['flags']}, {r['type']}, {r['color']})" for r in rows) + ';')
    SQL.write_text('\n'.join(lines) + '\n')
    print(f'{len(rows)} rows -> {SQL.relative_to(CRAFT)}')


if __name__ == '__main__':
    main()
