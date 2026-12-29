"""
ACF-248 Encounter Journal: where a dungeon or raid boss stands on the instance's dungeon map.

place(map, x, y, z) -> (floor, x, y), x and y 0-1 on the 1002 x 668 map picture. It is worked out as the client does it
for the player's own dot:
  * floor   DungeonMapChunk (map, WMO group stood in, min z) -> DungeonMap.floor_index. The group comes from the server's
            collision data (data/vmaps): the first group floor under the creature.
  * x, y    DungeonMap bounds. Our column names are wrong: min_x..min_y is the range of world Y (the picture's right to
            left edge), max_x..max_y the range of world X (bottom to top).
  * floor 0 = the map without a floor number (WorldMapArea bounds): the outdoor part of Ulduar or Old Stratholme, and
            instances that are all terrain.
A creature in no known group gets a floor only when a single floor's bounds hold it; else it is reported.

Bosses with no spawn row (a script summons them) are listed in cli/data/journal_boss_places.json.
"""

from __future__ import annotations

import json
import math
import struct
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

VMAPS = Path('/workspace/project/data/vmaps')
PLACES_FILE = Path(__file__).resolve().parent.parent / 'data' / 'journal_boss_places.json'
MID = 0.5 * 64 * 533.33333333
TILE = 533.33333333
UP, DOWN = 3.0, 80.0             # look for a floor from this far above the creature to this far below it (flyers)

AREA_ROW = {309: 793}            # Zul'Gurub's picture was drawn for the bounds of the later map 859 (WorldMapArea 793)

NOT_OURS = {(289, 3), (289, 4)}  # (map, floor): Scholomance's pictures show the later rebuilt school, our rooms are not on them

Place = Tuple[int, float, float]


def _spawn(d: bytes, p: int):
    flags, _, _ = struct.unpack_from('<IHI', d, p)
    v = struct.unpack_from('<7f', d, p + 10)
    p += 38 + (24 if flags & 4 else 0)                 # 4 = MOD_HAS_BOUND
    n, = struct.unpack_from('<I', d, p)
    return (flags, v[:3], v[3:6], v[6], d[p + 4:p + 4 + n].decode()), p + 4 + n


def _bih_end(d: bytes, p: int) -> int:
    n, = struct.unpack_from('<I', d, p + 24)
    p += 28 + 4 * n
    n, = struct.unpack_from('<I', d, p)
    return p + 4 + 4 * n


def _groups(name: str) -> List[tuple]:
    """[(group id, low, high, vertices, triangles)] of a WMO's collision (.vmo, WorldModel::readFile)."""
    import numpy as np
    d = (VMAPS / f'{name}.vmo').read_bytes()
    p, out = 20, []
    if d[p:p + 4] != b'GMOD':
        return out
    count, = struct.unpack_from('<I', d, p + 4)
    p += 8
    for _ in range(count):
        box = struct.unpack_from('<6f', d, p)
        gid, = struct.unpack_from('<I', d, p + 28)
        n, = struct.unpack_from('<I', d, p + 40)
        p += 44                                        # box, flags, id, VERT, size, count
        if not n:
            continue
        verts = np.frombuffer(d, '<f4', n * 3, p).reshape(-1, 3)
        p += 12 * n + 8
        n, = struct.unpack_from('<I', d, p)
        tris = np.frombuffer(d, '<u4', n * 3, p + 4).reshape(-1, 3)
        p = _bih_end(d, p + 4 + 12 * n + 4)
        size, = struct.unpack_from('<I', d, p + 4)     # LIQU
        p += 8 + size
        out.append((gid, box[:3], box[3:], verts, tris))
    return out


class Places:
    def __init__(self, db):
        self.floor = {r['id']: r for r in db.d('SELECT * FROM dungeonmap')}
        self.by_map = defaultdict(list)
        for r in self.floor.values():
            self.by_map[r['map_id']].append(r)
        self.chunks = defaultdict(list)
        for r in db.d('SELECT map_id, wmo_group_id g, dungeon_map_id f, min_z FROM dungeonmapchunk'):
            if r['f'] in self.floor:
                self.chunks[r['map_id'], r['g']].append((float(r['min_z']), r['f']))
        self.area = {r['map_id']: r for r in db.d('SELECT * FROM worldmaparea WHERE area_id > 0 ORDER BY id DESC')}
        for m, a in AREA_ROW.items():
            self.area[m] = next(iter(db.d('SELECT * FROM worldmaparea WHERE id = %s', (a,))), self.area.get(m))
        self._models: Dict[int, dict] = {}
        self._wmo: Dict[str, List[tuple]] = {}

    # -- collision
    def _spawns(self, m: int, x: float, y: float) -> List[tuple]:
        """The WMOs placed on the tile (all of them on a map without tiles)."""
        maps = self._models.setdefault(m, {})
        tree = VMAPS / f'{m:03}.vmtree'
        if not tree.exists():
            return []
        if None not in maps:
            d = tree.read_bytes()
            maps[None] = []
            if not d[8]:                               # not tiled: one global model after the GOBJ mark
                p = _bih_end(d, 13) + 4
                maps[None] = [_spawn(d, p)[0]] if p < len(d) else []
        key = (int(32 - y / TILE), int(32 - x / TILE))
        if key not in maps:
            maps[key], f = [], VMAPS / f'{m:03}_{key[0]:02}_{key[1]:02}.vmtile'
            if f.exists():
                d = f.read_bytes()
                n, = struct.unpack_from('<I', d, 8)
                p = 12
                for _ in range(n):
                    s, p = _spawn(d, p)
                    p += 4                             # its place in the tree
                    if not s[0] & 1:                   # 1 = MOD_M2
                        maps[key].append(s)
        return maps[None] + maps[key]

    def group(self, m: int, x: float, y: float, z: float) -> List[int]:
        """WMO group ids with a floor under the point, nearest first."""
        import numpy as np
        hits = []
        for _, pos, rot, scale, name in self._spawns(m, x, y):
            if name not in self._wmo:
                self._wmo[name] = _groups(name)
            # G3D fromEulerAnglesZYX(rot y, rot x, rot z), inverted; a building stands upright, so only the turn (y) counts
            a = math.radians(rot[1])
            dx, dy, dz = MID - x - pos[0], MID - y - pos[1], z - pos[2]
            lx = (math.cos(a) * dx + math.sin(a) * dy) / scale
            ly = (-math.sin(a) * dx + math.cos(a) * dy) / scale
            lz = dz / scale
            for gid, lo, hi, v, t in self._wmo[name]:
                if not (lo[0] - 1 <= lx <= hi[0] + 1 and lo[1] - 1 <= ly <= hi[1] + 1) or lz < lo[2] - UP:
                    continue
                p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
                den = (p1[:, 1] - p2[:, 1]) * (p0[:, 0] - p2[:, 0]) + (p2[:, 0] - p1[:, 0]) * (p0[:, 1] - p2[:, 1])
                ok = np.abs(den) > 1e-9
                den = np.where(ok, den, 1)
                u = ((p1[:, 1] - p2[:, 1]) * (lx - p2[:, 0]) + (p2[:, 0] - p1[:, 0]) * (ly - p2[:, 1])) / den
                w = ((p2[:, 1] - p0[:, 1]) * (lx - p2[:, 0]) + (p0[:, 0] - p2[:, 0]) * (ly - p2[:, 1])) / den
                ok &= (u >= 0) & (w >= 0) & (u + w <= 1)
                fz = (u * p0[:, 2] + w * p1[:, 2] + (1 - u - w) * p2[:, 2])[ok]
                fz = fz[(fz <= lz + UP) & (fz >= lz - DOWN)]
                if len(fz):
                    hits.append((abs(lz - float(fz.max())), gid))
        return [g for _, g in sorted(hits)]

    # -- map
    def on_floor(self, m: int, floor: int, x: float, y: float) -> Optional[Place]:
        if (m, floor) in NOT_OURS:
            return None
        if floor:
            r = next((r for r in self.by_map[m] if r['floor_index'] == floor), None)
            if r:
                left, right, top, bottom = (float(r[k]) for k in ('min_y', 'min_x', 'max_y', 'max_x'))
        if not floor or not r:                         # no floor of its own: the area's bounds
            r = self.area.get(m)
            if not r:
                return None
            left, right, top, bottom = (float(r[k]) for k in ('loc_left', 'loc_right', 'loc_top', 'loc_bottom'))
        if left == right or top == bottom:
            return None
        fx, fy = (left - y) / (left - right), (top - x) / (top - bottom)
        return (floor, round(fx, 3), round(fy, 3)) if 0 <= fx <= 1 and 0 <= fy <= 1 else None

    def place(self, m: int, floors: List[int], x: float, y: float, z: float) -> Optional[Place]:
        rows = {r['floor_index'] for r in self.by_map[m]}
        if rows:                                       # a picture without bounds of its own cannot be aimed at
            floors = [f for f in floors if f == 0 or f in rows]
        for g in self.group(m, x, y, z):
            fits = [c for c in self.chunks.get((m, g), []) if c[0] <= z + 1]
            if fits:
                got = self.floor[max(fits)[1]]['floor_index']
                if got in floors:
                    return self.on_floor(m, got, x, y)
        if 0 in floors:
            return self.on_floor(m, 0, x, y)
        fits = [p for p in (self.on_floor(m, f, x, y) for f in floors) if p]
        return fits[0] if len(fits) == 1 else None


def load() -> Dict[Tuple[int, str], dict]:
    """(map, boss name) -> {'at': [x, y, z][, 'floor']} (world) or {'pos': [floor, x, y]} (on the picture, 0-1): the bosses
    no spawn row places, or whose spawn row is not where they are fought. Used before the spawn rows."""
    rows = json.loads(PLACES_FILE.read_text())['places'] if PLACES_FILE.exists() else []
    return {(r['map'], r['name']): r for r in rows}


def load_also() -> Dict[Tuple[int, str], List[Place]]:
    """(map, boss name) -> [(floor, x, y)]: his markers on further pictures of the instance that show his room again."""
    out = defaultdict(list)
    for r in json.loads(PLACES_FILE.read_text()).get('also', []) if PLACES_FILE.exists() else []:
        out[r['map'], r['name']].append(tuple(r['pos']))
    return dict(out)
