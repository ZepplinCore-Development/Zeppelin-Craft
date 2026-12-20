"""Find DEAD ZONES in a zone: open, walkable outdoor patches with no creature spawns and no patrol
paths, and pick spots to fill them (ACF-170; first use ACF-149 hunter pet families).

Used by `zep world terrain deadzones` and `deadzones-fill`.

1. Sample grid (`step`, default 8.33 yd = a quarter ADT chunk) over the zone. A cell is WALKABLE when
   - the server .map area grid puts it in the zone (zone + sub-areas; creature.zoneId is 0 here),
   - it has server ground (a terrain hole = WMO floor: out),
   - no liquid over the ground (server .map liquid section, AC GetLiquidData),
   - mmap_query puts it ON_MESH, <= 3 yd away, slope <= max_slope, and the navmesh z is within
     NAV_TOL of the heightmap (well above = a WMO floor / bridge / roof, well under = a cave).
2. Blocked cells (not counted as open ground):
   - TOWNS: friendly creatures (FactionTemplate friendly to Alliance or Horde) with an npcflag or the
     guard extra flag, each with a radius (innkeeper / flight master / guard: TOWN_BIG, other
     service NPC: TOWN_NPC, plain friendly: TOWN_PLAIN). A sub-area (not the zone itself) holding an
     innkeeper, a flight master or >= 3 friendly service NPCs, no more other creatures than friendly
     ones, and at most TOWN_AREA_MAX of ground is blocked whole.
   - ROADS (`roads=True`): ADT ground texture layers (see road_raster): named road textures (road,
     cobble, brick, street, paved, path...) plus thin, long strips of plain dirt textures (dirt
     tracks), then buffered by `road_buffer` yd.
3. Occupants: every creature spawn (critters only with `critters=True`), its wander_distance added;
   waypoint_data paths (creature_addon / creature_template_addon), SAI `waypoints` and
   `script_waypoint` legs, densified every 4 yd; gameobjects that matter (quest givers, chests,
   herbs, ore, goobers: types 2 3 10) at the smaller `go_radius`.
4. R(cell) = min(distance to the nearest occupant, distance to the nearest blocked cell) = radius of
   the largest empty open circle centred there. Dead cells = R >= `clearance`; clusters = 8-connected
   dead cells; a cluster is kept when its largest R >= `min_radius`. Ranked by that radius.
   REACHABLE = a COMPLETE mmap path from the centre to one of the 4 nearest non-critter spawns in the
   zone (sealed plateaus and unused map edges fail it); fill skips unreachable clusters.
   Blocked components of <= SMALL_HOLE cells (a tree or rock the navmesh cuts out) do not count as
   walls.
5. Level band per cluster: levels of the nearest LEVEL_N hostile / neutral non-critter, non-service
   creatures within LEVEL_RANGE yd of the centre.
"""
import json
import math
import re
import struct
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from lib.display_reach import _q
from lib.terrain_reader import MapHeightReader, INVALID_HEIGHT

CRAFT = Path(__file__).resolve().parents[2]
DATA_MAPS = CRAFT.parent / 'data' / 'maps'
DATA_MMAPS = CRAFT.parent / 'data' / 'mmaps'
MMAP_QUERY = CRAFT / 'cli' / 'lib' / 'navmesh_checker' / 'mmap_query'
SPAWN_ID_MAX = 0xFFFFFF

TILE = 533.33333
CHUNK = TILE / 16
MAP_HALF = 17066.666015625
ROAD_RES = CHUNK / 16                         # 2.08 yd road raster

ROAD_TEX = re.compile(r'road|cobble|brick|street|paved|flagstone|pavement|(?<![a-z])path', re.I)
ROAD_WEIGHT = 0.5
ROAD_MIN_SPAN = 25.0
TRACK_TEX = re.compile(r'dirt|gravel|trail', re.I)       # dirt-track candidates (thin + long only)
TRACK_SKIP = re.compile(r'rock|grass|moss|sand|shore|mud|crack|underwater', re.I)
TRACK_OPEN, TRACK_SPAN, TRACK_ELONG = 3, 80.0, 25.0
NAV_TOL = 2.5
SMALL_HOLE = 3
TOWN_BIG, TOWN_NPC, TOWN_PLAIN = 70.0, 40.0, 20.0
TOWN_AREA_MAX = 100000.0                    # a bigger sub-area (a lake, a valley) is never a town whole
NPC_INNKEEPER, NPC_FLIGHT = 0x10000, 0x2000
EXTRA_GUARD = 0x8000
GO_TYPES = (2, 3, 10)
LEVEL_N, LEVEL_RANGE = 10, 300.0
WP_STEP = 4.0

# PNG colours
C_VOID, C_WATER, C_STEEP, C_OPEN = (18, 18, 22), (40, 70, 140), (70, 64, 60), (52, 92, 52)
C_TOWN, C_ROAD, C_ROADBUF = (200, 130, 40), (230, 210, 120), (120, 112, 74)
C_DEAD, C_SPAWN, C_WP, C_GO, C_FILL = (150, 230, 150), (230, 50, 50), (220, 80, 220), (60, 210, 230), (255, 255, 255)


# --------------------------------------------------------------------------------------------------
# server liquid (AC GridTerrainData::LoadLiquidData / GetLiquidData)
# --------------------------------------------------------------------------------------------------
class Liquid:
    NO_TYPE, NO_HEIGHT = 0x1, 0x2

    def __init__(self, reader: MapHeightReader):
        self.reader, self.cache = reader, {}

    def _grid(self, m, gx, gy):
        k = (m, gx, gy)
        if k not in self.cache:
            p = Path(self.reader.get_grid_file(m, gx, gy))
            self.cache[k] = None
            if p.exists():
                d = p.read_bytes()
                off = struct.unpack_from('<11I', d, 0)[7]
                if off:
                    self.cache[k] = (d, off) + struct.unpack_from('<IBBHBBBBf', d, off)
        return self.cache[k]

    def level(self, m, x, y):
        """Liquid surface z at (x, y), or None."""
        gx, gy = self.reader.world_to_grid(x, y)[:2]
        g = self._grid(m, gx, gy)
        if g is None:
            return None
        d, off, _fc, flags, lflags, _lt, offx, offy, w, h, level = g
        p = off + 16
        xi = int(128 * (32 - x / TILE)) & 127
        yi = int(128 * (32 - y / TILE)) & 127
        cf = lflags
        if not flags & self.NO_TYPE:
            cf = d[p + 512 + (xi >> 3) * 16 + (yi >> 3)]
            p += 512 + 256
        if not cf:
            return None
        if not flags & self.NO_HEIGHT:
            cx, cy = xi - offy, yi - offx
            if not (0 <= cx < h and 0 <= cy < w):
                return None
            level = struct.unpack_from('<f', d, p + 4 * (cx * w + cy))[0]
        return level


# --------------------------------------------------------------------------------------------------
# roads from ADT texture layers
# --------------------------------------------------------------------------------------------------
def _alpha(mc, ofs_alpha, layer_ofs, flags, big):
    """64x64 float alpha of one MCLY layer (0..1)."""
    base = ofs_alpha + layer_ofs
    if flags & 0x200:                                   # RLE compressed (big alpha only)
        out, p = bytearray(), base
        while len(out) < 4096 and p < len(mc):
            b = mc[p]
            p += 1
            n = b & 0x7F
            if b & 0x80:
                out += bytes([mc[p]]) * n
                p += 1
            else:
                out += mc[p:p + n]
                p += n
        a = np.frombuffer(bytes(out[:4096]).ljust(4096, b'\0'), np.uint8).astype(np.float32) / 255
    elif big:
        a = np.frombuffer(bytes(mc[base:base + 4096]).ljust(4096, b'\0'), np.uint8).astype(np.float32) / 255
    else:
        raw = np.frombuffer(bytes(mc[base:base + 2048]).ljust(2048, b'\0'), np.uint8)
        a = np.empty(4096, np.float32)
        a[0::2], a[1::2] = (raw & 0xF) / 15, (raw >> 4) / 15
    return a.reshape(64, 64)


def _base(t):
    return re.split(r'[\\/]', t)[-1].lower()


def road_raster(files, map_dir, map_id, box, pattern=ROAD_TEX, tracks=TRACK_TEX):
    """Road mask over box (x0, y0, x1, y1) at ROAD_RES (2.08 yd).

    Two sources, both from the ADT texture layers as the client blends them (layer k shows
    a_k x prod(1 - a_j) of the layers drawn over it, pooled 4x4 texels):
      - NAMED roads: textures matching `pattern`, summed; weight >= ROAD_WEIGHT, patches >= ROAD_MIN_SPAN.
      - DIRT TRACKS: each texture matching `tracks` (and not TRACK_SKIP) on its own; weight >= ROAD_WEIGHT,
        the parts narrower than ~2 x TRACK_OPEN cells (mask minus its opening), kept when a piece spans
        >= TRACK_SPAN yd and is elongated (span^2 / area >= TRACK_ELONG). Redridge's Lakeridge Highway
        is plain redridgedirtbase.blp: only this finds it. Fringes of dirt patches are branchy, not long.
    Returns (mask bool [R, C], origin (R0, C0) in global raster units, Counter source -> road cells).
    Global raster index: R = (MAP_HALF - x) / ROAD_RES, C = (MAP_HALF - y) / ROAD_RES."""
    from lib.adt_placement import AdtFile
    x0, y0, x1, y1 = box
    R0, R1 = int((MAP_HALF - x1) / ROAD_RES), int((MAP_HALF - x0) / ROAD_RES) + 1
    C0, C1 = int((MAP_HALF - y1) / ROAD_RES), int((MAP_HALF - y0) / ROAD_RES) + 1
    shape = (R1 - R0, C1 - C0)
    weight = np.zeros(shape, np.float32)
    owner = np.full(shape, -1, np.int32)
    track = {}                                          # texture -> uint8 weight raster
    names, counts = [], Counter()
    wdt = files.find(f'WORLD/MAPS/{map_dir}/{map_dir}.WDT')
    big = True
    if wdt:
        d = wdt.read_bytes()
        i = d.find(b'DHPM')
        big = i < 0 or bool(struct.unpack_from('<I', d, i + 8)[0] & 0x4)
    for tx in range(int(32 - y1 / TILE), int(32 - y0 / TILE) + 1):
        for ty in range(int(32 - x1 / TILE), int(32 - x0 / TILE) + 1):
            p = files.find(f'WORLD/MAPS/{map_dir}/{map_dir}_{tx}_{ty}.ADT')
            if p is None:
                continue
            a = AdtFile(p.read_bytes())
            tex = [_base(t) for t in a._names('MTEX')]
            road_ids = {i for i, t in enumerate(tex) if pattern.search(t)}
            track_ids = {i for i, t in enumerate(tex) if tracks is not None and i not in road_ids
                         and tracks.search(t) and not TRACK_SKIP.search(t)}
            if not road_ids and not track_ids:
                continue
            for mc in a.mcnks():
                n = struct.unpack_from('<I', mc, 0x0C)[0]
                ofs_ly, ofs_al = struct.unpack_from('<I', mc, 0x1C)[0], struct.unpack_from('<I', mc, 0x24)[0]
                ly = [struct.unpack_from('<IIIi', mc, ofs_ly + k * 16) for k in range(n)]
                if not any(t in road_ids or t in track_ids for t, *_ in ly):
                    continue
                px, py = struct.unpack_from('<2f', mc, 0x68)
                r0 = int(round((MAP_HALF - px) / ROAD_RES)) - R0
                c0 = int(round((MAP_HALF - py) / ROAD_RES)) - C0
                rr = slice(max(r0, 0), max(min(r0 + 16, shape[0]), 0))
                cc = slice(max(c0, 0), max(min(c0 + 16, shape[1]), 0))
                if rr.stop <= rr.start or cc.stop <= cc.start:
                    continue
                sr, sc = slice(rr.start - r0, rr.stop - r0), slice(cc.start - c0, cc.stop - c0)
                al = [np.ones((64, 64), np.float32)] + [
                    _alpha(mc, ofs_al, o, f, big) if f & 0x100 else np.zeros((64, 64), np.float32)
                    for _t, f, o, _e in ly[1:]]
                vis, cover = [None] * n, np.zeros((64, 64), np.float32)
                for k in range(n - 1, -1, -1):          # top layer first
                    vis[k] = al[k] * (1 - cover)
                    cover = cover + vis[k]
                pool = lambda v: v.reshape(16, 4, 16, 4).mean(axis=(1, 3))
                for k, (t, *_r) in enumerate(ly):
                    if t in track_ids:
                        r = track.setdefault(tex[t], np.zeros(shape, np.uint8))
                        r[rr, cc] = np.maximum(r[rr, cc], (pool(vis[k])[sr, sc] * 255).astype(np.uint8))
                if not any(t in road_ids for t, *_ in ly):
                    continue
                road = np.zeros((64, 64), np.float32)
                best = np.zeros((64, 64), np.float32)
                bestk = np.full((64, 64), -1, np.int32)
                for k, (t, *_r) in enumerate(ly):
                    if t in road_ids:
                        road += vis[k]
                        upd = vis[k] > best
                        best[upd], bestk[upd] = vis[k][upd], t
                pooled = pool(road)
                weight[rr, cc] = np.maximum(weight[rr, cc], pooled[sr, sc])
                ow = bestk.reshape(16, 4, 16, 4)[:, 0, :, 0][sr, sc]
                key = [tex[t] if t >= 0 else '(blend)' for t in ow.ravel()]
                idx = np.array([names.index(k) if k in names else (names.append(k) or len(names) - 1)
                                for k in key], np.int32).reshape(ow.shape)
                owner[rr, cc] = np.where(pooled[sr, sc] >= ROAD_WEIGHT, idx, owner[rr, cc])
    mask = weight >= ROAD_WEIGHT
    lab, nlab = ndimage.label(mask, structure=np.ones((3, 3)))
    for i, sl in enumerate(ndimage.find_objects(lab) if nlab else [], 1):
        if max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) * ROAD_RES < ROAD_MIN_SPAN:
            mask[sl][lab[sl] == i] = False
    for i in owner[mask]:
        counts[names[i] if i >= 0 else '(blend)'] += 1
    cross = ndimage.generate_binary_structure(2, 1)
    for t, r in track.items():
        m = r >= int(ROAD_WEIGHT * 255)
        thin = m & ~ndimage.binary_opening(m, structure=cross, iterations=TRACK_OPEN)
        lab, nlab = ndimage.label(thin, structure=np.ones((3, 3)))
        for i, sl in enumerate(ndimage.find_objects(lab) if nlab else [], 1):
            piece = lab[sl] == i
            span = max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start)
            if span * ROAD_RES >= TRACK_SPAN and span * span / piece.sum() >= TRACK_ELONG:
                new = piece & ~mask[sl]
                mask[sl] |= piece
                counts[f'track {t}'] += int(new.sum())
    return mask, (R0, C0), counts


# --------------------------------------------------------------------------------------------------
# DB loaders
# --------------------------------------------------------------------------------------------------
def _factions():
    """FactionTemplate id -> 'friendly' (to Alliance or Horde players) | 'hostile' | 'neutral'."""
    out = {}
    for r in _q('SELECT id, faction_group, friend_group, enemy_group FROM factiontemplate', dbc=True):
        i, fg, fr, en = (int(v) for v in r[:4])
        if fg & 6 or fr & 7:
            out[i] = 'friendly'
        elif en & 7 or fg & 8:
            out[i] = 'hostile'
        else:
            out[i] = 'neutral'
    return out


def load_creatures(map_id, box):
    x0, y0, x1, y1 = box
    rows = _q('SELECT c.guid, c.id, c.position_x, c.position_y, c.position_z, c.wander_distance, ct.faction, '
              'ct.npcflag, ct.flags_extra, ct.type, ct.minlevel, ct.maxlevel, c.MovementType, '
              'ct.name FROM creature c JOIN creature_template ct ON ct.entry = c.id '
              f'WHERE c.map = {int(map_id)} AND c.position_x BETWEEN {x0} AND {x1} '
              f'AND c.position_y BETWEEN {y0} AND {y1}')
    fac = _factions()
    out = []
    for r in rows:
        out.append({'guid': int(r[0]), 'entry': int(r[1]), 'x': float(r[2]), 'y': float(r[3]), 'z': float(r[4]),
                    'wander': float(r[5]) if int(r[12]) == 1 else 0.0, 'side': fac.get(int(r[6]), 'neutral'),
                    'npcflag': int(r[7]), 'extra': int(r[8]), 'type': int(r[9]),
                    'lvl': (int(r[10]), int(r[11])), 'name': r[13] if len(r) > 13 else ''})
    return out


def _densify(pts, step=WP_STEP):
    out = []
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if d > 400:                                     # teleport / other map coords: not a walked leg
            out.append(a)
            continue
        n = max(1, int(d / step))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out + pts[-1:]


def load_paths(map_id, box):
    """Patrol points (densified legs) of every path with a point inside box."""
    x0, y0, x1, y1 = box
    inb = lambda px, py: f'{px} BETWEEN {x0} AND {x1} AND {py} BETWEEN {y0} AND {y1}'
    paths = defaultdict(list)
    ids = {int(r[0]) for r in _q('SELECT ca.path_id FROM creature_addon ca JOIN creature c ON c.guid = ca.guid '
                                 f'WHERE c.map = {int(map_id)} AND ca.path_id > 0')}
    ids |= {int(r[0]) for r in _q('SELECT DISTINCT cta.path_id FROM creature_template_addon cta JOIN creature c '
                                  f'ON c.id = cta.entry WHERE c.map = {int(map_id)} AND cta.path_id > 0')}
    sql = [
        ('wp', 'SELECT id, point, position_x, position_y FROM waypoint_data WHERE '
               f'{inb("position_x", "position_y")} ORDER BY id, point'),
        ('sai', 'SELECT entry, pointid, position_x, position_y FROM waypoints WHERE '
                f'{inb("position_x", "position_y")} ORDER BY entry, pointid'),
        ('esc', 'SELECT entry, pointid, location_x, location_y FROM script_waypoint WHERE '
                f'{inb("location_x", "location_y")} ORDER BY entry, pointid'),
    ]
    for tag, s in sql:
        for r in _q(s):
            if tag == 'wp' and int(r[0]) not in ids:
                continue
            paths[(tag, int(r[0]))].append((float(r[2]), float(r[3])))
    pts = []
    for p in paths.values():
        pts += _densify(p)
    return pts, len(paths)


def load_gameobjects(map_id, box):
    x0, y0, x1, y1 = box
    return [(float(r[0]), float(r[1])) for r in _q(
        'SELECT g.position_x, g.position_y FROM gameobject g JOIN gameobject_template t ON t.entry = g.id '
        f'WHERE g.map = {int(map_id)} AND t.type IN ({",".join(map(str, GO_TYPES))}) '
        f'AND g.position_x BETWEEN {x0} AND {x1} AND g.position_y BETWEEN {y0} AND {y1}')]


def area_names(ids):
    if not ids:
        return {}
    return {int(r[0]): r[1] for r in _q(f'SELECT id, name_enus FROM areatable WHERE id IN '
                                       f'({",".join(map(str, ids))})', dbc=True)}


# --------------------------------------------------------------------------------------------------
# navmesh
# --------------------------------------------------------------------------------------------------
def _mesh(map_id, pts):
    """[(x, y, z)] -> [(on_mesh, mx, my, mz, slope)] via one batched mmap_query run."""
    inp = ''.join(f'{map_id} {x:.2f} {y:.2f} {z + 0.5:.2f}\n' for x, y, z in pts) + 'QUIT\n'
    res = subprocess.run([str(MMAP_QUERY), str(DATA_MMAPS)], input=inp, capture_output=True, text=True,
                         timeout=3600)
    out = []
    for ln in res.stdout.splitlines():
        f = ln.split()
        if len(f) < 11:
            out.append((False, 0, 0, 0, 90))
            continue
        out.append((f[4] == 'ON_MESH', float(f[7]), float(f[8]), float(f[9]), float(f[10])))
    return out + [(False, 0, 0, 0, 90)] * (len(pts) - len(out))


def reachable(map_id, src, targets):
    """True when mmap_query finds a COMPLETE path from src to any of targets [(x, y, z)]."""
    q = subprocess.Popen([str(MMAP_QUERY), str(DATA_MMAPS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)
    try:
        for d in targets:
            q.stdin.write(f'PATH {map_id} {src[0]:.2f} {src[1]:.2f} {src[2]:.2f} {d[0]:.2f} {d[1]:.2f} {d[2]:.2f}\n')
            q.stdin.flush()
            f = q.stdout.readline().split()
            if len(f) >= 2 and f[1] == 'COMPLETE':
                return True
        return False
    finally:
        q.stdin.write('QUIT\n')
        q.stdin.close()
        q.wait()


def paths_ok(map_id, src, dsts):
    """PATH COMPLETE from src to each dst (list of bools)."""
    q = subprocess.Popen([str(MMAP_QUERY), str(DATA_MMAPS)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)
    ok = []
    try:
        for d in dsts:
            q.stdin.write(f'PATH {map_id} {src[0]:.2f} {src[1]:.2f} {src[2]:.2f} {d[0]:.2f} {d[1]:.2f} {d[2]:.2f}\n')
            q.stdin.flush()
            f = q.stdout.readline().split()
            if len(f) < 3 or f[1] != 'COMPLETE':
                ok.append(False)
                continue
            n = int(f[2])
            pts = [tuple(map(float, f[3 + 3 * j:6 + 3 * j])) for j in range(n)]
            length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            ok.append(length <= 2.5 * max(math.dist(src[:2], d[:2]), 1.0))
    finally:
        q.stdin.write('QUIT\n')
        q.stdin.close()
        q.wait()
    return ok


# --------------------------------------------------------------------------------------------------
# scan
# --------------------------------------------------------------------------------------------------
def scan(map_id, area_ids, box, zone_id, files=None, map_dir=None, step=CHUNK / 4, min_radius=40.0,
         clearance=25.0, max_slope=35.0, roads=True, road_buffer=15.0, go_radius=12.0, critters=False,
         log=print):
    """Grid, masks, occupants and ranked clusters of one zone. See the module docstring."""
    x0, y0, x1, y1 = box
    hm = MapHeightReader(DATA_MAPS)
    liq = Liquid(hm)
    xs = np.arange(x1, x0, -step)                       # rows: north (max x) first
    ys = np.arange(y1, y0, -step)                       # cols: west (max y) first
    R, C = len(xs), len(ys)
    area = np.zeros((R, C), np.int32)
    ground = np.full((R, C), np.nan, np.float32)
    water = np.zeros((R, C), bool)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            a = hm.get_area(map_id, x, y)
            if a not in area_ids:
                continue
            area[i, j] = a
            h = hm.get_height(map_id, x, y)
            if h == INVALID_HEIGHT:
                continue
            ground[i, j] = h
            lv = liq.level(map_id, x, y)
            if lv is not None and lv > h + 0.3:
                water[i, j] = True
    inzone = area > 0
    probe = np.argwhere(inzone & ~np.isnan(ground) & ~water)
    log(f'  grid {R}x{C} at {step:.2f} yd, {int(inzone.sum())} cells in zone, {len(probe)} dry -> navmesh')
    mesh = _mesh(map_id, [(xs[i], ys[j], float(ground[i, j])) for i, j in probe])
    walk = np.zeros((R, C), bool)
    steep = np.zeros((R, C), bool)
    for (i, j), (on, mx, my, mz, sl) in zip(probe, mesh):
        if on and math.hypot(mx - xs[i], my - ys[j]) <= 3.0 and abs(mz - ground[i, j]) <= NAV_TOL:
            if sl <= max_slope:
                walk[i, j] = True
            else:
                steep[i, j] = True
        else:
            steep[i, j] = True                          # off-mesh / WMO floor / cave: not open ground

    pad = 120.0
    cbox = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    crs = load_creatures(map_id, cbox)
    paths, npaths = load_paths(map_id, cbox)
    gos = load_gameobjects(map_id, cbox)

    def cell(x, y):
        return int(round((x1 - x) / step)), int(round((y1 - y) / step))

    # towns
    town = np.zeros((R, C), bool)
    town_src = []
    hub = defaultdict(lambda: [0, 0, 0, 0])             # sub-area -> [inn/flight, service, friendly, other]
    for c in crs:
        if c['type'] == 8:
            continue
        a = hm.get_area(map_id, c['x'], c['y'])
        if a not in area_ids or a == zone_id:
            continue
        serve = c['side'] == 'friendly' or (c['side'] == 'neutral' and c['npcflag'])
        hub[a][2 if serve else 3] += 1
        if serve:
            hub[a][0] += bool(c['npcflag'] & (NPC_INNKEEPER | NPC_FLIGHT))
            hub[a][1] += bool(c['npcflag'])
    for c in crs:
        if c['side'] == 'hostile' or c['type'] == 8 or not (c['side'] == 'friendly' or c['npcflag'] or
                                                            c['extra'] & EXTRA_GUARD):
            continue
        big = c['npcflag'] & (NPC_INNKEEPER | NPC_FLIGHT) or c['extra'] & EXTRA_GUARD
        town_src.append((c['x'], c['y'], TOWN_BIG if big else TOWN_NPC if c['npcflag'] else TOWN_PLAIN))
    # a whole sub-area is a town only when its hub NPCs outnumber everything else there (Lake Everstill
    # holds Lakeshire's fishermen but is a murloc lake)
    cells = Counter(area[inzone].tolist())
    town_areas = {a for a, (b, sv, fr, ot) in hub.items()
                  if (b or sv >= 3) and fr >= ot and cells.get(a, 0) * step * step <= TOWN_AREA_MAX}
    for a in town_areas:
        town |= area == a
    gx, gy = np.meshgrid(xs, ys, indexing='ij')
    if town_src:
        t = cKDTree(np.c_[[s[0] for s in town_src], [s[1] for s in town_src]])
        rad = np.array([s[2] for s in town_src])
        pts = np.c_[gx.ravel(), gy.ravel()]
        for k, idx in enumerate(t.query_ball_point(pts, TOWN_BIG)):
            if idx and any(math.dist(pts[k], town_src[n][:2]) <= rad[n] for n in idx):
                town.flat[k] = True

    # roads
    road = np.zeros((R, C), bool)
    road_near = np.zeros((R, C), bool)
    road_counts = Counter()
    road_cells = 0
    if roads and files is not None:
        rmask, (R0, C0), road_counts = road_raster(files, map_dir, map_id, box)
        road_cells = int(rmask.sum())
        if road_cells:
            dist = ndimage.distance_transform_edt(~rmask) * ROAD_RES
            ri = np.clip(((MAP_HALF - gx) / ROAD_RES).astype(int) - R0, 0, rmask.shape[0] - 1)
            ci = np.clip(((MAP_HALF - gy) / ROAD_RES).astype(int) - C0, 0, rmask.shape[1] - 1)
            dd = dist[ri, ci]
            road = dd <= step / 2
            road_near = dd <= road_buffer

    # occupant distance (spawns with wander radius, paths, gameobjects)
    occ = np.full((R, C), 1e6, np.float32)
    pts = np.c_[gx.ravel(), gy.ravel()]
    spawns = [c for c in crs if critters or c['type'] != 8]
    if spawns:
        st = cKDTree(np.c_[[c['x'] for c in spawns], [c['y'] for c in spawns]])
        wand = np.array([c['wander'] for c in spawns])
        d, ix = st.query(pts, k=min(6, len(spawns)))
        d, ix = np.atleast_2d(d.T).T, np.atleast_2d(ix.T).T
        occ = np.minimum(occ, np.maximum((d - wand[ix]).min(axis=1), 0).reshape(R, C))
    if paths:
        d, _ = cKDTree(np.array(paths)).query(pts)
        occ = np.minimum(occ, d.reshape(R, C))
    go_near = np.zeros((R, C), bool)
    if gos:
        d, _ = cKDTree(np.array(gos)).query(pts)
        go_near = (d <= go_radius).reshape(R, C)

    # open ground and the empty-circle radius
    blocked = ~walk | town | road_near | go_near
    soft = ~walk & ~water & ~town & ~road_near & ~go_near & inzone & ~np.isnan(ground)
    lab, n = ndimage.label(blocked, structure=np.ones((3, 3)))
    sizes = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1)) if n else []
    small = np.isin(lab, [k + 1 for k, s in enumerate(sizes) if s <= SMALL_HOLE]) & soft
    wall = blocked & ~small
    wall_d = ndimage.distance_transform_edt(~wall) * step
    radius = np.minimum(occ, wall_d)
    radius[wall] = 0
    dead = (radius >= clearance) & walk & ~blocked

    lab, n = ndimage.label(dead, structure=np.ones((3, 3)))
    names = area_names(sorted({int(a) for a in np.unique(area) if a}))
    mobs = [c for c in crs if c['side'] != 'friendly' and c['type'] != 8 and not c['npcflag']]
    mt = cKDTree(np.c_[[c['x'] for c in mobs], [c['y'] for c in mobs]]) if mobs else None
    anyc = [c for c in crs if c['type'] != 8 and hm.get_area(map_id, c['x'], c['y']) in area_ids]
    at = cKDTree(np.c_[[c['x'] for c in anyc], [c['y'] for c in anyc]]) if anyc else None
    clusters = []
    for k in range(1, n + 1):
        m = lab == k
        rmax = float(radius[m].max())
        if rmax < min_radius:
            continue
        ci, cj = np.unravel_index(np.argmax(np.where(m, radius, -1)), radius.shape)
        cx, cy = float(xs[ci]), float(ys[cj])
        band, near = None, []
        if mt is not None:
            d, ix = mt.query([cx, cy], k=min(LEVEL_N, len(mobs)), distance_upper_bound=LEVEL_RANGE)
            near = [mobs[i] for dd, i in zip(np.atleast_1d(d), np.atleast_1d(ix)) if np.isfinite(dd)]
        if near:
            lo = sorted(c['lvl'][0] for c in near)
            hi = sorted(c['lvl'][1] for c in near)
            band = (lo[len(lo) // 5], hi[min(len(hi) - 1, (4 * len(hi)) // 5)])
        top = Counter(c['name'] for c in near).most_common(3)
        # reachable on foot: a COMPLETE navmesh path to one of the 4 nearest creature spawns (roads are no
        # proof: Stratholme's streets on map 0 sit inside the sealed city with the empty ground round them)
        tg = []
        if at is not None:
            for k2 in at.query([cx, cy], k=min(4, len(anyc)))[1].ravel():
                tg.append((anyc[k2]['x'], anyc[k2]['y'], anyc[k2]['z']))
        reach = reachable(map_id, (cx, cy, float(ground[ci, cj])),
                          [t for t in tg if t[2] != INVALID_HEIGHT])
        clusters.append({'center': [round(cx, 1), round(cy, 1), round(float(ground[ci, cj]), 2)],
                         'radius': round(rmax, 1), 'cells': int(m.sum()),
                         'area_yd2': int(m.sum() * step * step),
                         'subarea': names.get(int(area[ci, cj]), str(int(area[ci, cj]))),
                         'levels': list(band) if band else None,
                         'nearest_mobs': [f'{nm} x{c}' for nm, c in top], 'reachable': reach, '_label': k})
    clusters.sort(key=lambda c: (-c['radius'], -c['cells']))
    for r, c in enumerate(clusters, 1):
        c['rank'] = r
    return {'map': map_id, 'step': step, 'xs': xs, 'ys': ys, 'area': area, 'ground': ground, 'water': water,
            'walk': walk, 'steep': steep, 'town': town, 'road': road, 'road_near': road_near, 'go_near': go_near,
            'radius': radius, 'dead': dead, 'labels': lab, 'clusters': clusters, 'creatures': crs,
            'paths': paths, 'npaths': npaths, 'gos': gos, 'town_areas': {a: names.get(a, str(a)) for a in town_areas},
            'road_counts': road_counts, 'road_cells': road_cells, 'mesh_slope': max_slope,
            'params': {'min_radius': min_radius, 'clearance': clearance, 'road_buffer': road_buffer,
                       'go_radius': go_radius, 'roads': roads, 'critters': critters}}


# --------------------------------------------------------------------------------------------------
# fill
# --------------------------------------------------------------------------------------------------
def fill_points(res, per_zone, spacing=25.0, zones=None, gap=20.0, seed=170, remote=False):
    """Up to per_zone spots in each of the first `zones` clusters (all when None): cells with
    R >= gap (>= gap from every occupant / blocked cell), >= spacing apart, centre first, then
    farthest-point, each pathable from the cluster centre. Unreachable clusters are skipped, and so are
    REMOTE ones (no mob within LEVEL_RANGE: unused map edges) unless remote=True. -> [(rank, x, y, z, o)]."""
    import random
    rng = random.Random(seed)
    xs, ys, rad, lab = res['xs'], res['ys'], res['radius'], res['labels']
    out = []
    for cl in [c for c in res['clusters'] if c['reachable'] and (remote or c['levels'])][:zones]:
        cand = [(i, j) for i, j in np.argwhere((lab == cl['_label']) & (rad >= gap))]
        if not cand:
            continue
        pts = [(float(xs[i]), float(ys[j]), float(res['ground'][i, j]), float(rad[i, j])) for i, j in cand]
        pts.sort(key=lambda p: -p[3])
        taken = [q[1:3] for q in out]                   # spacing holds across neighbouring clusters too
        pts = [p for p in pts if all(math.dist(p[:2], q) >= spacing for q in taken)]
        if not pts:
            continue
        picks = [pts[0]]
        while len(picks) < per_zone:
            best = max(pts, key=lambda p: min(math.dist(p[:2], q[:2]) for q in picks))
            if min(math.dist(best[:2], q[:2]) for q in picks) < spacing:
                break
            picks.append(best)
        ok = paths_ok(res['map'], picks[0][:3], [p[:3] for p in picks])
        for p, good in zip(picks, ok):
            if good:
                out.append((cl['rank'], round(p[0], 3), round(p[1], 3), round(p[2], 3),
                            round(rng.uniform(0, 2 * math.pi), 3)))
    return out


# --------------------------------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------------------------------
def to_json(res, zone):
    return {'zone': zone, 'map': res['map'], 'step': res['step'], 'params': res['params'],
            'roads': {'cells': res['road_cells'], 'textures': dict(res['road_counts'])},
            'town_subareas': sorted(res['town_areas'].values()),
            'occupants': {'creatures': len(res['creatures']), 'paths': res['npaths'], 'gameobjects': len(res['gos'])},
            'clusters': [{k: v for k, v in c.items() if not k.startswith('_')} for c in res['clusters']]}


def render_png(res, path, scale=2, fills=()):
    """Top-down map: north up, west left. Dead clusters light green with their circle and rank."""
    from PIL import Image, ImageDraw
    R, C = res['area'].shape
    img = np.zeros((R, C, 3), np.uint8)
    img[:] = C_VOID
    inz = res['area'] > 0
    img[inz] = C_STEEP
    img[res['walk']] = C_OPEN
    img[res['water']] = C_WATER
    img[res['road_near'] & inz] = C_ROADBUF
    img[res['road'] & inz] = C_ROAD
    img[res['town'] & inz] = C_TOWN
    img[res['dead']] = (np.array(C_DEAD) * 0.55 + np.array(C_OPEN) * 0.45).astype(np.uint8)
    for c in res['clusters']:
        img[res['labels'] == c['_label']] = C_DEAD
    # zone border
    a = res['area']
    edge = np.zeros_like(inz)
    edge[1:, :] |= a[1:, :] != a[:-1, :]
    edge[:, 1:] |= a[:, 1:] != a[:, :-1]
    img[edge & inz & ~res['dead']] = (img[edge & inz & ~res['dead']] * 0.7).astype(np.uint8)
    im = Image.fromarray(img).resize((C * scale, R * scale), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    x1, y1, st = res['xs'][0], res['ys'][0], res['step']

    def px(x, y):
        return (y1 - y) / st * scale + scale / 2, (x1 - x) / st * scale + scale / 2

    for x, y in res['paths'][::2]:
        u, v = px(x, y)
        dr.point((u, v), fill=C_WP)
    for x, y in res['gos']:
        u, v = px(x, y)
        dr.rectangle((u - 1, v - 1, u + 1, v + 1), outline=C_GO)
    for c in res['creatures']:
        u, v = px(c['x'], c['y'])
        col = C_TOWN if c['side'] == 'friendly' else C_SPAWN
        dr.ellipse((u - 1.5, v - 1.5, u + 1.5, v + 1.5), fill=col)
    for c in res['clusters']:
        u, v = px(*c['center'][:2])
        r = c['radius'] / st * scale
        dr.ellipse((u - r, v - r, u + r, v + r), outline=(255, 255, 255) if c['reachable'] else (255, 90, 90))
        dr.text((u + 3, v - 6), str(c['rank']), fill=(0, 0, 0))
    for f in fills:
        u, v = px(f[1], f[2])
        dr.line((u - 5, v, u + 5, v), fill=(0, 0, 0), width=3)
        dr.line((u, v - 5, u, v + 5), fill=(0, 0, 0), width=3)
        dr.line((u - 4, v, u + 4, v), fill=C_FILL)
        dr.line((u, v - 4, u, v + 4), fill=C_FILL)
    # legend
    leg = [('open', C_OPEN), ('dead zone', C_DEAD), ('steep/off-mesh', C_STEEP), ('water', C_WATER),
           ('road', C_ROAD), ('road buffer', C_ROADBUF), ('town', C_TOWN), ('hostile spawn', C_SPAWN),
           ('patrol', C_WP), ('gameobject', C_GO), ('red ring = unreachable', (255, 90, 90)), ('+ new spawn', C_FILL)]
    dr.rectangle((4, 4, 150, 8 + 12 * len(leg)), fill=(0, 0, 0))
    for k, (t, col) in enumerate(leg):
        dr.rectangle((8, 8 + 12 * k, 16, 16 + 12 * k), fill=col)
        dr.text((20, 6 + 12 * k), t, fill=(230, 230, 230))
    im.save(path)
    return path


def fill_sql(points, entry, guids, map_id, comment, spawntime=300, wander=8.0):
    """VALUES rows for `creature` (same column list as zz_[F-149B]_scarlet_mastiffs.sql)."""
    cm = comment.replace("'", "''")
    return [f"({g}, {entry}, {map_id}, 0, 0, 1, 1, 0, {x:.3f}, {y:.3f}, {z:.3f}, {o:.3f}, {spawntime}, "
            f"{wander:g}, 0, 1, 0, {1 if wander else 0}, 0, 0, 0, '', 0, 0, '{cm} dead zone {rank}')"
            for (rank, x, y, z, o), g in zip(points, guids)]


# --------------------------------------------------------------------------------------------------
# density: how crowded a spot is against the zone's own baseline (ACI-591 / ACF-149C clearance check)
# --------------------------------------------------------------------------------------------------
def density(map_id, area_ids, box, guids, radii=(30.0, 50.0), exclude=()):
    """Zone baseline and per-spawn crowding for new spawns.

    Zone hostiles = spawns whose FactionTemplate is hostile to players (see _factions), non-critter, inside
    the zone by the server .map area grid. Baseline = for every zone hostile, the other hostiles within each
    radius (median / p75 / p90). Per guid in `guids`: nearest other spawn (any creature but critters) and the
    hostiles within each radius. Spawns in `exclude` (the new block) never count as occupants or baseline."""
    hm = MapHeightReader(DATA_MAPS)
    ex = set(exclude) | set(guids)
    allc = [c for c in load_creatures(map_id, box) if c['type'] != 8]
    occ = [c for c in allc if c['guid'] not in ex]
    zone_host = [c for c in occ if c['side'] == 'hostile' and hm.get_area(map_id, c['x'], c['y']) in area_ids]
    out = {'baseline': {}, 'spots': [], 'n_hostile': len(zone_host)}
    hp = np.array([(c['x'], c['y']) for c in zone_host]) if zone_host else np.zeros((0, 2))
    ht = cKDTree(hp) if len(hp) else None
    allt = cKDTree(np.array([(c['x'], c['y']) for c in occ]))
    host_all = [c for c in occ if c['side'] == 'hostile']
    hat = cKDTree(np.array([(c['x'], c['y']) for c in host_all])) if host_all else None
    for r in radii:
        if ht is None:
            continue
        n = np.array([len(v) - 1 for v in ht.query_ball_point(hp, r)])
        out['baseline'][r] = tuple(float(np.percentile(n, p)) for p in (50, 75, 90))
    new = {c['guid']: c for c in allc if c['guid'] in set(guids)}
    for g in guids:
        c = new.get(g)
        if not c:
            out['spots'].append({'guid': g, 'missing': True})
            continue
        d, i = allt.query((c['x'], c['y']))
        spot = {'guid': g, 'x': c['x'], 'y': c['y'], 'nearest': float(d), 'nearest_name': occ[int(i)]['name'],
                'hostile': {}, 'in_zone': hm.get_area(map_id, c['x'], c['y']) in area_ids}
        for r in radii:
            spot['hostile'][r] = len(hat.query_ball_point((c['x'], c['y']), r)) if hat is not None else 0
        out['spots'].append(spot)
    return out
