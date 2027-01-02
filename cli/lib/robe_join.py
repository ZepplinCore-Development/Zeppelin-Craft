"""
ACI-746: a robe skirt that joins the chest it is worn with.

Project Reforged redrew the Netherwind skirt, so curate ships its chest with the skirt of the WotLK HD client
pack: harsher colours, red fringes and damaged rows along the top edge, seen as a band across the waist.
patch-hd-everything has a clean upscale of the same stock art for chest AND skirt. Its chest lines up with
Reforged's, which gives the colour conversion. That pack is half the size, so the line work (brightness only, no
fringes) comes from the WotLK HD client skirt. Below each join the stripes are shifted into line with the texture
above and the rest of the difference is faded out.

    python3 -m cli.lib.robe_join OUT_DIR        # writes ITEM/TEXTURECOMPONENTS/... under OUT_DIR

Ship as a manifest delta of zep-hd-curated (`patch-hd-everything+fixed`), then `-p Q --build`.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from .component_bake import write_component_blp
from .wardrobe.blp import read_blp

LIB = Path(__file__).resolve().parents[3] / 'Zeppelin-Tools/Asset Library/COMMUNITY'
CHEST = LIB / 'projectreforged-wotlk-1.5.5/files/PATCH-G/ITEM/TEXTURECOMPONENTS'
SOFT = LIB / 'patch-hd-everything/mpq/source-assets/ITEM/TEXTURECOMPONENTS'
CRISP = LIB / 'world of warcraft 3.3.5a hd/files/PATCH-7/ITEM/TEXTURECOMPONENTS'
ROBES = ['Robe_RaidMage_B_01Purple']
WIDE, NARROW, BEND = 40, 10, 28       # rows over which the broad / fine difference and the line shift fade out
LUMA = np.array([0.299, 0.587, 0.114])


def _rgb(path, size=None) -> np.ndarray:
    img = read_blp(path).convert('RGB')
    return np.asarray(img.resize(size, Image.LANCZOS) if size else img).astype(float)


def _terms(rgb: np.ndarray) -> np.ndarray:
    r, g, b = (rgb.reshape(-1, 3) / 255).T
    return np.stack([np.ones_like(r), r, g, b, r * r, g * g, b * b, r * g, r * b, g * b], 1)


def colour_fit(robe: str) -> np.ndarray:
    """Least squares from the soft pack's chest colours to Reforged's, cloth both packs paint alike."""
    src, dst = [], []
    for part in ('Upper', 'Lower'):
        for sex in 'MF':
            rel = f'Torso{part}Texture/{robe}_Chest_T{part[0]}_{sex}.blp'
            b = _rgb(CHEST / rel)
            a = _rgb(SOFT / rel, (b.shape[1], b.shape[0]))
            keep = (b.max(-1) > 24) & (a.max(-1) > 24) & (np.abs(a - b).mean(-1) < 40)   # not the cut-out
            src.append(a[keep])
            dst.append(b[keep])
    return np.linalg.lstsq(_terms(np.concatenate(src)), np.concatenate(dst), rcond=None)[0]


def _blur(a: np.ndarray, sigma: float, axis: int = 0) -> np.ndarray:
    n = int(sigma * 3) + 1
    kern = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    pad = [(n, n) if i == axis else (0, 0) for i in range(a.ndim)]
    return np.apply_along_axis(np.convolve, axis, np.pad(a, pad, 'edge'), kern / kern.sum(), 'valid')


def _shift(above: np.ndarray, below: np.ndarray, reach: int = 7) -> np.ndarray:
    """Per column: how far `below`'s first row must be sampled sideways to match the row above it."""
    w, steps = len(above), np.arange(-reach, reach + 1)
    cost = np.stack([_blur(np.abs(above - below[np.clip(np.arange(w) + s, 0, w - 1)]).sum(-1), 7)
                     + 1.5 * abs(s) for s in steps])
    weight = np.exp(-(cost - cost.min(0)) / 6)
    return _blur((weight * steps[:, None]).sum(0) / weight.sum(0), 5)


def join(above: np.ndarray, below: np.ndarray) -> np.ndarray:
    """`below` with its first rows pulled onto the last row of `above`."""
    h, w = below.shape[:2]
    rows, cols = np.arange(h), np.arange(w)
    fade = lambda n: np.clip(1 - rows / n, 0, 1) ** 2
    shift, out = _shift(above[-1], below[0]), below.copy()
    for y in range(BEND):
        for c in range(3):
            out[y, :, c] = np.interp(cols + shift * fade(BEND)[y], cols, below[y, :, c])
    diff = above[-1] - out[0]
    broad = _blur(diff, 10)
    return out + broad * fade(WIDE)[:, None, None] + (diff - broad) * fade(NARROW)[:, None, None]


def _skirt_part(folder: str, name: str, fit: np.ndarray) -> np.ndarray:
    """Soft pack's colours, converted, with the crisp pack's line work in the brightness."""
    crisp = _rgb(CRISP / folder / name)
    soft = _rgb(SOFT / folder / name, (crisp.shape[1], crisp.shape[0]))
    soft = _blur(_blur(soft, 1.2), 1.2, 1)                          # its stair steps
    line = crisp @ LUMA
    line = line - _blur(_blur(line, 5), 5, 1)
    own = soft @ LUMA
    own = own - _blur(_blur(own, 5), 5, 1)
    rgb = (_terms(soft) @ fit).reshape(soft.shape)
    row = np.arange(len(line))
    edge = np.clip((np.minimum(row, row[::-1]) - 6) / 8, 0, 1)      # the crisp pack's border rows are damaged
    return rgb + (0.85 * edge[:, None] * (line - own))[..., None]


def skirt(robe: str) -> dict:
    fit = colour_fit(robe)
    chest = np.mean([_rgb(CHEST / f'TorsoLowerTexture/{robe}_Chest_TL_{s}.blp') for s in 'MF'], 0)
    out, above = {}, chest
    for folder, tag in (('LegUpperTexture', 'LU'), ('LegLowerTexture', 'LL')):
        above = join(above, _skirt_part(folder, f'{robe}_Robe_{tag}_U.blp', fit)).clip(0, 255)
        out[f'{folder}/{robe}_Robe_{tag}_U.blp'.upper()] = Image.fromarray(above.round().astype('uint8')).convert('RGBA')
    return out


def build(out_dir) -> list:
    done = []
    for robe in ROBES:
        for rel, img in skirt(robe).items():
            path = Path(out_dir) / 'ITEM/TEXTURECOMPONENTS' / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            write_component_blp(img, path)        # palette: DXT1 stair-steps blue on purple
            done.append(path)
    return done


if __name__ == '__main__':
    for p in build(sys.argv[1]):
        print(p)
