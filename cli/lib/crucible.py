"""ACI-569: the crucible of Gilnid's room (Deadmines) that can tip over and pour ("Pour the Crucible").

The stock crucible is a part of one WMO doodad, GoblinMeltingPot.m2 (basin on the pillar, cauldron above it,
chains, four small pots). A doodad cannot be animated from the server, so the model is split in two:
* GOBLINMELTINGPOT.M2 (same path, overrides stock): everything except the basin and its lava.
* ZEP_CRUCIBLE.M2, a gameobject model: basin, lava, bubbles, steam, plus a falling stream of molten metal.
  Sequences 153-156 (gameobject Custom0-3, SMSG_GAMEOBJECT_CUSTOM_ANIM 0-3) tip it over one corner each.
Both halves must ship together with the gameobject spawn, or the pillar has no basin (or two).

Rules that are easy to miss:
* Gameobject custom animations are sequences 153-156 (wowdecomp s_animSequenceIds), not 158-161.
* The basin's four corners are its spouts: LANES are their directions in the model, world = model + 89 degrees
  (the WMO stands at -91). The core script (zeppelin_deadmines.cpp) holds the same four world angles.
* The gameobject's origin is ORIGIN_Z above the doodad's, over the basin: the client looks for the room a
  gameobject stands in from its origin, and the doodad's own origin is inside the pillar.
* An M2 event needs a timeline for every sequence: the client does not check, and crashes on the first pour
  (CM2Model::ProcessEventCallbacks). Animation tracks are checked. The crucible has no events: the doodad beside it
  keeps the stock ones, so its sound loop (3382) still plays, and only once.
* The basin meets the pillar at PIVOT; the opposite corner rises to about 14 yd at TILT, below the small pots (16.4).
"""
import math
import struct
from pathlib import Path

from lib.ground_decal import _pad, _quat, _string, _write

DIR = 'WORLD\\AZEROTH\\DEADMINES\\PASSIVEDOODADS\\GOBLINMELTINGPOT\\'
SRC = Path('Asset Library/STOCK/files/common-2/World/AZEROTH/DEADMINES/PASSIVEDOODADS/GOBLINMELTINGPOT')
LANES = [15.6, 105.6, 195.6, 285.6]                  # model degrees; world 104.6, 194.6, 284.6, 14.6
PIVOT = (-.28, 0.0, 3.0)
TILT = 24.0
ORIGIN_Z = 9.0
LENGTH = 8000
T_TIPPED, T_FALL, T_FLOOR, T_STOP, T_DRY, T_BACK = 2700, 2400, 3000, 5400, 5900, 7600
LAVA_LIFT, LAVA_GROW = 2.8, 1.18                     # the lava runs up to the lip while he pours
B_BASIN, B_LAVA, B_STREAM = 0, 1, 2                  # stock bone slots; 2 held a chain that stays in the doodad
STREAM_PALETTE = 6                                   # place of bone 2 in the stock bone palette
BUBBLES = range(17, 25)                              # submeshes
STREAM_LIKE = 11                                     # stock small stream: material, texture, scroll
BASIN_TOP = 12.0
# centre line of the stream at TILT, along the lane (yd from the pivot axis, height in the model), half width
STREAM = [(11.3, 5.7, 1.5), (13.4, 6.1, 1.5), (15.0, 5.3, 1.6), (15.9, 4.0, 1.6), (16.6, 2.0, 1.6), (17.1, -.8, 1.7),
          (17.5, -3.8, 1.8), (17.8, -7.0, 2.0)]


def _axis_quat(phi, deg):
    h = math.radians(deg) / 2
    return -math.sin(phi) * math.sin(h), math.cos(phi) * math.sin(h), 0.0, math.cos(h)


def _track(d, at, fmt, seqs):
    """Write a linear, per-sequence track: seqs = [(times, packed values)]."""
    times, vals = [], []
    for t, v in seqs:
        times.append((len(t), _pad(d)))
        d += struct.pack(f'<{len(t)}I', *t)
        vals.append((len(v), _pad(d)))
        for x in v:
            d += x if isinstance(x, bytes) else struct.pack(fmt, *x)
    ot = _pad(d)
    for p in times:
        d += struct.pack('<II', *p)
    ov = _pad(d)
    for p in vals:
        d += struct.pack('<II', *p)
    struct.pack_into('<HhIIII', d, at, 1, -1, len(seqs), ot, len(seqs), ov)


def _skin(raw, keep, tri_filter=None, extra=None):
    """Same vertex lists, only the submeshes of `keep` (their batches with them). extra = (indices, first vertex, count)."""
    h = struct.unpack_from('<4s11I', raw, 0)
    look = list(struct.unpack_from(f'<{h[1]}H', raw, h[2]))
    tri = struct.unpack_from(f'<{h[3]}H', raw, h[4])
    props = bytearray(raw[h[6]:h[6] + 4 * h[5]])
    subs, batches, tris = [], [], []
    for new, i in enumerate(keep):
        s = bytearray(raw[h[8] + 48 * i:h[8] + 48 * (i + 1)])
        a, n = struct.unpack_from('<2H', s, 8)
        t = list(tri[a:a + n])
        if tri_filter and i == 0:
            t = [k for j in range(0, n, 3) if tri_filter([look[x] for x in t[j:j + 3]]) for k in t[j:j + 3]]
        struct.pack_into('<2H', s, 8, len(tris), len(t))
        tris += t
        subs.append(s)
        for b in range(h[9]):
            r = bytearray(raw[h[10] + 24 * b:h[10] + 24 * (b + 1)])
            if struct.unpack_from('<H', r, 4)[0] == i:
                struct.pack_into('<2H', r, 4, new, new)
                batches.append(r)
    if extra:
        idx, first, count = extra
        base = len(look)
        look += range(first, first + count)
        props += bytes((STREAM_PALETTE, 0, 0, 0)) * count
        s = bytearray(raw[h[8] + 48 * STREAM_LIKE:h[8] + 48 * (STREAM_LIKE + 1)])
        struct.pack_into('<4H', s, 4, base, count, len(tris), len(idx))
        struct.pack_into('<H', s, 18, B_STREAM)
        struct.pack_into('<7f', s, 20, 0, 0, -ORIGIN_Z, 0, 0, -ORIGIN_Z, 20)
        tris += [base + k for k in idx]
        r = bytearray(raw[h[10] + 24 * STREAM_LIKE:h[10] + 24 * (STREAM_LIKE + 1)])
        if struct.unpack_from('<H', r, 4)[0] != STREAM_LIKE:
            raise ValueError('stock batch order changed')
        struct.pack_into('<2H', r, 4, len(subs), len(subs))
        subs.append(s)
        batches.append(r)
    out = bytearray(48)
    head = []
    for n, blob in ((len(look), struct.pack(f'<{len(look)}H', *look)), (len(tris), struct.pack(f'<{len(tris)}H', *tris)),
                    (len(look), bytes(props)), (len(subs), b''.join(subs)), (len(batches), b''.join(batches))):
        head += [n, _pad(out)]
        out += blob
    struct.pack_into('<4s11I', out, 0, b'SKIN', *head, h[11])
    return bytes(out)


def _is_basin(d):
    n, o = struct.unpack_from('<2I', d, 0x3C)
    v = [struct.unpack_from('<3f8B', d, o + 48 * i) for i in range(n)]
    return lambda t: all(v[k][7] == B_BASIN and v[k][2] < BASIN_TOP for k in t)


def _shift(d, dz):
    """Move the whole model down by dz: vertices, bone pivots, emitters."""
    for head, stride, at in ((0x3C, 48, 8), (0x2C, 88, 84), (0x128, 476, 16)):
        n, o = struct.unpack_from('<2I', d, head)
        for i in range(n):
            p = o + stride * i + at
            struct.pack_into('<f', d, p, struct.unpack_from('<f', d, p)[0] - dz)


def _stream(d):
    """Append the stream's vertices (lane along +X from the pivot axis). Returns (indices, first vertex, count)."""
    n, o = struct.unpack_from('<2I', d, 0x3C)
    verts = bytearray(d[o:o + 48 * n])
    across, run, rows = 6, 0.0, []
    for k, (r, z, w) in enumerate(STREAM):
        if k:
            run += math.hypot(r - STREAM[k - 1][0], z - STREAM[k - 1][1])
        a, b = STREAM[max(k - 1, 0)], STREAM[min(k + 1, len(STREAM) - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, tz)
        nx, nz = -tz / ln, tx / ln                   # outward side of the curve
        rows.append((r, z, w, nx, nz, run))
    for r, z, w, nx, nz, run in rows:
        for j in range(across + 1):
            u = j / across * 2 - 1
            bulge = .55 * w * (1 - u * u)
            verts += struct.pack('<3f8B3f4f', PIVOT[0] + r + nx * bulge, w * u, z + nz * bulge, 255, 0, 0, 0, B_STREAM, 0, 0, 0,
                                 nx, u * .5, nz, .3 + .15 * (u + 1), run * .028, 0, 0)
    idx = []
    for k in range(len(rows) - 1):
        for j in range(across):
            a = k * (across + 1) + j
            idx += [a, a + 1, a + across + 1, a + 1, a + across + 2, a + across + 1]
    at = _pad(d)
    d += verts
    count = len(rows) * (across + 1)
    struct.pack_into('<2I', d, 0x3C, n + count, at)
    return idx, n, count


def _crucible(stock, pose):
    d = bytearray(stock)
    struct.pack_into('<II', d, 8, *_string(d, 'Zep_Crucible'))
    extra = _stream(d)
    n, o = struct.unpack_from('<2I', d, 0x128)
    struct.pack_into('<2I', d, 0x128, 1, o + 476 * (n - 1))        # the steam over the basin only
    struct.pack_into('<8I', d, 0xD8, *([0] * 8))                   # collision stays with the doodad
    struct.pack_into('<2I', d, 0x100, 0, 0)                        # so do the sound events, see above
    _, bo = struct.unpack_from('<2I', d, 0x2C)
    bone = lambda i: bo + 88 * i
    for i in [B_LAVA, *range(4, 24), 50]:
        struct.pack_into('<h', d, bone(i) + 8, B_BASIN if i == B_LAVA else B_LAVA)
    for i in (B_BASIN, B_LAVA, B_STREAM):
        struct.pack_into('<I', d, bone(i) + 4, 0x200)
        struct.pack_into('<3f', d, bone(i) + 76, *(PIVOT if i == B_BASIN else (PIVOT[0], 0, 7.45 if i == B_LAVA else 6.1)))
        for k in range(3):
            struct.pack_into('<HhIIII', d, bone(i) + 16 + 20 * k, 0, -1, 0, 0, 0, 0)
    one, up, wide = (1, 1, 1), (0, 0, LAVA_LIFT), (LAVA_GROW, LAVA_GROW, 1)
    tilt, lift, grow, turn, flow = ([([0], [_quat((0, 0, 0, 1))])], [([0], [(0, 0, 0)])], [([0], [one])],
                                    [([0], [_quat((0, 0, 0, 1))])], [([0], [(0, 0, 0)])])
    for a in LANES:
        phi = math.radians(a)
        q = lambda x: _quat(_axis_quat(phi, x))
        yaw = _quat((0, 0, math.sin(phi / 2), math.cos(phi / 2)))
        tilt.append(([0, 500, 700, 900, 1700, T_TIPPED, T_STOP, 6500, T_BACK - 300, T_BACK, LENGTH],
                     [q(x) for x in (0, 2.5, 1, 3, 13, TILT, TILT, 10, -1.5, 0, 0)]))
        lift.append(([0, 900, T_FALL, T_STOP, T_BACK, LENGTH], [(0, 0, 0), (0, 0, 0), up, up, (0, 0, 0), (0, 0, 0)]))
        grow.append(([0, 900, T_FALL, T_STOP, T_BACK, LENGTH], [one, one, wide, wide, one, one]))
        turn.append(([0], [yaw]))
        flow.append(([0, T_FALL - 1, T_FALL, T_FLOOR, T_STOP, T_DRY, T_DRY + 1, LENGTH],
                     [(0, 0, 0), (0, 0, 0), (1, .6, .05), one, one, (.98, .05, 1), (0, 0, 0), (0, 0, 0)]))
    if pose is not None:                             # preview: the standing model holds the full pour of one lane
        for t, k in ((tilt, 5), (lift, 2), (grow, 2), (turn, 0), (flow, 3)):
            t[0] = ([0], [t[pose + 1][1][k]])
    _track(d, bone(B_BASIN) + 36, '', tilt)
    _track(d, bone(B_LAVA) + 16, '<3f', lift)
    _track(d, bone(B_LAVA) + 56, '<3f', grow)
    _track(d, bone(B_STREAM) + 36, '', turn)
    _track(d, bone(B_STREAM) + 56, '<3f', flow)
    n, o = struct.unpack_from('<2I', d, 0x1C)
    if n != 1:
        raise ValueError('stock model has more than one sequence')
    seqs = bytearray(d[o:o + 64])
    for i in range(4):
        r = bytearray(d[o:o + 64])
        struct.pack_into('<HHIfI', r, 0, 153 + i, 0, LENGTH, 0, 0x21)
        struct.pack_into('<hH', r, 60, -1, i + 1)
        seqs += r
    at = _pad(d)
    d += seqs
    struct.pack_into('<2I', d, 0x1C, 5, at)
    look = [-1] * 157                                # longer than the highest id: a direct table
    look[0], look[153:157] = 0, [1, 2, 3, 4]
    at = _pad(d)
    d += struct.pack('<157h', *look)
    struct.pack_into('<2I', d, 0x24, 157, at)
    _shift(d, ORIGIN_Z)
    box = (-20, -20, -8 - ORIGIN_Z, 20, 20, 18 - ORIGIN_Z, 30)
    struct.pack_into('<7f', d, 0xA0, *box)
    for i in range(5):                               # bounds of the sequences: kept in view while it pours
        struct.pack_into('<7f', d, struct.unpack_from('<I', d, 0x20)[0] + 64 * i + 32, *box)
    struct.pack_into('<I', d, 0x44, 1)
    return bytes(d), extra


def build(zpak: Path, tools: Path, pose=None):
    """Write both models into source-assets and parsed-assets of <zpak>. pose 0-3 = a still of that lane's pour."""
    m2 = (tools / SRC / 'GoblinMeltingPot.m2').read_bytes()
    skin = (tools / SRC / 'GoblinMeltingPot00.skin').read_bytes()
    basin = _is_basin(m2)
    if struct.unpack_from('<I', m2, 0x2C)[0] != 53 or struct.unpack_from('<I', skin, 28)[0] != 25:
        raise ValueError('stock GoblinMeltingPot changed')
    rest = bytearray(m2)
    struct.pack_into('<I', rest, 0x44, 1)            # one detail level is enough: 4 400 -> 4 100 triangles
    struct.pack_into('<I', rest, 0x128, 6)           # the last emitter (basin steam) moves with the basin
    keep = [i for i in range(25) if i != 2 and i not in BUBBLES]
    pot, extra = _crucible(m2, pose)
    return _write(zpak, {
        DIR + 'GOBLINMELTINGPOT.M2': bytes(rest),
        DIR + 'GOBLINMELTINGPOT00.SKIN': _skin(skin, keep, lambda t: not basin(t)),
        DIR + 'ZEP_CRUCIBLE.M2': pot,
        DIR + 'ZEP_CRUCIBLE00.SKIN': _skin(skin, [0, 2, *BUBBLES], basin, extra),
    })
