"""Painted copies of a skin's `_Extra` texture for a face marking (ACI-461).

HD heads draw the ears and the skin under the jaw from the skin's own extra texture (CharSections section 0
texture_2, M2 texture type 8). The client lays marking layers on the composited skin only, so paint stopped there.
The source client (ReplaceExtraSkinTexture / ZepMarkedExtraPath) takes `<extra>_<marking file from "Mark" on>.blp`
in place of the extra when that file exists, e.g. TrollFemaleSkin00_22_Extra_MarkFace22.blp. No CharSections row.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from lib.wardrobe.blp import read_blp

# (race, sex, face marking value) -> baked colour to take the paint from, colours to paint, hue centre, hue reach,
# saturation ramp (none, full), darkest paint value, boxes (y0, y1, x0, x1 of 512)
# the model draws skin from (ears, temple, under the jaw); teeth, gums, earring and eyeball lie outside them
SAND = (22, 32, 33, 34, 35, 36, 39, 40, 15, 16, 17)       # offered to Sand Trolls, 15-17 death knights
PAINT = {
    (8, 1, 22): (38, SAND, 0, 10, (0.45, 0.65), 40, ((0, 145, 50, 285), (145, 335, 405, 512), (395, 460, 120, 392))),
    (8, 0, 84): (38, SAND, 0, 14, (0.45, 0.68), 18, ((155, 512, 0, 118),)),
}


def paint_layer(baked, centre, reach, ramp, darkest, boxes, min_px=8):
    """512 RGBA float layer (alpha 0-1): the pixels of the baked extra that are the paint's colour."""
    d = np.asarray(baked.convert('RGB'), np.float32)
    mx, mn = d.max(axis=2), d.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    hue = np.degrees(np.arctan2(np.sqrt(3) * (d[..., 1] - d[..., 2]), 2 * d[..., 0] - d[..., 1] - d[..., 2])) % 360
    dist = np.minimum(np.abs(hue - centre), 360 - np.abs(hue - centre))
    a = np.clip((sat - ramp[0]) / (ramp[1] - ramp[0]), 0, 1) * np.clip((reach + 8 - dist) / 8, 0, 1)
    a[mx < darkest] = 0
    allowed = np.zeros(a.shape, bool)
    for y0, y1, x0, x1 in boxes:
        allowed[y0:y1, x0:x1] = True
    # near-black creases inside the paint have no stable hue: they belong to it
    a[ndimage.binary_fill_holes(ndimage.binary_closing(a > 0.4, iterations=2)) & (mx < 90)] = 1
    a[~allowed] = 0
    lab, n = ndimage.label(a > 0.4)
    core = np.isin(lab, 1 + np.flatnonzero(ndimage.sum(lab > 0, lab, range(1, n + 1)) >= min_px))
    a *= ndimage.binary_dilation(core, iterations=1)
    _, (iy, ix) = ndimage.distance_transform_edt(~(core & (a >= 1)), return_indices=True)
    return np.where((a >= 1)[..., None], d, d[iy, ix]), a


def run(craft: Path, query, write_blp, write=False):
    """Returns [(relative path, RGB image, painted share)]."""
    root = craft / 'zpaks' / 'zep-skin-expansion' / 'mpq'
    ours, parsed = root / 'source-assets', root / 'parsed-assets'
    hd = craft / 'zpaks' / 'zep-hd-curated' / 'mpq' / 'parsed-assets'

    def norm(rel):
        return rel.replace('\\\\', '\\').replace('\\', '/')

    def read(rel):
        for path in (hd / rel.upper(), ours / rel):         # PATCH-Q loads after PATCH-L
            if path.is_file():
                return read_blp(path).convert('RGB')
        raise FileNotFoundError(f'{rel}: not in zep-hd-curated or zep-skin-expansion')

    result = []
    for (race, sex, value), (baked, colours, *cut) in PAINT.items():
        rows = query(f"SELECT base_section, type, color_index, texture_1, texture_2 FROM charsections WHERE race = {race} "
                     f"AND gender = {sex} AND ((base_section = 0 AND color_index IN "
                     f"({', '.join(map(str, (baked, *colours)))})) OR (base_section = 6 AND type = {value}))")
        extra = {int(r['color_index']): norm(r['texture_2']) for r in rows if int(r['base_section']) == 0}
        mark = next(norm(r['texture_1']) for r in rows if int(r['base_section']) == 6).rsplit('/', 1)[-1]
        rgb, a = paint_layer(read(extra[baked]), *cut)
        for c in colours:
            base = read(extra[c])
            if base.size != (a.shape[1], a.shape[0]):
                raise ValueError(f'{extra[c]}: {base.size}, the paint is {a.shape}')
            out = np.asarray(base, np.float32) * (1 - a[..., None]) + rgb * a[..., None]
            im = Image.fromarray(out.round().astype(np.uint8), 'RGB')
            rel = f"{extra[c][:-4]}_{mark[mark.index('Mark'):]}"
            if write:
                for path in (ours / rel, parsed / rel.upper()):
                    write_blp(path, im.convert('RGBA'))
            result.append((rel, im, float((a > 0.5).mean())))
    return result
