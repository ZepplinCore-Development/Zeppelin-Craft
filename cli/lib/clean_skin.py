"""Clean twins of baked skin colours: the same tone without the paint (ACI-456).

A mod 907 colour with markings baked into its body and faces is replaced in the creator by a new colour: a plain
colour of the same race and sex moved to the baked colour's tone. The tone comes from the two colours' `_Extra`
textures (the HD head: same art, no paint), pixel against pixel, as a curve lightness -> Lab. Shadows and highlights
so take the hue they have on the baked skin; one fixed hue offset tints dark areas. The baked colour's rows and files
stay: they are the source for a later marking cut (ACI-446).
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

# (race, sex, baked colour) -> new colour, plain colour it is built from, first CharSections id (40 ids each), why.
# Options: cloth_from = colour whose underwear cloth is laid on the new body's own skin, so no tone edge shows (its body
# must be unpainted under the underwear); without it the base's underwear is recoloured and takes the baked cloth.
# cloth_seed = a cloth patch must reach this Lab distance somewhere (default 0): drops bright flecks of the donor's skin.
# move_from = colours whose characters move to the new one (default the baked colour). Pick the base with the best head art match and unbanded faces: stock
# colours 0-8 have 256-colour palettes, the mod 907 ones fewer (colour 17's cheeks came out as contour rings).
# Rows: ids 114000-114999 (markings_regroup.py skips them when it numbers colours). Never renumber a shipped colour.
CLEAN = {
    (4, 0, 33): dict(new=44, base=13, id=114000, note='Illidari male skin 1, fire demon skin'),
    (4, 1, 25): dict(new=44, base=8, id=114040, cloth_from=25, note='Illidari female skin 1, fire demon skin'),
    # 27's first clean colour, 36, was colour 17 brightened: banded cheeks and a clipped white patch on the forehead
    (4, 1, 27): dict(new=45, base=0, id=114080, cloth_from=17, move_from=(36,),
                     note='Illidari female skin 3, white rune skin; replaces clean colour 36'),
    # 35 / 37 / 38 (first clean colours of 26 / 28 / 29) wore the grey-blue underwear skin of 18 / 19 on a moved body
    (4, 1, 26): dict(new=46, base=19, id=114120, cloth_from=19, cloth_seed=14, move_from=(35,),
                     note='Illidari female skin 2, dark red fel skin; replaces clean colour 35'),
    (4, 1, 28): dict(new=47, base=5, id=114160, cloth_from=18, cloth_seed=14, move_from=(37,),
                     note='Illidari female skin 4, grey violet rune skin; replaces clean colour 37'),
    (4, 1, 29): dict(new=48, base=5, id=114200, cloth_from=19, cloth_seed=14, move_from=(38,),
                     note='Illidari female skin 5, dark blue rune skin; replaces clean colour 38'),
}
# Single faces whose shipped texture is a poor recolour (contour rings), rebuilt in place from a stock colour's same face
# type: (race, sex, colour, face type) -> base colour, colours that share its files. Same file names, no SQL. Run again
# after mod907_import.py or accessories.py, which write the poor version.
FACES = {
    (4, 1, 34, 12): dict(base=5, also=(43,)),        # Cenarion female skin 5, death knight face 4 (ACI-456)
}
# Shipped bodies with scraps of a removed accessory on them, patched in place from a stock colour of the same art:
# (race, sex, colour) -> base colour. The face box stays as it is (the face textures cover it). No SQL. Run again after
# accessories.py.
BODIES = {
    (4, 1, 43): 5,        # Cenarion female skin 5: dark scratches of the moonsilver on shoulder, arms, belly (ACI-456)
}
# Head textures (_Extra: ears, scalp) with a removed accessory still painted on: (race, sex, colour) -> the baked colour
# whose _Extra is cleaned, a stock colour of the same art, the box (x0, y0, x1, y1 of the texture) to clean. Written as
# <stem>Skin00_za<colour>_Extra.blp, which accessories.py puts in the colour's row; the baked colour keeps its own file.
EXTRAS = {
    (4, 1, 42): dict(baked=33, base=6, box=(0, 0.45, 0.17, 1)),    # Cenarion female skins 4 and 5: three moonsilver
    (4, 1, 43): dict(baked=34, base=5, box=(0, 0.45, 0.17, 1)),    # ear studs (ACI-456)
}
# Faces whose forehead shine is one flat palette entry lighter than the skin round it (a hard-edged pale patch):
# (race, sex, colour, face type) -> the shine colour of the colour's other faces. Patched in place in the upper face
# texture, no SQL; a second run changes nothing. Run again after mod907_import.py.
SHINES = {
    (4, 1, 10, 17): (236, 222, 178),        # female death knight, yellow-green skin, last face (ACI-456)
    **{(4, 1, 11, t): (218, 189, 173) for t in range(9, 18)},       # the same on the brown skin, all nine extra faces
}
SHINE_BOX = (0.5, 0.1, 0.62, 0.95)          # mid forehead of the upper face texture (x0, y0, x1, y1): no eyes, no eye glow
BODY_SCRAP = 9          # Lab distance from the plain body that makes a pixel a scrap
ID_SPAN = 40
FOLDERS = {1: 'Human', 3: 'Dwarf', 4: 'NightElf', 5: 'Scourge', 6: 'Tauren', 7: 'Gnome', 8: 'Troll',
           10: 'BloodElf', 11: 'Draenei'}
SQL = '[F-230]_charsections_clean_skins.sql'
CHAR_SQL = 'zz_[I-456]_clean_skins.sql'


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def rgb_of(L):
    fy = (L[..., 0] + 16) / 116
    f = np.stack([fy + L[..., 1] / 500, fy, fy - L[..., 2] / 200], axis=-1)
    xyz = np.where(f > 0.206893, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.95047, 1.0, 1.08883])
    c = xyz @ np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]).T
    c = np.where(c > 0.0031308, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055, 12.92 * c)
    return np.clip(c * 255, 0, 255)


def tone_curve(base_extra, baked_extra, box=(0.02, 0.2, 0.85, 0.8), mask=None):
    """(lightness knots, Lab at each, base hue at each) from the shared face art of the two _Extra textures, or from the
    pixels of `mask` (any two pictures of its size)."""
    size = (512, 512) if mask is None else mask.shape[::-1]
    a = np.asarray(base_extra.convert('RGB').resize(size, Image.BOX))
    b = np.asarray(baked_extra.convert('RGB').resize(size, Image.BOX))
    if mask is None:
        x0, y0, x1, y1 = [int(v * 512) for v in box]
        mask = np.zeros((512, 512), bool)
        mask[y0:y1, x0:x1] = True
    la, lb = lab(a[mask]), lab(b[mask])
    ncc = float(np.corrcoef(la[:, 0], lb[:, 0])[0, 1])
    if ncc < 0.9:
        raise SystemExit(f'the two textures are not the same art (lightness correlation {ncc:.2f})')
    knots, out, hue = [], [], []
    for lo in range(0, 100, 3):
        m = (la[:, 0] >= lo) & (la[:, 0] < lo + 3)
        if m.sum() >= 60:
            knots.append(np.median(la[m, 0]))
            out.append(np.median(lb[m], axis=0))
            hue.append(np.median(la[m, 1:], axis=0))
    out = np.array(out)
    out[:, 0] = np.maximum.accumulate(out[:, 0])
    return np.array(knots), out, np.array(hue), ncc


def apply_curve(rgb, curve, detail=0.35):
    """rgb through the curve; `detail` of the base's own hue variation is kept (lips, cheeks)."""
    knots, out, hue, _ = curve
    src = lab(rgb)
    L = src[..., 0]
    new = np.stack([np.interp(L, knots, out[:, k]) for k in range(3)], axis=-1)
    # past the measured range: keep the contrast, fade the hue with the lightness below it
    new[..., 0] += np.where(L > knots[-1], L - knots[-1], 0)
    low = np.clip(L / max(knots[0], 1e-6), 0, 1)
    new = np.where((L < knots[0])[..., None], new * low[..., None], new)
    for k in (1, 2):
        new[..., k] += detail * np.clip(src[..., k] - np.interp(L, knots, hue[:, k - 1]), -12, 12)
    return rgb_of(new)


def near_skin(rgb, body):
    """Lab hue distance of each pixel from the base body at the same lightness: small = skin, large = cloth."""
    s, b = lab(rgb), lab(body).reshape(-1, 3)
    ks = [(np.median(b[m, 0]), np.median(b[m, 1:], axis=0)) for lo in range(0, 100, 4)
          if (m := (b[:, 0] >= lo) & (b[:, 0] < lo + 4)).sum() >= 200]
    kl, kh = np.array([k for k, _ in ks]), np.array([h for _, h in ks])
    d = np.hypot(*(s[..., k + 1] - np.interp(s[..., 0], kl, kh[:, k]) for k in (0, 1)))
    return d


def run(craft: Path, query, resolver, write_blp, eye_island, write=False, only=None):
    """Build every CLEAN entry. Returns report lines; writes textures, DBC SQL and the characters SQL when write.
    only = text in the file name: writes just those textures and no SQL."""
    from lib.wardrobe.blp import read_blp
    from lib.wardrobe.compositor import REGIONS
    zpak = craft / 'zpaks' / 'zep-skin-expansion'
    src, parsed = zpak / 'mpq' / 'source-assets', zpak / 'mpq' / 'parsed-assets'
    report, images = [], {}
    dbc = ['-- Clean twins of baked skin colours. GENERATED by `zep build clean-skin --write` (cli/lib/clean_skin.py).',
           '-- Do not edit, re-run the command.']
    chars = ['-- Characters on a baked skin colour move to its clean twin. GENERATED by `zep build clean-skin --write`.']

    def esc(p):
        return p.replace('\\', '\\\\')

    for (race, sex, baked), e in sorted(CLEAN.items()):
        new, base = e['new'], e['base']
        sx = ('Male', 'Female')[sex]
        stem = f'Character\\{FOLDERS[race]}\\{sx}\\{FOLDERS[race]}{sx}'
        rows = {}
        cloth_from = e.get('cloth_from', baked)
        for c in {base, baked, cloth_from}:
            rows[c] = {}
            for r in query(f'SELECT id, base_section, type, flags, texture_1, texture_2 FROM charsections WHERE '
                           f'race = {race} AND gender = {sex} AND base_section IN (0, 1, 4) AND color_index = {c} '
                           f'ORDER BY id'):
                r = {k: v.replace('\\\\', '\\') if isinstance(v, str) else v for k, v in r.items()}
                rows[c][int(r['base_section']), int(r['type'])] = r
        if len(rows[base]) > ID_SPAN:
            raise SystemExit(f'{len(rows[base])} rows, only {ID_SPAN} ids')

        def load(p):
            f = resolver.find(p)
            if not f:
                raise FileNotFoundError(p)
            return read_blp(f).convert('RGBA')

        curve = tone_curve(load(rows[base][0, 0]['texture_2']), load(rows[baked][0, 0]['texture_2']))
        body = load(rows[base][0, 0]['texture_1'])
        body_px = np.asarray(body.convert('RGB').resize((512, 512), Image.BOX))[:, 256:]
        cloth_body = load(rows[cloth_from][0, 0]['texture_1']).convert('RGB').resize((512, 512), Image.LANCZOS)
        eye = eye_island(race, sex)
        done = {}

        def recolour(path, kind, donor=None):
            if (path, kind) in done:
                return done[path, kind]
            im = load(path)
            a = np.asarray(im).astype(np.float32)
            out = apply_curve(a[..., :3], curve)
            if kind == 'cloth':                       # underwear: only its skin moves; the cloth is the baked colour's
                cloth = np.asarray(load(donor).convert('RGB').resize(im.size, Image.LANCZOS)).astype(np.float32)
                if 'cloth_from' in e:             # cloth = where that colour's underwear leaves its own body skin
                    x, y, w_, h_ = REGIONS['TorsoUpper' if 'Torso' in path else 'LegUpper']
                    box = (x * 2, y * 2, (x + w_) * 2, (y + h_) * 2)
                    under = np.asarray(cloth_body.crop(box).resize(im.size, Image.LANCZOS))
                    d = np.linalg.norm(lab(cloth) - lab(under), axis=2)
                    a = np.asarray(body.resize((512, 512), Image.LANCZOS).crop(box).resize(im.size)).astype(np.float32)
                    out = apply_curve(a[..., :3], curve)
                else:
                    d = near_skin(a[..., :3], body_px)
                if 'cloth_seed' in e:             # pale and not gold = the donor's highlight or a rim pixel, not cloth
                    c, u = lab(cloth), lab(under)
                    d = np.where((c[..., 0] > np.maximum(u[..., 0] - 12, 38)) & (c[..., 2] < 2), 0, d)
                d = ndimage.median_filter(d, 3)
                patch, _n = ndimage.label(d >= e.get('cloth', 7))
                keep = np.unique(patch[(d >= e.get('cloth_seed', 0)) & (patch > 0)])
                skin = ndimage.binary_opening(~np.isin(patch, keep), iterations=2, border_value=1)
                w = ndimage.gaussian_filter(skin.astype(np.float32), 0.8)[..., None]
                out = cloth + w * (out - cloth)
            elif kind in ('upper', 'lower'):          # the eyeball stays the baked colour's own
                y0, h = (0, 64) if kind == 'upper' else (64, 128)
                k = Image.fromarray((ndimage.binary_dilation(eye, iterations=2)[y0:y0 + h] * 255).astype(np.uint8))
                k = np.asarray(k.resize(im.size, Image.BILINEAR)).astype(np.float32)[..., None] / 255
                own = np.asarray(load(donor).convert('RGB').resize(im.size, Image.LANCZOS)).astype(np.float32)
                out = out + k * (own - out)
            name = path.rsplit('\\', 1)[-1]
            name = f"{stem.rsplit(chr(92), 1)[0]}\\{name[:-4].rsplit('_', 1)[0]}_zs{new:02d}.blp"
            images[name] = Image.fromarray(np.dstack([out, a[..., 3]]).round().clip(0, 255).astype(np.uint8), 'RGBA')
            done[path, kind] = name
            return name

        dbc += ['', f"-- {FOLDERS[race]} {sx} colour {new} = colour {baked} without its markings ({e['note']}), "
                    f'built from colour {base}',
                f"DELETE FROM charsections WHERE id BETWEEN {e['id']} AND {e['id'] + ID_SPAN - 1};"]
        for n, ((section, kind), r) in enumerate(sorted(rows[base].items())):
            t1, t2 = r['texture_1'], r['texture_2'] or ''
            if section == 0:                          # the baked colour's head texture is clean: use it as it is
                t1, t2 = recolour(t1, 'body'), rows[baked][0, 0]['texture_2']
            elif section == 1:
                own = rows[baked].get((1, kind)) or rows[baked][1, 0]
                t1, t2 = recolour(t1, 'lower', own['texture_1']), recolour(t2, 'upper', own['texture_2'])
            else:
                own = rows[cloth_from][4, kind]
                t1 = recolour(t1, 'cloth', own['texture_1'])
                t2 = recolour(t2, 'cloth', own['texture_2']) if t2 else ''
            dbc.append('INSERT INTO charsections (id, race, gender, base_section, texture_1, texture_2, texture_3, '
                       f"flags, type, color_index) VALUES ({e['id'] + n}, {race}, {sex}, {section}, '{esc(t1)}', "
                       f"'{esc(t2)}', '', {r['flags']}, {kind}, {new});")
        for old in e.get('move_from', (baked,)):
            chars += [f"-- {FOLDERS[race]} {sx} {old} -> {new} ({e['note']})",
                      f'UPDATE characters SET skin = {new} WHERE race = {race} AND gender = {sex} AND skin = {old};']
        report.append(f'{FOLDERS[race]} {sx} {baked} -> {new}: {len(rows[base])} rows, {len(done)} textures from '
                      f'colour {base}, head art match {curve[3]:.3f}')

    def one(race, sex, c, section, t):
        r = query(f'SELECT texture_1, texture_2 FROM charsections WHERE race = {race} AND gender = {sex} AND '
                  f'base_section = {section} AND type = {t} AND color_index = {c} ORDER BY id DESC LIMIT 1')[0]
        return [r[k].replace('\\\\', '\\') for k in ('texture_1', 'texture_2')]

    def art(p):
        return read_blp(resolver.find(p)).convert('RGBA')

    for (race, sex, colour), base in sorted(BODIES.items()):
        (plain, extra), (name, own_extra) = one(race, sex, base, 0, 0), one(race, sex, colour, 0, 0)
        im = art(name)
        a = np.asarray(im).astype(np.float32)
        new = np.asarray(art(plain).resize(im.size, Image.LANCZOS)).astype(np.float32)[..., :3]
        new = apply_curve(new, tone_curve(art(extra), art(own_extra)), detail=1.0)
        d = lab(a[..., :3]) - lab(new)
        d = np.linalg.norm(d - ndimage.median_filter(d, (31, 31, 1)), axis=2)        # a tone step is no scrap
        bad = ndimage.binary_dilation(d > BODY_SCRAP, iterations=2)
        bad[im.height * 5 // 8:, :im.width // 2] = False
        w = ndimage.gaussian_filter(bad.astype(np.float32), 0.8)[..., None]
        out = a[..., :3] + w * (new - a[..., :3])
        images[name] = Image.fromarray(np.dstack([out, a[..., 3]]).round().clip(0, 255).astype(np.uint8), 'RGBA')
        report.append(f'{FOLDERS[race]} {("Male", "Female")[sex]} {colour} body: {bad.mean():.1%} patched from colour '
                      f'{base}')
    for (race, sex, colour, kind), e in sorted(FACES.items()):
        curve = tone_curve(art(one(race, sex, e['base'], 0, 0)[1]), art(one(race, sex, colour, 0, 0)[1]))
        source = one(race, sex, e['base'], 1, kind)
        for c in (colour, *e['also']):
            for path, name in zip(source, one(race, sex, c, 1, kind)):
                a = np.asarray(art(path)).astype(np.float32)
                out = apply_curve(a[..., :3], curve, detail=1.0)
                images[name] = Image.fromarray(np.dstack([out, a[..., 3]]).round().clip(0, 255).astype(np.uint8), 'RGBA')
        report.append(f'{FOLDERS[race]} {("Male", "Female")[sex]} {colour} face type {kind}: rebuilt from colour '
                      f"{e['base']}, head art match {curve[3]:.3f}")
    for (race, sex, colour, kind), shine in sorted(SHINES.items()):
        name = one(race, sex, colour, 1, kind)[1]
        im = art(name)
        a = np.asarray(im).astype(np.float32)
        x0, y0, x1, y1 = (round(v * n) for v, n in zip(SHINE_BOX, im.size * 2))
        bad = np.zeros(a.shape[:2], bool)
        light, top = lab(a[y0:y1, x0:x1, :3])[..., 0], lab(np.array(shine))[0]
        # tones between skin and shine = the edge is soft already (a second run); a flat entry has none
        if not ((light > top - 5) & (light < top - 1)).any():
            bad[y0:y1, x0:x1] = light > top - 1
        if bad.any():
            flat = np.where(bad[..., None], np.float32(shine), a[..., :3])
            near = ndimage.binary_dilation(bad, iterations=2)[..., None]                # soften the step round it
            a[..., :3] = np.where(near, ndimage.gaussian_filter(flat, (1.2, 1.2, 0)), flat)
        images[name] = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')
        report.append(f'{FOLDERS[race]} {("Male", "Female")[sex]} {colour} face type {kind}: forehead shine, '
                      f'{int(bad.sum())} px toned down')
    for (race, sex, colour), e in sorted(EXTRAS.items()):
        own, plain = art(one(race, sex, e['baked'], 0, 0)[1]), art(one(race, sex, e['base'], 0, 0)[1])
        a = np.asarray(own).astype(np.float32)
        curve = tone_curve(plain, own)
        new = apply_curve(np.asarray(plain.resize(own.size, Image.LANCZOS)).astype(np.float32)[..., :3], curve, detail=1.0)
        new += ndimage.median_filter(a[..., :3] - new, (25, 25, 1))                   # the ear's own local tone
        inside = np.zeros(a.shape[:2], bool)
        x0, y0, x1, y1 = (round(v * n) for v, n in zip(e['box'], own.size * 2))
        inside[y0:y1, x0:x1] = True
        d = np.linalg.norm(lab(a[..., :3]) - lab(np.clip(new, 0, 255)), axis=2)
        patch, _n = ndimage.label((d > BODY_SCRAP) & inside)
        bad = np.isin(patch, np.unique(patch[(d > 2.5 * BODY_SCRAP) & (patch > 0)]))  # a stud, not a palette step
        bad = ndimage.binary_dilation(bad, iterations=3)
        w = ndimage.gaussian_filter(bad.astype(np.float32), 0.8)[..., None]
        out = a[..., :3] + w * (new - a[..., :3])
        sx = ('Male', 'Female')[sex]
        images[f'Character\\{FOLDERS[race]}\\{sx}\\{FOLDERS[race]}{sx}Skin00_za{colour:02d}_Extra.blp'] = Image.fromarray(
            np.dstack([out, a[..., 3]]).round().clip(0, 255).astype(np.uint8), 'RGBA')
        report.append(f"{FOLDERS[race]} {sx} {colour} head texture: {ndimage.label(bad)[1]} spots, {int(bad.sum())} px "
                      f"patched from colour {e['base']}, head art match {curve[3]:.3f}")
    if only:
        images = {n: im for n, im in images.items() if only.lower() in n.lower()}
    if write:
        for name, im in images.items():
            rel = name.replace('\\', '/')
            write_blp(src / rel, im)
            dst = parsed / rel.upper()
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes((src / rel).read_bytes())
        if only:
            return report, images
        (zpak / 'dbc' / SQL).write_text('\n'.join(dbc) + '\n')
        (zpak / 'sql_characters' / CHAR_SQL).write_text('\n'.join(chars) + '\n')
    return report, images
