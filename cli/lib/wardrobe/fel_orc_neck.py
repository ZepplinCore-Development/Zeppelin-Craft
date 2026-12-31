"""
ACF-049: hide the neck seam of fel orc NPC bakes on Project Reforged's FelOrcMale mesh.

The neck of the mesh reads the face part of the skin atlas and the shoulders read the torso part, and the two were
never painted to meet: at the join the skin jumps by up to 40 of 255. `soften` moves the face part's colour to the
torso's along the join and lets the change fade out into the face. The correction is measured on the bare HD skin of
the tone, never on the bake, because a bake can have a collar there. Clothes, eyes, teeth and spikes are not touched.

NECK is the join in UV: (face u, v, torso u, v) for one side, throat to nape. Both sides of the face share the atlas.
"""

from __future__ import annotations

import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .blp import read_blp, write_blp_dxt

SKINS = (Path(__file__).resolve().parents[4] / 'Zeppelin-Tools/Asset Library/COMMUNITY/patch-hd-everything'
         / 'mpq/source-assets')

NECK = [(0.163, 0.997, 0.504, 0.006), (0.161, 0.992, 0.520, 0.008), (0.165, 0.982, 0.534, 0.010),
        (0.186, 0.953, 0.555, 0.012), (0.236, 0.908, 0.566, 0.010), (0.297, 0.839, 0.575, 0.008),
        (0.358, 0.717, 0.581, 0.007), (0.345, 0.695, 0.925, 0.018), (0.333, 0.674, 0.942, 0.018),
        (0.317, 0.659, 0.964, 0.018), (0.292, 0.641, 0.982, 0.018)]
FADE = 0.055                     # distance, in atlas widths, over which the correction fades to about a third
FACE = (0.0, 0.625, 0.414, 1.0)  # u0, v0, u1, v1 of the face; tusk, spike and eye cells lie to its right


def _mean(a, u, v, r=0.010):
    """Mean colour of a small window, kept inside the atlas part the point belongs to."""
    h, w = a.shape[:2]
    u0, v0, u1, v1 = FACE if v > 0.5 else (0.5, 0.0, 1.0, 0.25)
    x0, x1 = int(max(u - r, u0) * w), int(np.ceil(min(u + r, u1) * w))
    y0, y1 = int(max(v - r, v0) * h), int(np.ceil(min(v + r, v1) * h))
    return a[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)].reshape(-1, 3).mean(0)


def soften(bake: Image.Image, skin: Image.Image) -> Image.Image:
    """The bake with its neck edge matched to the torso of `skin`, the bare fel orc skin of the same tone."""
    s = np.asarray(skin.convert('RGB'), np.float32)
    a = np.asarray(bake.convert('RGBA'), np.float32).copy()
    h, w = a.shape[:2]
    pts, off = [], []
    knots = [(np.array(n[:2]), _mean(s, *n[2:]) - _mean(s, *n[:2])) for n in NECK]
    for (p, c), (q, d) in zip(knots, knots[1:]):
        for t in np.linspace(0, 1, 9)[:-1]:
            pts.append(p + (q - p) * t)
            off.append(c + (d - c) * t)
    pts, off = np.array(pts), np.array(off)
    x0, y0, x1, y1 = int(FACE[0] * w), int(FACE[1] * h), int(FACE[2] * w), int(FACE[3] * h)
    v, u = np.mgrid[y0:y1, x0:x1]
    uv = np.stack([(u + .5) / w, (v + .5) / h], -1)
    d2 = ((uv[:, :, None, :] - pts) ** 2).sum(-1)
    near = np.sqrt(d2.min(-1))
    k = np.exp(-(d2 - d2.min(-1, keepdims=True)) / (2 * 0.02 ** 2))
    delta = (k[..., None] * off).sum(2) / k.sum(-1)[..., None]
    a[y0:y1, x0:x1, :3] += delta * np.exp(-(near / FADE) ** 2)[..., None]
    return Image.fromarray(a.clip(0, 255).round().astype(np.uint8), 'RGBA')


def bare_skin(source_assets: Path, tone: int) -> Image.Image:
    """The HD fel orc skin of a tone with its face, no clothes: what `soften` measures the join on."""
    from .compositor import SCALE, _blit
    d = source_assets / 'Character' / 'FelOrc' / 'Male'
    img = read_blp(d / f'FelOrcMaleSkin00_{tone:02d}.blp').convert('RGBA').resize((256 * SCALE, 256 * SCALE), Image.LANCZOS)
    for part in ('FaceLower', 'FaceUpper'):
        _blit(img, read_blp(d / f'FelOrcMale{part}00_{tone:02d}.blp').convert('RGBA'), part)
    return img


@lru_cache(maxsize=3)
def _skin(tone: int) -> Image.Image:
    return bare_skin(SKINS, tone)


def soften_blp(data: bytes, tone: int) -> bytes:
    """`soften` on BLP bytes: the op blp.fel_orc_neck of the curate recipes."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'bake.blp'
        f.write_bytes(data)
        write_blp_dxt(soften(read_blp(f), _skin(tone)), f)
        return f.read_bytes()
