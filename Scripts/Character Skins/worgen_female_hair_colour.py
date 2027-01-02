"""ACI-460: the worgen female's Hair Color layers, so the mane fades into the skin colour instead of ending in a line.

Her mane mesh (hair colour, texture type 6) is welded to the head (face texture, skin colour) from the brow between the
ears to behind the jaw, and to the throat ruff (_Extra, skin colour) down the side of the neck. Both welds were a hard
edge. Same method as the male (worgen_male_hair_colour.py, whose helpers this uses), on her own geometry:
  - WorgenFemaleScalpLower|Upper00_0N.blp: fur in the hair colour for the face, full at the weld, fading out with the
    distance to it on the MODEL (HEAD_FADE), strand by strand. Set as texture_2 / texture_3 of her hair rows (CharSections
    section 3, mod-worgoblin/dbc/[F-030]_charsections.sql), pasted last over the face.
  - the throat patch of WorgenFemaleMane00_0N.blp: the same fur, its fade in the alpha. Drawn by a second, blended pass
    over the throat triangles (`skin.overlay` in model_transforms.json); the mane's own batches are opaque.
Both take their strength from one function of the position, so they agree where head and throat meet. The layers are
semi-transparent over the skin, so the 5 hair colours fit every skin colour. The ears are painted in the same face box
(geosets 202-213): their texels stay skin-coloured. She has no shoulder coat: the throat's fade also ends towards the
body (BODY_FADE), which has no layer to take it on.

  python3 "Scripts/Character Skins/worgen_female_hair_colour.py"

worgen_mane_colour.py writes the female manes through `throat_layer` here, so either script gives the same files.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worgen_male_hair_colour as H  # noqa: E402
from worgen_male_hair_colour import COLOURS, CRAFT, STRAND_GAIN, _at, _fur, _low, _raster, _smooth, _spread, read_blp  # noqa: E402
from subrace_icons import write_blp_rgba  # noqa: E402

FEMALE = H.MALE.parent / 'female'
FACE_BOX = ((0, 256, 320, 512),)
HEAD_FADE = (0.008, 0.085)           # yards from the mane: full hair colour up to .., plain skin from ..
NECK_FADE = (0.006, 0.10)            # the same behind the jaw and on the throat
NECK_Z = (2.20, 2.14)                # height over which HEAD_FADE turns into NECK_FADE
BODY_FADE = (0.0, 0.045)             # yards from the throat's weld with the body: nothing at .., untouched from ..
STRANDS = 0.011                      # yards the fur's light and dark strands move the fade, so it ends in tufts
RIM = (0.015, 0.05)                  # yards from the mane over which the forehead's own strands replace the mane's, which run
                                     # on past the weld: the hood edge painted on the face (a dark strip with a row of
                                     # tufts) drew a line there
RIM_GRAIN = 0.45                     # share of the strands' contrast the finest grain keeps in that strip
EAR_PX = 3.0                         # px over which a layer ends at the painted ear


def _detail(img, sigma=5.0):
    """Lightness detail of a fur texture: spread 1, mean 0."""
    from worgen_mane_colour import lab
    L = lab(np.asarray(img.convert('RGB')).astype(float))[..., 0]
    d = L - ndimage.gaussian_filter(L, sigma)
    return np.clip(d / max(np.median(np.abs(d)) * 1.48, 1e-3), -1.8, 1.8)


class Geometry:
    """Where the female's hair layers lie on the model (colour independent)."""

    def __init__(self):
        from lib.colour_split import Model, model_bytes
        m = self.m = Model(*model_bytes(12, 1, source='recipe'))
        weld = lambda a, b: H.Geometry._weld(self, a, b)  # noqa: E731
        base = [p for p in m.parts if p[3] == 0]
        skin = next(t for t, tt, _, _ in base if tt == 1 and len(t) > 1000)
        cu = m.uv[skin].mean(1)
        on_face = (cu[:, 0] < 0.5) & (cu[:, 1] >= 0.625)
        mane = next(t for t, tt, _, _ in base if tt == 6 and len(t) > 1000)
        throat = next(t for t, tt, _, _ in base if tt == 8 and m.uv[t, 0].max() < 0.82)
        head, body = skin[on_face], skin[~on_face]
        self.mane_head, self.mane_throat = weld(mane, head), weld(mane, throat)
        self.root = cKDTree(np.concatenate([self.mane_head[0], self.mane_throat[0]]))
        self.body = cKDTree(weld(body, throat)[0])

        # only the meshes that reach the hairline: teeth, tongue and eyes share the box
        reach = self.root.query(m.pos[head].mean(1))[0] < 0.2
        pos, cov = _raster(m, head[reach], 512, FACE_BOX)
        gap, (self.face_pos,) = _spread(cov[320:, :256], [pos[320:, :256]])
        self.face_near = gap <= 8                          # runs on past the mesh's edge, for the mips
        ears = np.concatenate([t for t, tt, _, g in m.parts if tt == 1 and 202 <= g <= 213])
        self.ear = _raster(m, ears, 512, FACE_BOX)[1][320:, :256]

        # for every face texel the mane texels at its mirror image over the weld
        at, cov = _raster(m, mane, 256, ((0, 256, 0, 256),))
        y, x = np.nonzero(cov)
        edge = self.mane_head[0][cKDTree(self.mane_head[0]).query(self.face_pos)[1]]
        d, i = cKDTree(at[y, x]).query(2 * edge - self.face_pos, k=4)
        self.mirror_px = y[i], x[i]
        self.mirror_w = 1 / (d + 1e-3) ** 2
        self.mirror_w /= self.mirror_w.sum(-1, keepdims=True)

        pos, self.throat_cov = _raster(m, throat, 256, ((0, 256, 0, 256),))
        _, (self.throat_pos,) = _spread(self.throat_cov, [pos])
        hair = np.concatenate([t for t, tt, s, _ in m.parts if tt == 6 and s not in m.blended])
        self.mane_cov = _raster(m, hair, 256, ((0, 256, 0, 256),))[1]

    def fade(self, pos, wobble):
        neck = 1 - _smooth(pos[..., 2], NECK_Z[1], NECK_Z[0])
        lo, hi = (HEAD_FADE[i] + (NECK_FADE[i] - HEAD_FADE[i]) * neck for i in (0, 1))
        d = self.root.query(pos)[0]
        # the strands move the fade's end, never the weld itself: full hair colour there, whatever the strand
        return 1 - _smooth(d + wobble * _smooth(d, 0.0, 0.03), lo, hi)


def _mane_low(colour):
    from worgen_mane_colour import fur_mask, lab, mane_base
    a = np.asarray(mane_base('female', colour)).astype(float)[..., :3]
    return _low(lab(a), fur_mask('female', *a.shape[:2]), 4.0)


def scalp(colour, geo):
    """(upper, lower) RGBA face layers."""
    from worgen_mane_colour import face_fur, lab, mane_base, rgb_of
    face = Image.new('RGB', (256, 192))
    for part, y in (('upper', 0), ('lower', 64)):
        face.paste(read_blp(str(FEMALE / f'worgenfemaleface{part}00_00.blp')).convert('RGB'), (0, y))
    detail = _detail(face)
    alpha = geo.fade(geo.face_pos, -detail * STRANDS) * geo.face_near
    alpha *= _smooth(ndimage.distance_transform_edt(~geo.ear), 0.0, EAR_PX)
    low = _mane_low(colour)
    tone = H._tone(geo.face_pos, geo.mane_head, low, colour)
    rgb = _fur(detail, tone, colour)
    # at the brow: the mane mirrored over the weld, so its strands run on and both sides have one tone
    base = lab(np.asarray(mane_base('female', colour)).astype(float)[..., :3])
    own = tone + ((base - low)[geo.mirror_px] * geo.mirror_w[..., None]).sum(-2)
    d = geo.root.query(geo.face_pos)[0]
    own[..., 0] += _detail(face, 1.2) * _smooth(d, 0.0, RIM[0]) * RIM_GRAIN * STRAND_GAIN * face_fur(colour)[1][0]
    brow = _smooth(geo.face_pos[..., 2], NECK_Z[1], NECK_Z[0])
    k = (brow * (1 - _smooth(d, *RIM)))[..., None]
    rgb = rgb * (1 - k) + rgb_of(own) * k
    px = np.dstack([rgb, alpha * 255]).round().astype(np.uint8)
    return Image.fromarray(px[:64], 'RGBA'), Image.fromarray(px[64:], 'RGBA')


def throat_layer(mane_img, colour, geo):
    """The mane texture with the throat patch painted for the overlay pass: fur in the hair colour, alpha = the fade."""
    a = np.asarray(mane_img).astype(float).copy()
    detail = _detail(read_blp(str(FEMALE / 'worgenfemaleskin00_00_extra.blp')))
    alpha = geo.fade(geo.throat_pos, -detail * STRANDS) * _smooth(geo.body.query(geo.throat_pos)[0], *BODY_FADE)
    near = ndimage.distance_transform_edt(~geo.throat_cov) <= 6
    rgb = _fur(detail, H._tone(geo.throat_pos, geo.mane_throat, _mane_low(colour), colour), colour)
    paint = near & ~geo.mane_cov
    a[..., :3][paint] = rgb[paint]
    a[..., 3] = np.where(near, alpha * 255, 255)
    return Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')


def main():
    from worgen_mane_colour import mane_base
    geo = Geometry()
    for colour in range(COLOURS):
        up, lo = scalp(colour, geo)
        for im, dst in ((up, 'WorgenFemaleScalpUpper'), (lo, 'WorgenFemaleScalpLower'),
                        (throat_layer(mane_base('female', colour), colour, geo), 'WorgenFemaleMane')):
            out = FEMALE / f'{dst}00_{colour:02d}.blp'
            write_blp_rgba(out, im)
            print(out.relative_to(CRAFT))


if __name__ == '__main__':
    main()
