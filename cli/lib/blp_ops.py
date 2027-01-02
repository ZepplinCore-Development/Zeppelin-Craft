"""
BLP edit ops — declarative, replayable edits to WoW 3.3.5a BLP2 textures (F-203).

Registered into `m2_ops.OPS` so `model_transforms.json` can carry them exactly
like the M2/WMO ops.

The op that lives here is `blp.alpha_bleed` (I-372).  Alpha-tested foliage
textures must have their opaque RGB *dilated* into the fully transparent
texels.  The client's alpha test plus bilinear/mip filtering pulls neighbouring
texels in, so whatever colour sits under the transparent area bleeds into every
texel that survives the cutoff.  Blizzard always bleeds the art outward, which
is why a stock ground-clutter atlas draws 0% black at every mip level; an
upscaler that leaves the transparent region pure black makes the clutter render
as black cards with patches of art.

Only RGB changes.  For DXT3/DXT5 the alpha half of each block is copied through
byte-for-byte, so alpha is bit-exact by construction and the file keeps its
original encoding, dimensions and mip count.
"""

import math
import struct
from typing import Any, Dict, List, Optional, Tuple

BLP_MAGIC = b'BLP2'

COLOR_PAL = 1
COLOR_DXT = 2
COLOR_ARGB = 3

ALPHA_DXT1 = 0
ALPHA_DXT3 = 1
ALPHA_DXT5 = 7

HEADER_SIZE = 20
MIP_COUNT = 16
OFS_MIP_OFFSETS = 20
OFS_MIP_SIZES = 20 + MIP_COUNT * 4
PALETTE_OFFSET = 20 + MIP_COUNT * 4 * 2  # 148

# A texel at or above this alpha is "kept" by the client's alpha test and is
# therefore a legitimate source colour to bleed outward.
DEFAULT_THRESHOLD = 128


class BlpOpError(Exception):
    """A BLP op could not be applied to this file."""


# --------------------------------------------------------------------------
# header
# --------------------------------------------------------------------------

class BlpHeader:
    __slots__ = ('color_type', 'alpha_depth', 'alpha_type', 'has_mips',
                 'width', 'height', 'mip_offsets', 'mip_sizes')

    def __init__(self, data: bytes):
        if bytes(data[:4]) != BLP_MAGIC:
            raise BlpOpError(f"not a BLP2 file (magic {bytes(data[:4])!r})")
        _, ct, ad, at, hm = struct.unpack_from('<IBBBB', data, 4)
        self.color_type = ct
        self.alpha_depth = ad
        self.alpha_type = at
        self.has_mips = hm
        self.width, self.height = struct.unpack_from('<II', data, 12)
        self.mip_offsets = list(struct.unpack_from('<16I', data, OFS_MIP_OFFSETS))
        self.mip_sizes = list(struct.unpack_from('<16I', data, OFS_MIP_SIZES))

    def levels(self) -> List[Tuple[int, int, int, int, int]]:
        """(level, offset, size, width, height) for each stored mip."""
        out = []
        for i in range(MIP_COUNT):
            if self.mip_sizes[i] == 0:
                continue
            w = max(1, self.width >> i)
            h = max(1, self.height >> i)
            out.append((i, self.mip_offsets[i], self.mip_sizes[i], w, h))
        return out


# --------------------------------------------------------------------------
# DXT colour block codec
# --------------------------------------------------------------------------

def _unpack565(v: int) -> Tuple[int, int, int]:
    return (((v >> 11) & 31) * 255 // 31,
            ((v >> 5) & 63) * 255 // 63,
            (v & 31) * 255 // 31)


def _pack565(c: Tuple[int, int, int]) -> int:
    r = min(31, max(0, (c[0] * 31 + 127) // 255))
    g = min(63, max(0, (c[1] * 63 + 127) // 255))
    b = min(31, max(0, (c[2] * 31 + 127) // 255))
    return (r << 11) | (g << 5) | b


def _decode_colour_block(block: bytes, four_colour_only: bool) -> List[Tuple[int, int, int]]:
    c0, c1 = struct.unpack_from('<HH', block, 0)
    idx = struct.unpack_from('<I', block, 4)[0]
    a, b = _unpack565(c0), _unpack565(c1)
    palette = [a, b]
    if four_colour_only or c0 > c1:
        palette.append(tuple((2 * a[k] + b[k]) // 3 for k in range(3)))
        palette.append(tuple((a[k] + 2 * b[k]) // 3 for k in range(3)))
    else:
        palette.append(tuple((a[k] + b[k]) // 2 for k in range(3)))
        palette.append((0, 0, 0))
    return [palette[(idx >> (2 * j)) & 3] for j in range(16)]


def _encode_colour_block(texels: List[Tuple[int, int, int]]) -> bytes:
    """Fit 16 RGB texels with a 4-colour DXT1 block.

    Endpoints come from the extremes along the principal axis, then two
    refinement passes re-solve the endpoints by least squares against the
    current index assignment.  DXT4/5 always reads the colour half in
    4-colour mode, so c0 > c1 is enforced.
    """
    lo = [min(t[k] for t in texels) for k in range(3)]
    hi = [max(t[k] for t in texels) for k in range(3)]
    if lo == hi:
        # Flat block — a single colour, every index 0.
        v = _pack565(tuple(lo))
        # c0 must be > c1 for 4-colour mode; if packing collides, nudge c1 down.
        c0, c1 = v, v
        if c0 == 0:
            c0 = 1  # keep c0 > c1 == 0
        else:
            c1 = c0 - 1
        return struct.pack('<HHI', c0, c1, 0)

    mean = [sum(t[k] for t in texels) / 16.0 for k in range(3)]
    # Principal axis by power iteration on the 3x3 covariance.
    cov = [[0.0] * 3 for _ in range(3)]
    for t in texels:
        d = [t[k] - mean[k] for k in range(3)]
        for i in range(3):
            for j in range(3):
                cov[i][j] += d[i] * d[j]
    axis = [hi[k] - lo[k] for k in range(3)]
    for _ in range(8):
        nxt = [sum(cov[i][j] * axis[j] for j in range(3)) for i in range(3)]
        norm = max(abs(v) for v in nxt)
        if norm < 1e-9:
            break
        axis = [v / norm for v in nxt]

    proj = [sum((t[k] - mean[k]) * axis[k] for k in range(3)) for t in texels]
    imin, imax = proj.index(min(proj)), proj.index(max(proj))
    ep0, ep1 = list(texels[imax]), list(texels[imin])

    def build(e0, e1):
        a, b = tuple(int(round(v)) for v in e0), tuple(int(round(v)) for v in e1)
        return [a, b,
                tuple((2 * a[k] + b[k]) // 3 for k in range(3)),
                tuple((a[k] + 2 * b[k]) // 3 for k in range(3))]

    indices = [0] * 16
    for _ in range(2):
        pal = build(ep0, ep1)
        for j, t in enumerate(texels):
            best, bd = 0, None
            for p in range(4):
                d = sum((t[k] - pal[p][k]) ** 2 for k in range(3))
                if bd is None or d < bd:
                    best, bd = p, d
            indices[j] = best
        # Least-squares re-solve: weights 1, 0, 2/3, 1/3 on endpoint 0.
        w = (1.0, 0.0, 2.0 / 3.0, 1.0 / 3.0)
        a11 = a12 = a22 = 0.0
        b1 = [0.0] * 3
        b2 = [0.0] * 3
        for j, t in enumerate(texels):
            x = w[indices[j]]
            y = 1.0 - x
            a11 += x * x
            a12 += x * y
            a22 += y * y
            for k in range(3):
                b1[k] += x * t[k]
                b2[k] += y * t[k]
        det = a11 * a22 - a12 * a12
        if abs(det) < 1e-9:
            break
        ep0 = [max(0.0, min(255.0, (a22 * b1[k] - a12 * b2[k]) / det)) for k in range(3)]
        ep1 = [max(0.0, min(255.0, (a11 * b2[k] - a12 * b1[k]) / det)) for k in range(3)]

    c0 = _pack565(tuple(int(round(v)) for v in ep0))
    c1 = _pack565(tuple(int(round(v)) for v in ep1))
    if c0 == c1:
        if c1 > 0:
            c1 -= 1
        else:
            c0 += 1
    swapped = c0 < c1
    if swapped:
        c0, c1 = c1, c0

    pal = [_unpack565(c0), _unpack565(c1)]
    pal.append(tuple((2 * pal[0][k] + pal[1][k]) // 3 for k in range(3)))
    pal.append(tuple((pal[0][k] + 2 * pal[1][k]) // 3 for k in range(3)))
    idx = 0
    for j, t in enumerate(texels):
        best, bd = 0, None
        for p in range(4):
            d = sum((t[k] - pal[p][k]) ** 2 for k in range(3))
            if bd is None or d < bd:
                best, bd = p, d
        idx |= best << (2 * j)
    return struct.pack('<HHI', c0, c1, idx)


def _encode_colour_blocks(texels) -> bytes:
    """_encode_colour_block for many blocks at once: n x 16 x 3 RGB in, n * 8 bytes out.

    Byte-identical to the one-block function, which stays as the reference (recipes pin result
    hashes): same float operations in the same order, so do not reorder the sums here.
    """
    import numpy as np
    t = np.asarray(texels, dtype=np.int64).reshape(-1, 16, 3)
    n = len(t)

    def pack(c):
        r, g, b = ((c[:, k] * m + 127) // 255 for k, m in ((0, 31), (1, 63), (2, 31)))
        return (np.clip(r, 0, 31) << 11) | (np.clip(g, 0, 63) << 5) | np.clip(b, 0, 31)

    def palette(a, b):
        return np.stack([a, b, (2 * a + b) // 3, (a + 2 * b) // 3], axis=1)

    def nearest(pal):                                   # first of equals, as the scalar loop
        d = ((t[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(axis=3)
        return d.argmin(axis=2)

    lo, hi = t.min(axis=1), t.max(axis=1)
    flat = (lo == hi).all(axis=1)
    d = t - (t.sum(axis=1) / 16.0)[:, None, :]
    cov = np.zeros((n, 3, 3))
    for j in range(16):
        cov += d[:, j, :, None] * d[:, j, None, :]
    axis = (hi - lo).astype(np.float64)
    going = np.ones(n, bool)
    for _ in range(8):
        nxt = cov[:, :, 0] * axis[:, None, 0] + cov[:, :, 1] * axis[:, None, 1] + cov[:, :, 2] * axis[:, None, 2]
        norm = np.abs(nxt).max(axis=1)
        going &= norm >= 1e-9
        axis[going] = nxt[going] / norm[going, None]
    proj = d[:, :, 0] * axis[:, None, 0] + d[:, :, 1] * axis[:, None, 1] + d[:, :, 2] * axis[:, None, 2]
    rows = np.arange(n)
    ep0 = t[rows, proj.argmax(axis=1)].astype(np.float64)
    ep1 = t[rows, proj.argmin(axis=1)].astype(np.float64)

    weight = np.array((1.0, 0.0, 2.0 / 3.0, 1.0 / 3.0))
    going = np.ones(n, bool)
    for _ in range(2):
        x = weight[nearest(palette(np.rint(ep0).astype(np.int64), np.rint(ep1).astype(np.int64)))]
        y = 1.0 - x
        a11, a12, a22 = np.zeros(n), np.zeros(n), np.zeros(n)
        b1, b2 = np.zeros((n, 3)), np.zeros((n, 3))
        for j in range(16):
            xj, yj = x[:, j], y[:, j]
            a11 += xj * xj
            a12 += xj * yj
            a22 += yj * yj
            b1 += xj[:, None] * t[:, j]
            b2 += yj[:, None] * t[:, j]
        det = a11 * a22 - a12 * a12
        going &= np.abs(det) >= 1e-9
        g, dg = going, det[going, None]
        ep0[g] = np.clip((a22[g, None] * b1[g] - a12[g, None] * b2[g]) / dg, 0.0, 255.0)
        ep1[g] = np.clip((a11[g, None] * b2[g] - a12[g, None] * b1[g]) / dg, 0.0, 255.0)

    c0, c1 = pack(np.rint(ep0).astype(np.int64)), pack(np.rint(ep1).astype(np.int64))
    same = c0 == c1
    c0, c1 = np.where(same & (c1 == 0), c0 + 1, c0), np.where(same & (c1 > 0), c1 - 1, c1)
    c0, c1 = np.maximum(c0, c1), np.minimum(c0, c1)

    def unpack(c):
        table = np.array([_unpack565(int(v)) for v in np.unique(c)], dtype=np.int64)
        return table[np.searchsorted(np.unique(c), c)]
    index = nearest(palette(unpack(c0), unpack(c1)))
    bits = (index << (2 * np.arange(16))).sum(axis=1)

    v = pack(lo)                                        # flat blocks: one colour, every index 0
    c0 = np.where(flat, np.where(v == 0, 1, v), c0)
    c1 = np.where(flat, np.where(v == 0, 0, v - 1), c1)
    bits = np.where(flat, 0, bits)
    out = np.zeros(n, dtype=[('c0', '<u2'), ('c1', '<u2'), ('idx', '<u4')])
    out['c0'], out['c1'], out['idx'] = c0, c1, bits
    return out.tobytes()


def _write_colour_halves(data: bytearray, offset: int, texels: list) -> None:
    """Encode one DXT3/DXT5 level's blocks and write their colour halves (bytes 8-15 of each block)."""
    for at in range(0, len(texels), 65536):             # bounded memory for 2048 textures
        enc = _encode_colour_blocks(texels[at:at + 65536])
        for i in range(len(enc) // 8):
            base = offset + (at + i) * 16 + 8
            data[base:base + 8] = enc[i * 8:i * 8 + 8]


def _block_alpha(block: bytes, alpha_type: int) -> List[int]:
    """Per-texel alpha from the 8-byte alpha half of a DXT3/DXT5 block."""
    if alpha_type == ALPHA_DXT3:
        return [((block[j >> 1] >> (4 * (j & 1))) & 0xF) * 17 for j in range(16)]
    a0, a1 = block[0], block[1]
    bits = int.from_bytes(block[2:8], 'little')
    out = []
    for j in range(16):
        c = (bits >> (3 * j)) & 7
        if c == 0:
            out.append(a0)
        elif c == 1:
            out.append(a1)
        elif a0 > a1:
            out.append(((8 - c) * a0 + (c - 1) * a1) // 7)
        elif c == 6:
            out.append(0)
        elif c == 7:
            out.append(255)
        else:
            out.append(((6 - c) * a0 + (c - 1) * a1) // 5)
    return out


# --------------------------------------------------------------------------
# dilation
# --------------------------------------------------------------------------

def _dilate(rgb: List[Optional[Tuple[int, int, int]]], w: int, h: int) -> int:
    """Flood known colours outward over the None texels.  Returns texels filled.

    Repeated 4-neighbour passes, each filling only texels adjacent to an
    already-known one and averaging those neighbours, i.e. a nearest-known
    colour fill.  Runs until nothing is left or nothing more can be reached.
    """
    unknown = [i for i, v in enumerate(rgb) if v is None]
    if not unknown or len(unknown) == len(rgb):
        return 0
    filled = 0
    while unknown:
        pending = []
        nxt = []
        for i in unknown:
            x, y = i % w, i // w
            acc = [0, 0, 0]
            n = 0
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    v = rgb[ny * w + nx]
                    if v is not None:
                        acc[0] += v[0]
                        acc[1] += v[1]
                        acc[2] += v[2]
                        n += 1
            if n:
                pending.append((i, (acc[0] // n, acc[1] // n, acc[2] // n)))
            else:
                nxt.append(i)
        if not pending:
            break  # nothing reachable — image is entirely transparent
        for i, v in pending:
            rgb[i] = v
            filled += 1
        unknown = nxt
    return filled


def _edge_depth(kept: List[bool], w: int, h: int, limit: int) -> List[int]:
    """4-neighbour steps from the cut-out edge, 1 = outermost kept texel, capped at `limit`; 0 = transparent.
    The border of the image is not an edge (the art runs on past it)."""
    depth = [limit if k else 0 for k in kept]
    front = [i for i, k in enumerate(kept) if not k]
    for step in range(1, limit):
        nxt = []
        for i in front:
            x, y = i % w, i // w
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h:
                    j = ny * w + nx
                    if depth[j] > step:
                        depth[j] = step
                        nxt.append(j)
        front = nxt
    return depth


def _repaint_rim(rgb: List[Tuple[int, int, int]], alpha: List[int], w: int, h: int,
                 threshold: int, rim: int) -> Tuple[List[Optional[Tuple[int, int, int]]], int]:
    """`rgb` with the outer `rim` kept texels repainted from the art further in, transparent texels None.

    Each takes the distance-weighted mean of the inner art within 2 * rim + 1 texels (a nearest-texel fill
    leaves streaks across the leaf). A part too thin to have an inside is painted from its own middle line.
    Returns (rgb, texels repainted).
    """
    depth = _edge_depth([a >= threshold for a in alpha], w, h, rim + 1)
    out = [c if d > rim else None for c, d in zip(rgb, depth)]
    reach = 2 * rim + 1
    window = [(dx, dy, math.exp(-(dx * dx + dy * dy) / (2.0 * rim * rim)))
              for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1)
              if dx * dx + dy * dy <= reach * reach]

    def paint(todo, art):
        rest = []
        for i in todo:
            x, y = i % w, i // w
            total, acc = 0.0, [0.0, 0.0, 0.0]
            for dx, dy, wt in window:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    c = art[ny * w + nx]
                    if c is not None:
                        total += wt
                        for k in range(3):
                            acc[k] += wt * c[k]
            if total:
                out[i] = tuple(int(v / total + 0.5) for v in acc)
            else:
                rest.append(i)
        return rest

    todo = [i for i, d in enumerate(depth) if 0 < d <= rim]
    thin = paint(todo, list(out))
    if thin:
        middle: List[Optional[Tuple[int, int, int]]] = [None] * len(rgb)
        left = set(thin)
        for i in thin:
            x, y = i % w, i // w
            if all(depth[i] >= depth[ny * w + nx]
                   for nx in range(max(0, x - 1), min(w, x + 2)) for ny in range(max(0, y - 1), min(h, y + 2))
                   if ny * w + nx in left):
                middle[i] = rgb[i]
        paint(thin, middle)
    return out, len(todo)


def _half(rgb: List[Tuple[int, int, int]], w: int, h: int) -> Tuple[List[Tuple[int, int, int]], int, int]:
    """The next mip level's colours, 2x2 box."""
    nw, nh = max(1, w // 2), max(1, h // 2)
    out = []
    for y in range(nh):
        for x in range(nw):
            q = [rgb[min(h - 1, 2 * y + dy) * w + min(w - 1, 2 * x + dx)] for dy in (0, 1) for dx in (0, 1)]
            out.append(tuple((q[0][k] + q[1][k] + q[2][k] + q[3][k] + 2) // 4 for k in range(3)))
    return out, nw, nh


# --------------------------------------------------------------------------
# the op
# --------------------------------------------------------------------------

def _op_alpha_bleed(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Dilate the opaque RGB into the transparent texels, alpha untouched.

    `rim` (default 0): the outer `rim` kept texels of mip 0 are background too, repaint them from the art
    further in. For an upscale whose alpha mask came out wider than its painted leaves (ACI-692): there the
    dark outline is inside the cut-out, and a plain bleed would spread it. The smaller mips' colours are then
    rebuilt from the repainted level 0, so no level keeps the old outline.
    """
    threshold = int(cfg.get('threshold', DEFAULT_THRESHOLD))
    rim = int(cfg.get('rim', 0))
    hdr = BlpHeader(data)

    if hdr.color_type != COLOR_DXT:
        raise BlpOpError(
            f"colorType {hdr.color_type} not supported (only DXT, colorType {COLOR_DXT})")
    if hdr.alpha_depth in (0, 1) or hdr.alpha_type not in (ALPHA_DXT3, ALPHA_DXT5):
        raise BlpOpError(
            f"needs an 8-bit DXT3/DXT5 alpha channel "
            f"(alphaDepth={hdr.alpha_depth}, alphaType={hdr.alpha_type}) — "
            "nothing to bleed into")

    total_filled = 0
    levels = 0
    repainted = 0
    above = None        # rim: (rgb, w, h) of the level above, fully known
    for _lvl, offset, size, w, h in hdr.levels():
        bw, bh = max(1, w // 4), max(1, h // 4)
        nblocks = bw * bh
        if nblocks * 16 > size:
            break  # truncated / sub-4px tail, leave it alone

        # Decode this level into a flat RGB + alpha image.
        rgb: List[Optional[Tuple[int, int, int]]] = [None] * (bw * 4 * bh * 4)
        alpha = [0] * (bw * 4 * bh * 4)
        iw = bw * 4
        for bi in range(nblocks):
            block = data[offset + bi * 16: offset + bi * 16 + 16]
            av = _block_alpha(block, hdr.alpha_type)
            cv = _decode_colour_block(block[8:16], four_colour_only=True)
            bx, by = (bi % bw) * 4, (bi // bw) * 4
            for j in range(16):
                x, y = bx + (j % 4), by + (j // 4)
                p = y * iw + x
                alpha[p] = av[j]
                rgb[p] = cv[j] if rim or av[j] >= threshold else None

        if rim and above is None:
            rgb, repainted = _repaint_rim(rgb, alpha, iw, bh * 4, threshold, rim)
        elif rim:
            small, sw, sh = _half(*above)
            if (sw, sh) == (iw, bh * 4):
                rgb = small
            else:                       # under 4 px: the block repeats the last row / column
                rgb = [small[min(y, sh - 1) * sw + min(x, sw - 1)] for y in range(bh * 4) for x in range(iw)]
        filled = _dilate(rgb, iw, bh * 4)
        if rim:
            if None in rgb:
                raise BlpOpError(f'rim {rim}: level {_lvl} has nothing opaque to paint from')
            above = (rgb, iw, bh * 4) if above is None or (sw, sh) == (iw, bh * 4) else (small, sw, sh)
        if not filled and not rim:
            continue
        total_filled += filled
        levels += 1

        # Re-encode colour halves; alpha halves are copied through untouched.
        level_texels = []
        for bi in range(nblocks):
            bx, by = (bi % bw) * 4, (bi // bw) * 4
            texels = []
            for j in range(16):
                x, y = bx + (j % 4), by + (j // 4)
                v = rgb[y * iw + x]
                texels.append(v if v is not None else (0, 0, 0))
            level_texels.append(texels)
        _write_colour_halves(data, offset, level_texels)

    if rim:
        return (f"blp.alpha_bleed: repainted {repainted} edge texels (rim {rim}), dilated RGB into {total_filled} "
                f"transparent texels, colours of {levels} mip level(s) rewritten, alpha untouched")
    if not total_filled:
        return "blp.alpha_bleed: nothing to bleed (no transparent texels)"
    return (f"blp.alpha_bleed: dilated RGB into {total_filled} transparent texels "
            f"across {levels} mip level(s), alpha untouched")


def _map_dxt1_block(block: bytes, remap) -> bytes:
    """A DXT1 block with its two colours mapped. c0 > c1 selects four colours, else three plus transparent, so the
    order is restored by swapping the colours and their indices."""
    c0, c1, idx = struct.unpack('<HHI', block)
    four = c0 > c1
    n0, n1 = _pack565(remap(_unpack565(c0))), _pack565(remap(_unpack565(c1)))
    if four and n0 == n1:
        return struct.pack('<HHI', n0, n1, 0)   # one colour left; index 3 would now read as transparent
    if (n0 > n1) != four and n0 != n1:
        n0, n1 = n1, n0
        swap = (1, 0, 3, 2) if four else (1, 0, 2, 3)
        idx = sum(swap[(idx >> (2 * j)) & 3] << (2 * j) for j in range(16))
    return struct.pack('<HHI', n0, n1, idx)


def _op_recolour(data: bytearray, cfg: Dict[str, Any]) -> str:
    """blp.recolour {"weights": [[r, g, b] x 10]}: every texel's RGB through a quadratic colour map,
    out = [1, r, g, b, r², g², b², rg, rb, gb] . weights (channels 0..1 in, 0..255 out, clipped).
    Colour halves are re-encoded, DXT3/DXT5 alpha halves copied byte for byte, so alpha is exact.
    Palettised files: only the palette is mapped (ACI-676).
    DXT1 (most icons): only the two block colours are mapped, the texel indices stay, so 1-bit alpha is exact too.
    The weights are fitted on two pixel-aligned colours of one texture (I-392: retail dragonspawn2
    armour black -> red carries the boss armour, whose palette is the black set's, to red)."""
    w = cfg['weights']
    if len(w) != 10 or any(len(r) != 3 for r in w):
        raise BlpOpError("blp.recolour needs 10 x 3 weights")
    hdr = BlpHeader(data)
    dxt1 = hdr.alpha_type == 0
    palettised = hdr.color_type == COLOR_PAL
    dxt = hdr.color_type == COLOR_DXT and (dxt1 or hdr.alpha_type in (ALPHA_DXT3, ALPHA_DXT5))
    if not (palettised or dxt):
        raise BlpOpError(f"blp.recolour supports palettised and DXT1/DXT3/DXT5 only (colorType {hdr.color_type}, alphaType {hdr.alpha_type})")
    cache: Dict[Tuple[int, int, int], Tuple[int, int, int]] = {}

    def remap(c: Tuple[int, int, int]) -> Tuple[int, int, int]:
        if c not in cache:
            r, g, b = (v / 255.0 for v in c)
            f = (1.0, r, g, b, r * r, g * g, b * b, r * g, r * b, g * b)
            cache[c] = tuple(max(0, min(255, int(round(sum(f[i] * w[i][k] for i in range(10)))))) for k in range(3))
        return cache[c]
    if palettised:                                     # 256 BGRA entries after the 148-byte header; indices and alpha stay
        for at in range(PALETTE_OFFSET, PALETTE_OFFSET + 1024, 4):
            data[at:at + 3] = bytes(remap((data[at + 2], data[at + 1], data[at]))[::-1])
        return "blp.recolour: 256 palette entries, alpha untouched"
    blocks = levels = 0
    for _lvl, offset, size, wd, ht in hdr.levels():
        nblocks = max(1, wd // 4) * max(1, ht // 4)
        if nblocks * (8 if dxt1 else 16) > size:
            break
        levels += 1
        level_texels = []
        for bi in range(nblocks):
            if dxt1:
                base = offset + bi * 8
                data[base:base + 8] = _map_dxt1_block(bytes(data[base:base + 8]), remap)
                blocks += 1
                continue
            base = offset + bi * 16 + 8
            texels = [remap(c) for c in _decode_colour_block(bytes(data[base:base + 8]), four_colour_only=True)]
            level_texels.append(texels)
            blocks += 1
        if level_texels:
            _write_colour_halves(data, offset, level_texels)
    return f"blp.recolour: {blocks} blocks over {levels} mip level(s), alpha untouched"


OPS: Dict[str, Any] = {
    'blp.alpha_bleed': _op_alpha_bleed,
    'blp.recolour': _op_recolour,
}


# ---------------------------------------------------------------------------
# Mip trimming (I-486)
# ---------------------------------------------------------------------------

# Item\TextureComponents region sizes the 3.3.5a character compositor expects
# (256x256 body atlas). Cataclysm ships most newer components at twice this size;
# the 3.3.5a client then draws NOTHING for that region (a tabard leaves the torso
# bare, I-486), while a component of the right size composites normally.
WOTLK_COMPONENT_SIZE = {
    "armuppertexture": (128, 64), "armlowertexture": (128, 64),
    "handtexture": (128, 32), "torsouppertexture": (128, 64),
    "torsolowertexture": (128, 32), "leguppertexture": (128, 64),
    "leglowertexture": (128, 64), "foottexture": (128, 32),
}


def drop_top_mips(data: bytes, max_w: int, max_h: int) -> Optional[bytes]:
    """Return a BLP2 whose mip 0 is the first stored mip that fits max_w x max_h,
    or None when the file already fits (or has no smaller mip to fall back to).

    Lossless: the smaller mips are the ones the artist's file already carries;
    only the header's size, offsets and sizes change. Palette (or the unused
    1024-byte palette block of a DXT file) is kept byte-for-byte."""
    if data[:4] != BLP_MAGIC:
        raise ValueError("not a BLP2 file")
    magic, typ, comp, ad, at, hm, w, h = struct.unpack_from('<4sIBBBBII', data, 0)
    if w <= max_w and h <= max_h:
        return None
    offs = struct.unpack_from('<16I', data, 20)
    sizes = struct.unpack_from('<16I', data, 84)
    mips = [data[o:o + n] for o, n in zip(offs, sizes) if o and n]
    skip = 0
    while (w >> skip) > max_w or (h >> skip) > max_h:
        skip += 1
    if skip >= len(mips):
        return None
    keep = mips[skip:]
    pal = data[148:148 + 1024]
    cur = 148 + 1024
    new_offs, new_sizes = [], []
    for m in keep:
        new_offs.append(cur)
        new_sizes.append(len(m))
        cur += len(m)
    new_offs += [0] * (16 - len(new_offs))
    new_sizes += [0] * (16 - len(new_sizes))
    return (struct.pack('<4sIBBBBII', magic, typ, comp, ad, at, hm, max(1, w >> skip), max(1, h >> skip))
            + struct.pack('<16I', *new_offs) + struct.pack('<16I', *new_sizes)
            + pal + b''.join(keep))
