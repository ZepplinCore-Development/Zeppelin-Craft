"""
ACI-676: the blue and gold Tier 2 mage look-alike textures for the appletrey HD meshes.

Project Reforged is the only pack with the mage colours in the layout of those meshes, but it repainted
"OutlandBlue" red. Stock is blue cloth with gold trim, and so is the robe worn with it (Goblin Merc 23142).
Its Netherwind (Purple) file has the same layout and splits cleanly by hue: blue / cyan trim -> gold,
purple cloth -> blue.

    python3 -m cli.lib.mage_t2_blue OUT_DIR
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from .wardrobe.blp import read_blp, write_blp_dxt

PACK = (Path(__file__).resolve().parents[3] / 'Zeppelin-Tools/Asset Library/COMMUNITY'
        / 'projectreforged-wotlk-1.5.5/files/PATCH-G/ITEM/OBJECTCOMPONENTS')
FILES = {
    'SHOULDER/SHOULDER_ROBE_RAIDMAGE_B_01PURPLE.blp': 'SHOULDER/SHOULDER_ROBE_RAIDMAGE_B_01OUTLANDBLUE.BLP',
    'Head/HELM_ROBE_RAIDMAGE_B_01PURPLE.blp': 'HEAD/HELM_ROBE_RAIDMAGE_B_01OUTLANDBLUE.BLP',
}
GOLD, BLUE = 43, 222                 # target hues, degrees
TRIM_BELOW, CLOTH_ABOVE = 248, 280   # source hues: trim up to the first, cloth from the second, blend between
GLOW_FROM = 0.422                    # the effect cells start here (share of the width)


def _hsv(hue, sat, val):
    """RGB (0-255) for one hue and arrays of saturation and value."""
    c, x = val * sat, val * sat * (1 - abs((hue / 60) % 2 - 1))
    order = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(hue // 60)]
    return np.stack([np.broadcast_to(p, val.shape) + val - c for p in order], -1) * 255


def recolour(img: Image.Image) -> Image.Image:
    a = np.asarray(img.convert('RGBA')).astype(float)
    hsv = np.asarray(img.convert('RGB').convert('HSV')).astype(float)
    hue, sat, val = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    cloth = np.clip((hue - TRIM_BELOW) / (CLOTH_ABOVE - TRIM_BELOW), 0, 1)
    cloth[hue < 90] = 1                                    # reds next to the purples
    cloth[:, int(img.width * GLOW_FROM):] = 0              # glow and particle cells: gold only
    cloth = cloth[..., None]
    luma = (a[..., :3] @ [0.299, 0.587, 0.114]) / 255      # V alone is flat across the blue-to-cyan shading
    gold_val = np.clip(0.4 * val + 0.95 * luma, 0, 1)
    rgb = _hsv(GOLD, sat, gold_val) * (1 - cloth) + _hsv(BLUE, np.clip(sat * 1.15, 0, 1), val) * cloth
    return Image.fromarray(np.dstack([rgb, a[..., 3]]).clip(0, 255).astype('uint8'), 'RGBA')


def build(out_dir) -> list:
    done = []
    for src, dst in FILES.items():
        out = Path(out_dir) / dst
        out.parent.mkdir(parents=True, exist_ok=True)
        write_blp_dxt(recolour(read_blp(PACK / src)), out, 'DXT5')
        done.append(out)
    return done


if __name__ == '__main__':
    print(*build(sys.argv[1]), sep='\n')
