"""
Model edit ops — declarative, replayable edits to WoW 3.3.5a M2 and WMO files (F-203).

Binary client assets are gitignored in every zpak, so a hand-edited .m2 is
uncommittable: it lives as an untracked binary on one machine and a fresh
checkout silently rebuilds the patch without it.  The fix is to commit the
*recipe* instead of the derived binary — `model_transforms.json` names the
donor asset in source-assets and the ops to replay onto parsed-assets at
build time.

Ops are keyed by name so the set can grow without touching call sites:

    {"op": "m2.camera.fov", "index": 0, "value": 0.75}

`apply_ops` returns a list of human-readable descriptions of what changed.
Every op must be idempotent in effect — the preprocessor re-copies the base
from source-assets before replaying, so ops are always applied to pristine
bytes, never on top of themselves.
"""

import struct
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

from lib.m2_vertex_shifter import read_m2_header

# WotLK.  The camera struct differs in Cata (v272+): FOV moved from a scalar
# field to an animated M2Track appended after `roll`, and the struct grew from
# 100 to 116 bytes.  Refuse anything we have not laid out.
M2_VERSION_WOTLK = 264

# Offsets from the MD20 base, WotLK header layout.
OFS_VERSION = 4
OFS_N_CAMERAS = 272
OFS_OFS_CAMERAS = 276
OFS_N_MATERIALS = 0x70  # uint32 count, uint32 offset; 4 bytes each: uint16 flags, uint16 blend

CAMERA_STRIDE = 100
CAMERA_FOV_OFFSET = 4  # after uint32 type

# Offsets within the v264 camera struct.  Each M2Track is 20 bytes:
#   uint32 type; float fov; float far_clip; float near_clip;   -> 16
#   M2Track positions;                                         -> 36
#   C3Vector position_base;                                    -> 48
#   M2Track target_position;                                   -> 68
#   C3Vector target_base;                                      -> 80
#   M2Track roll;                                              -> 100
CAMERA_POSITION_TRACK_OFFSET = 16
CAMERA_POSITION_BASE_OFFSET = 36
CAMERA_TARGET_TRACK_OFFSET = 48
CAMERA_TARGET_BASE_OFFSET = 68

# Aim shifts are small: a glue-scene camera sits ~8 units from its subject, so
# a whole frame height is ~3 units.  Anything past this is a units mistake.
PAN_ABS_MAX = 5.0

# Sanity bound: glue-scene cameras sit around 0.7-1.2 rad.  A value outside
# this is almost certainly a units mistake (degrees for radians) rather than
# an intentional edit.
FOV_MIN = 0.05
FOV_MAX = 3.0


class M2OpError(Exception):
    """An op could not be applied to this file."""


def _require_wotlk(data: bytes, base: int) -> None:
    version = struct.unpack_from('<I', data, base + OFS_VERSION)[0]
    if version != M2_VERSION_WOTLK:
        raise M2OpError(
            f"M2 version {version} — ops are laid out for WotLK v{M2_VERSION_WOTLK} only "
            f"(the camera struct moved in Cata v272+)"
        )


def find_cameras(data: bytes) -> tuple:
    """Locate the camera block.

    Returns (n_cameras, ofs_cameras_abs).
    """
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)

    n = struct.unpack_from('<I', data, base + OFS_N_CAMERAS)[0]
    ofs = struct.unpack_from('<I', data, base + OFS_OFS_CAMERAS)[0]
    ofs_abs = base + ofs

    if n and ofs_abs + n * CAMERA_STRIDE > len(data):
        raise M2OpError(
            f"camera block ({n} x {CAMERA_STRIDE}B at {ofs_abs}) runs past EOF {len(data)}"
        )
    return n, ofs_abs


def _op_camera_fov(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the field-of-view of one camera, in radians.

    A retroported glue scene whose FOV is wider than the set was built for
    renders void wedges at the frame edges — see F-151 / UI_Goblin.
    """
    if 'value' not in cfg:
        raise M2OpError("m2.camera.fov requires 'value' (radians)")
    value = float(cfg['value'])
    if not (FOV_MIN <= value <= FOV_MAX):
        raise M2OpError(f"fov {value} out of range [{FOV_MIN}, {FOV_MAX}] — radians expected")

    index = int(cfg.get('index', 0))
    n, ofs_abs = find_cameras(data)
    if index >= n:
        raise M2OpError(f"camera index {index} but model has {n} camera(s)")

    at = ofs_abs + index * CAMERA_STRIDE + CAMERA_FOV_OFFSET
    before = struct.unpack_from('<f', data, at)[0]
    struct.pack_into('<f', data, at, value)
    return f"camera[{index}].fov {before:.5f} -> {value:.5f}"



def _track_is_zero(data: bytes, base: int, track_at: int) -> bool:
    """True if a camera position/target track carries no non-zero key.

    The track animates the camera *relative to* its base vector, so the base
    is only the effective position/aim when every key is zero.  Glue scenes
    ship 2-key all-zero tracks (a 33s loop that never moves), which is why
    editing the base works at all — but check, never assume.

    A sequence without flag 0x20 keeps its keys in its external .anim file: the
    offsets are relative to that file, so reading them here gives unrelated bytes
    (tigernohair was refused as "animated" for this, I-490).  Those sequences are
    skipped; global-sequence tracks always have their keys in the M2.
    """
    interp, gs = struct.unpack_from('<Hh', data, track_at)
    n_seq, o_seq = struct.unpack_from('<II', data, base + 0x1C)
    _nts, _ots, nvs, ovs = struct.unpack_from('<IIII', data, track_at + 4)
    stride = 36 if interp > 1 else 12  # M2SplineKey<C3Vector> vs plain C3Vector
    for k in range(nvs):
        if gs < 0 and k < n_seq and not struct.unpack_from('<I', data, base + o_seq + 64 * k + 12)[0] & 0x20:
            continue
        n2, o2 = struct.unpack_from('<II', data, base + ovs + 8 * k)
        for j in range(n2):
            v = struct.unpack_from('<3f', data, base + o2 + stride * j)
            if any(abs(c) > 1e-6 for c in v):
                return False
    return True


def _op_camera_pan(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Tilt a camera by offsetting its aim point, leaving the camera put.

    `dz` is in world units on the target.  **Negative dz aims lower, which
    moves the scene UP in frame and opens margin below the subject** — that is
    a "pan down".  `dx`/`dy` swing it horizontally.  The camera position is
    untouched, so distance and perspective do not change; only the framing
    does.

    To convert a share-of-frame into units: the frame is
    `2 * dist * tan(fov/2)` wide at the subject and that over the aspect ratio
    tall, so 10% of the frame height at 16:9 is
    `0.10 * (2 * dist * tan(fov/2)) / (16/9)`.
    """
    dx = float(cfg.get('dx', 0.0))
    dy = float(cfg.get('dy', 0.0))
    dz = float(cfg.get('dz', 0.0))
    if not any((dx, dy, dz)):
        raise M2OpError("m2.camera.pan requires a non-zero dx, dy or dz")
    for name, v in (('dx', dx), ('dy', dy), ('dz', dz)):
        if abs(v) > PAN_ABS_MAX:
            raise M2OpError(
                f"pan {name}={v} exceeds +/-{PAN_ABS_MAX} world units — units mistake?"
            )

    index = int(cfg.get('index', 0))
    n, ofs_abs = find_cameras(data)
    if index >= n:
        raise M2OpError(f"camera index {index} but model has {n} camera(s)")
    cam = ofs_abs + index * CAMERA_STRIDE
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']

    # The base vector is only the effective aim if the track adds nothing.
    for label, track_off in (('position', CAMERA_POSITION_TRACK_OFFSET),
                             ('target', CAMERA_TARGET_TRACK_OFFSET)):
        if not _track_is_zero(data, base, cam + track_off):
            raise M2OpError(
                f"camera[{index}] {label} track carries non-zero keys — the base "
                f"vector is not the effective value, so panning it would not move "
                f"the camera as intended"
            )

    at = cam + CAMERA_TARGET_BASE_OFFSET
    before = struct.unpack_from('<3f', data, at)
    after = (before[0] + dx, before[1] + dy, before[2] + dz)
    struct.pack_into('<3f', data, at, *after)

    pos = struct.unpack_from('<3f', data, cam + CAMERA_POSITION_BASE_OFFSET)
    import math as _math
    d_before = _math.dist(pos, before)
    d_after = _math.dist(pos, after)
    return (f"camera[{index}].target "
            f"({before[0]:.4f}, {before[1]:.4f}, {before[2]:.4f}) -> "
            f"({after[0]:.4f}, {after[1]:.4f}, {after[2]:.4f})  "
            f"dist {d_before:.3f} -> {d_after:.3f}")


def _op_camera_set(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Place a camera: position base, target base and (optionally) fov, all absolute (I-490).

    Written by `zep model portrait-fix`, which aims a model's portrait camera at its head in the Stand pose.
    Like m2.camera.pan, refused when the position/target tracks carry non-zero keys (the bases would not be
    the effective values). `index` = camera array slot (the portrait camera is the one the camera lookup names).
    """
    try:
        pos = tuple(float(v) for v in cfg['pos'])
        tgt = tuple(float(v) for v in cfg['target'])
    except (KeyError, TypeError, ValueError):
        raise M2OpError("m2.camera.set requires 'pos' and 'target' ([x, y, z] each)")
    if len(pos) != 3 or len(tgt) != 3:
        raise M2OpError("m2.camera.set: 'pos' and 'target' take three numbers")
    import math as _math
    if _math.dist(pos, tgt) < 1e-4:
        raise M2OpError("m2.camera.set: pos and target coincide")
    index = int(cfg.get('index', 0))
    n, ofs_abs = find_cameras(data)
    if index >= n:
        raise M2OpError(f"camera index {index} but model has {n} camera(s)")
    cam = ofs_abs + index * CAMERA_STRIDE
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    for label, track_off in (('position', CAMERA_POSITION_TRACK_OFFSET),
                             ('target', CAMERA_TARGET_TRACK_OFFSET)):
        if not _track_is_zero(data, base, cam + track_off):
            raise M2OpError(f"camera[{index}] {label} track carries non-zero keys")
    msg = []
    if 'fov' in cfg:
        msg.append(_op_camera_fov(data, {'index': index, 'value': cfg['fov']}))
    b_pos = struct.unpack_from('<3f', data, cam + CAMERA_POSITION_BASE_OFFSET)
    b_tgt = struct.unpack_from('<3f', data, cam + CAMERA_TARGET_BASE_OFFSET)
    struct.pack_into('<3f', data, cam + CAMERA_POSITION_BASE_OFFSET, *pos)
    struct.pack_into('<3f', data, cam + CAMERA_TARGET_BASE_OFFSET, *tgt)
    f = lambda v: '(' + ', '.join(f'{c:.3f}' for c in v) + ')'
    msg.append(f"camera[{index}] pos {f(b_pos)} -> {f(pos)}, target {f(b_tgt)} -> {f(tgt)}")
    return '; '.join(msg)


# ---------------------------------------------------------------------------
# WMO ops
#
# A WMO is a flat chunk stream: 4-byte reversed magic, uint32 size, payload.
# Interior fog lives in MFOG on the *root* file; each 48-byte entry is
#
#   uint32 flags        (bit 0 = infinite radius — the group-wide fog)
#   C3Vector pos        (12B)
#   float smaller_radius, larger_radius
#   SMOFogDef fog[2]    land at +24, underwater at +36
#                       each: float end, float start_scalar, CImVector color
#
# `end` is in yards and `start_scalar` is a fraction of it, so the fog ramps
# from end*start_scalar to end.  Group headers select entries via MOGP.fogIds,
# but an entry flagged infinite-radius applies to the whole model.
# ---------------------------------------------------------------------------

WMO_VERSION = 17
MFOG_STRIDE = 48
MOGP_HEADER_SIZE = 68
MFOG_FOG_OFFSET = {'land': 24, 'water': 36}

# A cave you are meant to see across runs 200-670 yd in stock 3.3.5; the
# WotLK authoring default is 444.44 (16000/36).  Anything outside this band is
# almost certainly a units mistake rather than an intentional edit.
FOG_END_MIN = 1.0
FOG_END_MAX = 10000.0


def _wmo_chunks(data: bytes):
    """Yield (magic, payload_offset, size) for each top-level WMO chunk."""
    off = 0
    while off + 8 <= len(data):
        magic = bytes(data[off:off + 4])[::-1]
        size = struct.unpack_from('<I', data, off + 4)[0]
        yield magic, off + 8, size
        off += 8 + size


def find_mfog(data: bytes) -> tuple:
    """Locate the fog block of a root WMO.

    Returns (n_entries, ofs_abs).
    """
    version = None
    mfog = None
    for magic, ofs, size in _wmo_chunks(data):
        if magic == b'MVER':
            version = struct.unpack_from('<I', data, ofs)[0]
        elif magic == b'MFOG':
            mfog = (ofs, size)

    if version is None:
        raise M2OpError("no MVER chunk — not a WMO")
    if version != WMO_VERSION:
        raise M2OpError(f"WMO version {version} — ops are laid out for v{WMO_VERSION}")
    if mfog is None:
        raise M2OpError("no MFOG chunk — fog ops need the root WMO, not a group file")

    ofs, size = mfog
    return size // MFOG_STRIDE, ofs


def _mfog_field(data: bytearray, cfg: Dict[str, Any], field_offset: int) -> int:
    """Resolve one float inside an MFOG entry to an absolute byte offset."""
    index = int(cfg.get('index', 0))
    which = cfg.get('fog', 'land')
    if which not in MFOG_FOG_OFFSET:
        raise M2OpError(f"fog {which!r} — expected one of {sorted(MFOG_FOG_OFFSET)}")

    n, ofs_abs = find_mfog(data)
    if index >= n:
        raise M2OpError(f"fog index {index} but model has {n} MFOG entr{'y' if n == 1 else 'ies'}")

    return ofs_abs + index * MFOG_STRIDE + MFOG_FOG_OFFSET[which] + field_offset


def _op_wmo_fog_end(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the distance, in yards, at which interior fog is fully opaque.

    Cataclysm-authored interiors carry fog ends the 3.3.5 renderer draws as a
    wall well short of the far side of the room — see I-353 / Gallywix Labor
    Mine, a 275 yd cave shipped with a 27.78 yd fog end.

    Pick the index off `MOGP.fogIds[0]`, not off the infinite-radius flag: the
    3.3.5 client takes fogIds literally and applies that entry across the whole
    group even when its own radius is a couple of yards.  The entry actually in
    use is the one whose fog colour you see on screen.
    """
    if 'value' not in cfg:
        raise M2OpError("wmo.fog.end requires 'value' (yards)")
    value = float(cfg['value'])
    if not (FOG_END_MIN <= value <= FOG_END_MAX):
        raise M2OpError(f"fog end {value} out of range [{FOG_END_MIN}, {FOG_END_MAX}] — yards expected")

    at = _mfog_field(data, cfg, 0)
    before = struct.unpack_from('<f', data, at)[0]
    struct.pack_into('<f', data, at, value)
    return f"fog[{cfg.get('index', 0)}].{cfg.get('fog', 'land')}.end {before:.2f} -> {value:.2f} yd"


def _op_wmo_fog_start_scalar(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set where the fog ramp begins, as a fraction of the fog end."""
    if 'value' not in cfg:
        raise M2OpError("wmo.fog.start_scalar requires 'value' (0-1 fraction of end)")
    value = float(cfg['value'])
    if not (0.0 <= value <= 1.0):
        raise M2OpError(f"start_scalar {value} out of range [0, 1]")

    at = _mfog_field(data, cfg, 4)
    before = struct.unpack_from('<f', data, at)[0]
    struct.pack_into('<f', data, at, value)
    return f"fog[{cfg.get('index', 0)}].{cfg.get('fog', 'land')}.start_scalar {before:.3f} -> {value:.3f}"


def _op_wmo_group_drop_chunk(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Remove one sub-chunk from a WMO group file's MOGP and fix the MOGP size.

    The 3.3.5 client never reads WMO chunk magics — Wow.exe carries no constant
    for MOGP, MOPY, MODR, MOBN or any other — it walks the optional sub-chunks
    after MOBA by position, in the order the group flags imply.  Cataclysm
    inserted MOBS straight after MOBA, so on a raw 4.x group the client reads
    MOBS as MODR, MODR as MOBN, MOBN as MOBR and so on.  The BSP it builds is
    garbage, so it cannot tell the camera is inside an interior group and the
    tower's inner walls vanish (I-370).  Stock 3.3.5 has no MOBS in 8288 groups;
    Open Azeroth's converted Cata WMOs are byte-identical to the 4.3.4 files
    with only MOBS removed.
    """
    name = cfg.get('chunk')
    if not name or len(name) != 4:
        raise M2OpError("wmo.group.drop_chunk requires 'chunk' (4-letter magic, e.g. MOBS)")
    want = name.encode('ascii')

    version = None
    mogp = None
    for magic, ofs, size in _wmo_chunks(data):
        if magic == b'MVER':
            version = struct.unpack_from('<I', data, ofs)[0]
        elif magic == b'MOGP':
            mogp = (ofs, size)
    if version != WMO_VERSION:
        raise M2OpError(f"WMO version {version} — ops are laid out for v{WMO_VERSION}")
    if mogp is None:
        raise M2OpError("no MOGP chunk — drop_chunk needs a WMO group file, not the root")

    mogp_ofs, mogp_size = mogp
    if mogp_ofs + mogp_size != len(data):
        raise M2OpError("MOGP does not end at EOF — truncated or padded group file")

    off = mogp_ofs + MOGP_HEADER_SIZE
    end = mogp_ofs + mogp_size
    while off + 8 <= end:
        magic = bytes(data[off:off + 4])[::-1]
        size = struct.unpack_from('<I', data, off + 4)[0]
        if magic == want:
            del data[off:off + 8 + size]
            struct.pack_into('<I', data, mogp_ofs - 4, mogp_size - 8 - size)
            return f"MOGP.{name} removed ({8 + size} bytes)"
        off += 8 + size

    raise M2OpError(f"no {name} sub-chunk in MOGP")


def _op_bounds_box(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the M2 bounding box (header +0xA0, two C3Vectors) from the model's own vertices.

    WHY: for a creature without attachment 18 (props used as creatures) the client puts the name plate at
    1.25 x the height of this box. Some HD props have a box several times their real size, and the plate then
    floats far above them (ACI-569, FishPlatter01: box 2.75 yd, dish 0.52 yd). The sphere radius stays.
    m2.bounds.box: 'top' (yards) caps the height, for a model with something small high above it (flies over a meat pile).
    """
    _require_wotlk(data, 0)
    n, ofs = struct.unpack_from('<II', data, 0x3C)
    if n == 0 or ofs + n * 48 > len(data):
        raise M2OpError(f"m2.bounds.box: vertex block out of range (n={n}, ofs={ofs}, size={len(data)})")
    pts = [struct.unpack_from('<3f', data, ofs + i * 48) for i in range(n)]
    old = struct.unpack_from('<6f', data, 0xA0)
    box = [min(c) for c in zip(*pts)] + [max(c) for c in zip(*pts)]
    if 'top' in cfg:
        box[5] = min(box[5], float(cfg['top']))
    struct.pack_into('<6f', data, 0xA0, *box)
    return f"m2.bounds.box: height {old[5] - old[2]:.3f} -> {box[5] - box[2]:.3f} (from {n} vertices)"


def _op_bounds_sphere_radius(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the M2 bounding-sphere radius (header +0xB8).

    WHY: the 3.3.5 client frustum-culls a doodad by this sphere. Cata-era models ship it
    UNDERSIZED - measured median stored/true ratio 0.74 across the Whitemane World/Azeroth
    set and 0.65 across our retroported Lost Isles doodads, against 1.36 for stock 3.3.5
    models (which are deliberately generous). An undersized sphere culls a model while its
    geometry still fills the screen, and it bites hardest CLOSE UP on LARGE models, because
    that is when the sphere centre most easily leaves the frustum while the mesh does not.

    `value` may be a number, or "auto" to recompute from the model's own vertices (the max
    distance from the origin), which is what the field is meant to hold. The bounding BOX
    (+0xA0..+0xB8) is already correct on these models and is left alone.

    Check the I-322 precedent before trusting a bounding-radius theory: a radius correlation
    there was confidently reported and WRONG (the real cause was anim[0].length = 0). That
    was an oversized radius and a model that would not go away - the opposite sign and the
    opposite symptom - but verify in-client on ONE model before sweeping the set.
    """
    _require_wotlk(data, 0)
    n_verts, ofs_verts = struct.unpack_from('<II', data, 0x3C)
    old = struct.unpack_from('<f', data, 0xB8)[0]

    value = cfg.get('value', 'auto')
    auto = isinstance(value, str) and value.lower() == 'auto'
    if auto:
        if n_verts == 0 or ofs_verts + n_verts * 48 > len(data):
            raise M2OpError("m2.bounds.sphere_radius auto: vertex block out of range "
                            f"(n={n_verts}, ofs={ofs_verts}, size={len(data)})")
        best = 0.0
        for i in range(n_verts):
            x, y, z = struct.unpack_from('<3f', data, ofs_verts + i * 48)
            best = max(best, (x * x + y * y + z * z) ** 0.5)
        new = best
    else:
        new = float(value)

    if new <= 0.0:
        raise M2OpError(f"m2.bounds.sphere_radius: refusing a non-positive radius ({new})")
    struct.pack_into('<f', data, 0xB8, new)
    src = f" (auto, from {n_verts} vertices)" if auto else ""
    return f"m2.bounds.sphere_radius: {old:.3f} -> {new:.3f}{src}"



# ---------------------------------------------------------------------------
# Bone / global-flag ops (I-364)
#
# An HD replacement mesh converted down from a modern build can arrive with two
# defects that a WotLK client only trips over when it plays a COMBAT animation,
# which is why they survive casual testing and then hang the client mid-attack
# (the failure mode recorded in I-191):
#
#   * a modern bit left in `globalFlags` that 3.3.5a does not know; the project's
#     own m2_head_rebase.py already masks these to & 0x1F.
#   * a lost `keyBoneId`, so the client cannot resolve a key bone it expects.
#
# Both are pure in-place field writes — no size change, so .skin offsets are safe.

OFS_GLOBAL_FLAGS = 0x10
OFS_N_BONES = 0x2C
OFS_OFS_BONES = 0x30
BONE_STRIDE = 88
BONE_KEYBONE_OFFSET = 0     # int32 keyBoneId
BONE_PARENT_OFFSET = 8      # int16 parent
BONE_PIVOT_OFFSET = 76      # 3 x float


def _op_global_flags_mask(data: bytearray, cfg: Dict[str, Any]) -> str:
    """AND `globalFlags` with a mask, dropping bits a WotLK client cannot read."""
    if 'mask' not in cfg:
        raise M2OpError("m2.global_flags.mask requires 'mask'")
    mask = int(cfg['mask'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)

    at = base + OFS_GLOBAL_FLAGS
    before = struct.unpack_from('<I', data, at)[0]
    after = before & mask
    struct.pack_into('<I', data, at, after)
    return f"globalFlags {before:#x} -> {after:#x} (mask {mask:#x})"


def _op_bone_keybone(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set one bone's `keyBoneId`.

    Guarded by `expect_parent_keybone` and `expect_pivot` where given: a bone
    index is only meaningful for the exact mesh the recipe was written against,
    so assert the shape before writing rather than silently tagging the wrong
    bone if an upstream pack changes.
    """
    if 'index' not in cfg or 'value' not in cfg:
        raise M2OpError("m2.bone.keybone requires 'index' and 'value'")
    index, value = int(cfg['index']), int(cfg['value'])

    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n = struct.unpack_from('<I', data, base + OFS_N_BONES)[0]
    ofs = base + struct.unpack_from('<I', data, base + OFS_OFS_BONES)[0]
    if index >= n:
        raise M2OpError(f"bone index {index} but model has {n} bone(s)")
    if ofs + n * BONE_STRIDE > len(data):
        raise M2OpError(f"bone block runs past EOF ({len(data)})")

    at = ofs + index * BONE_STRIDE

    expect_pivot = cfg.get('expect_pivot')
    if expect_pivot is not None:
        piv = struct.unpack_from('<3f', data, at + BONE_PIVOT_OFFSET)
        tol = float(cfg.get('pivot_tolerance', 0.05))
        if any(abs(a - float(b)) > tol for a, b in zip(piv, expect_pivot)):
            raise M2OpError(
                f"bone {index} pivot {tuple(round(v, 3) for v in piv)} does not match "
                f"expected {tuple(expect_pivot)} within {tol} — wrong bone, refusing"
            )

    expect_pk = cfg.get('expect_parent_keybone')
    if expect_pk is not None:
        parent = struct.unpack_from('<h', data, at + BONE_PARENT_OFFSET)[0]
        if parent < 0 or parent >= n:
            raise M2OpError(f"bone {index} has no parent, expected one with keyBoneId {expect_pk}")
        pk = struct.unpack_from('<i', data, ofs + parent * BONE_STRIDE + BONE_KEYBONE_OFFSET)[0]
        if pk != int(expect_pk):
            raise M2OpError(
                f"bone {index} parent {parent} has keyBoneId {pk}, expected {expect_pk} "
                f"— wrong bone, refusing"
            )

    before = struct.unpack_from('<i', data, at + BONE_KEYBONE_OFFSET)[0]
    struct.pack_into('<i', data, at + BONE_KEYBONE_OFFSET, value)
    return f"bone[{index}].keyBoneId {before} -> {value}"


OFS_N_KEYBONE_LOOKUP = 0x34
OFS_OFS_KEYBONE_LOOKUP = 0x38
BONE_CRC_OFFSET = 12        # uint32 boneNameCRC


def _op_bone_swap_labels(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Swap the identity labels (keyBoneId + boneNameCRC) of two bones, and the key-bone
    lookup entries that point at them. Geometry, weights and animation are untouched.

    For mirrored bone pairs a pack labelled left-for-right (I-470: the Project Reforged
    orc male's ankles). The client's own skinning uses bone indices, so the model itself
    looks right; anything that matches bones BY LABEL - the x64 client's ZepEquipModels
    collections (boots, gauntlets) - binds the left piece to the right bone.

    `a`, `b`: bone indices; `expect_pivot_a` / `expect_pivot_b` (required): their rest
    pivots, so a pack update that renumbers bones is refused rather than mislabelled.
    """
    for k in ('a', 'b', 'expect_pivot_a', 'expect_pivot_b'):
        if k not in cfg:
            raise M2OpError(f"m2.bone.swap_labels requires '{k}'")
    a, b = int(cfg['a']), int(cfg['b'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n = struct.unpack_from('<I', data, base + OFS_N_BONES)[0]
    ofs = base + struct.unpack_from('<I', data, base + OFS_OFS_BONES)[0]
    if a == b or a >= n or b >= n:
        raise M2OpError(f"bones {a}/{b} invalid for a model with {n} bone(s)")
    tol = float(cfg.get('pivot_tolerance', 0.02))
    for idx, want in ((a, cfg['expect_pivot_a']), (b, cfg['expect_pivot_b'])):
        piv = struct.unpack_from('<3f', data, ofs + idx * BONE_STRIDE + BONE_PIVOT_OFFSET)
        if any(abs(p - float(w)) > tol for p, w in zip(piv, want)):
            raise M2OpError(f"bone {idx} pivot {tuple(round(v, 3) for v in piv)} does not match "
                            f"expected {tuple(want)} within {tol} - wrong bone, refusing")
    at_a, at_b = ofs + a * BONE_STRIDE, ofs + b * BONE_STRIDE
    ka, kb = (struct.unpack_from('<i', data, x + BONE_KEYBONE_OFFSET)[0] for x in (at_a, at_b))
    ca, cb = (struct.unpack_from('<I', data, x + BONE_CRC_OFFSET)[0] for x in (at_a, at_b))
    struct.pack_into('<i', data, at_a + BONE_KEYBONE_OFFSET, kb)
    struct.pack_into('<i', data, at_b + BONE_KEYBONE_OFFSET, ka)
    struct.pack_into('<I', data, at_a + BONE_CRC_OFFSET, cb)
    struct.pack_into('<I', data, at_b + BONE_CRC_OFFSET, ca)
    # key-bone lookup: key -> bone index; the key that named a now names b and vice versa
    kn = struct.unpack_from('<I', data, base + OFS_N_KEYBONE_LOOKUP)[0]
    ko = base + struct.unpack_from('<I', data, base + OFS_OFS_KEYBONE_LOOKUP)[0]
    fixed = []
    for key, now in ((ka, b), (kb, a)):
        if 0 <= key < kn:
            struct.pack_into('<h', data, ko + 2 * key, now)
            fixed.append(f"lookup[{key}]={now}")
    return (f"bones {a}/{b}: keyBoneId {ka}/{kb} -> {kb}/{ka}, crc {ca:08x}/{cb:08x} swapped"
            + (f", {' '.join(fixed)}" if fixed else ""))



OFS_N_SEQUENCES = 0x1C
OFS_OFS_SEQUENCES = 0x20
SEQUENCE_STRIDE = 64
SEQ_ANIM_ID_OFFSET = 0      # uint16
SEQ_SUB_ID_OFFSET = 2       # uint16
SEQ_LENGTH_OFFSET = 4       # uint32, milliseconds
SEQ_FLAGS_OFFSET = 12       # uint32
SEQ_ALIAS_NEXT_OFFSET = 62  # uint16

SEQ_FLAG_PRIMARY = 0x20     # bone data is embedded in the .m2 (else it is in <model><animId>-<sub>.anim)
SEQ_FLAG_ALIAS = 0x40       # data lives in the sequence named by aliasNext


def _op_sequence_flags(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set one animation sequence's flags.

    An alias (0x40) with no primary (0x20) anywhere it resolves to leaves the
    client with no sequence that claims to own the data.  I-364: the HD shredder's
    two Attack1H sequences are flagged 0x40 pointing at sequence 54, which is
    flagged 0x0 and whose aliasNext is ITSELF — so resolution never terminates and
    the client hangs the moment an attack plays.  Both attacks in fact carry their
    own data (940 and 835 keyframes), so the repair is to stop lying about it.

    0x20 does NOT mean "owns data" in general: it means the keyframes are inside
    the .m2.  A sequence with neither 0x20 nor 0x40 keeps them in an external
    .anim, and its track offsets are offsets into THAT file — marking it 0x20 makes
    the client read them from the .m2 instead (NaN bones; NaN-positioned model
    sounds then crash FMOD with INT_DIVIDE_BY_ZERO at 0x0094BF6B — I-248).  So
    adding 0x20 to an external-anim sequence is refused.

    `expect_anim_id` guards the write: sequence indices only mean anything for the
    exact mesh the recipe was written against.
    """
    if 'index' not in cfg or 'value' not in cfg:
        raise M2OpError("m2.sequence.flags requires 'index' and 'value'")
    index, value = int(cfg['index']), int(cfg['value'])

    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n = struct.unpack_from('<I', data, base + OFS_N_SEQUENCES)[0]
    ofs = base + struct.unpack_from('<I', data, base + OFS_OFS_SEQUENCES)[0]
    if index >= n:
        raise M2OpError(f"sequence index {index} but model has {n} sequence(s)")
    if ofs + n * SEQUENCE_STRIDE > len(data):
        raise M2OpError(f"sequence block runs past EOF ({len(data)})")

    at = ofs + index * SEQUENCE_STRIDE
    anim_id = struct.unpack_from('<H', data, at + SEQ_ANIM_ID_OFFSET)[0]

    expect = cfg.get('expect_anim_id')
    if expect is not None and anim_id != int(expect):
        raise M2OpError(
            f"sequence {index} has animID {anim_id}, expected {expect} — wrong "
            f"sequence, refusing"
        )

    before = struct.unpack_from('<I', data, at + SEQ_FLAGS_OFFSET)[0]
    if (value & SEQ_FLAG_PRIMARY) and not (before & (SEQ_FLAG_PRIMARY | SEQ_FLAG_ALIAS)):
        raise M2OpError(
            f"sequence {index} (animID {anim_id}) keeps its keyframes in an external "
            f".anim (flags {before:#x}); setting 0x20 would make the client read them "
            f"from the .m2 — refusing"
        )
    struct.pack_into('<I', data, at + SEQ_FLAGS_OFFSET, value)
    return f"sequence[{index}] (animID {anim_id}).flags {before:#x} -> {value:#x}"


def _op_sequence_length(data: bytearray, cfg: Dict[str, Any]) -> str:
    """{"op": "m2.sequence.length", "index": 0, "value": 1000, "expect": 0, "expect_anim_id": 0}

    Set one animation sequence's length in milliseconds. ACI-322: the HD Silverleaf's only sequence has length 0
    (stock 3333), so the client never takes the gathered node off the screen. Keyframes are not touched: this is for
    a sequence with a wrong length, not for changing its speed. `expect` (the length now) and `expect_anim_id` are
    optional guards.
    """
    if 'index' not in cfg or 'value' not in cfg:
        raise M2OpError("m2.sequence.length requires 'index' and 'value'")
    index, value = int(cfg['index']), int(cfg['value'])
    if not 1 <= value <= 3600000:
        raise M2OpError(f"m2.sequence.length: {value} ms is outside 1-3600000")
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<2I', data, base + OFS_N_SEQUENCES)
    if not 0 <= index < n:
        raise M2OpError(f"sequence index {index} but model has {n} sequence(s)")
    at = base + ofs + index * SEQUENCE_STRIDE
    if base + ofs + n * SEQUENCE_STRIDE > len(data):
        raise M2OpError(f"sequence block runs past EOF ({len(data)})")
    anim_id = struct.unpack_from('<H', data, at + SEQ_ANIM_ID_OFFSET)[0]
    before = struct.unpack_from('<I', data, at + SEQ_LENGTH_OFFSET)[0]
    if cfg.get('expect_anim_id') is not None and anim_id != int(cfg['expect_anim_id']):
        raise M2OpError(f"sequence {index} has animID {anim_id}, expected {cfg['expect_anim_id']}, refusing")
    if cfg.get('expect') is not None and before != int(cfg['expect']):
        raise M2OpError(f"sequence {index} has length {before}, expected {cfg['expect']}, refusing")
    struct.pack_into('<I', data, at + SEQ_LENGTH_OFFSET, value)
    return f"sequence[{index}] (animID {anim_id}).length {before} -> {value} ms"


OFS_N_EVENTS = 0x100
EVENT_STRIDE = 36
EVENT_TRACK_OFFSET = 24     # M2TrackBase: int16 interpolation, int16 global sequence, M2Array of per-sequence times


def _op_event_times(data: bytearray, cfg: Dict[str, Any]) -> str:
    """{"op": "m2.event.times", "index": 17, "event": "$FD1", "sequence": 13, "expect_anim_id": 94,
        "expect": [33], "value": [866]}

    Set when a model event fires in one sequence (milliseconds); an empty `value` stops it firing there. ACI-750: the
    HD hawkstrider fires $FD1 (creaturesounddata.sound_fidget_id_1, the rear-up cry) 33 ms into MountSpecial, its beak
    opens at 800; stock fires it at 866. Retail models use $FD1-$FD5 for other sounds than 3.3.5 does, so a converted
    model can also carry one in an attack, where the client then plays the fidget cry. All fields are required, as
    event and sequence indices only mean anything for the exact file. Edits in place, so there can be no more times
    than before, and the sequence must keep its data in the .m2 (flag 0x20).
    """
    need = ('index', 'event', 'sequence', 'expect_anim_id', 'expect', 'value')
    if any(k not in cfg for k in need):
        raise M2OpError(f"m2.event.times requires {', '.join(need)}")
    index, seq = int(cfg['index']), int(cfg['sequence'])
    expect, value = [int(x) for x in cfg['expect']], [int(x) for x in cfg['value']]
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n_seq, o_seq = struct.unpack_from('<2I', data, base + OFS_N_SEQUENCES)
    n_ev, o_ev = struct.unpack_from('<2I', data, base + OFS_N_EVENTS)
    if not 0 <= index < n_ev or not 0 <= seq < n_seq:
        raise M2OpError(f"event {index} / sequence {seq}: model has {n_ev} event(s), {n_seq} sequence(s)")
    at = base + o_ev + index * EVENT_STRIDE
    name = bytes(data[at:at + 4]).decode('latin-1')
    if name != cfg['event']:
        raise M2OpError(f"event {index} is {name!r}, expected {cfg['event']!r}, refusing")
    sq = base + o_seq + seq * SEQUENCE_STRIDE
    anim_id = struct.unpack_from('<H', data, sq + SEQ_ANIM_ID_OFFSET)[0]
    length = struct.unpack_from('<I', data, sq + SEQ_LENGTH_OFFSET)[0]
    if anim_id != int(cfg['expect_anim_id']):
        raise M2OpError(f"sequence {seq} has animID {anim_id}, expected {cfg['expect_anim_id']}, refusing")
    if not struct.unpack_from('<I', data, sq + SEQ_FLAGS_OFFSET)[0] & SEQ_FLAG_PRIMARY:
        raise M2OpError(f"sequence {seq} (animID {anim_id}) keeps its data outside the .m2, refusing")
    n_out, o_out = struct.unpack_from('<2I', data, at + EVENT_TRACK_OFFSET + 4)
    if seq >= n_out:
        raise M2OpError(f"event {index} {name} has no entry for sequence {seq}")
    entry = base + o_out + 8 * seq
    n, o = struct.unpack_from('<2I', data, entry)
    if base + o + 4 * n > len(data):
        raise M2OpError(f"event {index} {name}: times run past EOF")
    before = list(struct.unpack_from(f'<{n}I', data, base + o))
    if before != expect:
        raise M2OpError(f"event {index} {name} in sequence {seq} fires at {before}, expected {expect}, refusing")
    if len(value) > n:
        raise M2OpError(f"m2.event.times: {len(value)} times do not fit in place of {n}")
    if value != sorted(value) or any(not 0 <= v <= length for v in value):
        raise M2OpError(f"m2.event.times: {value} must be ascending and within 0-{length} ms")
    if value:
        struct.pack_into(f'<{len(value)}I', data, base + o, *value)
        struct.pack_into('<I', data, entry, len(value))
    else:
        struct.pack_into('<2I', data, entry, 0, 0)
    return f"event[{index}] {name} in sequence[{seq}] (animID {anim_id}) {before} -> {value} ms"


# Collision block of the header: box (two C3Vectors), sphere radius, then count + offset of the triangle
# indices, vertices and normals.
OFS_COLLISION_BOX = 0xBC
OFS_COLLISION_RADIUS = 0xD4
OFS_N_COLLISION_INDICES = 0xD8
COLLISION_EMPTY = 10000000.0


def _op_collision_clear(data: bytearray, cfg: Dict[str, Any]) -> str:
    """{"op": "m2.collision.clear"}

    Give a model Blizzard's "no collision" header: box +10000000 to -10000000 (min above max on purpose), radius 0, no
    collision mesh. Converters that see no mesh leave a box of 32768 and a radius of 56755 instead (ACI-322). A model
    that does have a collision mesh is refused unless `expect_indices` gives its index count (three per triangle), as
    players would then walk through it. The drawing bounds (m2.bounds.*) are another part of the header.
    """
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n = struct.unpack_from('<I', data, base + OFS_N_COLLISION_INDICES)[0]
    if n != int(cfg.get('expect_indices', 0)):
        raise M2OpError(f"m2.collision.clear: model has {n} collision indices, "
                        f"expected {int(cfg.get('expect_indices', 0))}, refusing")
    radius = struct.unpack_from('<f', data, base + OFS_COLLISION_RADIUS)[0]
    struct.pack_into('<7f', data, base + OFS_COLLISION_BOX, *[COLLISION_EMPTY] * 3, *[-COLLISION_EMPTY] * 3, 0.0)
    if n:
        struct.pack_into('<6I', data, base + OFS_N_COLLISION_INDICES, *[0] * 6)
    return f"collision cleared (radius {radius:.3f} -> 0, {n} indices dropped)"


def _op_sequence_lookup(data: bytearray, cfg: Dict[str, Any]) -> str:
    """{"op": "m2.sequence.lookup", "anim_id": 42, "expect": 17, "value": 14}

    Point an animation id at another sequence. The client starts at the sequence the lookup names and picks a random
    variation by following variationNext from there (M2Model.cpp FindSequenceIndex, PickRandomSequenceVariation), so
    a lookup that names a later variation never plays the ones before it. ACI-636: netherdrake2 named its gliding
    Swim variation, so the drake flew with still wings. A lookup that names a later variation is not wrong by itself:
    measure both first. On the drake and proto-drake mounts variation 1 IS the flap (ACI-395). The table is a hash (slot = id % size, then quadratic steps).
    """
    if any(k not in cfg for k in ('anim_id', 'expect', 'value')):
        raise M2OpError("m2.sequence.lookup requires 'anim_id', 'expect' and 'value'")
    aid, expect, value = int(cfg['anim_id']), int(cfg['expect']), int(cfg['value'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs, size, lofs = struct.unpack_from('<4I', data, base + OFS_N_SEQUENCES)
    if not size:
        raise M2OpError("m2.sequence.lookup: model has no sequence lookup")
    if not 0 <= value < n:
        raise M2OpError(f"m2.sequence.lookup: sequence {value} but model has {n}")

    def anim(i: int) -> int:
        return struct.unpack_from('<H', data, base + ofs + i * SEQUENCE_STRIDE + SEQ_ANIM_ID_OFFSET)[0]

    if anim(value) != aid:
        raise M2OpError(f"m2.sequence.lookup: sequence {value} has animID {anim(value)}, expected {aid}")
    slot = aid % size
    for step in range(1, size + 2):
        at = base + lofs + 2 * slot
        cur = struct.unpack_from('<H', data, at)[0]
        if cur == 0xFFFF or cur >= n:
            break
        if anim(cur) == aid:
            if cur != expect:
                raise M2OpError(f"m2.sequence.lookup: animID {aid} is sequence {cur}, expected {expect}")
            struct.pack_into('<H', data, at, value)
            return f"sequence lookup animID {aid}: {cur} -> {value}"
        slot = (slot + step * step) % size
    raise M2OpError(f"m2.sequence.lookup: animID {aid} is not in the lookup")


OFS_N_TEXTURES = 0x50
TEXTURE_STRIDE = 16


def _op_texture_set(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set one texture record's type, filename and/or flags (1 = wrap U, 2 = wrap V; without them the edge pixels smear).

    F-216: patch-hd-everything's golemcannonstone combines its skin with a hardcoded texture
    whose filename was lost in conversion (type 0, empty name -> black); its sibling golemstone
    carries the same layer intact as Creature\\Golemstone\\orbreflect02.blp. A new name is
    APPENDED at the end of the file (nothing moves; .skin files index vertices, not file offsets).

    ACI-458: Project Reforged's orc male clamps its hair texture, retail wraps it: grafted hair whose UVs run past
    0..1 drew as one flat colour. `flags` 3 is retail's value.

    `expect_type` / `expect_name` / `expect_flags` guard the write: texture indices only mean anything for the exact
    file the recipe was written against.
    """
    if 'index' not in cfg or not {'type', 'name', 'flags'} & set(cfg):
        raise M2OpError("m2.texture.set requires 'index' and 'type', 'name' and/or 'flags'")
    index = int(cfg['index'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_TEXTURES)
    if index >= n:
        raise M2OpError(f"texture index {index} but model has {n} texture(s)")
    at = base + ofs + TEXTURE_STRIDE * index
    typ, flags, ln, no = struct.unpack_from('<4I', data, at)
    old_name = bytes(data[base + no:base + no + ln - 1]).decode('latin1') if ln else ''
    if 'expect_type' in cfg and typ != int(cfg['expect_type']):
        raise M2OpError(f"texture {index} is type {typ}, expected {cfg['expect_type']} — wrong file, refusing")
    if 'expect_name' in cfg and old_name != str(cfg['expect_name']):
        raise M2OpError(f"texture {index} is named {old_name!r}, expected {cfg['expect_name']!r} — refusing")
    if 'expect_flags' in cfg and flags != int(cfg['expect_flags']):
        raise M2OpError(f"texture {index} has flags {flags}, expected {cfg['expect_flags']} — refusing")
    new_type, new_flags = int(cfg.get('type', typ)), int(cfg.get('flags', flags))
    if 'name' in cfg:
        raw = str(cfg['name']).encode('latin1') + b'\0'
        while (len(data) - base) % 16:
            data.append(0)
        name_at = len(data) - base
        data += raw
        ln, no = len(raw), name_at
    struct.pack_into('<4I', data, at, new_type, new_flags, ln, no)
    new_name = cfg.get('name', old_name)
    note = f", flags {flags} -> {new_flags}" if new_flags != flags else ''
    return f"texture[{index}] type {typ} -> {new_type}, name {old_name!r} -> {new_name!r}{note}"


OFS_N_PARTICLES = 0x128
PARTICLE_STRIDE = 476            # WotLK M2ParticleOld
PARTICLE_BLEND_AT = 0x28


def _op_particle_blend(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set emitters' blending type (0 opaque, 1 alpha key, 2 alpha, 3 no-alpha add, 4 add).

    F-216: the HD packs' downports of retail models (revenant2_earth / _fire / _water, revenantair2 and
    ~250 more) wrote retail's alpha-blended emitters (2) as additive (4), so they glow and wash out; our
    WXL conversion keeps retail's blend (7 BlendAdd -> 3). `values` (one per emitter) or `value` with
    `indices` (default: every emitter); `expect` (a value or a per-emitter list) guards the write.
    """
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_PARTICLES)
    if 'values' in cfg:                               # one value per emitter (the whole table)
        vals = [int(v) for v in cfg['values']]
        if len(vals) != n:
            raise M2OpError(f"{len(vals)} blend values but model has {n} emitter(s) — wrong file, refusing")
        idx = list(range(n))
    elif 'value' in cfg:
        idx = [int(i) for i in cfg.get('indices', range(n))]
        vals = [int(cfg['value'])] * len(idx)
    else:
        raise M2OpError("m2.particle.blend requires 'value' or 'values'")
    exp = cfg.get('expect')
    exp = exp if isinstance(exp, list) else None if exp is None else [int(exp)] * len(idx)
    out = []
    for k, i in enumerate(idx):
        if i >= n:
            raise M2OpError(f"emitter {i} but model has {n} emitter(s)")
        at = base + ofs + PARTICLE_STRIDE * i + PARTICLE_BLEND_AT
        if exp is not None and data[at] != int(exp[k]):
            raise M2OpError(f"emitter {i} blend is {data[at]}, expected {exp[k]} — wrong file, refusing")
        if data[at] != vals[k]:
            out.append(f'{i}:{data[at]}->{vals[k]}')
        data[at] = vals[k]
    return 'particle blend ' + (', '.join(out) or 'unchanged')


PARTICLE_LIFE_TRACK_AT = 0x98   # M2Track<float> lifespan (seconds) in M2ParticleOld


def _op_particle_life(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set every lifespan key of one emitter: {"index": i, "value": seconds, "expect": old seconds}.

    ACI-480: the HD blood spurts' emitter #5 spawns ground splat models that lived 45 s. Each splat is
    a projected decal that queries the world's triangles under it every frame, so a lasting melee
    (Gilneas City battle) piled them up and cost ~20 ms of CPU a frame. `expect` guards the write.
    """
    if 'index' not in cfg or 'value' not in cfg:
        raise M2OpError("m2.particle.life requires 'index' and 'value'")
    i, value = int(cfg['index']), float(cfg['value'])
    if not 0.0 < value <= 120.0:
        raise M2OpError(f"m2.particle.life: value must be in (0, 120] seconds, got {value}")
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_PARTICLES)
    if i >= n:
        raise M2OpError(f"emitter {i} but model has {n} emitter(s)")
    at = base + ofs + PARTICLE_STRIDE * i + PARTICLE_LIFE_TRACK_AT
    nvs, ovs = struct.unpack_from('<II', data, at + 12)
    keys = []
    for k in range(nvs):
        n2, o2 = struct.unpack_from('<II', data, base + ovs + 8 * k)
        keys += [base + o2 + 4 * j for j in range(n2)]
    if not keys:
        raise M2OpError(f"emitter {i} lifespan track has no keys")
    old = [struct.unpack_from('<f', data, k)[0] for k in keys]
    if 'expect' in cfg and any(abs(v - float(cfg['expect'])) > 0.001 for v in old):
        raise M2OpError(f"emitter {i} lifespan is {old}, expected {cfg['expect']} — wrong file, refusing")
    for k in keys:
        struct.pack_into('<f', data, k, value)
    return f"emitter[{i}] lifespan {old} -> {value} s"


PARTICLE_COLOR_AT = 0x104       # FBlock<C3Vector> colour over life (0..255 per channel) in M2ParticleOld


def _op_particle_color(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set one emitter's colour over life, in place: {"index": i, "values": [[r, g, b] per key], "expect": [old]}.

    ACI-676: the HD Tier 2 priest shoulder's smoke is cyan for every item colour; the red look-alike's copy
    of the model needs orange smoke. One value per existing key (0..255); `expect` guards the write.
    """
    if 'index' not in cfg or 'values' not in cfg:
        raise M2OpError("m2.particle.color requires 'index' and 'values'")
    i, vals = int(cfg['index']), [[float(c) for c in v] for v in cfg['values']]
    if any(len(v) != 3 or not all(0.0 <= c <= 255.0 for c in v) for v in vals):
        raise M2OpError("m2.particle.color: every value must be 3 floats in [0, 255]")
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_PARTICLES)
    if i >= n:
        raise M2OpError(f"emitter {i} but model has {n} emitter(s)")
    nk, ok = struct.unpack_from('<II', data, base + ofs + PARTICLE_STRIDE * i + PARTICLE_COLOR_AT + 8)
    if nk != len(vals):
        raise M2OpError(f"emitter {i} has {nk} colour key(s), got {len(vals)} — wrong file, refusing")
    old = [[round(c, 1) for c in struct.unpack_from('<3f', data, base + ok + 12 * k)] for k in range(nk)]
    exp = cfg.get('expect')
    if exp is not None and (len(exp) != nk or any(abs(a - float(b)) > 0.5 for o, e in zip(old, exp) for a, b in zip(o, e))):
        raise M2OpError(f"emitter {i} colours are {old}, expected {exp} — wrong file, refusing")
    for k, v in enumerate(vals):
        struct.pack_into('<3f', data, base + ok + 12 * k, *v)
    return f"emitter[{i}] colour {old} -> {vals}"


PARTICLE_MODEL_AT = {'geometry': 0x18, 'recursion': 0x20}   # M2Array<char> in M2ParticleOld


def _op_particle_model(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Repoint one emitter's spawned model: {"index": i, "name": "...m2", "field": "geometry"|"recursion"}.

    ACI-495: the HD blood spurts colour by texture AND by the splat model their emitter #5 spawns
    (geometry_model_filename); a purple spurt cloned from the green one must spawn the purple splat.
    The name is APPENDED at the end of the file (nothing moves). The donor's length convention is
    kept: HD pack spurts count the characters without the NUL, stock models count it.
    `expect_name` guards the write.
    """
    if 'index' not in cfg or 'name' not in cfg:
        raise M2OpError("m2.particle.model requires 'index' and 'name'")
    field = cfg.get('field', 'geometry')
    if field not in PARTICLE_MODEL_AT:
        raise M2OpError(f"m2.particle.model field must be one of {sorted(PARTICLE_MODEL_AT)}")
    i = int(cfg['index'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_PARTICLES)
    if i >= n:
        raise M2OpError(f"emitter {i} but model has {n} emitter(s)")
    at = base + ofs + PARTICLE_STRIDE * i + PARTICLE_MODEL_AT[field]
    ln, no = struct.unpack_from('<II', data, at)
    raw_old = bytes(data[base + no:base + no + ln]) if ln else b''
    with_nul = raw_old.endswith(b'\0')
    old = raw_old.rstrip(b'\0').decode('latin1')
    if 'expect_name' in cfg and old != str(cfg['expect_name']):
        raise M2OpError(f"emitter {i} {field} model is {old!r}, expected {cfg['expect_name']!r} — refusing")
    name = str(cfg['name']).encode('latin1')
    while (len(data) - base) % 16:
        data.append(0)
    name_at = len(data) - base
    data += name + b'\0'
    struct.pack_into('<II', data, at, len(name) + (1 if with_nul else 0), name_at)
    return f"emitter[{i}] {field} model {old!r} -> {cfg['name']!r}"


OFS_N_REPLACEABLE_LOOKUP = 0x68
OFS_N_TEXTURE_LOOKUP = 0x80


def _relocate_array(data: bytearray, base: int, header_at: int, blob: bytes, count: int) -> None:
    """Write an array at the end of the file (16-aligned) and repoint its header (count, offset)."""
    while (len(data) - base) % 16:
        data.append(0)
    struct.pack_into('<II', data, base + header_at, count, len(data) - base)
    data += blob


def _op_texture_add(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Append one texture record: the texture table moves to the end of the file (append-only).

    I-396: the HD lasher samples one creature skin (type 11) on its single submesh; the
    per-region split adds types 12/13 so a display's texture_variation_2/3 colour the other
    parts. A replaceable type (> 0) is also entered in the replaceable-texture lookup (header
    0x68, indexed by type), which grows to cover it. `expect_count` guards the current count.
    """
    if 'type' not in cfg:
        raise M2OpError("m2.texture.add requires 'type'")
    typ, flags = int(cfg['type']), int(cfg.get('flags', 0))
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_TEXTURES)
    if 'expect_count' in cfg and n != int(cfg['expect_count']):
        raise M2OpError(f"model has {n} texture(s), expected {cfg['expect_count']} — refusing")
    ln = no = 0
    if cfg.get('name'):
        raw = str(cfg['name']).encode('latin1') + b'\0'
        while (len(data) - base) % 16:
            data.append(0)
        ln, no = len(raw), len(data) - base
        data += raw
    table = bytes(data[base + ofs:base + ofs + TEXTURE_STRIDE * n]) + struct.pack('<4I', typ, flags, ln, no)
    _relocate_array(data, base, OFS_N_TEXTURES, table, n + 1)
    note = ''
    if typ > 0:
        rn, ro = struct.unpack_from('<II', data, base + OFS_N_REPLACEABLE_LOOKUP)
        look = list(struct.unpack_from('<%dh' % rn, data, base + ro))
        if typ < rn and look[typ] != -1:
            raise M2OpError(f"replaceable type {typ} already maps to texture {look[typ]} — refusing")
        look += [-1] * (typ + 1 - rn)
        look[typ] = n
        _relocate_array(data, base, OFS_N_REPLACEABLE_LOOKUP, struct.pack('<%dh' % len(look), *look), len(look))
        note = f", replaceable lookup[{typ}] = {n}"
    return f"texture[{n}] added: type {typ}, flags {flags}, name {cfg.get('name', '')!r}{note}"


def _op_texlookup_set(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Replace the texture lookup table (batch textureComboIndex -> texture index), append-only.

    I-396: each split part's batches point their combo at their own (skin N, env layer) pair.
    `expect` guards the current table.
    """
    if 'values' not in cfg:
        raise M2OpError("m2.texlookup.set requires 'values'")
    values = [int(v) for v in cfg['values']]
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_TEXTURE_LOOKUP)
    before = list(struct.unpack_from('<%dH' % n, data, base + ofs))
    if 'expect' in cfg and before != [int(v) for v in cfg['expect']]:
        raise M2OpError(f"texture lookup is {before}, expected {cfg['expect']} — refusing")
    ntex = struct.unpack_from('<I', data, base + OFS_N_TEXTURES)[0]
    if any(v >= ntex for v in values):
        raise M2OpError(f"texture lookup {values} names a texture past the {ntex} in the model")
    _relocate_array(data, base, OFS_N_TEXTURE_LOOKUP, struct.pack('<%dH' % len(values), *values), len(values))
    return f"texture lookup {before} -> {values}"


OFS_N_BONE_LOOKUP = 0x78


def _op_bonelookup_set(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Replace the bone lookup table (a section's boneComboIndex + a vertex's palette index -> bone), in place.

    ACI-569: the HD meat pile's table is all zeroes, so its four animated flies follow bone 0 and hang still in the air.
    `expect` guards the current table; the count must stay the same.
    """
    if 'values' not in cfg or 'expect' not in cfg:
        raise M2OpError("m2.bonelookup.set requires 'values' and 'expect'")
    values = [int(v) for v in cfg['values']]
    base = read_m2_header(data)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_BONE_LOOKUP)
    before = list(struct.unpack_from('<%dH' % n, data, base + ofs))
    if before != [int(v) for v in cfg['expect']]:
        raise M2OpError(f"bone lookup is {before}, expected {cfg['expect']} - refusing")
    nbones = struct.unpack_from('<I', data, base + 0x2C)[0]
    if len(values) != n or any(not 0 <= v < nbones for v in values):
        raise M2OpError(f"m2.bonelookup.set needs {n} values below {nbones}")
    struct.pack_into('<%dH' % n, data, base + ofs, *values)
    return f"bone lookup {before} -> {values}"


OFS_N_VIEWS = 0x44


def _op_views_count(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the number of skin profiles (LODs) the model declares.

    F-216: several community-pack models (patch-hd-* drakemount2grand*) declare 2-4 skin profiles but
    ship only <name>00.skin; the client asks for the missing LOD file at distance. Declaring only the
    shipped ones is what the files can support. `expect` guards the current count.
    """
    if 'value' not in cfg:
        raise M2OpError("m2.views.count requires 'value'")
    value = int(cfg['value'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    before = struct.unpack_from('<I', data, base + OFS_N_VIEWS)[0]
    if 'expect' in cfg and before != int(cfg['expect']):
        raise M2OpError(f"model declares {before} skin profiles, expected {cfg['expect']} — refusing")
    if not 1 <= value <= before:
        raise M2OpError(f"skin profile count {value} must be 1..{before}")
    struct.pack_into('<I', data, base + OFS_N_VIEWS, value)
    return f"skin profiles {before} -> {value}"


OFS_N_ATTACHMENTS = 0xF0
OFS_N_ATTACHMENT_LOOKUP = 0xF8
ATTACHMENT_STRIDE = 40


def _op_attachment_add(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Append one attachment point {id, bone, pos: [x, y, z], expect_count}: append-only.

    The attachment table moves to the end of the file with the new record (animate track empty,
    as every HD character attachment ships) and the attachment lookup (indexed by attachment id)
    points `id` at it, growing if needed. Refuses an id the lookup already maps.
    ACF-229: Spaceslam's female fel orc is the HD orc female rig with its helm point (11, bone
    214) stripped, so a player's helmet had nowhere to attach; bone 214 is still in the rig.
    """
    for k in ('id', 'bone', 'pos'):
        if k not in cfg:
            raise M2OpError(f"m2.attachment.add requires '{k}'")
    aid, bone = int(cfg['id']), int(cfg['bone'])
    pos = [float(v) for v in cfg['pos']]
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_ATTACHMENTS)
    if 'expect_count' in cfg and n != int(cfg['expect_count']):
        raise M2OpError(f"model has {n} attachment(s), expected {cfg['expect_count']} — refusing")
    nbones = struct.unpack_from('<I', data, base + 0x2C)[0]
    if not 0 <= bone < nbones:
        raise M2OpError(f"bone {bone} out of range (model has {nbones})")
    ln, lo = struct.unpack_from('<II', data, base + OFS_N_ATTACHMENT_LOOKUP)
    look = list(struct.unpack_from('<%dh' % ln, data, base + lo)) if ln else []
    if aid < len(look) and look[aid] != -1:
        raise M2OpError(f"attachment id {aid} already maps to record {look[aid]} — refusing")
    rec = struct.pack('<IHH3fHhIIII', aid, bone, 0, *pos, 0, -1, 0, 0, 0, 0)
    table = bytes(data[base + ofs:base + ofs + ATTACHMENT_STRIDE * n]) + rec
    _relocate_array(data, base, OFS_N_ATTACHMENTS, table, n + 1)
    look += [-1] * (aid + 1 - len(look))
    look[aid] = n
    if aid < ln:
        struct.pack_into('<h', data, base + lo + 2 * aid, n)
    else:
        _relocate_array(data, base, OFS_N_ATTACHMENT_LOOKUP, struct.pack('<%dh' % len(look), *look), len(look))
    return f"attachment[{n}] added: id {aid}, bone {bone}, pos {tuple(pos)}"


# ops that only ever APPEND to the file (allowed to grow it), and m2.bone.swap_labels, which edits in place and moves
# nothing, so it may stand in one recipe with them (orc male, ACI-458)
APPEND_ONLY = {'m2.bounds.box', 'm2.vertices.set', 'm2.vertices.uv', 'm2.bonelookup.set', 'm2.texture.set', 'm2.particle.model', 'm2.particle.life', 'm2.particle.color', 'm2.texture.add', 'm2.texlookup.set', 'm2.views.count',
               'm2.attachment.add', 'm2.bone.swap_labels',
               'm2.camera.set'}      # in place, so it may follow an appending op (ACI-395: tigernohair's recipe had stopped running)

# WMO group header (I-372): SMOGroupHeader batch counts at MOGP data + 0x28 (trans), 0x2A (int), 0x2C (ext);
# file offset 0x3C/0x3E/0x40 after MVER (12 B) and the MOGP chunk header (8 B). Transition batches are drawn twice
# by InteriorRender (blend 9 then 7, alpha ref 0) and ignore the material's alpha key, so foliage put in the
# transition range by a converter draws as solid quads; moving it to `int` draws it once with its material.
def _op_wmo_group_batch_counts(data: bytearray, cfg: Dict[str, Any]) -> str:
    if bytes(data[12:16]) != b'PGOM':
        raise ValueError('wmo.group.batch_counts: not a WMO group file (no MOGP at 12)')
    cur = list(struct.unpack_from('<3H', data, 0x3C))
    exp, new = list(cfg['expect']), list(cfg['values'])
    if cur != exp:
        raise ValueError(f'wmo.group.batch_counts: counts {cur} != expected {exp}')
    if sum(new) != sum(cur):
        raise ValueError(f'wmo.group.batch_counts: total {sum(new)} != {sum(cur)} (batches must all stay in a range)')
    struct.pack_into('<3H', data, 0x3C, *new)
    return f'batch counts trans/int/ext {cur} -> {new}'


# ACI-372: the same defect in a group whose other transition batches must stay (they blend daylight into an interior).
# Moves only the last batches of the transition range to the interior range. The counts alone are not enough: a batch
# drawn once writes alpha = texture alpha x vertex alpha and is alpha-tested at 224, and MOCV alpha here is the
# portal daylight weight (0 = deep inside), so the batch vanishes wherever the client does not set it to 255 itself.
# FixColorVertexAlpha does that at load for every vertex after the last transition batch, but not when the root has
# MOHD flag 0x8 (converted retail WMOs): there the file must hold 255.
def _op_wmo_group_trans_to_int(data: bytearray, cfg: Dict[str, Any]) -> str:
    """{"op": "wmo.group.trans_to_int", "expect": [t, i, e], "first": k, "root_flags": MOHD flags, "daylight": 180}

    Batches k..t-1 become interior batches. Their daylight weight (MOCV alpha a) is folded into the colour,
    c + a/255 * (daylight - c), because an interior batch has no exterior-lit pass."""
    op = 'wmo.group.trans_to_int'
    if bytes(data[12:16]) != b'PGOM':
        raise M2OpError(f'{op}: not a WMO group file (no MOGP at 12)')
    trans, inter, ext = struct.unpack_from('<3H', data, 0x3C)
    first, day = int(cfg['first']), int(cfg.get('daylight', 180))
    if [trans, inter, ext] != list(cfg['expect']):
        raise M2OpError(f"{op}: counts {[trans, inter, ext]} != expected {cfg['expect']}")
    if not 0 < first < trans:
        raise M2OpError(f'{op}: first {first} must be inside the transition range 1..{trans - 1}')
    chunks: Dict[bytes, Tuple[int, int]] = {}
    off = 20 + 68                                       # MVER, MOGP chunk header, SMOGroupHeader
    while off + 8 <= len(data):
        size = struct.unpack_from('<I', data, off + 4)[0]
        chunks.setdefault(bytes(data[off:off + 4])[::-1], (off + 8, size))   # first MOCV = the lighting colours
        off += 8 + size
    if b'MOBA' not in chunks or b'MOCV' not in chunks:
        raise M2OpError(f'{op}: group has no MOBA or no MOCV')
    moba, mocv = chunks[b'MOBA'][0], chunks[b'MOCV'][0]
    ranges = [struct.unpack_from('<HH', data, moba + b * 24 + 18) for b in range(chunks[b'MOBA'][1] // 24)]
    lo, hi = min(r[0] for r in ranges[first:trans]), max(r[1] for r in ranges[first:trans])
    # the client splits the colour list at the last transition batch's vertexEnd, so the vertices must split there too
    if ranges[first - 1][1] >= lo or max(r[1] for r in ranges[:first]) >= lo or \
            any(r[0] <= hi for r in ranges[trans:]):
        raise M2OpError(f'{op}: vertices of batches {first}..{trans - 1} are shared with other batches')
    alpha = 255 if int(cfg['root_flags']) & 0x8 else 0
    for v in range(lo, hi + 1):
        at = mocv + v * 4
        a = data[at + 3]
        for k in range(3):
            data[at + k] = round(data[at + k] + (day - data[at + k]) * a / 255)
        data[at + 3] = alpha
    struct.pack_into('<3H', data, 0x3C, first, inter + trans - first, ext)
    return f'batches {first}..{trans - 1} trans -> int ({hi - lo + 1} vertices, MOCV alpha {alpha})'


# ACI-657: faces out of a WMO group's collision tree (still drawn). The client uses the BSP for camera and player
# collision AND to decide which group the camera is in (CMap::LocateViewerMapObjs: the first BSP face straight below
# the camera; a face of an exterior group = outdoors, and then the interior and everybody in it is not drawn).
def _op_wmo_group_bsp_drop_faces(data: bytearray, cfg: Dict[str, Any]) -> str:
    """{"op": "wmo.group.bsp_drop_faces", "faces": [...], "expect_faces": MOVI triangle count}

    Removes the faces' references from every MOBN leaf (MOBR compacted inside the leaf, so no size or offset moves).
    Geometry, MOPY and batches stay, so the group looks the same. For exterior-shell faces that run through an
    interior group. The server's vmaps are built from MOPY / MOVI and do not change."""
    op = 'wmo.group.bsp_drop_faces'
    if bytes(data[12:16]) != b'PGOM':
        raise M2OpError(f'{op}: not a WMO group file (no MOGP at 12)')
    chunks: Dict[bytes, Tuple[int, int]] = {}
    off = 20 + 68                                       # MVER, MOGP chunk header, SMOGroupHeader
    while off + 8 <= len(data):
        size = struct.unpack_from('<I', data, off + 4)[0]
        chunks.setdefault(bytes(data[off:off + 4])[::-1], (off + 8, size))
        off += 8 + size
    if any(k not in chunks for k in (b'MOVI', b'MOBN', b'MOBR')):
        raise M2OpError(f'{op}: group has no MOVI, MOBN or MOBR')
    total = chunks[b'MOVI'][1] // 6
    if total != int(cfg['expect_faces']):
        raise M2OpError(f"{op}: {total} faces != expected {cfg['expect_faces']}")
    drop = {int(f) for f in cfg['faces']}
    (mobn, mobn_size), (mobr, mobr_size) = chunks[b'MOBN'], chunks[b'MOBR']
    found, refs = set(), 0
    for node in range(mobn, mobn + mobn_size, 16):      # {u16 flags, i16 neg, i16 pos, u16 nFaces, u32 start, f32 dist}
        flags, _, _, count, start = struct.unpack_from('<HhhHI', data, node)
        if not flags & 0x4 or not count:                # leaves only
            continue
        if (start + count) * 2 > mobr_size:
            raise M2OpError(f'{op}: leaf runs past MOBR')
        faces = struct.unpack_from(f'<{count}H', data, mobr + start * 2)
        gone = [f for f in faces if f in drop]
        if not gone:
            continue
        kept = [f for f in faces if f not in drop]
        struct.pack_into(f'<{count}H', data, mobr + start * 2, *kept, *gone)
        struct.pack_into('<H', data, node + 6, len(kept))
        found.update(gone)
        refs += len(gone)
    if found != drop:
        raise M2OpError(f'{op}: faces not in the tree: {sorted(drop - found)}')
    return f'{len(drop)} faces out of the BSP ({refs} leaf references)'


# WMO root doodads (I-109): MODD entries are 40 B {nameOfs:24|flags:8, pos C3Vector, rot C4Quaternion, scale, color};
# pos is model space, z up. Open Azeroth raised Stormwind's street terrain above the WMO's outdoor floors, so
# props placed on those floors (wagons, barrels, braziers, signposts) render with their bases in the ground.
def _find_root_chunk(data: bytearray, magic: bytes) -> Tuple[int, int]:
    off = 0
    while off + 8 <= len(data):
        m = bytes(data[off:off + 4])[::-1]
        size = struct.unpack_from('<I', data, off + 4)[0]
        if m == magic:
            return off + 8, size
        off += 8 + size
    raise M2OpError(f'{magic.decode()} chunk not found')


def _op_wmo_doodad_lift(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Raise MODD doodads by dz. cfg: {"doodads": [{"index", "z", "dz", "model"?}, ...]};
    `z` is the expected model-space z before the edit (pins the recipe to the base file)."""
    if bytes(data[12:16]) != b'DHOM':
        raise M2OpError('wmo.doodad.lift: not a WMO root file (no MOHD at 12)')
    ofs, size = _find_root_chunk(data, b'MODD')
    n = size // 40
    for d in cfg['doodads']:
        k = int(d['index'])
        if k >= n:
            raise M2OpError(f'wmo.doodad.lift: index {k} but MODD has {n} entries')
        at = ofs + k * 40 + 12
        cur = struct.unpack_from('<f', data, at)[0]
        if abs(cur - float(d['z'])) > 1e-3:
            raise M2OpError(f'wmo.doodad.lift: doodad {k} z {cur:.4f} != expected {d["z"]}')
        struct.pack_into('<f', data, at, cur + float(d['dz']))
    return f"lifted {len(cfg['doodads'])} doodads"


OFS_N_LIGHTS = 0x108          # WotLK header: M2Array<M2Light>
LIGHT_STRIDE = 156
LIGHT_COLOR_TRACK = {'ambient': 16, 'diffuse': 56}   # M2Track<C3Vector> offsets inside M2Light


def _op_light_color(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set every key of one M2 light's ambient or diffuse colour track.

        {"op": "m2.light.color", "index": 2, "track": "diffuse",
         "expect": [0.729, 0.831, 0.827], "value": [0.809, 0.809, 0.809]}

    A glue scene lights the character with the scene model's own lights. The Alliance create scene's light 2 is a
    cyan fill (0.73, 0.83, 0.83 x 1.98) at character height: warm human skin hides it, grey and brown worgen fur
    turned blue (ACI-460). `expect` (the current first key, +-0.002) makes a changed donor fail loudly."""
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    track = cfg.get('track', 'diffuse')
    if track not in LIGHT_COLOR_TRACK:
        raise M2OpError(f"m2.light.color: track must be one of {sorted(LIGHT_COLOR_TRACK)}")
    value = [float(v) for v in cfg['value']]
    if len(value) != 3 or not all(0.0 <= v <= 4.0 for v in value):
        raise M2OpError(f"m2.light.color: value must be 3 floats in [0, 4], got {cfg['value']}")
    index = int(cfg.get('index', 0))
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_LIGHTS)
    if index >= n:
        raise M2OpError(f"m2.light.color: light index {index} but model has {n} light(s)")
    at = base + ofs + index * LIGHT_STRIDE + LIGHT_COLOR_TRACK[track]
    _nts, _ots, nvs, ovs = struct.unpack_from('<IIII', data, at + 4)
    keys = []
    for k in range(nvs):
        n2, o2 = struct.unpack_from('<II', data, base + ovs + 8 * k)
        keys += [base + o2 + 12 * j for j in range(n2)]
    if not keys:
        raise M2OpError(f"m2.light.color: light {index} {track} track has no keys")
    first = struct.unpack_from('<3f', data, keys[0])
    if 'expect' in cfg and any(abs(a - float(b)) > 0.002 for a, b in zip(first, cfg['expect'])):
        raise M2OpError(f"m2.light.color: light {index} {track} is {tuple(round(c, 4) for c in first)}, "
                        f"expected {cfg['expect']}")
    for k in keys:
        struct.pack_into('<3f', data, k, *value)
    return (f"light[{index}].{track} {tuple(round(c, 3) for c in first)} -> {tuple(value)} "
            f"({len(keys)} key{'s' if len(keys) != 1 else ''})")


def _op_vertices_set(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Move single vertices: `vertices` = [{v, from: [x, y, z], pos: [x, y, z], normal: [x, y, z]}, ...].

    For a small piece the pack ships deformed (ACI-433: the undead male's right cheek bolt, squashed to half its
    height). Same count and size, so the .skin files, UVs and bone weights stay valid. `from` is the position the
    recipe was written against; any other value there means another mesh, and the op refuses. A vertex is shared by
    every geoset and LOD that indexes it: check the users first.
    """
    verts = cfg.get('vertices')
    if not verts:
        raise M2OpError("m2.vertices.set requires 'vertices'")
    base = read_m2_header(data)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + 0x3C)
    ofs += base
    if ofs + n * 48 > len(data):
        raise M2OpError(f"vertex block runs past EOF ({len(data)})")
    far = 0.0
    for e in verts:
        i = int(e['v'])
        if not 0 <= i < n:
            raise M2OpError(f"vertex {i} but model has {n}")
        at = ofs + 48 * i
        cur = struct.unpack_from('<3f', data, at)
        if max(abs(a - b) for a, b in zip(cur, e['from'])) > 1e-4:
            raise M2OpError(f"vertex {i} is at {cur}, expected {e['from']} - wrong mesh, refusing")
        far = max(far, sum((a - b) ** 2 for a, b in zip(cur, e['pos'])) ** 0.5)
        struct.pack_into('<3f', data, at, *e['pos'])
        struct.pack_into('<3f', data, at + 20, *e['normal'])
    return f"m2.vertices.set: {len(verts)} vertices moved, at most {far:.4f}"


def _op_vertices_uv(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Give single vertices another place on the texture: `vertices` = [{v, from: [u, v], uv: [u, v]}, ...] (ACI-746).

    For two parts that meet on the body but not on the texture (orc male: waist ring against legs and robe skirt, a
    painted stripe jumps sideways there). `from` is the value the recipe was written against; any other value means
    another mesh, and the op refuses. A vertex is shared by every geoset and LOD that indexes it: check the users first.
    """
    verts = cfg.get('vertices')
    if not verts:
        raise M2OpError("m2.vertices.uv requires 'vertices'")
    base = read_m2_header(data)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + 0x3C)
    ofs += base
    if ofs + n * 48 > len(data):
        raise M2OpError(f"vertex block runs past EOF ({len(data)})")
    far = 0.0
    for e in verts:
        i = int(e['v'])
        if not 0 <= i < n:
            raise M2OpError(f"vertex {i} but model has {n}")
        at = ofs + 48 * i + 32
        cur = struct.unpack_from('<2f', data, at)
        if max(abs(a - b) for a, b in zip(cur, e['from'])) > 1e-4:
            raise M2OpError(f"vertex {i} is at texture place {cur}, expected {e['from']} - wrong mesh, refusing")
        far = max(far, *(abs(a - b) for a, b in zip(cur, e['uv'])))
        struct.pack_into('<2f', data, at, *e['uv'])
    return f"m2.vertices.uv: {len(verts)} vertices, texture place moved at most {far:.5f}"


def _op_shear_z(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Shear a static prop: z += `per_x` * x + `per_y` * y, on the mesh AND its collision hull (ACF-242).

    Levels or re-slopes a ramp or gangplank while its posts stay upright. Prefer it to pitching the gameobject:
    the client applies the full rotation quaternion, the server's GameObjectModel only the yaw, so a pitched ramp
    has two different collision shapes. Normals, bounding boxes and spheres (header, sequences) are recomputed.
    Bone pivots, lights, cameras and attachments are not moved, so a model with more than one bone is refused.
    """
    kx, ky = float(cfg.get('per_x', 0.0)), float(cfg.get('per_y', 0.0))
    if not kx and not ky:
        raise M2OpError("m2.shear_z requires 'per_x' and / or 'per_y'")
    base = read_m2_header(data)['base_offset']
    _require_wotlk(data, base)
    if struct.unpack_from('<I', data, base + OFS_N_BONES)[0] > 1:
        raise M2OpError('m2.shear_z: static one-bone props only')

    def block(header_at, stride):
        n, ofs = struct.unpack_from('<II', data, base + header_at)
        if base + ofs + n * stride > len(data):
            raise M2OpError(f'm2.shear_z: block at header {header_at:#x} runs past EOF')
        return [base + ofs + i * stride for i in range(n)]

    def points(ats):
        out = []
        for at in ats:
            x, y, z = struct.unpack_from('<3f', data, at)
            out.append((x, y, z + kx * x + ky * y))
            struct.pack_into('<3f', data, at, *out[-1])
        return out

    def normals(ats):
        for at in ats:
            x, y, z = struct.unpack_from('<3f', data, at)
            x, y = x - kx * z, y - ky * z
            ln = (x * x + y * y + z * z) ** 0.5
            if ln > 1e-9:
                struct.pack_into('<3f', data, at, x / ln, y / ln, z / ln)

    def bounds(pts):
        return ([min(p[k] for p in pts) for k in range(3)] + [max(p[k] for p in pts) for k in range(3)]
                + [max(sum(c * c for c in p) ** 0.5 for p in pts)])

    verts, hull = block(0x3C, 48), block(0xE0, 12)
    mesh = bounds(points(verts))
    normals([at + 20 for at in verts])
    struct.pack_into('<7f', data, base + 0xA0, *mesh)
    for at in block(0x1C, 64):
        struct.pack_into('<7f', data, at + 32, *mesh)
    if hull:
        struct.pack_into('<7f', data, base + 0xBC, *bounds(points(hull)))
        normals(block(0xE8, 12))
    return f'm2.shear_z: {len(verts)} vertices + {len(hull)} collision, z {mesh[2]:.2f}..{mesh[5]:.2f}'


def _op_material_flags(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the render flags of one material (0x1 unlit, 0x2 unfogged, 0x4 two-sided, 0x10 no depth write).

    ACI-474: retail cloth is often two layers a few millimetres apart (a front and a back, each with its own
    normals). Drawn two-sided, both layers show from either side and z-fight at a distance (one depth step is
    about z * z * 2.7e-7 yards: 5 mm at 135 yd): sunlit and shaded patches jump with every camera step. Clearing
    0x4 leaves one layer a side. Only for cloth whose every face HAS that opposite layer, else its back vanishes.
    `expect` = the flags the recipe was written for.
    """
    if 'index' not in cfg or 'value' not in cfg or 'expect' not in cfg:
        raise M2OpError("m2.material.flags requires 'index', 'expect' and 'value'")
    index, value = int(cfg['index']), int(cfg['value'])
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_MATERIALS)
    if not 0 <= index < n or base + ofs + n * 4 > len(data):
        raise M2OpError(f'material index {index} but model has {n} material(s)')
    at = base + ofs + index * 4
    before = struct.unpack_from('<H', data, at)[0]
    if before != int(cfg['expect']):
        raise M2OpError(f'material {index} has flags {before:#x}, expected {int(cfg["expect"]):#x}, refusing')
    struct.pack_into('<H', data, at, value)
    return f'material[{index}].flags {before:#x} -> {value:#x}'


def _op_material_blend(data: bytearray, cfg: Dict[str, Any]) -> str:
    """Set the blending mode of one material (0 opaque, 1 alpha key, 2 alpha, 3 no-alpha add, 4 add, 5 mod, 6 mod2x).

    ACI-438: a pack model whose leaves are cut out by the texture's alpha but whose material is opaque (0) draws the
    transparent texels solid, black here: the client has no alpha test on mode 0. `expect` = the mode the recipe was
    written for. The batch's shader id follows by itself (the client derives it from the mode for a 3.3.5 skin).
    """
    if 'index' not in cfg or 'value' not in cfg or 'expect' not in cfg:
        raise M2OpError("m2.material.blend requires 'index', 'expect' and 'value'")
    index, value = int(cfg['index']), int(cfg['value'])
    if not 0 <= value <= 6:
        raise M2OpError(f'm2.material.blend value {value} is not a 3.3.5 blending mode (0-6)')
    base = read_m2_header(data, allow_no_vertices=True)['base_offset']
    _require_wotlk(data, base)
    n, ofs = struct.unpack_from('<II', data, base + OFS_N_MATERIALS)
    if not 0 <= index < n or base + ofs + n * 4 > len(data):
        raise M2OpError(f'material index {index} but model has {n} material(s)')
    at = base + ofs + index * 4 + 2
    before = struct.unpack_from('<H', data, at)[0]
    if before != int(cfg['expect']):
        raise M2OpError(f'material {index} has blend {before}, expected {int(cfg["expect"])}, refusing')
    struct.pack_into('<H', data, at, value)
    return f'material[{index}].blend {before} -> {value}'


OPS: Dict[str, Callable[[bytearray, Dict[str, Any]], str]] = {
    'm2.vertices.set': _op_vertices_set,
    'm2.vertices.uv': _op_vertices_uv,
    'm2.shear_z': _op_shear_z,
    'm2.light.color': _op_light_color,
    'm2.material.flags': _op_material_flags,
    'm2.material.blend': _op_material_blend,
    'wmo.doodad.lift': _op_wmo_doodad_lift,
    'm2.texture.set': _op_texture_set,
    'm2.texture.add': _op_texture_add,
    'm2.texlookup.set': _op_texlookup_set,
    'm2.bonelookup.set': _op_bonelookup_set,
    'm2.views.count': _op_views_count,
    'm2.attachment.add': _op_attachment_add,
    'm2.camera.fov': _op_camera_fov,
    'm2.camera.pan': _op_camera_pan,
    'm2.camera.set': _op_camera_set,
    'm2.bounds.sphere_radius': _op_bounds_sphere_radius,
    'm2.bounds.box': _op_bounds_box,
    'm2.global_flags.mask': _op_global_flags_mask,
    'm2.bone.keybone': _op_bone_keybone,
    'm2.bone.swap_labels': _op_bone_swap_labels,
    'm2.sequence.flags': _op_sequence_flags,
    'm2.sequence.length': _op_sequence_length,
    'm2.event.times': _op_event_times,
    'm2.collision.clear': _op_collision_clear,
    'm2.sequence.lookup': _op_sequence_lookup,
    'm2.particle.blend': _op_particle_blend,
    'm2.particle.model': _op_particle_model,
    'm2.particle.life': _op_particle_life,
    'm2.particle.color': _op_particle_color,
    'wmo.fog.end': _op_wmo_fog_end,
    'wmo.fog.start_scalar': _op_wmo_fog_start_scalar,
    'wmo.group.drop_chunk': _op_wmo_group_drop_chunk,
}

# BLP texture ops live in their own module (codec-heavy) but share the op
# namespace so model_transforms.json can carry them like any other edit.
from lib.blp_ops import OPS as _BLP_OPS  # noqa: E402

OPS.update(_BLP_OPS)
OPS['wmo.group.batch_counts'] = _op_wmo_group_batch_counts
OPS['wmo.group.trans_to_int'] = _op_wmo_group_trans_to_int
OPS['wmo.group.bsp_drop_faces'] = _op_wmo_group_bsp_drop_faces

# ops that read another model / skin (patch_builder passes their bytes as cfg['_donor_model'] / ['_donor_skin'])
from lib.skin_ops import import_vertices as _import_vertices, table_append as _table_append, \
    vertices_slice as _vertices_slice, import_rigid as _import_rigid, graft_model as _graft_model  # noqa: E402

OPS['m2.import_vertices'] = _import_vertices
OPS['m2.table.append'] = _table_append
OPS['m2.vertices.slice'] = _vertices_slice
OPS['m2.import_rigid'] = _import_rigid
OPS['m2.graft'] = _graft_model


def _op_fel_orc_neck(data: bytearray, cfg: Dict[str, Any]) -> str:
    """blp.fel_orc_neck {tone: 0-2}: match the neck edge of a fel orc NPC bake to its torso (ACF-049)."""
    from lib.wardrobe.fel_orc_neck import soften_blp   # numpy and PIL only when a recipe needs them
    data[:] = soften_blp(bytes(data), int(cfg['tone']))
    return f'fel_orc_neck: tone {cfg["tone"]}'


OPS['blp.fel_orc_neck'] = _op_fel_orc_neck


def _op_face_layer(data: bytearray, cfg: Dict[str, Any]) -> str:
    """blp.face_layer {pack, lower, upper}: compose a lost CharSections face layer onto an NPC bake (ACI-693)."""
    from lib.wardrobe.face_layer import add_layer
    data[:] = add_layer(bytes(data), cfg['pack'], cfg['lower'], cfg['upper'])
    return f"face_layer: {cfg['lower']} + {cfg['upper']}"


OPS['blp.face_layer'] = _op_face_layer
APPEND_ONLY.update({'m2.import_vertices', 'm2.table.append', 'm2.vertices.slice', 'm2.import_rigid', 'm2.graft'})


def apply_ops_bytes(data: bytes, ops: List[Dict[str, Any]]) -> tuple:
    """apply_ops on a buffer: -> (new bytes, descriptions). Same size rules."""
    buf = bytearray(data)
    size_before = len(buf)
    applied = []
    for cfg in ops:
        func = OPS.get(cfg.get('op'))
        if not func:
            raise M2OpError(f"unknown op {cfg.get('op')!r} (known: {', '.join(sorted(OPS))})")
        applied.append(func(buf, cfg))
    if len(buf) != size_before and bytes(buf[:4]) == b'MD20' and \
            not (len(buf) > size_before and all(c.get('op') in APPEND_ONLY for c in ops)):
        raise M2OpError("ops changed the file size — offsets in .skin files would break")
    return bytes(buf), applied


def apply_ops(m2_path: Path, ops: List[Dict[str, Any]]) -> List[str]:
    """Replay ops onto an M2 in place.

    Args:
        m2_path: File to edit (a parsed-assets copy — never source-assets).
        ops: List of op dicts, each with an 'op' key naming the operation.

    Returns:
        One description string per applied op.

    Raises:
        M2OpError: unknown op, or an op that could not be applied.  The file
            is left untouched — ops are applied to a buffer and only written
            back once all of them succeed.
    """
    data = bytearray(m2_path.read_bytes())
    size_before = len(data)
    applied = []

    for cfg in ops:
        name = cfg.get('op')
        func = OPS.get(name)
        if not func:
            raise M2OpError(f"unknown op {name!r} (known: {', '.join(sorted(OPS))})")
        applied.append(func(data, cfg))

    # .skin files hold offsets into the .m2; a WMO group file has nothing pointing into it.
    if len(data) != size_before and bytes(data[:4]) == b'MD20' and \
            not (len(data) > size_before and all(c.get('op') in APPEND_ONLY for c in ops)):
        raise M2OpError("ops changed the file size — offsets in .skin files would break")

    m2_path.write_bytes(bytes(data))
    return applied
