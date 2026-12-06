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
        if n_lk:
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
