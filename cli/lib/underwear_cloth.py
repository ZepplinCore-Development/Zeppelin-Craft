"""Cut an underwear texture down to its cloth, so body markings show on the skin round it (ACI-461).

The client pastes underwear (CharSections section 4) OVER the marking layers on the upper legs and the female upper
torso. Most packs paint the whole 256x128 region opaque, skin included, so any marking stops dead at the region's
edge. Only the alpha planes are written here (0 = skin, 255 = cloth); palette and indices stay as they were, so the
cut is repeatable and nothing is lost.
"""
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from lib.wardrobe.blp import read_blp

# atlas box (of 512) each underwear texture covers
REGION = {'texture_1': (256, 192, 512, 320), 'texture_2': (256, 0, 512, 128)}
LOW, HIGH = 10.0, 30.0       # difference from the body skin: below = skin, above = cloth
MIN_CLOTH = 60               # smaller islands are compression noise


def cloth_alpha(pairs):
    """One alpha for a set of colours wearing the SAME garment: [(underwear path, body skin path)]. The biggest
    difference over all colours decides, so cloth that happens to match one skin is still cloth on the others."""
    diff = None
    for under, skin, box in pairs:
        u = np.asarray(read_blp(under).convert('RGB')).astype(float)
        s = read_blp(skin).convert('RGB')
        k = s.width / 512
        s = s.crop([int(v * k) for v in box]).resize((u.shape[1], u.shape[0]), Image.BOX)
        d = np.abs(u - np.asarray(s).astype(float)).max(2)
        diff = d if diff is None else np.maximum(diff, d)
    diff = ndimage.median_filter(diff, 3)
    a = np.clip((diff - LOW) / (HIGH - LOW), 0, 1)
    solid = ndimage.binary_fill_holes(a > 0.5)
    lab, n = ndimage.label(solid)
    if n:
        size = ndimage.sum(solid, lab, range(1, n + 1))
        solid = np.isin(lab, 1 + np.flatnonzero(size >= MIN_CLOTH))
    # one-pixel lines (the resampled border column of the HD atlases) are no cloth, thin tips next to cloth are
    thick = ndimage.binary_opening(solid, np.ones((2, 2)))
    solid &= ndimage.binary_dilation(thick, iterations=2)
    inner = ndimage.binary_erosion(solid, border_value=1)
    near = ndimage.binary_dilation(solid, iterations=2)
    a = np.where(inner, 1.0, np.where(near, a, 0.0))
    return Image.fromarray((a * 255).round().astype(np.uint8), 'L')


def with_alpha(blob: bytes, alpha: Image.Image) -> bytes:
    """The BLP with an 8-bit alpha plane on every mip, added or replaced. Palettized only."""
    if blob[:4] != b'BLP2' or blob[8] != 1 or blob[9] not in (0, 8):
        raise ValueError('not a palettized BLP2 with no alpha or 8-bit alpha')
    w, h = struct.unpack('<II', blob[12:20])
    offs, sizes = struct.unpack('<16I', blob[20:84]), struct.unpack('<16I', blob[84:148])
    planes = 1 if blob[9] == 0 else 2
    mips, new_offs, new_sizes = [], [0] * 16, [0] * 16
    pos = 148 + 1024
    for i, (off, size) in enumerate(zip(offs, sizes)):
        if not off or not size:
            break
        if size != planes * w * h:
            raise ValueError(f'mip {w}x{h} is {size} bytes, not {planes * w * h}')
        mip = blob[off:off + w * h] + alpha.resize((w, h), Image.BOX).tobytes()
        new_offs[i], new_sizes[i] = pos, len(mip)
        mips.append(mip)
        pos += len(mip)
        w, h = max(w // 2, 1), max(h // 2, 1)
    head = blob[:9] + bytes([8]) + blob[10:20] + struct.pack('<16I', *new_offs) + struct.pack('<16I', *new_sizes)
    return head + blob[148:148 + 1024] + b''.join(mips)


def run(craft: Path, query, race: int, sex: int, colours, write=False):
    """Returns [(texture path, share of the region that is cloth)]. All the colours must wear the same garment.

    A texture of the HD pack (PATCH-Q, which loads after PATCH-L) is not rewritten: its cut copy goes to
    zep-skin-expansion as <stem>_cloth.blp, and the CharSections row has to name that copy."""
    ours = craft / 'zpaks' / 'zep-skin-expansion' / 'mpq' / 'source-assets'
    hd = craft / 'zpaks' / 'zep-hd-curated' / 'mpq' / 'parsed-assets'

    def find(rel):
        rel = rel.replace('\\\\', '\\').replace('\\', '/')
        rel = rel.replace('_cloth.blp', '.blp')     # the row already names the copy: cut the original again
        for path in (ours / rel, hd / rel.upper()):
            if path.is_file():
                return path
        raise FileNotFoundError(f'{rel}: not in zep-skin-expansion or zep-hd-curated')

    def target(path):
        if path.is_relative_to(ours):
            return path
        rel = next(r[c] for r in rows for c in REGION if int(r['base_section']) == 4 and r[c] and find(r[c]) == path).replace('\\\\', '\\').replace('\\', '/')
        return ours / (rel.replace('_cloth.blp', '.blp')[:-4] + '_cloth.blp')

    rows = query(f"SELECT base_section, color_index, texture_1, texture_2 FROM charsections WHERE race = {race} AND "
                 f"gender = {sex} AND base_section IN (0, 4) AND type = 0 "
                 f"AND color_index IN ({', '.join(map(str, colours))})")
    skins = {int(r['color_index']): r['texture_1'] for r in rows if int(r['base_section']) == 0}
    result = []
    for col, box in REGION.items():
        pairs = [(find(r[col]), find(skins[int(r['color_index'])]), box) for r in rows
                 if int(r['base_section']) == 4 and r[col]]
        if not pairs:
            continue
        # a borrowed garment (two colours on one file) is compared with the skin it was painted for
        own = {}
        for u, s, b in pairs:
            if u not in own or u.stem[-2:] == s.stem[-2:]:
                own[u] = (u, s, b)
        same = [p for p in own.values() if p[0].stem[-2:] == p[1].stem[-2:]]
        alpha = cloth_alpha(same)
        cloth = float((np.asarray(alpha) > 127).mean())
        for u in own:
            blob = with_alpha(u.read_bytes(), alpha)
            out = target(u)
            if write:
                parsed = ours.parent / 'parsed-assets' / str(out.relative_to(ours)).upper()
                for path in (out, parsed):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(blob)
            result.append((out, cloth))
    return result
