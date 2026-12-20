"""ACI-537: read and set M2 (v264) animation variation weights (M2Sequence.frequency).

The 3.3.5 client picks one variation of an animation id by these weights each time the
animation (re)starts. A creature model can carry a variation that does not look like its
name: RAVEN.M2 Fly (135) var 1 is a 4 s glide with the wings held still, picked half the
time, so Gilnean Crows took off without flapping at random. Weights are edited in place
(same file size); nothing else in the file moves.

M2Sequence (64 bytes, array at header 0x1C): id u16 @0, variation u16 @2, duration u32 @4,
moveSpeed f32 @8, flags u32 @0xC, frequency i16 @0x10 (0..0x7FFF), ... variationNext i16
@0x3C, aliasNext u16 @0x3E.
"""
import struct

SEQ_STRIDE = 64
FREQ_OFF = 0x10
MAX_FREQ = 0x7FFF


def sequences(data: bytes):
    """[(index, anim_id, variation, duration_ms, flags, frequency, variation_next, alias_next)]"""
    if data[:4] != b"MD20":
        raise ValueError("not an MD20 M2")
    n, off = struct.unpack_from("<II", data, 0x1C)
    out = []
    for i in range(n):
        b = off + i * SEQ_STRIDE
        aid, var, dur = struct.unpack_from("<HHI", data, b)
        flags = struct.unpack_from("<I", data, b + 0x0C)[0]
        freq = struct.unpack_from("<h", data, b + FREQ_OFF)[0]
        vnext, alias = struct.unpack_from("<hH", data, b + 0x3C)
        out.append((i, aid, var, dur, flags, freq, vnext, alias))
    return out


def set_weights(data: bytes, anim_id: int, weights: dict) -> bytes:
    """Return DATA with anim_id's variation weights set: {variation: frequency}.

    Every variation of anim_id must be named, and the weights must sum to MAX_FREQ (0x7FFF), so
    the client's weighted pick can never fall through to an unnamed variation."""
    seqs = [s for s in sequences(data) if s[1] == anim_id]
    if not seqs:
        raise ValueError("animation %d not in model" % anim_id)
    have = {s[2] for s in seqs}
    if set(weights) != have:
        raise ValueError("animation %d has variations %s; give a weight for each" % (anim_id, sorted(have)))
    if sum(weights.values()) != MAX_FREQ:
        raise ValueError("weights must sum to %d (got %d)" % (MAX_FREQ, sum(weights.values())))
    buf = bytearray(data)
    n, off = struct.unpack_from("<II", data, 0x1C)
    for s in seqs:
        struct.pack_into("<h", buf, off + s[0] * SEQ_STRIDE + FREQ_OFF, int(weights[s[2]]))
    return bytes(buf)
