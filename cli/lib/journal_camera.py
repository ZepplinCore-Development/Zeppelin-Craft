"""
ACF-248 Encounter Journal: how the journal's model panel sees each creature.

PlayerModel:SetCreature looks through the model's character-info camera (camera id 1) and Lua can read neither that
camera nor the mesh, so showing the whole body and moving and zooming it need numbers from the M2 the client loads.

Per creature entry: (distance, middle y, middle z, fov, max zoom, own, rise, zoom, y, z, zoom, y, z)
  middle    where the middle of the panel meets the plane of the model's turning axis (x = 0); the camera never moves,
            the model does
  distance  camera to that point
  fov       the camera's angle over the panel's DIAGONAL (GxuXformCreateProjection_SG)
  max zoom  the zoom at which the mesh, turned any way, comes near the camera (more would cut holes in it)
  own       1 = the model has a camera 1 the client accepts. 0 = the client's default camera (CGCharacterModelBase::ConfigureCamera).
  rise      how much further the model moves up for the same step on the panel, because the camera looks up or down
  zoom y z  the start view over a map (LOW), then in the panel of full height (FULL): the zoom at which the whole
            body shows, and the point of the model that belongs in the middle of the panel
  then only for a camera of the model's own whose far clip can cut the body off:
  far, reach, x y z    its far clip, the mesh's reach round the middle point, where it stands

The two cameras are not in the same units. A model's own camera is scaled with the model when it loads, so everything
is in model units and zoom 1 is the camera's own view, whatever the UI scale. The default camera is fixed in world
units (at (5.5556, 0, 2.4167), aimed at the middle of the header's bounding box, fov 0.5) while the model is drawn at
UI scale x screen factor: its zoom is world units per model unit, and ZepJournal.lua divides by that factor.
Most of the very large bosses have no camera 1: seen from 5.6 yards they fill the panel with skin (ACI-561).

Two things do not scale with the model, so ZepJournal.lua moves it along the line of sight instead of only shrinking it
(k times as large at k times the distance is the same picture):
  - particles are drawn in world units: Ragnaros at 1/40 stood in a white panel of his own full-size fire. A model
    without a camera of its own is drawn at its true size, further away; the default camera's far clip is 5000.
  - a camera's far clip: Kologarn's stands 97 units away with a far clip of 27.8, so nothing of him was drawn.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import struct
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

ZOOM_MIN, ZOOM_MAX = 1.5, 4.0      # the most a model may be zoomed in, of its start view: at least / at most
FAR_SHARE = 0.95                   # the mesh stays inside this share of the camera's far clip (ZepJournal.lua too)
NEAR_SHARE = 0.85                  # the mesh may come this share of the way to the camera
DEFAULT_CAMERA = (5.5555558, 0.0, 2.4166667)
DEFAULT_FOV = 0.5
FACING = 0.6                       # DEFAULT_FACING in ZepJournal.lua
PANEL_W, LOW, FULL = 280, 213, 426 # the panel in UI units: width, height over a map, height without one
EDGE, FOOT = 8, 20                 # kept free of the body, UI units: the sides and top; the foot (the mouse hint)
CACHE = Path('/workspace/project/logs/journal_camera_cache.json')   # measuring all models takes a minute; safe to delete
GLOW_SHARE = 0.3                   # from this share of the vertices on, a see-through part is the body itself (a slime, a ghost)

View = Tuple[float, ...]


def fit(points, pos, target, fov: float, w: float, h: float, top: float) -> Tuple[float, float, float]:
    """(zoom <= top, y, z): the start view that shows every point (n x 3, already turned to FACING)."""
    import numpy as np
    pos, target = np.array(pos, float), np.array(target, float)
    f = target - pos
    dist = float(np.linalg.norm(f))
    f /= dist
    r = np.cross(f, (0.0, 0.0, 1.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    ty = math.tan(fov / 2 / math.sqrt(1 + (w / h) ** 2))
    tx = ty * w / h
    x0, x1 = -1 + 2 * EDGE / w, 1 - 2 * EDGE / w
    y0, y1 = -1 + 2 * FOOT / h, 1 - 2 * EDGE / h

    def look(zoom, mid):
        """The points' box on the panel (-1..1), or None when one is at or behind the camera."""
        d = points * zoom + (0.0, target[1] - zoom * mid[0], target[2] - zoom * mid[1]) - pos
        depth = d @ f
        if depth.min() < 0.1 * dist:
            return None
        sx, sy = (d @ r) / depth / tx, (d @ u) / depth / ty
        return sx.min(), sx.max(), sy.min(), sy.max()

    def centred(zoom):
        mid = [float(points[:, 1].min() + points[:, 1].max()) / 2, float(points[:, 2].min() + points[:, 2].max()) / 2]
        for _ in range(12):
            box = look(zoom, mid)
            if box is None:
                return None
            ex = (box[0] + box[1]) / 2 - (x0 + x1) / 2
            ey = (box[2] + box[3]) / 2 - (y0 + y1) / 2
            ex, ey = max(-1.0, min(1.0, ex)), max(-1.0, min(1.0, ey))      # near the camera a full step overshoots
            mid[0] += ex * tx * dist / zoom * r[1]
            mid[1] += ey * ty * dist / zoom / max(u[2], 0.3)
            if abs(ex) + abs(ey) < 1e-3:
                break
        box = look(zoom, mid)
        ok = box and box[0] >= x0 - 0.01 and box[1] <= x1 + 0.01 and box[2] >= y0 - 0.01 and box[3] <= y1 + 0.01
        return mid if ok else None

    lo, hi = 0.0, top
    best = centred(top)
    if best:
        return top, best[0], best[1]
    for _ in range(24):
        z = (lo + hi) / 2
        mid = centred(z)
        if mid:
            lo, best = z, mid
        else:
            hi = z
    if not best:
        raise ValueError('no start view shows this model')
    return lo, best[0], best[1]


def body_vertices(d, skin: Optional[bytes], geosets: int, character: bool):
    """Indices of the vertices the panel draws as solid body, or None for all of them. Glow sheets, light rays and
    parts at alpha 0 reach far past the body (Kil'jaeden's by three times) and would make it start tiny."""
    import numpy as np
    from lib import portrait_render as pr
    if not skin:
        return None
    idx, tri, subs, batches = pr.skin_data(skin)
    ids = [s[0] for s in subs]
    show = pr.character_geoset_filter(ids) if character else pr.geoset_filter(geosets, ids)
    tr = pr.Track(d, pr.stand_sequence(d), None)
    u = struct.unpack_from
    (nmat, omat), (ncol, ocol), (nw, ow), (nwc, owc) = (u('<II', d, k) for k in (0x70, 0x48, 0x58, 0x90))
    solid, blended, glow = set(), set(), set()     # opaque or cut out; alpha blended; added light
    for b in batches:
        if b['sub'] >= len(subs) or not show(subs[b['sub']][0]) or b['layer'] > 0:
            continue
        mode = u('<HH', d, omat + 4 * b['mat'])[1] if b['mat'] < nmat else 0
        alpha = 1.0
        wi = u('<H', d, owc + 2 * b['wcombo'])[0] if b['wcombo'] < nwc else nw
        for at in ([ow + 20 * wi] if wi < nw else []) + ([ocol + 40 * b['color'] + 20] if 0 <= b['color'] < ncol else []):
            a = tr.first(at, '<h')
            alpha *= max(a[0], 0) / 32767 if a else 1.0
        if alpha > 0.02:
            _sid, start, count = subs[b['sub']]
            (solid if mode in (0, 1) else blended if mode == 2 else glow).update(idx[tri[start:start + count]].tolist())
    # a slime's puddle is alpha blended and nearly half of it; a light sheet or shadow is a small part
    if len(blended) >= GLOW_SHARE * len(solid | blended):
        solid |= blended
    if len(solid) < GLOW_SHARE * len(solid | blended | glow):
        solid |= blended | glow
    return np.array(sorted(solid), int) if solid else None


def view_of(data: bytes, anim_loader=None, skin: Optional[bytes] = None, geosets: int = 0,
            character: bool = False) -> Optional[View]:
    import numpy as np
    from lib import portrait_camera as pc
    mf, verts = pc.decode(data)
    if mf.error or not verts:
        return None
    d = pc._body(data)
    n, ofs = struct.unpack_from('<II', d, 0x118)       # camera lookup by id
    idx = struct.unpack_from('<h', d, ofs + 2)[0] if n > 1 else -1
    # CM2Model stops making cameras at the first one with a bad angle or clip range (several HD models have such)
    good = next((i for i, c in enumerate(mf.cameras) if not 0 < c.fov < math.pi or c.far <= c.near), len(mf.cameras))
    own = 0 <= idx < good
    clip = ()
    if own:
        cam = mf.cameras[idx]
        pos, target, fov = cam.pos, cam.target, cam.fov
    else:
        pos, fov = DEFAULT_CAMERA, DEFAULT_FOV
        box = struct.unpack_from('<6f', d, 0xA0)
        target = tuple((box[k] + box[k + 3]) / 2 for k in range(3))
    if math.dist(pos, target) < 1e-3 or not 0.01 < fov < 3.1 or pos[0] - target[0] < 1e-3:
        return None
    # carry the target along the line of sight to the turning axis: that is where the body is, near or far
    k = pos[0] / (pos[0] - target[0])
    level = math.hypot(pos[0] - target[0], pos[1] - target[1]) / math.dist(pos, target)
    target = tuple(pos[i] + (target[i] - pos[i]) * k for i in range(3))
    dist = math.dist(pos, target)
    # the body as it stands (Stand, two moments), not the mesh's rest pose: Ragnaros rests 50 yards tall
    pts = [np.array(pc.stand_pose(data, anim_loader, t).verts, float) for t in (0.0, 0.5)]
    every = pts
    body = body_vertices(d, skin, geosets, character)
    pts = np.concatenate(pts if body is None else [p[body] for p in pts])
    # the 95th percentile of the vertices' distance from the turning axis: one long tail does not decide it
    radius = float(np.percentile(np.hypot(pts[:, 0], pts[:, 1]), 95))
    c, s = math.cos(FACING), math.sin(FACING)
    turned = np.stack([pts[:, 0] * c - pts[:, 1] * s, pts[:, 0] * s + pts[:, 1] * c, pts[:, 2]], axis=1)
    top = 1.0 if own else 4.0                          # an own camera's view is never closer than it was made
    low, full = (fit(turned, pos, target, fov, PANEL_W, h, top) for h in (LOW, FULL))
    near = NEAR_SHARE * math.hypot(pos[0], pos[1]) / radius if radius > 1e-3 else ZOOM_MAX * full[0]
    most = max(ZOOM_MIN * max(low[0], full[0]), min(ZOOM_MAX * max(low[0], full[0]), near))
    if own:
        middle = (0.0, full[1], full[2])
        reach = max(float(np.linalg.norm(p - middle, axis=1).max()) for p in every)
        if dist + reach * most > FAR_SHARE * cam.far:
            clip = (cam.far, reach, *pos)
    return tuple(float(x) for x in (dist, target[1], target[2], fov, most, own, 1 / level, *low, *full, *clip))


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
    path = {r['id']: (r['model_path'], r['geosets'] or 0) for r in db.d(
        'SELECT i.id, i.creature_geoset_data geosets, m.model_path FROM creaturedisplayinfo i JOIN creaturemodeldata m ON m.id = i.model_id')}
    ours = _winning_m2_files()

    def loader(m2):
        """Stand's keys, when the model keeps them in an .anim file beside it."""
        def load(anim, variation):
            a = f'{m2[:-3]}{anim:04d}-{variation:02d}.anim'
            f = ours[a][1] if a in ours else stock_asset(a)
            return Path(f).read_bytes() if f else None
        return load
    out: Dict[int, View] = {}
    seen: Dict[tuple, Optional[View]] = {}
    code = b''.join((Path(__file__).parent / n).read_bytes()
                    for n in ('journal_camera.py', 'portrait_camera.py', 'portrait_render.py'))
    code = hashlib.md5(code).hexdigest()               # a change to the measuring drops every kept view
    try:
        kept = json.loads(CACHE.read_text())
        kept = kept['views'] if kept['code'] == code else {}
    except (OSError, ValueError, KeyError):
        kept = {}
    fresh = {}

    def stamp(f):
        return [str(f), f.stat().st_size, f.stat().st_mtime_ns] if f else None

    skins = _winning_m2_files(('.skin',))
    for e in ids:
        p, geosets = path.get(display.get(e), (None, 0))
        if not p:
            continue
        p = norm(re.sub(r'\.(mdx|mdl)$', '.m2', p, flags=re.I))
        key = (p, geosets)
        if key not in seen:
            k = p[:-3] + '00.skin'
            skin = skins[k][1] if k in skins else stock_asset(k)
            f = ours[p][1] if p in ours else stock_asset(p)
            f, skin = (Path(x) if x else None for x in (f, skin))
            name = json.dumps([stamp(f), stamp(skin), geosets])
            if name in kept:
                v = kept[name]
            else:
                v = view_of(f.read_bytes(), loader(p), skin.read_bytes() if skin else None, geosets,
                            p.startswith('character/')) if f else None
            fresh[name] = v
            seen[key] = tuple(v) if v else None
            if seen[key] is None and report is not None:
                report.append(f'  no camera for the model panel: {p} (creature {e})')
        if seen[key]:
            out[e] = seen[key]
    if any(k not in kept for k in fresh):
        try:
            tmp = CACHE.with_name(f'{CACHE.name}.{os.getpid()}')
            tmp.write_text(json.dumps({'code': code, 'views': {**kept, **fresh}}))
            tmp.replace(CACHE)
        except OSError:
            pass                                       # no cache: the next run measures again
    return out
