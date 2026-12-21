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
transfer worgen_mane_colour.py gives the mane, so mane, ruff and shoulders keep one tone), alpha = COAT_REGION feathered.
COAT_REGION was read off `zep model colour-split` with a grid painted into TorsoUpper (x 256-511 of the 512 atlas: 256
= chest centre .. 511 = spine; y 0 = top of the shoulders): x >= 384, y < 64 is the back of the shoulders under the mane.
ACI-460 (2026-12-22): y < 64 alone failed in the creator. A probe coat showed it lands on the shoulder TOPS (TU y 0-31
faces forward, normal +x), which the creator's low back camera does not see; the fur seen under the mane from behind
is TU x 384-511, y 48-104 (normal -x, z 2.04-2.16 of 2.76, from the M2 UVs). The region now runs to y 88, feather 8.

  python3 "Scripts/Character Skins/worgen_male_hair_colour.py"
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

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


COAT_REGION = (384, 512, 0, 88)     # x0, x1, y0, y1 on the 512 atlas: shoulder tops + the upper back under the mane
COAT_FEATHER = 8.0                  # px


def coat(colour):
    """Full-atlas RGBA (512): the colour-0 body's TorsoUpper fur in the hair colour, alpha = COAT_REGION feathered."""
    from worgen_mane_colour import CHROMA_KEEP, face_fur, lab, rgb_of
    a = np.asarray(read_blp(str(MALE / 'worgenmaleskin00_00.blp')).convert('RGBA')).astype(float)
    x0, x1, y0, y1 = COAT_REGION
    alpha = np.zeros(a.shape[:2])
    alpha[y0:y1, x0:x1] = 1
    alpha = ndimage.gaussian_filter(alpha, COAT_FEATHER).clip(0, 1)
    alpha[:, :256] = 0                  # never outside TorsoUpper (the feather would reach the arm regions)
    alpha[128:, :] = 0
    src = lab(a[..., :3])
    region = src[y0:y1, x0:x1].reshape(-1, 3)
    mu_s, sd_s = region.mean(0), region.std(0)
    mu_t, sd_t = face_fur(colour)
    out = src.copy()
    out[..., 0] = mu_t[0] + (src[..., 0] - mu_s[0]) * (sd_t[0] / max(sd_s[0], 1e-3))
    out[..., 1:] = mu_t[1:] + (src[..., 1:] - mu_s[1:]) * CHROMA_KEEP
    rgb = np.where(alpha[..., None] > 0, rgb_of(out), 0)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).round().astype(np.uint8), 'RGBA')


def main():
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
        write_blp_rgba(out, coat(colour))
        print(out.relative_to(CRAFT))


if __name__ == '__main__':
    main()
