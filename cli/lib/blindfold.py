"""The night elf female's Illidari blindfold, gold and dark: the male's two marking layers moved onto her face (ACI-456).

No female face texture has a blindfold to cut, so the male layers (Face Markings 22 / 23) are carried over by position on
the head: every texel of the female face takes the male texel at the same angle round the head and the same height above
the eyes, read from the two HD models. Bits of the male's pink skin left on the band's edge take the nearest leather.
The female face has another UV layout, so a 2D copy would not sit on the eyes.

Values are storage keys (characters store them): 24 and 25 follow the last value of markings_regroup.py's face row, which
refuses to grow into them. The client counts a row's values without gaps, so a new value here must be the next number.
"""
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

# value -> (name, the male layer it comes from)
VALUES = {24: ('Illidari blindfold', 22), 25: ('Illidari blindfold dark', 23)}
RACE, SEX, FACE_ROW = 4, 1, 6
ID_BASE, ID_END = 118000, 118009
SQL = '[I-456]_charsections_female_blindfold.sql'
MALE = 'Character\\NightElf\\Male\\NightElfMaleMarkFace{:02d}.blp'
# not ...MarkFaceNN: markings_regroup.py deletes every file of that name before it writes its own
FEMALE = 'Character\\NightElf\\Female\\NightElfFemaleBlindfold{:02d}.blp'
MODELS = 'zpaks/zep-hd-curated/mpq/parsed-assets/CHARACTER/NIGHTELF'
SIZE = 512
# per sex: the head's vertical axis (x) and the eye centres' height (z) in the model; the height range read (yards)
AXIS = {0: (-0.015, 2.296, 0.07), 1: (-0.042, 2.140, 0.05)}
RADIUS = 0.09                                    # turns the angle into yards, so both axes weigh the same


def head_positions(craft, sex):
    """512 x 512 x 3: the model position of every head texel (NaN where the head mesh has none)."""
    name = ('MALE', 'FEMALE')[sex]
    folder = Path(craft) / MODELS / name
    m2 = (folder / f'NIGHTELF{name}.M2').read_bytes()
    skin = (folder / f'NIGHTELF{name}00.SKIN').read_bytes()
    nv, ov = struct.unpack_from('<II', m2, 0x3C)
    raw = np.frombuffer(m2, np.uint8, nv * 48, ov).reshape(nv, 48)
    pos = raw[:, :12].copy().view('<f4').reshape(nv, 3)
    uv = raw[:, 32:40].copy().view('<f4').reshape(nv, 2)
    ni, oi, nt, ot, _np, _op, ns, os_ = struct.unpack_from('<8I', skin, 4)
    tri = np.frombuffer(skin, '<u2', ni, oi)[np.frombuffer(skin, '<u2', nt, ot)].reshape(-1, 3)
    best = None
    for i in range(ns):                          # the head = the biggest geoset 0 part lying in the head box
        gid, level, _vs, _vc, start, count = struct.unpack_from('<6H', skin, os_ + 48 * i)
        t = tri[(start + (level << 16)) // 3:][:count // 3]
        u = uv[t.ravel()]
        if gid == 0 and len(u) and ((u[:, 0] < 0.5) & (u[:, 1] > 0.62)).all() and (best is None or len(t) > len(best)):
            best = t
    if best is None:
        raise SystemExit(f'night elf {name.lower()}: no head part in the model')
    out = np.full((SIZE, SIZE, 3), np.nan, np.float32)
    for f in best:
        u, p = uv[f] * SIZE, pos[f]
        (x0, y0), (x1, y1) = np.floor(u.min(0)).astype(int).clip(0, SIZE - 1), np.ceil(u.max(0)).astype(int).clip(0, SIZE - 1)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (u[1, 1] - u[2, 1]) * (u[0, 0] - u[2, 0]) + (u[2, 0] - u[1, 0]) * (u[0, 1] - u[2, 1])
        if abs(d) < 1e-9:
            continue
        w0 = ((u[1, 1] - u[2, 1]) * (gx - u[2, 0]) + (u[2, 0] - u[1, 0]) * (gy - u[2, 1])) / d
        w1 = ((u[2, 1] - u[0, 1]) * (gx - u[2, 0]) + (u[0, 0] - u[2, 0]) * (gy - u[2, 1])) / d
        w2 = 1 - w0 - w1
        ok = (w0 >= -0.05) & (w1 >= -0.05) & (w2 >= -0.05)
        q = w0[..., None] * p[0] + w1[..., None] * p[1] + w2[..., None] * p[2]
        out[y0:y1 + 1, x0:x1 + 1][ok] = q[ok]
    return out


def face_coords(craft, sex):
    """(angle in yards, height above the eyes, mask) of the face texels round the eyes."""
    x0, z0, reach = AXIS[sex]
    p = head_positions(craft, sex)
    angle, z = np.arctan2(p[..., 1], p[..., 0] - x0) * RADIUS, p[..., 2] - z0
    ok = np.isfinite(angle) & (np.abs(z) < reach) & (np.abs(angle) < 2.0 * RADIUS)
    parts, n = ndimage.label(ok)
    return angle, z, parts == 1 + int(np.argmax(ndimage.sum(ok, parts, range(1, n + 1))))


def male_texel(craft):
    """For every female texel the male (x, y) at the same place on the head; NaN outside the face."""
    from scipy.interpolate import griddata
    am, zm, om = face_coords(craft, 0)
    af, zf, of = face_coords(craft, 1)
    yy, xx = np.mgrid[:SIZE, :SIZE]
    out = []
    for grid in (xx, yy):
        a = np.full((SIZE, SIZE), np.nan)
        a[of] = griddata(np.c_[am[om], zm[om]], grid[om].astype(float), np.c_[af[of], zf[of]])
        w = np.isfinite(a).astype(float)         # smoothed: the mesh facets otherwise show as kinks in the leather
        s = ndimage.gaussian_filter(np.nan_to_num(a), 1.5) / np.maximum(ndimage.gaussian_filter(w, 1.5), 1e-6)
        out.append(np.where(w > 0, s, np.nan))
    return out


def leather_source(gold):
    """(row, column) index of the nearest leather pixel: itself for leather, else (pink skin on the edge) its neighbour."""
    rgb = gold[..., :3].astype(float)
    hue = np.degrees(np.arctan2(np.sqrt(3) * (rgb[..., 1] - rgb[..., 2]),
                                2 * rgb[..., 0] - rgb[..., 1] - rgb[..., 2])) % 360
    good = (gold[..., 3] > 200) & (hue > 18) & (hue < 80)
    return ndimage.distance_transform_edt(~good, return_indices=True)[1], int(((gold[..., 3] > 0) & ~good).sum())


def run(craft, resolver, write_blp, read_blp, write=False):
    """-> (report lines, {value: RGBA image}); writes the textures and the CharSections SQL when write."""
    craft = Path(craft)
    zpak = craft / 'zpaks' / 'zep-skin-expansion'
    u, v = male_texel(craft)
    ok = np.isfinite(u) & np.isfinite(v)
    male = {n: np.asarray(read_blp(resolver.find(MALE.format(n))).convert('RGBA')) for _name, n in VALUES.values()}
    near, cleaned = leather_source(male[22])     # the dark layer is the gold one recoloured: same pixels
    report, images = [f'{cleaned} edge pixels of male skin colour take the nearest leather'], {}
    sql = ['-- Night elf female Illidari blindfold, gold and dark (Face Markings 24, 25). GENERATED by',
           '-- `zep build female-blindfold --write` (cli/lib/blindfold.py) - do not edit.',
           f'DELETE FROM charsections WHERE id BETWEEN {ID_BASE} AND {ID_END};']
    for i, (value, (name, source)) in enumerate(sorted(VALUES.items())):
        layer = male[source].astype(float)
        alpha = layer[..., 3]
        pm = np.dstack([layer[near[0], near[1], :3] * alpha[..., None] / 255, alpha])
        out = np.zeros((SIZE, SIZE, 4))
        for c in range(4):
            out[..., c][ok] = ndimage.map_coordinates(pm[..., c], [v[ok], u[ok]], order=1)
        a = out[..., 3:]
        out[..., :3] = np.where(a > 0, out[..., :3] * 255 / np.maximum(a, 1e-3), 0)
        images[value] = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
        rel = FEMALE.format(value)
        report.append(f'{rel} ({name}, from male value {source}, {int((a > 128).sum())} px)')
        path = rel.replace('\\', '\\\\')
        sql.append('INSERT INTO charsections (id, race, gender, base_section, texture_1, texture_2, texture_3, flags, type, '
                   f"color_index) VALUES ({ID_BASE + i}, {RACE}, {SEX}, {FACE_ROW}, '{path}', '', '', 17, {value}, 0);"
                   f'  -- {name}')
        if write:
            src = zpak / 'mpq' / 'source-assets' / rel.replace('\\', '/')
            write_blp(src, images[value])
            dst = zpak / 'mpq' / 'parsed-assets' / rel.replace('\\', '/').upper()
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
    if write:
        (zpak / 'dbc' / SQL).write_text('\n'.join(sql) + '\n')
    report.append(f'dbc/{SQL}')
    return report, images
