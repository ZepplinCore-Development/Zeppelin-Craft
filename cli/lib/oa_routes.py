"""Patrol paths left on stock ground under / over Open Azeroth terrain (ACI-426).

Used by `zep world terrain route-oa`. Open Azeroth (PATCH-O) re-sculpted many tiles; a waypoint_data
point keeps the stock z, and the last leg into a point ends at that raw z, so the walker sinks into
the raised ground (Dune Smasher 23120: 3.3 yd) or walks on air over lowered ground.

A point is flagged when its z sits on stock ground (within ON_STOCK) while the shipped OA ground is
more than `min_shift` away from both the stock ground and the point. Ground = client triangulation
of the ADT (AdtFile._terrain_triangle), stock tile against patch-open-azeroth parsed-assets.
Quel'Thalas and Azuremyst were moved from map 530: their stock ground is read at the old place.
"""
from collections import defaultdict, namedtuple
from pathlib import Path

from lib.adt_placement import AdtFile

TILE = 533.33333
ON_STOCK = 1.5
MAPS = {0: 'AZEROTH', 1: 'KALIMDOR', 530: 'EXPANSION01', 534: 'HYJALPAST', 543: 'HELLFIRERAMPART'}
STOCK_ORDER = ('patch-3', 'patch-2', 'patch', 'lichking', 'expansion', 'common-2', 'common')
MOVED = {0: (-4 * TILE, 4 * TILE), 1: (18 * TILE, 34 * TILE)}   # world shift of the zones moved from map 530

Point = namedtuple('Point', 'map path point x y z stock oa tile')


class OaGround:
    """Stock and shipped Open Azeroth ground at (map, x, y)."""

    def __init__(self, oa_maps: Path, stock_files: Path):
        self.oa_maps = Path(oa_maps)
        self.stock = defaultdict(dict)
        for mpq in reversed(STOCK_ORDER):                  # later wins: patch-3 last
            for p in (Path(stock_files) / mpq).rglob('*'):
                if p.suffix.lower() == '.adt':
                    self.stock[p.parent.name.upper()][p.name.upper()] = p
        self.cache = {}

    def _tile(self, kind, m, x, y):
        name = f'{MAPS[m]}_{int(32 - y / TILE)}_{int(32 - x / TILE)}.ADT'
        key = (kind, name)
        if key not in self.cache:
            if kind == 'oa':
                p = self.oa_maps / MAPS[m] / name
                p = p if p.exists() else None
            else:
                p = self.stock[MAPS[m]].get(name)
            self.cache[key] = AdtFile(p.read_bytes()) if p else None
        return self.cache[key], name

    def heights(self, m, x, y):
        """(stock ground, OA ground, tile name), or None off the OA tiles / with no stock tile."""
        oa, name = self._tile('oa', m, x, y)
        if oa is None:
            return None
        sx, sy = x, y
        stock, _ = self._tile('stock', m, x, y)
        if stock is None and m in MOVED:
            sx, sy = x - MOVED[m][0], y - MOVED[m][1]
            stock, _ = self._tile('stock', 530, sx, sy)
        if stock is None:
            return None
        ho, hs = oa._terrain_triangle(x, y)[0], stock._terrain_triangle(sx, sy)[0]
        return None if ho is None or hs is None else (hs, ho, name)


def sweep(rows, ground: OaGround, min_shift=0.3):
    """rows [(map, path, point, x, y, z)] -> (points checked, flagged [Point])."""
    checked, out = 0, []
    for m, path, pt, x, y, z in sorted(rows, key=lambda r: (r[0], int(r[3] // TILE), int(r[4] // TILE))):
        if m not in MAPS:
            continue
        h = ground.heights(m, x, y)
        if h is None:
            continue
        checked += 1
        hs, ho, name = h
        if abs(z - hs) <= ON_STOCK and abs(ho - hs) > min_shift and abs(ho - z) > min_shift:
            out.append(Point(m, path, pt, x, y, z, hs, ho, name))
    return checked, sorted(out, key=lambda p: (p.map, p.path, p.point))
