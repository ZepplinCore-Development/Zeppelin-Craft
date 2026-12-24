"""ACI-191: make a swimming/flying creature's attack drive its whole body.

How the 3.3.5a client picks the bones (wowdecomp Unit_C.cpp / M2Model.cpp):

- CGUnit_C::ShouldSplitTorsoAnimation: while the unit swims, flies, moves or falls,
  an attack, wound or cast plays on the torso key bone only; the base animation
  (SwimIdle / Swim) stays on bone index 0.
- CGUnit_C::ModelLoaded: torso key bone = key bone 4 (SpineLow) when the model has
  it, else 6 (Head), else none. None = the attack is not played at all.
- CM2Model::Animate: a bone without a sequence of its own takes its parent's, and a
  parentless bone takes bone 0's. So the attack reaches the torso bone's subtree only.
- UnsetBoneSequence ignores a bone with no parent, and callbacks from such a bone
  report id -1 (base), so a parentless torso bone never ends its attack: client hang.

So: make the body root key bone 4, and hang it under bone 0.
"""
import struct

BONE_SIZE = 88
SEQ_SIZE = 64
SPINE_LOW, ROOT = 4, 26
COMBAT_ANIMS = {8, 9, 10, 16, 17, 18}


def _pair(d, o):
    return struct.unpack_from('<II', d, o)


def bones(d):
    """[(key bone id, flags, parent)] of a v264 M2."""
    if d[:4] != b'MD20' or struct.unpack_from('<I', d, 4)[0] != 264:
        raise ValueError('not a v264 MD20 model')
    n, o = _pair(d, 0x2C)
    return [struct.unpack_from('<iIh', d, o + i * BONE_SIZE) for i in range(n)]


def key_bones(d):
    n, o = _pair(d, 0x34)
    return {k: b for k, b in enumerate(struct.unpack_from(f'<{n}h', d, o)) if b >= 0}


def subtree(bl, root):
    """Bones that follow `root` (parents always come first in an M2)."""
    got = {root}
    for i, (_, _, parent) in enumerate(bl):
        if parent in got:
            got.add(i)
    return got


def skinned_bones(d):
    n, o = _pair(d, 0x3C)
    return {d[o + i * 48 + 16 + j] for i in range(n) for j in range(4) if d[o + i * 48 + 12 + j]}


def report(d):
    """(torso key bone id or None, bone index or None, skinned bones it drives, skinned bones it does not)."""
    bl, kb = bones(d), key_bones(d)
    key = next((k for k in (SPINE_LOW, 6) if k in kb), None)
    skin = skinned_bones(d)
    if key is None:
        return None, None, set(), skin
    drive = subtree(bl, kb[key])
    return key, kb[key], skin & drive, skin - drive


def _is_still(d, bone):
    """No keys on any track (constant identity)."""
    _, o = _pair(d, 0x2C)
    for k in range(3):
        _, _, _, _, nv, ov = struct.unpack_from('<hhIIII', d, o + bone * BONE_SIZE + 16 + k * 20)
        if any(_pair(d, ov + s * 8)[0] for s in range(nv)):
            return False
    return True


def split_at(data, bone, blend=None):
    """Make `bone` the torso key bone (4), under bone 0. Returns (bytes, report lines). Same file size."""
    d = bytearray(data)
    bl, kb = bones(d), key_bones(d)
    if not 0 < bone < len(bl):
        raise ValueError(f'bone must be 1..{len(bl) - 1}: bone 0 always plays the base animation')
    if kb.get(SPINE_LOW, bone) != bone:
        raise ValueError(f'the model already has key bone {SPINE_LOW} on bone {kb[SPINE_LOW]}')
    old, _, parent = bl[bone]
    if old not in (-1, SPINE_LOW, ROOT):
        raise ValueError(f'bone {bone} is key bone {old}, which would be lost')
    nk, ok = _pair(d, 0x34)
    if nk <= SPINE_LOW or (old == ROOT and nk <= ROOT):
        raise ValueError('key bone table is too short')
    _, ob = _pair(d, 0x2C)
    lines = []
    if parent < 0:
        if not _is_still(d, 0) or bl[0][2] >= 0 or bl[0][1] & 0x7F:
            raise ValueError('bone 0 moves or is a billboard: it cannot carry the body')
        struct.pack_into('<h', d, ob + bone * BONE_SIZE + 8, 0)
        lines.append(f'bone {bone}: parent none -> 0')
    if old == ROOT:
        if bl[0][0] != -1:
            raise ValueError(f'bone 0 is already key bone {bl[0][0]}')
        struct.pack_into('<i', d, ob, ROOT)
        struct.pack_into('<h', d, ok + ROOT * 2, 0)
        lines.append(f'key bone {ROOT} (Root): bone {bone} -> 0')
    struct.pack_into('<i', d, ob + bone * BONE_SIZE, SPINE_LOW)
    struct.pack_into('<h', d, ok + SPINE_LOW * 2, bone)
    lines.append(f'key bone {SPINE_LOW} (SpineLow): bone {bone}')
    if blend is not None:
        ns, os_ = _pair(d, 0x1C)
        for i in range(ns):
            o = os_ + i * SEQ_SIZE
            anim = struct.unpack_from('<H', d, o)[0]
            was = struct.unpack_from('<I', d, o + 28)[0]
            if anim in COMBAT_ANIMS and was != blend:
                struct.pack_into('<I', d, o + 28, blend)
                lines.append(f'sequence {i} (anim {anim}): blend {was} -> {blend} ms')
    return bytes(d), lines
