"""
Portrait camera framing scan (I-490).

A 3D unit portrait (PlayerModel:SetCamera(0), oUF/ElvUI) looks through the model's portrait camera
(type 0, found through the camera lookup). This module decodes that camera, the model's rest-pose mesh and
its Head attachment from the M2 the client actually loads, and measures what the camera frames:

  head_x/head_y  where the Head attachment lands in the frame (-1..1 = inside; |v| > 1 = off frame)
  zoom           frame height at the head's (else the target's) depth / the mesh's height
  subject_zoom   frame height at the depth of the near side of what is in frame / the mesh's height. This is
                 the flagging metric: the HD murloc's target looks fine, but its face sits right in front of
                 the lens, so the subject depth (and with it the subject zoom) collapses
  clipped        share of rest-pose vertices behind the camera or nearer than its near clip

Thresholds are calibrated on the stock 3.3.5a files of the same CreatureModelData rows (stock portraits are
the reference for "looks right"), so the flags say "outside what stock does", not an absolute rule.

Conventions: v264 cameras are 100 bytes (type, fov, far, near, pos track @16, pos base @36, target track
@48, target base @68, roll @80). v272+ cameras are 116 bytes (type, far, near, pos track @12, base @32,
target track @44, base @64, roll @76, fov track @96); the client's ZepModernM2 collapses the fov track's
first value into the scalar, so this does too. Camera positions are base + track; the track is
ignored here (static portrait cameras are all-zero tracks; an animated one is measured at its base).
fov is treated as the full vertical angle; the convention cancels out against the stock calibration.
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HEAD_ATTACHMENT = 11
DEFAULT_FOV = 0.7853982


@dataclass
class Camera:
    index: int
    type: int
    fov: float
    near: float
    far: float
    pos: Tuple[float, float, float]
    target: Tuple[float, float, float]


@dataclass
class ModelFrame:
    version: int = 0
    cameras: List[Camera] = field(default_factory=list)
    portrait_index: Optional[int] = None      # through the camera lookup (id 0)
    head: Optional[Tuple[float, float, float]] = None
    zmin: float = 0.0
    zmax: float = 0.0
    n_vertices: int = 0
    error: str = ''

    @property
    def height(self) -> float:
        return self.zmax - self.zmin

    def portrait(self) -> Optional[Camera]:
        if self.portrait_index is None or self.portrait_index >= len(self.cameras):
            return None
        return self.cameras[self.portrait_index]


def _body(data: bytes) -> memoryview:
    if data[:4] == b'MD21':
        # chunked: the MD20 body follows the 8-byte chunk header
        return memoryview(data)[8:]
    return memoryview(data)


def _track_first_float(d: memoryview, off: int) -> Optional[float]:
    """First value of an M2Track<float> (v272 layout: interp, gs, timestamps M2Array, values M2Array)."""
    try:
        _i, _g, _nt, _ot, nv, ov = struct.unpack_from('<HHIIII', d, off)
        for k in range(nv):
            n2, o2 = struct.unpack_from('<II', d, ov + 8 * k)
            if n2:
                return struct.unpack_from('<f', d, o2)[0]
    except struct.error:
        pass
    return None


def decode(data: bytes, vertices: Optional[List[Tuple[float, float, float]]] = None) -> Tuple[ModelFrame, list]:
    """The model's cameras, portrait camera index, Head attachment and rest-pose mesh height.

    Returns (frame, verts): verts is the rest-pose vertex list (positions only) for the projection.
    """
    mf = ModelFrame()
    d = _body(data)
    if bytes(d[:4]) != b'MD20':
        mf.error = 'not MD20/MD21'
        return mf, []
    try:
        mf.version = ver = struct.unpack_from('<I', d, 4)[0]
        n_cam, o_cam = struct.unpack_from('<II', d, 0x110)
        n_lk, o_lk = struct.unpack_from('<II', d, 0x118)
        stride = 100 if ver <= 264 else 116
        for i in range(n_cam):
            c = o_cam + i * stride
            if ver <= 264:
                t, fov, far, near = struct.unpack_from('<Ifff', d, c)
                pos = struct.unpack_from('<3f', d, c + 36)
                tgt = struct.unpack_from('<3f', d, c + 68)
            else:
                t, far, near = struct.unpack_from('<Iff', d, c)
                pos = struct.unpack_from('<3f', d, c + 32)
                tgt = struct.unpack_from('<3f', d, c + 64)
                fov = _track_first_float(d, c + 96) or DEFAULT_FOV
            mf.cameras.append(Camera(i, t, fov, near, far, pos, tgt))
        if n_cam and mf.cameras[0].type == 0:
            # the x64 client (patch 0136) looks through SLOT 0 when it is a portrait camera, and only follows the
            # lookup when slot 0 is another type: ghost.m2 has two type-0 cameras, lookup -> 1, client -> 0
            mf.portrait_index = 0
        elif n_lk:
            idx = struct.unpack_from('<h', d, o_lk)[0]
            if 0 <= idx < n_cam:
                mf.portrait_index = idx
        elif n_cam:
            mf.portrait_index = 0 if mf.cameras[0].type == 0 else None
        # Head attachment: attachment lookup[11] -> attachment (40 bytes: id, bone, unk, position @8)
        n_al, o_al = struct.unpack_from('<II', d, 0xF8)
        n_at, o_at = struct.unpack_from('<II', d, 0xF0)
        if n_al > HEAD_ATTACHMENT:
            ai = struct.unpack_from('<h', d, o_al + 2 * HEAD_ATTACHMENT)[0]
            if 0 <= ai < n_at:
                mf.head = struct.unpack_from('<3f', d, o_at + 40 * ai + 8)
        if mf.head is None:   # some files skip the lookup: scan by id
            for i in range(n_at):
                if struct.unpack_from('<I', d, o_at + 40 * i)[0] == HEAD_ATTACHMENT:
                    mf.head = struct.unpack_from('<3f', d, o_at + 40 * i + 8)
                    break
        n_v, o_v = struct.unpack_from('<II', d, 0x3C)
        verts = []
        if n_v and o_v + 48 * n_v <= len(d):
            for i in range(n_v):
                verts.append(struct.unpack_from('<3f', d, o_v + 48 * i))
        mf.n_vertices = len(verts)
        if verts:
            zs = [v[2] for v in verts]
            mf.zmin, mf.zmax = min(zs), max(zs)
        return mf, verts
    except struct.error as e:
        mf.error = f'decode: {e}'
        return mf, []


@dataclass
class Framing:
    head_x: Optional[float] = None
    head_y: Optional[float] = None
    head_depth: Optional[float] = None
    zoom: Optional[float] = None          # frame height at the head (or target) depth / mesh height
    clipped: float = 0.0                  # share of vertices behind the camera or inside the near clip
    in_frame: float = 0.0                 # share of vertices that project inside the frame
    subject_depth: Optional[float] = None # 10th percentile depth of the vertices inside the frame
    subject_zoom: Optional[float] = None  # frame height at that depth / mesh height: what the eye sees


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(_dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-9 else None


def measure(mf: ModelFrame, verts: list, sample: int = 4000) -> Optional[Framing]:
    cam = mf.portrait()
    if cam is None or mf.height <= 1e-6:
        return None
    f = _norm(_sub(cam.target, cam.pos))
    if f is None:
        return None
    r = _norm(_cross(f, (0.0, 0.0, 1.0))) or (1.0, 0.0, 0.0)
    u = _cross(r, f)
    th = math.tan(max(cam.fov, 1e-3) / 2.0)
    out = Framing()
    ref = mf.head if mf.head is not None else cam.target
    v = _sub(ref, cam.pos)
    depth = _dot(v, f)
    out.head_depth = depth
    if mf.head is not None and depth > 1e-6:
        out.head_x = _dot(v, r) / (depth * th)
        out.head_y = _dot(v, u) / (depth * th)
    out.zoom = (2.0 * max(depth, 0.0) * th) / mf.height
    if verts:
        step = max(1, len(verts) // sample)
        n = clipped = 0
        near = max(cam.near, 1e-4)
        depths = []
        for p in verts[::step]:
            n += 1
            w = _sub(p, cam.pos)
            dz = _dot(w, f)
            if dz <= near:
                clipped += 1
                continue
            if abs(_dot(w, r) / (dz * th)) <= 1 and abs(_dot(w, u) / (dz * th)) <= 1:
                depths.append(dz)
        out.clipped = clipped / n
        out.in_frame = len(depths) / n
        if depths:
            # the subject: the near side of what the frame shows (10th percentile of the in-frame depths)
            out.subject_depth = percentile(depths, 0.10)
            out.subject_zoom = (2.0 * out.subject_depth * th) / mf.height
    return out


def percentile(vals: List[float], q: float) -> float:
    s = sorted(vals)
    if not s:
        return float('nan')
    k = (len(s) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def same_camera(a: Optional[Camera], b: Optional[Camera], tol: float = 1e-3) -> bool:
    if a is None or b is None:
        return False
    return all(abs(x - y) <= tol for x, y in zip(a.pos + a.target, b.pos + b.target))


def to_json(obj) -> str:
    return json.dumps(obj, default=lambda o: asdict(o) if hasattr(o, '__dataclass_fields__') else str(o), indent=1)


# ---------------------------------------------------------------------------------------------------------
# Stand pose and head-and-shoulders framing (I-490 fixes)
#
# Portraits show the model in its Stand animation, and retail-made meshes are bound in a pose far from it
# (the HD turtle's rest pose puts its head where Stand has its eye), so framing is measured on the mesh
# skinned with frame 0 of Stand (animation id 0). The head is the subtree of key bone 6 (Head); its vertices
# (those weighted mostly to that subtree) give the head's centre and size.
# ---------------------------------------------------------------------------------------------------------

KEYBONE_HEAD = 6
HEAD_ATTACH_SIZE = 0.3     # no Head key bone: the head is taken as this share of the model's height around attachment 11
MIN_FRAME_SHARE = 0.3      # auto framing: the frame is at least this share of the model's height (small heads on big
                           # shoulders, the Infernal: a head-sized frame would be a skull close-up)
VIEW_K = 1.45              # the client's PlayerModel draws with tan(fov/2) / VIEW_K: fitted on F-219 tiles against
                           # this module's Stand-pose renders (IoU 0.77-0.98 at 1.4-1.6 on HD and stock models)
BONE_STRIDE = 88       # v264 M2CompBone: key id, flags, parent, submesh, crc, 3 tracks, pivot @76
SEQ_STRIDE = 64        # v264 M2Sequence: id, variation, duration, speed, flags @12, ...


@dataclass
class Pose:
    verts: List[Tuple[float, float, float]]          # skinned, Stand frame 0
    head_center: Optional[Tuple[float, float, float]] = None
    head_size: float = 0.0                           # largest extent of the head subtree's vertices
    head_points: int = 0
    note: str = ''
    head_idx: frozenset = frozenset()                # vertex indices of the head (occlusion test)
    mats: list = field(default_factory=list)         # bone matrices of the pose (4x4 row lists; normals, renders)


def _quat_mat(x, y, z, w):
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0.0],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0.0],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0.0],
            [0.0, 0.0, 0.0, 1.0]]


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def _tr(x, y, z):
    return [[1.0, 0, 0, x], [0, 1.0, 0, y], [0, 0, 1.0, z], [0, 0, 0, 1.0]]


def _apply(m, p):
    return (m[0][0] * p[0] + m[0][1] * p[1] + m[0][2] * p[2] + m[0][3],
            m[1][0] * p[0] + m[1][1] * p[1] + m[1][2] * p[2] + m[1][3],
            m[2][0] * p[0] + m[2][1] * p[1] + m[2][2] * p[2] + m[2][3])


def _cq(v: int) -> float:
    return (v + 32768 if v < 0 else v - 32767) / 32767.0


def stand_pose(data: bytes, anim_loader=None, t: float = 0.0, variation: int = 0,
               head_bones: Optional[List[int]] = None) -> Pose:
    """The mesh skinned with frame 0 of Stand, plus the head subtree's centre and size.

    anim_loader(anim_id, variation) -> bytes of the external .anim file (None when absent): v264 keeps a
    sequence's keys outside the M2 when its flags lack 0x20. A track without usable keys keeps its rest value.
    head_bones: bone indices whose subtrees are the head, in place of key bone 6 (two-headed nian, a head bone
    that sits on the chest).
    """
    d = _body(data)
    nb, ob = struct.unpack_from('<II', d, 0x2C)
    nk, ok_ = struct.unpack_from('<II', d, 0x34)
    nv, ov = struct.unpack_from('<II', d, 0x3C)
    ns, os_ = struct.unpack_from('<II', d, 0x1C)
    note = []
    seq, ext = None, None
    # The client plays the sequence the animation lookup table names (lookup[0] = Stand, then the
    # variationNext chain at +60), not the first id-0 entry: retail retroports carry a dozen id-0
    # sequences (retail anims remapped to Stand) whose first one can be a hunched pose (HD harpy, I-490).
    order = []
    nl, ol = struct.unpack_from('<II', d, 0x24)
    k = struct.unpack_from('<h', d, ol)[0] if nl else -1
    while 0 <= k < ns and k not in order:
        order.append(k)
        k = struct.unpack_from('<h', d, os_ + SEQ_STRIDE * k + 60)[0]
    order += [i for i in range(ns) if i not in order]
    for i in order:
        sid, var = struct.unpack_from('<HH', d, os_ + SEQ_STRIDE * i)
        if sid == 0 and var == variation:
            seq = i
            flags = struct.unpack_from('<I', d, os_ + SEQ_STRIDE * i + 12)[0]
            if not flags & 0x20:
                ext = anim_loader(sid, var) if anim_loader else None
                if ext is None:
                    note.append('Stand keys external and missing: rest pose')
            break
    if seq is None:
        note.append('no Stand: rest pose')

    duration = struct.unpack_from('<I', d, os_ + SEQ_STRIDE * seq + 4)[0] if seq is not None else 0
    tms = t * duration

    def first(track_at, size, fmt):
        """The track's value at `t` (share of Stand's duration), linear between keys (quaternions nlerp'd)."""
        if seq is None:
            return None
        _interp, gs = struct.unpack_from('<Hh', d, track_at)
        nts, ots, nvals, ovals = struct.unpack_from('<IIII', d, track_at + 4)
        idx = 0 if gs >= 0 else seq
        if idx >= nvals or idx >= nts:
            return None
        n2, o2 = struct.unpack_from('<II', d, ovals + 8 * idx)
        m2_, mo = struct.unpack_from('<II', d, ots + 8 * idx)
        if not n2:
            return None
        src = d
        if gs < 0 and not _seq_internal(d, os_, seq):   # the keys live in the .anim file
            if ext is None:
                return None
            src = memoryview(ext)
        try:
            k = 0
            if gs < 0 and m2_ == n2 and n2 > 1 and tms > 0:
                ts = struct.unpack_from(f'<{n2}I', src, mo)
                while k + 1 < n2 and ts[k + 1] <= tms:
                    k += 1
                if k + 1 < n2 and ts[k + 1] > ts[k]:
                    a = struct.unpack_from(fmt, src, o2 + size * k)
                    b = struct.unpack_from(fmt, src, o2 + size * (k + 1))
                    w = (tms - ts[k]) / (ts[k + 1] - ts[k])
                    if fmt == '<4h':
                        a = tuple(_cq(c) for c in a)
                        b = tuple(_cq(c) for c in b)
                        if sum(x * y for x, y in zip(a, b)) < 0:
                            b = tuple(-c for c in b)
                        return ('f',) + tuple(x + (y - x) * w for x, y in zip(a, b))
                    return tuple(x + (y - x) * w for x, y in zip(a, b))
            v = struct.unpack_from(fmt, src, o2 + size * k)
            return ('f',) + tuple(_cq(c) for c in v) if fmt == '<4h' else v
        except struct.error:
            return None

    pivots, parents, mats = [], [], []
    for i in range(nb):
        b = ob + BONE_STRIDE * i
        parent = struct.unpack_from('<h', d, b + 8)[0]
        pivot = struct.unpack_from('<3f', d, b + 76)
        t = first(b + 16, 12, '<3f') or (0.0, 0.0, 0.0)
        q = first(b + 36, 8, '<4h')
        s = first(b + 56, 12, '<3f') or (1.0, 1.0, 1.0)
        local = _mm(_tr(*pivot), _tr(*t))
        if q:
            local = _mm(local, _quat_mat(*q[1:]))
        local = _mm(local, [[s[0], 0, 0, 0], [0, s[1], 0, 0], [0, 0, s[2], 0], [0, 0, 0, 1.0]])
        local = _mm(local, _tr(-pivot[0], -pivot[1], -pivot[2]))
        if 0 <= parent < i:
            local = _mm(mats[parent], local)
        pivots.append(pivot)
        parents.append(parent)
        mats.append(local)

    head = None
    hb = struct.unpack_from('<h', d, ok_ + 2 * KEYBONE_HEAD)[0] if nk > KEYBONE_HEAD else -1
    if not 0 <= hb < nb:          # no lookup entry: a bone that names itself Head
        hb = next((i for i in range(nb) if struct.unpack_from('<i', d, ob + BONE_STRIDE * i)[0] == KEYBONE_HEAD), -1)
    roots = [b for b in head_bones if 0 <= b < nb] if head_bones else ([hb] if 0 <= hb < nb else [])
    if True:
        if roots:
            head = set(roots)
            for i in range(nb):           # parents come before children in M2 bone order
                if parents[i] in head:
                    head.add(i)

    verts, hpts, hidx = [], [], []
    for i in range(nv):
        o = ov + 48 * i
        p = struct.unpack_from('<3f', d, o)
        w = struct.unpack_from('<4B', d, o + 12)
        bi = struct.unpack_from('<4B', d, o + 16)
        tot = sum(w)
        if tot and all(b < nb for b, ww in zip(bi, w) if ww):
            acc = [0.0, 0.0, 0.0]
            for ww, b in zip(w, bi):
                if ww:
                    q = _apply(mats[b], p)
                    acc[0] += q[0] * ww
                    acc[1] += q[1] * ww
                    acc[2] += q[2] * ww
            p = (acc[0] / tot, acc[1] / tot, acc[2] / tot)
        verts.append(p)
        if head and sum(ww for ww, b in zip(w, bi) if b in head) * 2 > max(tot, 1):
            hpts.append(p)
            hidx.append(i)
    pose = Pose(verts=verts, note='; '.join(note))
    pose.mats = mats
    if hpts and verts:
        zs_ = [p[2] for p in verts]
        hz = max(zs_) - min(zs_)
        ext = max(percentile([p[k] for p in hpts], 0.9) - percentile([p[k] for p in hpts], 0.1) for k in range(3)) * 1.25
        if not head_bones and (len(hpts) > 0.5 * len(verts) or ext > 0.6 * max(hz, 1e-6)):
            hpts, hidx = [], []           # a "head" that is most of the model: the skeleton hangs the body on it
            note.append('head bone carries the body')
    if len(hpts) < 8 and verts:
        # no Head key bone: around attachment 11 (posed by its bone) if there is one, else the whole model
        zs = [p[2] for p in verts]
        hgt = max(zs) - min(zs)
        na, oa = struct.unpack_from('<II', d, 0xF0)
        for i in range(na):
            aid, bone = struct.unpack_from('<IH', d, oa + 40 * i)
            if aid == HEAD_ATTACHMENT:
                at = struct.unpack_from('<3f', d, oa + 40 * i + 8)
                at = _apply(mats[bone], at) if bone < nb else at
                rad = HEAD_ATTACH_SIZE * hgt / 2
                hidx = [k for k, p in enumerate(verts) if math.dist(p, at) <= rad]
                pose.head_center, pose.head_size, pose.head_points = at, 2 * rad, len(hidx)
                pose.head_idx = frozenset(hidx)
                pose.note = (pose.note + '; ' if pose.note else '') + 'head from attachment 11'
                return pose
        # no head bone or attachment: no head to frame (portrait-fix falls back to the fov correction)
        pose.note = (pose.note + '; ' if pose.note else '') + 'no head bone or attachment'
        return pose
    if len(hpts) >= 8:
        # 10th-90th percentile box, widened back by 1.25: horns, braids and branches do not set the size
        mn, mx = [], []
        for k in range(3):
            lo, hi = percentile([p[k] for p in hpts], 0.10), percentile([p[k] for p in hpts], 0.90)
            mid, half = (lo + hi) / 2, (hi - lo) / 2 * 1.25
            mn.append(mid - half)
            mx.append(mid + half)
        pose.head_center = tuple((a + b) / 2 for a, b in zip(mn, mx))
        pose.head_size = max(b - a for a, b in zip(mn, mx))
        pose.head_points = len(hpts)
        pose.head_idx = frozenset(hidx)
    return pose


def _seq_internal(d, os_, seq) -> bool:
    return bool(struct.unpack_from('<I', d, os_ + SEQ_STRIDE * seq + 12)[0] & 0x20)


def _basis(cam: Camera):
    f = _norm(_sub(cam.target, cam.pos))
    if f is None:
        return None
    r = _norm(_cross(f, (0.0, 0.0, 1.0))) or (1.0, 0.0, 0.0)
    return f, r, _cross(r, f)


@dataclass
class HeadFraming:
    ratio: float          # frame height at the head's depth / head size (stock median ~1.3: head and shoulders)
    y: float              # head centre's height in the frame, -1 bottom .. 1 top
    x: float              # head centre's side position, -1 .. 1
    in_front: bool        # the head is in front of the camera's near clip
    occluded: float       # share of in-frame vertices nearer to the camera than the head's front


def head_framing(cam: Camera, pose: Pose) -> Optional[HeadFraming]:
    if pose.head_center is None or not pose.head_size:
        return None
    b = _basis(cam)
    if b is None:
        return None
    f, r, u = b
    th = math.tan(max(cam.fov, 1e-3) / 2.0) / VIEW_K
    v = _sub(pose.head_center, cam.pos)
    dz = _dot(v, f)
    if dz <= max(cam.near, 1e-4):
        return HeadFraming(0.0, 0.0, 0.0, False, 1.0)
    front = dz - pose.head_size / 2
    n = near = 0
    step = max(1, len(pose.verts) // 4000)
    for p in pose.verts[::step]:
        w = _sub(p, cam.pos)
        z = _dot(w, f)
        if z <= 1e-4 or abs(_dot(w, r)) > z * th or abs(_dot(w, u)) > z * th:
            continue
        n += 1
        if z < front:
            near += 1
    return HeadFraming(2 * dz * th / pose.head_size, _dot(v, u) / (dz * th), _dot(v, r) / (dz * th), True,
                       near / n if n else 0.0)


def occlusion(f, pose: Pose, dist: float) -> float:
    """Share of the head's on-screen disc covered by non-head vertices in front of it, viewing along f from
    `dist` before the head centre (vertex counts: head points vs blockers)."""
    c = pose.head_center
    pos = tuple(c[k] - f[k] * dist for k in range(3))
    r = _norm(_cross(f, (0.0, 0.0, 1.0))) or (1.0, 0.0, 0.0)
    u = _cross(r, f)
    rad = pose.head_size / 2
    front = dist - rad
    step = max(1, len(pose.verts) // 6000)
    blockers = 0
    for k in range(0, len(pose.verts), step):
        if k in pose.head_idx:
            continue
        w = _sub(pose.verts[k], pos)
        z = _dot(w, f)
        if z <= 1e-4 or z >= front:
            continue
        # inside the cone through the head's disc
        sx, sy = _dot(w, r) / z, _dot(w, u) / z
        if sx * sx + sy * sy <= (rad * 0.8 / dist) ** 2:
            blockers += 1
    return blockers * step / max(pose.head_points, 1)


# candidate views (azimuth from straight-on, elevation), degrees; the model faces +X, so the camera sits on +X
VIEWS = [(30, 10), (-30, 10), (0, 10), (45, 10), (-45, 10), (30, 25), (-30, 25), (60, 10), (-60, 10), (0, 30),
         (75, 15), (-75, 15), (90, 20), (-90, 20)]


def _view_dir(az: float, el: float):
    a, e = math.radians(az), math.radians(el)
    return _norm((-math.cos(e) * math.cos(a), -math.cos(e) * math.sin(a), -math.sin(e)))


def auto_portrait(cam: Camera, pose: Pose, ratio: float, y: float, fov: Optional[float] = None,
                  min_share: float = MIN_FRAME_SHARE, view: Optional[Tuple[float, float]] = None) -> Optional[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, str]]:
    """(pos, target, fov, view) of a camera that frames the head at `ratio` (frame height / head size) with
    the head centre at height `y` in the frame.

    View direction: the camera's own when it looks at the model's front (+X is the model's facing) and nothing
    blocks the head; otherwise the least blocked of VIEWS (front three-quarter views first). view: (azimuth,
    elevation) in degrees forces that one view."""
    if pose.head_center is None or not pose.head_size:
        return None
    c = pose.head_center
    fov = fov or cam.fov
    if not fov or fov <= 0.01:
        fov = 0.95                    # a camera with fov 0 (troglodyte-style converter output): stock default
    zs = [p[2] for p in pose.verts] or [0.0]
    height = max(ratio * pose.head_size, min_share * (max(zs) - min(zs)))
    dist = height / (2 * math.tan(fov / 2) / VIEW_K)
    cands = []
    b = _basis(cam)
    if view is not None:
        cands.append((f'az{view[0]:g} el{view[1]:g} (set)', _view_dir(*view)))
    else:
        if b and b[0][0] <= -0.2:
            cands.append(('own', b[0]))
        cands += [(f'az{az} el{el}', _view_dir(az, el)) for az, el in VIEWS]
    scored = [(occlusion(f, pose, dist), n, f) for n, f in cands]
    best = min(sc for sc, _n, _f in scored)
    _sc, view, f = next(x for x in scored if x[0] <= best + 0.02)
    r = _norm(_cross(f, (0.0, 0.0, 1.0))) or (1.0, 0.0, 0.0)
    u = _cross(r, f)
    tgt = tuple(c[k] - u[k] * y * height / 2 for k in range(3))
    pos = tuple(tgt[k] - f[k] * dist for k in range(3))
    return pos, tgt, fov, f'{view} blocked {_sc:.2f}'


FIT_HUMANOID = (1.02, 0.0)     # fit_portrait (margin, extra below): stock player portraits are the head alone
FIT_CREATURE = (1.12, 0.35)    # the whole head plus some neck / shoulders, and no more (user, 2026-12-19)


def fit_portrait(cam: Camera, pose: Pose, margin: float, below: float, fov: Optional[float] = None,
                 view: Optional[Tuple[float, float]] = None):
    """(pos, target, fov, view) of the TIGHTEST camera that keeps every head vertex in frame (I-490 policy:
    humanoids = the head, creatures = the whole head plus a little, no wasted background).

    The view direction is auto_portrait's (own when it looks at the front, else the least blocked). The head's
    vertices (the head subtree: horns, jaw, hair) are boxed in the view plane; `below` extends the box down by
    that share of its height (neck, shoulders); the box is fitted in a square frame with `margin`, perspective
    included (a vertex nearer the camera needs more room). No min_share: a big body never widens the shot."""
    a = auto_portrait(cam, pose, 1.0, 0.0, fov, min_share=0.0, view=view)
    if a is None:
        return None
    pos0, tgt0, fov, vname = a
    f = _norm(_sub(tgt0, pos0))
    r = _norm(_cross(f, (0.0, 0.0, 1.0))) or (1.0, 0.0, 0.0)
    u = _cross(r, f)
    c = pose.head_center
    pts = [pose.verts[k] for k in pose.head_idx] if pose.head_idx else []
    if len(pts) < 8:                  # head from attachment 11 only: its ball
        h = pose.head_size / 2
        pts = [tuple(c[k] + dv[k] for k in range(3)) for dv in
               [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]]
    rel = [_sub(p, c) for p in pts]

    def box(vals):                    # 10th-90th percentile widened by 1.25 (stand_pose's head box): hanging
        lo, hi = percentile(vals, 0.10), percentile(vals, 0.90)     # hair, braids and horns do not set it
        mid, half = (lo + hi) / 2, (hi - lo) / 2 * 1.25
        return mid - half, mid + half
    x0, x1 = box([_dot(w, r) for w in rel])
    y0, y1 = box([_dot(w, u) for w in rel])
    zf = percentile([_dot(w, f) for w in rel], 0.10)            # the head's near side (perspective)
    y0 -= below * (y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tgt = tuple(c[k] + r[k] * cx + u[k] * cy for k in range(3))
    th = math.tan(fov / 2) / VIEW_K
    half = max(x1 - x0, y1 - y0) / 2
    dist = half * margin / th - zf
    pos = tuple(tgt[k] - f[k] * dist for k in range(3))
    return pos, tgt, fov, vname


def render_preview(cam: Camera, verts, triangles, size: int = 120, mark=None):
    """Flat-shaded offline render of what the portrait camera sees (PIL image, BG-blue background), with the
    client's projection (VIEW_K). triangles: vertex index triples (skin 00). mark: a point drawn as a red ring."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (size, size), (25, 30, 77))
    dr = ImageDraw.Draw(im)
    b = _basis(cam)
    if b is None:
        return im
    f, r, u = b
    th = math.tan(max(cam.fov, 1e-3) / 2) / VIEW_K
    near = max(cam.near, 1e-3)
    P = []
    for p in verts:
        w = _sub(p, cam.pos)
        z = _dot(w, f)
        P.append((z, _dot(w, r) / (z * th) if z > 1e-6 else 0.0, _dot(w, u) / (z * th) if z > 1e-6 else 0.0))
    faces = []
    for a, b_, c in triangles:
        if a >= len(P) or b_ >= len(P) or c >= len(P) or min(P[a][0], P[b_][0], P[c][0]) <= near:
            continue
        n = _norm(_cross(_sub(verts[b_], verts[a]), _sub(verts[c], verts[a])))
        shade = abs(_dot(n, f)) if n else 0.5
        faces.append(((P[a][0] + P[b_][0] + P[c][0]) / 3,
                      [((P[i][1] + 1) / 2 * size, (1 - P[i][2]) / 2 * size) for i in (a, b_, c)], shade))
    faces.sort(key=lambda x: -x[0])
    for _z, pts, shade in faces:
        g = int(60 + 190 * shade)
        dr.polygon(pts, fill=(g, g, g))
    if mark is not None:
        w = _sub(mark, cam.pos)
        z = _dot(w, f)
        if z > 1e-6:
            x = (_dot(w, r) / (z * th) + 1) / 2 * size
            y = (1 - _dot(w, u) / (z * th)) / 2 * size
            dr.ellipse((x - 3, y - 3, x + 3, y + 3), outline=(255, 0, 0))
    return im


def skin_triangles(skin: bytes) -> List[Tuple[int, int, int]]:
    """Vertex index triples of a v264 .skin (indices + triangles arrays)."""
    ni, oi, nt, ot = struct.unpack_from('<IIII', skin, 4)
    idx = struct.unpack_from(f'<{ni}H', skin, oi)
    t = struct.unpack_from(f'<{nt}H', skin, ot)
    return [(idx[t[i]], idx[t[i + 1]], idx[t[i + 2]]) for i in range(0, nt - 2, 3)]


def stand_pose_range(data: bytes, anim_loader=None, samples: int = 6, head_fn=None,
                     head_bones: Optional[List[int]] = None) -> Pose:
    """Pose at frame 0 of Stand variation 0 (the still portrait's frame), with the head centred on that frame and
    sized over the whole loop (`samples` evenly spaced times), so an animated portrait (portraitStill 0) still holds
    the head while it bobs and leans."""
    # every Stand variation: the client picks them at random by frequency (the rat's second Stand sniffs
    # upright, the fire proto-dragon boss swings its head down), so a frame must hold through all of them
    d = _body(data)
    ns, os_ = struct.unpack_from('<II', d, 0x1C)
    # weighted by frequency (int16 @16): a rare fidget (the rat's 13% sniff walks off) would shrink the
    # frame to a speck for the 87% of the time the main Stand plays; variations at 25%+ count
    freq = {}
    for i in range(ns):
        sid, var = struct.unpack_from('<HH', d, os_ + SEQ_STRIDE * i)
        if sid == 0:
            freq[var] = max(0, struct.unpack_from('<h', d, os_ + SEQ_STRIDE * i + 16)[0])
    tot = sum(freq.values())
    vars_ = sorted(v for v, f in freq.items() if tot and f >= 0.25 * tot) or [min(freq) if freq else 0]
    if 0 in freq and 0 not in vars_:
        vars_ = [0] + vars_
    # poses[0] = variation 0 at t=0: the frame a still portrait freezes on (client patch 0170, v67)
    poses = [stand_pose(data, anim_loader, k / samples, v, head_bones) for v in vars_ for k in range(samples)]
    if head_fn:                 # another head finder (front_head), run on every sampled pose
        poses = [head_fn(p) for p in poses]
    base = poses[0]
    heads = [p for p in poses if p.head_center is not None]
    if not heads:
        return base
    lo = [min(p.head_center[k] - p.head_size / 2 for p in heads) for k in range(3)]
    hi = [max(p.head_center[k] + p.head_size / 2 for p in heads) for k in range(3)]
    # centred on the still frame (Stand t=0, what portraitStill 1 - the default - shows); sized over the loop so an
    # animated portrait (portraitStill 0) keeps the head in frame
    base.head_center = (base.head_center if base.head_center is not None
                        else tuple(sum(p.head_center[k] for p in heads) / len(heads) for k in range(3)))
    base.head_size = max(max(b - a for a, b in zip(lo, hi)) * 0.85, max(p.head_size for p in heads))
    base.note = '; '.join(sorted(set(p.note for p in poses if p.note)))
    return base


def front_head(pose: Pose, share: float = 0.18) -> Pose:
    """Head = the front tip of the mesh (models face +X): the vertices in the front `share` of the body length,
    as a 10-90 percentile box x1.25. For beasts whose head bone is missing or sits on the body (rat: none,
    mine spider: body centre, undead warhorse: chest, void terror / fel beast: none)."""
    if not pose.verts:
        return pose
    # legs splay sideways (the mine spider's reach past its fangs): only the centreline counts as head
    ys = [v[1] for v in pose.verts]
    ymid = percentile(ys, 0.5)
    half = 0.2 * (percentile(ys, 0.98) - percentile(ys, 0.02))
    mid = [v for v in pose.verts if abs(v[1] - ymid) <= half]
    xs = [v[0] for v in mid]
    if not xs:
        return pose
    x0, x1 = min(xs), max(xs)
    pts = [v for v in mid if v[0] >= x1 - share * (x1 - x0)]
    if len(pts) < 8:
        return pose
    lo = [percentile([p[k] for p in pts], 0.10) for k in range(3)]
    hi = [percentile([p[k] for p in pts], 0.90) for k in range(3)]
    pose.head_center = tuple((a + b) / 2 for a, b in zip(lo, hi))
    pose.head_size = max(b - a for a, b in zip(lo, hi)) * 1.25
    pose.head_points = len(pts)
    pose.note = f'front head ({len(pts)} verts, front {share:.2f})'
    return pose


def fixed_head(pose: Pose, center: Tuple[float, float, float], size: float) -> Pose:
    """Head = a ball given by hand (model coordinates, Stand pose): for a model whose head is part of a body
    bone (the fel golem's face on its torso). The occlusion test counts the vertices inside the ball as head."""
    rad = size / 2
    idx = [k for k, p in enumerate(pose.verts) if math.dist(p, center) <= rad]
    pose.head_center, pose.head_size, pose.head_points = tuple(center), size, len(idx)
    pose.head_idx = frozenset(idx)
    pose.note = f'head set at {tuple(round(c, 2) for c in center)} size {size:g}'
    return pose
