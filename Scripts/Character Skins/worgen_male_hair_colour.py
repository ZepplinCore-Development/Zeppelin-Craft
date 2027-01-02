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

ACI-460 (2027-01-02): soft edges at the jaw and neck, the upper back and the hairline. Each of the three had a hard edge
PAINTED in the skin-keyed textures (a near-black jagged hood on every face, a near-black jagged mane base on every body
skin, dark tufts on the _Extra's throat patch), and the hair layers stopped on it or copied it. Now:
  - every hair layer makes its own fur: the strands of the colour-0 texture, levelled inside and outside the painted
    dark area separately (`strands`), on the hair colour's tone. The dark paint no longer shows in it;
  - it is opaque over the painted dark area and fades out PAST its edge, over the skin colour (HOOD_FADE, STRIPE_FADE);
  - at the mane its tone is moved to the mane texture's own tone at that point of the weld (`Weld`), fading out over
    TONE_REACH yards, so hood, shoulder and throat do not start darker than the mane they touch;
  - the throat ruff is a mesh of its own on the _Extra (skin colour). A second, alpha-blended pass over its triangles
    (`skin.overlay` in model_transforms.json) draws the MANE texture there; the fade is painted into the mane textures'
    alpha over the throat patch. The mane's own batches are opaque and ignore alpha.
worgen_mane_colour.py writes the male manes through `throat_layer` here, so either script gives the same files.

  python3 "Scripts/Character Skins/worgen_male_hair_colour.py"
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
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


# The hair side of the hairline on the 256 x 192 face box (x 0 muzzle .. 255 back of the head; y 0 crown, 64+ the lower
# texture): along the painted hood's edge over the brow and behind the cheek, then down behind the corner of the jaw.
HOOD = [(100, 36), (112, 27), (126, 17), (145, 9), (168, 9), (184, 22), (190, 45), (188, 66), (184, 80), (174, 94),
        (160, 106), (150, 120), (142, 138), (126, 162), (104, 192), (256, 192), (256, 0), (100, 0)]
HOOD_FADE = (-24.0, 7.0)             # px from the hairline (+ = hair side): nothing at .., full hair colour from ..
BROW_REACH = 12.0                    # px further out over the brow, where the eye is not in the way
BODY_BOX = ((0, 256, 0, 128), (256, 512, 0, 192))   # ArmUpper; TorsoUpper + TorsoLower on the 512 atlas
COAT_FADE = (0.07, 0.34)             # yards from the mane's root: full hair colour up to .., plain skin from ..
NECK_FADE = (0.0, 0.13)              # the same beside the throat, where the mane is only ~0.15 yd from the chest
NECK_FROM = (-0.06, 0.10)            # yards forward of the spine over which COAT_FADE turns into NECK_FADE (the chest)
COAT_STRANDS = 0.02                  # yards the fur's own light and dark strands move the fade, so it ends in tufts
COAT_PAD = 24                        # px the layer runs on past a UV border, for the mips
STRIPE_FADE = (-20.0, 4.0)           # px from the edge of the dark mane base painted on the back (+ = inside)
STRIPE_END = (0.22, 0.62)            # yards from the mane's root over which its hair colour ends down the spine
TUFT_FADE = (-0.045, 0.01)           # yards from the edge of the dark tufts painted on the throat (+ = inside)
STRAND_GAIN = 0.42                   # of the hair colour's own spread: the mane's strands are soft
TONE_MAX = 1.35                      # lightest tone taken from the mane at a weld, times the hair colour's mean
TONE_REACH = 0.22                    # yards from the weld over which a layer's tone leaves the mane's


def _smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def _low(img, mask, sigma):
    """Blur that only mixes texels of `mask`."""
    w = ndimage.gaussian_filter(mask.astype(float), sigma)
    f = img if img.ndim == 3 else img[..., None]
    out = np.stack([ndimage.gaussian_filter(f[..., c] * mask, sigma) for c in range(f.shape[2])], -1)
    return (out / np.maximum(w, 1e-4)[..., None]).reshape(img.shape)


def strands(L, dark, sigma=5.0):
    """Lightness detail of a fur texture (spread 1, mean 0) with the painted dark area and the rest levelled apart."""
    out = np.zeros_like(L)
    for k in (dark, ~dark):
        d = L - _low(L, k, sigma)
        out[k] = (d / max(d[k].std(), 1e-3))[k]
    # the painted edge itself is neither: no strand there, or it stays visible as an outline
    return np.clip(out, -1.8, 1.8) * _smooth(np.abs(_signed(dark)), 0.5, 3.5)


def _signed(mask):
    """px to the mask's edge, positive inside."""
    return ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)


def _raster(m, tris, size, boxes):
    """(pos, covered): the model position of every texel of a size x size atlas the triangles draw inside the boxes."""
    pos, covered = np.zeros((size, size, 3)), np.zeros((size, size), bool)
    for tri in tris:
        uv = (m.uv[tri] - np.floor(m.uv[tri].mean(0))) * size      # part of the shoulder is mapped one tile off
        a = np.vstack([uv.T, np.ones(3)])
        c = uv.mean(0)
        if abs(np.linalg.det(a)) < 1e-6 or not any(x0 <= c[0] < x1 and uv[:, 1].min() < y1 + 2 and uv[:, 1].max() > y0 - 2
                                                   for x0, x1, y0, y1 in boxes):
            continue
        (x0, y0), (x1, y1) = np.floor(uv.min(0)).astype(int).clip(0, size - 1), np.ceil(uv.max(0)).astype(int).clip(0, size - 1)
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        w = np.linalg.inv(a) @ np.stack([gx.ravel() + .5, gy.ravel() + .5, np.ones(gx.size)])
        k = (w >= -1e-6).all(0)
        pos[gy.ravel()[k], gx.ravel()[k]] = w[:, k].T @ m.pos[tri]
        covered[gy.ravel()[k], gx.ravel()[k]] = True
    return pos, covered


def _spread(covered, arrays):
    """Every array's values carried on to the texels outside `covered` (nearest), and the distance in px."""
    gap, (iy, ix) = ndimage.distance_transform_edt(~covered, return_indices=True)
    return gap, [a[iy, ix] for a in arrays]


class Geometry:
    """Where the male's hair layers lie on the model (colour independent)."""

    def __init__(self):
        from lib.colour_split import Model, model_bytes
        m = self.m = Model(*model_bytes(12, 0, source='recipe'))
        part = {(tt, g): [] for _, tt, _, g in m.parts}
        for t, tt, sub, g in m.parts:
            part[tt, g].append(t)
        # geoset 1501 (no cloak) is the upper back and the top of the shoulders, a mesh of its own. The
        # spare arms parked at z 0 share the real arms' texels, so only meshes that reach the shoulder count
        skin = np.concatenate([t for g in (0, 1501) for t in part[1, g] if m.pos[t, 2].min() < 2.1 < m.pos[t, 2].max()])
        cu = m.uv[skin].mean(1)
        on_face = (cu[:, 0] < 0.5) & (cu[:, 1] >= 0.625)
        head, body = skin[on_face], skin[~on_face]
        mane = np.concatenate([t for t in part[6, 0]])
        # the throat ruff, not the mouth, which is the other geoset 0 mesh on the _Extra (and not its overlay pass)
        throat = self.throat = next(t for t in part[8, 0] if m.uv[t, 0].max() > 0.3)

        self.body_pos, cov = _raster(m, body, 512, BODY_BOX)
        # pad inside each section: ArmUpper and TorsoUpper touch at x 256 and must not bleed into each other
        self.body_near = np.zeros_like(cov)
        for x0, x1, y0, y1 in BODY_BOX:
            s = np.s_[y0:y1, x0:x1]
            gap, (p,) = _spread(cov[s], [self.body_pos[s]])
            self.body_pos[s], self.body_near[s] = p, gap <= COAT_PAD
        self.body_cov = cov
        face_pos, cov = _raster(m, head, 512, ((0, 256, 320, 512),))
        _, (self.face_pos,) = _spread(cov[320:512, :256], [face_pos[320:512, :256]])
        self.throat_pos, self.throat_cov = _raster(m, throat, 256, ((0, 256, 0, 256),))
        _, (self.throat_pos,) = _spread(self.throat_cov, [self.throat_pos])
        # texels the mane's own (opaque) batches draw, any style: their colour is not ours to paint
        every = np.concatenate([t for (tt, g), ts in part.items() if tt == 6 for t in ts if len(ts)])
        over = np.isin(every, throat).all(1)
        self.mane_cov = _raster(m, every[~over], 256, ((0, 256, 0, 256),))[1]

        self.mane_face, self.mane_body = self._weld(mane, head), self._weld(mane, body)
        self.mane_throat, self.face_throat = self._weld(mane, throat), self._weld(head, throat)
        root = np.concatenate([self.mane_body[0], self.mane_throat[0]])
        root = root[root[:, 2] > 2.2]
        self.root = cKDTree(root)

    def _weld(self, a, b):
        """Points along the edges two meshes share (they do not share vertex ids): (position, uv on a, uv on b)."""
        m = self.m

        def edges(tris):
            e = {}
            for tri in tris:
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    ends = sorted(((tuple(np.round(m.pos[tri[k]], 3)), tri[k]) for k in (i, j)), key=lambda x: x[0])
                    e[ends[0][0], ends[1][0]] = (ends[0][1], ends[1][1])
            return e
        ea, eb = edges(a), edges(b)
        t = np.linspace(0, 1, 16)[:, None]
        out = [[f[v[0]] * (1 - t) + f[v[1]] * t for f, v in ((m.pos, ea[k]), (m.uv, ea[k]), (m.uv, eb[k]))]
               for k in ea.keys() & eb.keys()]
        return [np.concatenate(x) for x in zip(*out)]

    def fade(self, pos, wobble=0.0):
        """Strength of the hair colour at a point of the body or throat by its distance to the mane. One function of
        the position for both meshes, so they agree along the line where they meet."""
        front = _smooth(pos[..., 0], *NECK_FROM)
        lo, hi = (COAT_FADE[i] + (NECK_FADE[i] - COAT_FADE[i]) * front for i in (0, 1))
        t = np.clip((self.root.query(pos)[0] + wobble - lo) / (hi - lo), 0, 1)
        return 1 - t * t * (3 - 2 * t)


def _at(img, uv):
    h, w = img.shape[:2]
    return img[(uv[:, 1] % 1 * h).astype(int).clip(0, h - 1), (uv[:, 0] % 1 * w).astype(int).clip(0, w - 1)]


def _near_weld(points, values, pos):
    """(value at the nearest part of a weld, distance): inverse-distance mix of its points, for every texel."""
    d, i = cKDTree(points).query(pos, k=12)
    w = 1 / (d + 0.01) ** 2
    return (values[i] * w[..., None]).sum(-2) / w.sum(-1)[..., None], d[..., 0]


def _fur(detail, tone, colour):
    """RGB fur: strands in the hair colour's contrast on a Lab tone per texel."""
    from worgen_mane_colour import face_fur, rgb_of
    out = np.array(tone, float)
    out[..., 0] = np.maximum(out[..., 0] + detail * face_fur(colour)[1][0] * STRAND_GAIN, 1)
    return rgb_of(out)


def _tone(pos, weld, mane_low, colour):
    """Lab tone of a layer: the mane's own at the weld, the hair colour's mean TONE_REACH yards away from it."""
    from worgen_mane_colour import face_fur
    mean = face_fur(colour)[0]
    at = _at(mane_low, weld[1])
    fur = at[:, 0] > 0.5 * mean[0]                        # a weld beside the mouth has no mane fur to match
    at = at[fur] * (np.minimum(at[fur][:, :1], TONE_MAX * mean[0]) / at[fur][:, :1])
    v, d = _near_weld(weld[0][fur], at, pos)
    k = (1 - _smooth(d, 0.0, TONE_REACH))[..., None]
    return mean * (1 - k) + v * k


def _mane_low(colour):
    from worgen_mane_colour import fur_mask, lab, mane_base
    a = np.asarray(mane_base('male', colour)).astype(float)[..., :3]
    return _low(lab(a), fur_mask('male', *a.shape[:2]), 4.0)


def _dark(L, thr, keep):
    """The painted dark area: smoothed lightness under thr, inside keep, its largest patch only."""
    k = (ndimage.gaussian_filter(L, 1.2) < thr) & keep
    lab_, n = ndimage.label(k)
    if not n:
        return k
    size = ndimage.sum(k, lab_, range(1, n + 1))
    return ndimage.binary_fill_holes(lab_ == 1 + int(np.argmax(size)))


def hood_alpha():
    from worgen_mane_colour import lab
    face = np.vstack([np.asarray(read_blp(str(MALE / f'worgenmaleface{p}00_00.blp')).convert('RGB')).astype(float)
                      for p in ('upper', 'lower')])
    im = Image.new('L', (256 * 4, 192 * 4))
    ImageDraw.Draw(im).polygon([(x * 4, y * 4) for x, y in HOOD], fill=255)
    hair = np.asarray(im.resize((256, 192), Image.BOX)) > 127
    # the box's own outer borders are not a hairline: measure on a canvas that runs on past them
    wide = np.pad(hair, 40, mode='edge')
    edge = ndimage.gaussian_filter(_signed(wide), 2.5)[40:-40, 40:-40]
    detail = strands(lab(face)[..., 0], hair)
    brow = BROW_REACH * (1 - _smooth(np.arange(192)[:, None], 28, 60))
    alpha = _smooth(edge + detail * 4.0, HOOD_FADE[0] - brow, HOOD_FADE[1])
    alpha[:40, :97] = 0                                   # the ear is painted in this corner
    return alpha, detail


def scalp(colour, geo):
    """(upper, lower) RGBA face layers: crown and cheek ruff in the hair colour, fading out over the face's fur."""
    alpha, detail = hood_alpha()
    rgb = _fur(detail, _tone(geo.face_pos, geo.mane_face, _mane_low(colour), colour), colour)
    px = np.dstack([rgb, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(px[:64], 'RGBA'), Image.fromarray(px[64:], 'RGBA')


def coat(colour, geo):
    """Full-atlas RGBA (512): shoulder and upper-back fur in the hair colour, alpha = the fade from the mane."""
    from worgen_mane_colour import lab
    L = lab(np.asarray(read_blp(str(MALE / 'worgenmaleskin00_00.blp')).convert('RGB')).astype(float))[..., 0]
    back = np.zeros(L.shape, bool)
    back[:192, 424:] = True
    y = np.arange(512)[:, None]
    stripe = _dark(L, STRIPE_L[0] + (STRIPE_L[1] - STRIPE_L[0]) * _smooth(y, 60, 110), back)
    detail = strands(L, stripe)
    alpha = geo.fade(geo.body_pos, detail * COAT_STRANDS / 2)
    wide = np.pad(stripe, ((40, 0), (0, 40)), mode='edge')
    edge = ndimage.gaussian_filter(_signed(wide), 2.0)[40:, :-40]
    down = 1 - _smooth(geo.root.query(geo.body_pos)[0], *STRIPE_END)
    side = np.zeros(L.shape)
    side[:192, 392:] = 1                                  # the back half of the torso only
    alpha = np.maximum(alpha, _smooth(edge + detail * 4.0, *STRIPE_FADE) * down * side) * geo.body_near
    box = np.zeros(alpha.shape)
    for x0, x1, y0, y1 in BODY_BOX:
        box[y0:y1, x0:x1] = 1
    alpha *= box
    rgb = _fur(detail, _tone(geo.body_pos, geo.mane_body, _mane_low(colour), colour), colour)
    rgb = np.where(alpha[..., None] > 0, rgb, 0)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).round().astype(np.uint8), 'RGBA')


STRIPE_L = (25.0, 18.0)              # Lab lightness under which the colour-0 back is the painted mane base, at the
                                     # shoulder and lower down (where the plain fur is shaded darker too)
TUFT_L = 32.0                        # the same for the tufts on the colour-0 throat patch


def throat_layer(mane_img, colour, geo):
    """The mane texture with the throat patch painted for the overlay pass: fur in the hair colour, alpha = the fade."""
    from worgen_mane_colour import lab
    a = np.asarray(mane_img).astype(float).copy()
    L = lab(np.asarray(read_blp(str(MALE / 'worgenmaleskin00_00_extra.blp')).convert('RGB')).astype(float))[..., 0]
    cov = geo.throat_cov
    tuft = _dark(L, TUFT_L, ndimage.binary_dilation(cov, iterations=3))
    detail = strands(L, tuft)
    # the tufts grow out of the head: measured on the model, as strong as the hood is where they start
    hood, _ = hood_alpha()
    atlas = np.zeros((512, 512))
    atlas[320:512, :256] = hood
    start, _ = _near_weld(geo.face_throat[0], _at(atlas, geo.face_throat[1])[:, None], geo.throat_pos)
    inside, outside = geo.throat_pos[tuft & cov], geo.throat_pos[~tuft & cov]
    edge = np.where(tuft, cKDTree(outside).query(geo.throat_pos)[0], -cKDTree(inside).query(geo.throat_pos)[0])
    alpha = np.maximum(geo.fade(geo.throat_pos, detail * COAT_STRANDS / 2),
                       _smooth(edge + detail * 0.006, *TUFT_FADE) * start[..., 0])
    near = ndimage.distance_transform_edt(~cov) <= 6
    rgb = _fur(detail, _tone(geo.throat_pos, geo.mane_throat, _mane_low(colour), colour), colour)
    paint = near & ~geo.mane_cov
    a[..., :3][paint] = rgb[paint]
    a[..., 3] = np.where(near, alpha * 255, 255)
    return Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')


def main():
    for colour in range(COLOURS):           # first: the hair colours' tone (face_fur) is read from these
        for src, dst in (('faciallowerhair', 'WorgenMaleHairLower'), ('facialupperhair', 'WorgenMaleHairUpper')):
            write_blp_rgba(MALE / f'{dst}00_{colour:02d}.blp', keyed(MALE / f'{src}00_{colour:02d}.blp'))
    from worgen_mane_colour import mane_base
    geo = Geometry()
    for colour in range(COLOURS):
        up, lo = scalp(colour, geo)
        for im, dst in ((up, 'WorgenMaleScalpUpper'), (lo, 'WorgenMaleScalpLower'), (coat(colour, geo), 'WorgenMaleCoat'),
                        (throat_layer(mane_base('male', colour), colour, geo), 'WorgenMaleMane')):
            out = MALE / f'{dst}00_{colour:02d}.blp'
            write_blp_rgba(out, im)
            print(out.relative_to(CRAFT))


if __name__ == '__main__':
    main()
