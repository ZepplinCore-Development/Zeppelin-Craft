"""F-030: the worgen male Hair Color layers.

The worgen M2s have no hair texture (type 6): the mane draws with the skin's _Extra, so a hair colour row's
texture_1 changes nothing. On the male, Hair Color shows only through its facial hair rows (CharSections section 2,
keyed by hair colour), which paste over the face's lower and upper boxes. Blizzard's colour textures for that
(Character/Worgen/Male/FacialLowerHair00_0N / FacialUpperHair00_0N, retail fdid 452038-452047) are palettized with
no alpha: the area round the fur is a flat matte (45, 48, 50), which pasted as is would paint over the whole face.

This keys the matte out (feathered alpha), and writes the layers to WorgenMaleHairLower00_0N.blp /
WorgenMaleHairUpper00_0N.blp.

ACI-460 (2026-12-14): the facial hair rows NO LONGER point at these layers - they painted the whole head coat in the
hair colour, so skin and hair colour were not cleanly split. The rows carry no texture now (the head coat is the face
row's own fur, keyed by skin colour). The layers stay as the colour reference worgen_mane_colour.py moves the mane to.

ACI-460 (2026-12-21): the user wants the cheek ruff and the crown back in the hair colour, not the muzzle, forehead,
under-eye cheeks or throat. The same keyed layers, cut by SCALP_REGIONS, are written as WorgenMaleScalpLower|Upper00_0N.blp
and set as texture_2 / texture_3 of the hair style rows (section 3, keyed by hair colour; the client pastes the scalp
last on both face boxes, over face, eyes and beard). Regions were read off `zep model colour-split` with a grid painted
into the face boxes: x = column of the 256-wide box (0 muzzle .. 255 back of the head), y = 0-63 the upper box,
64-191 the lower one (0 crown, ~40 brow, ~70-120 cheek, ~140 jaw, 160+ under the jaw).

ACI-460 (2026-12-21): the shoulder fur at the base of the mane (bake region TorsoUpper) in the hair colour too. No
stock CharSections layer keyed by hair colour reaches the torso, so the client has one (wowdecomp-client: CharSections
base_section 11, type 0, colour = hair colour, texture_1 = a full-atlas layer pasted over the skin, under markings). Its
texture, WorgenMaleCoat00_0N.blp, is the colour-0 body atlas's fur moved to the hair colour's face fur (the same Lab
transfer worgen_mane_colour.py gives the mane, so mane, ruff and shoulders keep one tone).
ACI-460 (2026-12-31): the layer's alpha is a distance on the MODEL, not a box on the atlas. The shoulder is cut by UV
borders (TorsoUpper / ArmUpper at x 256, and front / back of the torso along the top of the shoulder), so a box with a
feather in pixels stopped at full strength on each border and showed a straight seam. Now every texel of both sections
takes its strength from its distance to the mane's root (COAT_FADE), so the two sides of a border always agree.
It fades out towards the throat ruff (COAT_THROAT), which draws the skin's _Extra and keeps the skin colour.

  python3 "Scripts/Character Skins/worgen_male_hair_colour.py"
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

CRAFT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CRAFT / 'cli'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.wardrobe.blp import read_blp  # noqa: E402
from subrace_icons import write_blp_rgba  # noqa: E402

MALE = CRAFT / 'zpaks' / 'mod-worgoblin' / 'mpq' / 'source-assets' / 'Character' / 'Worgen' / 'male'
MATTE = np.array([45, 48, 50])        # the flat fill round the fur in every colour of both boxes
COLOURS = 5


def keyed(path):
    """The texture with its matte transparent: alpha ramps in over 3-21 colour units off the matte, then is
    feathered (a 3 px blur) so the fur's edge fades into the face under it instead of a cut line."""
    rgb = np.asarray(read_blp(str(path)).convert('RGB')).astype(float)
    alpha = np.clip((np.linalg.norm(rgb - MATTE, axis=2) - 3) / 18, 0, 1)
    alpha = np.minimum(alpha, ndimage.gaussian_filter(alpha, 3.0) * 1.15).clip(0, 1)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), 'RGBA')


SCALP_REGIONS = (
    (96, 256, 0, 30),      # crown, between and behind the ears (not the brow)
    (176, 256, 0, 192),    # the ruff behind the cheek, top to bottom
    (144, 256, 128, 192),  # under the back of the jaw (the front of the throat stays skin)
)
SCALP_FEATHER = 6.0       # px, so the cut fades into the skin-coloured coat


def scalp(upper, lower):
    """The two keyed layers cut to SCALP_REGIONS, as (upper, lower) RGBA."""
    a = np.zeros((192, 256))
    for x0, x1, y0, y1 in SCALP_REGIONS:
        a[y0:y1, x0:x1] = 1
    a = ndimage.gaussian_filter(a, SCALP_FEATHER).clip(0, 1)
    out = []
    for im, (y0, y1) in ((upper, (0, 64)), (lower, (64, 192))):
        px = np.asarray(im.convert('RGBA')).astype(float)
        px[..., 3] *= a[y0:y1]
        out.append(Image.fromarray(px.astype(np.uint8), 'RGBA'))
    return out


COAT_BOX = (0, 512, 0, 128)          # x0, x1, y0, y1 on the 512 atlas: ArmUpper + TorsoUpper
COAT_FADE = (0.07, 0.34)             # yards from the mane's root: full hair colour up to .., plain skin from ..
COAT_THROAT = (0.0, 0.14)            # yards from the skin-coloured throat ruff: none up to .., unhindered from ..
COAT_STRANDS = 0.02                  # yards the fur's own light and dark strands move the fade, so it ends in tufts
COAT_PAD = 24                        # px the layer runs on past a UV border, for the mips


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _surface(pos, tris, n=12):
    """Points spread over the triangles' surface."""
    w = np.array([(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)])
    return np.einsum('kc,tcd->ktd', w, pos[tris]).reshape(-1, 3)


def coat_field():
    """(root, throat, covered) on the 512 atlas: each body texel's distance in yards to the line where the mane is
    welded to the body, and to the throat ruff, measured on the model. Texels outside the UV islands take the
    nearest covered texel's value for COAT_PAD px."""
    from lib.colour_split import Model, model_bytes
    m = Model(*model_bytes(12, 0, source='recipe'))
    # geoset 1501 (no cloak) is the upper back and the top of the shoulders, a mesh of its own. The
    # spare arms parked at z 0 share the real arms' texels, so only meshes that reach the shoulder count
    body = np.concatenate([t for t, tt, _, g in m.parts if tt == 1 and g in (0, 1501)
                           and m.pos[t, 2].min() < 2.1 < m.pos[t, 2].max()])
    mane = [t for t, tt, _, g in m.parts if tt == 6 and g == 0]
    ruff = np.concatenate([t for t, tt, _, g in m.parts if tt == 8 and g == 0])

    pos = np.zeros((512, 512, 3))
    covered = np.zeros((512, 512), bool)
    for tri in body:
        uv = (m.uv[tri] - np.floor(m.uv[tri].mean(0))) * 512      # part of the shoulder is mapped one tile off
        a = np.vstack([uv.T, np.ones(3)])
        if uv[:, 1].min() > COAT_BOX[3] + 2 or abs(np.linalg.det(a)) < 1e-6:
            continue
        (x0, y0), (x1, y1) = np.floor(uv.min(0)).astype(int).clip(0, 511), np.ceil(uv.max(0)).astype(int).clip(0, 511)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        w = np.linalg.inv(a) @ np.stack([gx.ravel() + .5, gy.ravel() + .5, np.ones(gx.size)])
        k = (w >= -1e-6).all(0)
        pos[gy.ravel()[k], gx.ravel()[k]] = w[:, k].T @ m.pos[tri]
        covered[gy.ravel()[k], gx.ravel()[k]] = True

    # the root: mane edges whose two ends sit on body vertices (the meshes do not share vertex ids)
    def key(v):
        return tuple(np.round(m.pos[v], 3))
    on_body = {key(v) for v in np.unique(body)}
    root = []
    for tri in np.concatenate(mane):
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if key(tri[i]) in on_body and key(tri[j]) in on_body:
                t = np.linspace(0, 1, 24)[:, None]
                root.append(m.pos[tri[i]] * (1 - t) + m.pos[tri[j]] * t)
    root = np.concatenate(root)
    ruff = cKDTree(_surface(m.pos, ruff))
    # shoulders only, and not the corner at the ruff: from there the coat would run down the chest
    root = root[(root[:, 2] > 2.2) & (ruff.query(root)[0] > COAT_THROAT[1])]
    out = [tree.query(pos)[0] for tree in (cKDTree(root), ruff)]
    # pad inside each section: ArmUpper and TorsoUpper touch at x 256 and must not bleed into each other
    near = np.zeros_like(covered)
    for x0, x1 in ((0, 256), (256, 512)):
        s = np.s_[:, x0:x1]
        gap, (iy, ix) = ndimage.distance_transform_edt(~covered[s], return_indices=True)
        for f in out:
            f[s] = f[s][iy, ix]
        near[s] = gap <= COAT_PAD
    return out[0], out[1], near


def coat(colour, field):
    """Full-atlas RGBA (512): the colour-0 body's shoulder fur in the hair colour, alpha = the fade from the mane."""
    from worgen_mane_colour import CHROMA_KEEP, face_fur, lab, rgb_of
    a = np.asarray(read_blp(str(MALE / 'worgenmaleskin00_00.blp')).convert('RGBA')).astype(float)
    src = lab(a[..., :3])
    root, throat, covered = field
    strands = src[..., 0] - ndimage.gaussian_filter(src[..., 0], 6.0)
    strands = np.clip(strands / max(strands[:128][covered[:128]].std(), 1e-3), -2, 2)
    alpha = 1 - _smooth(root + strands * COAT_STRANDS / 2, *COAT_FADE)
    alpha *= _smooth(throat, *COAT_THROAT) * covered
    x0, x1, y0, y1 = COAT_BOX
    box = np.zeros(alpha.shape)
    box[y0:y1, x0:x1] = 1
    alpha *= box
    w = alpha.ravel() / alpha.sum()
    mu_s = w @ src.reshape(-1, 3)
    sd_s = np.sqrt(w @ (src.reshape(-1, 3) - mu_s) ** 2)
    mu_t, sd_t = face_fur(colour)
    out = src.copy()
    out[..., 0] = mu_t[0] + (src[..., 0] - mu_s[0]) * (sd_t[0] / max(sd_s[0], 1e-3))
    out[..., 1:] = mu_t[1:] + (src[..., 1:] - mu_s[1:]) * CHROMA_KEEP
    rgb = np.where(alpha[..., None] > 0, rgb_of(out), 0)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).round().astype(np.uint8), 'RGBA')


def main():
    field = coat_field()
    for colour in range(COLOURS):
        for src, dst in (('faciallowerhair', 'WorgenMaleHairLower'), ('facialupperhair', 'WorgenMaleHairUpper')):
            out = MALE / f'{dst}00_{colour:02d}.blp'
            write_blp_rgba(out, keyed(MALE / f'{src}00_{colour:02d}.blp'))
            print(out.relative_to(CRAFT))
        up, lo = scalp(keyed(MALE / f'facialupperhair00_{colour:02d}.blp'), keyed(MALE / f'faciallowerhair00_{colour:02d}.blp'))
        for im, dst in ((up, 'WorgenMaleScalpUpper'), (lo, 'WorgenMaleScalpLower')):
            out = MALE / f'{dst}00_{colour:02d}.blp'
            write_blp_rgba(out, im)
            print(out.relative_to(CRAFT))
        out = MALE / f'WorgenMaleCoat00_{colour:02d}.blp'
        write_blp_rgba(out, coat(colour, field))
        print(out.relative_to(CRAFT))


if __name__ == '__main__':
    main()
