"""ACI-548: keyframed wheel spin for an M2 whose wheel key bones never turn in the 3.3.5a client.

How the client turns wheels (wowdecomp `CGUnit_C::InitWheels` / `RotateWheels`, 0x00715FD0 / 0x0071BD20):
every bone whose key-bone id is 27..34 (Wheel1..Wheel8) gets a PROCEDURAL rotation about +Y each frame,
angle += distance / pivot.z, where distance = m_currentSpeed * dt only while the UNIT'S OWN movement flags
say forward (0xD) or back (0x2). The rotation multiplies onto the keyframed one (`local = R_anim * proc`,
CM2Model bone update), and it is frozen on a Flying (0x2000) spline.

So a wheeled model that rides as a vehicle PASSENGER never turns its wheels: its own movement is empty
(the harness carries it). The Gilneas stagecoach carriage 38756 (vehicle 959) sits in seat 2 of the harness
43353, which does the moving; Blizzard's model keys no spin in any sequence (the Cata client turns it).
add_spin() puts the spin into the sequences instead: rotation keys about +Y on the wheel key bones (their
pivots are the hubs), so any sequence the carriage plays - mirrored from the vehicle through VehicleSeat
flags_b 0x10000 - turns the wheels. The procedural angle stays 0 on a passenger, so nothing doubles up.

Sign: the client's forward roll is Rotation(+angle, +Y) (C44Matrix::Rotation); FromQuaternion maps
q = (0, sin(a/2), 0, cos(a/2)) to exactly that matrix, so positive turns = forward. Whole turns per loop keep
the loop seamless whatever the spoke count. Compressed quaternion = uint16 (v + 1) * 32767.5
(M2AnimateTrack: value * 0.000030518044 - 1).
"""
import math
import struct
from typing import Dict, List, Tuple

from lib.m2_tracks import H_SEQ, SEQ_STRIDE, _append, check

BONE_STRIDE = 88
H_BONES = 0x2C
ROT_TRACK = 0x24
WHEEL_KEYS = range(27, 35)
STEP_DEG = 30.0          # key spacing; nlerp between keys stays exact well under 90 deg


def _seqs(d: bytes) -> List[Tuple[int, int, int, int]]:
    """(anim id, variation, length ms, flags) per sequence."""
    ns, so = struct.unpack_from('<II', d, H_SEQ)
    out = []
    for i in range(ns):
        aid, sub, length = struct.unpack_from('<HHI', d, so + SEQ_STRIDE * i)
        flags = struct.unpack_from('<I', d, so + SEQ_STRIDE * i + 12)[0]
        out.append((aid, sub, length, flags))
    return out


def wheel_bones(d: bytes) -> List[Dict]:
    """Every bone with a Wheel key-bone id (27..34): index, key id, pivot, rotation keys per sequence."""
    nb, bo = struct.unpack_from('<II', d, H_BONES)
    out = []
    for b in range(nb):
        o = bo + BONE_STRIDE * b
        key = struct.unpack_from('<i', d, o)[0]
        if key not in WHEEL_KEYS:
            continue
        tn, to = struct.unpack_from('<II', d, o + ROT_TRACK + 4)
        keys = [struct.unpack_from('<I', d, to + 8 * s)[0] for s in range(tn)]
        out.append({'bone': b, 'key': key, 'flags': struct.unpack_from('<I', d, o + 4)[0],
                    'pivot': struct.unpack_from('<3f', d, o + 0x4C), 'rot_keys': keys})
    return out


def _cq(v: float) -> int:
    return max(0, min(65535, int(round((v + 1.0) * 32767.5))))


def _spin_keys(length: int, turns: float) -> Tuple[bytes, bytes, int]:
    total = 360.0 * turns
    n = max(2, int(math.ceil(abs(total) / STEP_DEG)))
    ts, qs = bytearray(), bytearray()
    for k in range(n + 1):
        t = round(length * k / n)
        half = math.radians(total * k / n) / 2.0
        ts += struct.pack('<I', t)
        qs += struct.pack('<4H', _cq(0.0), _cq(math.sin(half)), _cq(0.0), _cq(math.cos(half)))
    return bytes(ts), bytes(qs), n + 1


def add_spin(data: bytes, turns_by_anim: Dict[int, float], force: bool = False) -> Tuple[bytes, List[str]]:
    """Key a +Y spin of `turns` whole wheel turns per loop into every sequence whose anim id is listed,
    on every wheel key bone. Returns (new bytes, report lines). Refuses a wheel bone that already has
    rotation keys unless force (then they are replaced)."""
    d = bytearray(data)
    if d[:4] != b'MD20':
        raise ValueError('not an MD20 model')
    if struct.unpack_from('<I', d, 4)[0] != 264:
        raise ValueError('WotLK v264 only (convert first)')
    bad = check(bytes(d))
    if bad:
        raise ValueError('track layout check failed: ' + '; '.join(bad[:3]))
    seqs = _seqs(bytes(d))
    wheels = wheel_bones(bytes(d))
    if not wheels:
        raise ValueError('no wheel key bones (key-bone id 27..34) in this model')
    for aid in turns_by_anim:
        if not any(s[0] == aid for s in seqs):
            raise ValueError(f'anim {aid} has no sequence in this model')
    rep = []
    nb, bo = struct.unpack_from('<II', d, H_BONES)
    for w in wheels:
        if any(w['rot_keys']) and not force:
            raise ValueError(f"bone {w['bone']} (Wheel{w['key'] - 26}) already has rotation keys; --force replaces them")
        if abs(w['pivot'][2]) < 0.001:
            raise ValueError(f"bone {w['bone']} pivot z is 0: the client reads pivot.z as the wheel radius")
        o = bo + BONE_STRIDE * w['bone']
        outer_t, outer_v = bytearray(), bytearray()
        for i, (aid, sub, length, flags) in enumerate(seqs):
            turns = turns_by_anim.get(aid)
            if turns is None or not (flags & 0x20) or not length:
                outer_t += struct.pack('<II', 0, 0)
                outer_v += struct.pack('<II', 0, 0)
                continue
            ts, qs, n = _spin_keys(length, turns)
            outer_t += struct.pack('<II', n, _append(d, ts))
            outer_v += struct.pack('<II', n, _append(d, qs))
            radius = w['pivot'][2]
            rep.append(f"bone {w['bone']} Wheel{w['key'] - 26} r={radius:.2f}: seq {i} anim {aid}.{sub} "
                       f"{length} ms, {turns:+g} turns = {2 * math.pi * radius * turns / (length / 1000):+.1f} yd/s rolled")
        ns = len(seqs)
        struct.pack_into('<HhII', d, o + ROT_TRACK, 1, -1, ns, _append(d, bytes(outer_t)))
        struct.pack_into('<II', d, o + ROT_TRACK + 12, ns, _append(d, bytes(outer_v)))
        struct.pack_into('<I', d, o + 4, struct.unpack_from('<I', d, o + 4)[0] | 0x200)   # transformed, as stock
    bad = check(bytes(d))
    if bad:
        raise ValueError('result fails the track layout check: ' + '; '.join(bad[:3]))
    return bytes(d), rep
