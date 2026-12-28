"""
ACF-248 Encounter Journal: how the journal's model panel sees each creature.

PlayerModel:SetCreature looks through the model's character-info camera (camera id 1) and Lua can read neither that
camera nor the mesh, so moving and zooming a model needs numbers from the M2 the client loads. Without them a drag
that suits a murloc hardly moves Ragnaros, and a zoom (SetModelScale) grows the model out of its feet.

Per creature entry: (distance, target y, target z, fov, max zoom)
  distance  camera to target, in model units
  target    the point in the middle of the panel; the zoom keeps it there
  fov       the camera's angle over the panel's DIAGONAL (GxuXformCreateProjection_SG)
  max zoom  the scale at which the mesh, turned any way, comes near the camera (more would cut holes in it)

A model without camera 1 gets the client's own default (CGCharacterModelBase::ConfigureCamera): camera at
(5.5556, 0, 2.4167) aimed at the middle of the bounding box.
"""

from __future__ import annotations

import math
import re
import struct
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ZOOM_MIN, ZOOM_MAX = 1.5, 4.0      # the most a model may be zoomed in: at least / at most
NEAR_SHARE = 0.85                  # the mesh may come this share of the way to the camera
FALLBACK_CAMERA = (5.5555558, 0.0, 2.4166667)
FALLBACK_FOV = math.pi / 4

View = Tuple[float, float, float, float, float]


def view_of(data: bytes) -> Optional[View]:
    from lib import portrait_camera as pc
    mf, verts = pc.decode(data)
    if mf.error or not verts:
        return None
    d = pc._body(data)
    n, ofs = struct.unpack_from('<II', d, 0x118)       # camera lookup by id
    idx = struct.unpack_from('<h', d, ofs + 2)[0] if n > 1 else -1
    if 0 <= idx < len(mf.cameras):
        cam = mf.cameras[idx]
        pos, target, fov = cam.pos, cam.target, cam.fov
    else:
        pos, fov = FALLBACK_CAMERA, FALLBACK_FOV
        target = tuple((min(v[k] for v in verts) + max(v[k] for v in verts)) / 2 for k in range(3))
    dist = math.dist(pos, target)
    if dist < 1e-3 or not 0.01 < fov < 3.1:
        return None
    # the 95th percentile of the vertices' distance from the turning axis: one long tail does not decide it
    radius = pc.percentile([math.hypot(v[0], v[1]) for v in verts], 0.95)
    zoom = NEAR_SHARE * math.hypot(pos[0], pos[1]) / radius if radius > 1e-3 else ZOOM_MAX
    return dist, target[1], target[2], fov, max(ZOOM_MIN, min(ZOOM_MAX, zoom))


def views(db, entries: Iterable[int], report: Optional[List[str]] = None) -> Dict[int, View]:
    """creature entry -> View, from the M2 of its first display (what SetCreature draws)."""
    from commands.model import _winning_m2_files
    from lib.model_sources import norm, stock_asset
    ids = sorted({int(e) for e in entries if e})
    if not ids:
        return {}
    display = {r['CreatureID']: r['CreatureDisplayID'] for r in db.w(
        f"SELECT CreatureID, CreatureDisplayID FROM creature_template_model WHERE CreatureID IN "
        f"({','.join(map(str, ids))}) ORDER BY CreatureID, Idx DESC")}         # the lowest Idx is read last and stays
    path = {r['id']: r['model_path'] for r in db.d(
        'SELECT i.id, m.model_path FROM creaturedisplayinfo i JOIN creaturemodeldata m ON m.id = i.model_id')}
    ours = _winning_m2_files()
    out: Dict[int, View] = {}
    seen: Dict[str, Optional[View]] = {}
    for e in ids:
        p = path.get(display.get(e))
        if not p:
            continue
        p = norm(re.sub(r'\.(mdx|mdl)$', '.m2', p, flags=re.I))
        if p not in seen:
            f = ours[p][1] if p in ours else stock_asset(p)
            seen[p] = view_of(Path(f).read_bytes()) if f else None
            if seen[p] is None and report is not None:
                report.append(f'  no camera for the model panel: {p} (creature {e})')
        if seen[p]:
            out[e] = seen[p]
    return out
