"""Minimap survey of every zone (ACT-217): missing sections and grain, outdoors and indoors.

`zep build wmo-minimap-check ZONE` answers "which quads of this zone's buildings are wrong" and
repairs them. This looks at every map at once, at the terrain tiles as well, and at the picture
itself. All of it is read from the SERVED archives (lib.mpq_read, nothing is extracted).

Terrain tiles, src '<map dir>\\mapX_YY.blp' (MinimapFrame.cpp MinimapBuildSource):
  NOROW   no md5translate row: the client keeps nothing there, a 533 yd hole.
  GREEN   row, but the file is absent or the name is over 39 characters.
  BLOCKS  squares of one map chunk (1/16 tile) in a flat or a different ground picture, next to
          each other with hard edges: the tile was rendered from terrain whose textures were not
          found. `n` = hard chunk edges. Where neighbouring chunks have no ground texture in
          common the ground itself changes in squares (Deepholm, Kezan): not a defect.
  GRAIN   a pixel-scale dither / screen pattern over the picture (see grain()).

Interiors, per WMO placement (WMOAreaTable name set included):
  which groups are asked for   MinimapUpdate + QueryMapObjMinimapGroup, see asked_groups().
  HOLE    a room the client asks for has no row, while other rooms of the WMO have a picture.
  EMPTY   the tile loads but is black or clear where the room is.
  WRONG / GREEN / GRAIN as above and in lib.wmo_minimap.
  NOMAP   the WMO has no picture for any room: all black inside. `stock` = the WMO is Blizzard's
          own file, and Blizzard never shipped a picture (normal for small houses and caves).

`stock` on a record = the same defect is in Blizzard's own files (same WMO file, no stock row
either; or the tile itself comes from a stock archive). Only the others are ours to repair.

Traps:
  * WMOAreaTable GROUP row flag 0x20 = terrain minimap inside that group: no interior tile is
    ever asked for from there. ROOT row flag 0x18 = one picture for the whole WMO, numbered with
    the group COUNT ('<stem>_279_..'); root flag 1 = exterior groups use WMO tiles too.
  * The zone of a WMO is the area id of the map chunk under its placement point, in the ADT. A
    WMO that is the whole map (WDT with a MODF, no terrain) gets Map.dbc's area.
  * Zone ids differ from what a player reads on screen where WMOAreaTable renames the inside
    (Undercity lies on Tirisfal chunks): the WMO's own area rows win when they name a zone.
"""
import math
import os
import re
import struct
from collections import defaultdict
from typing import Dict, List, Optional

import numpy as np

from lib.wmo_minimap import (MD5NAME_MAX, WmoMinimapAudit, WHITEMANE_MINIMAPS, chunks, group_quads,
                             room_mask)
from lib.zone_audio import Audit, norm

# maps no player can reach (test, unused or cut content)
SKIP_MAPS = {13, 25, 29, 35, 37, 42, 169, 451, 573, 597, 605, 606, 627,
             648}            # 648 = the Lost Isles donor map: players play that zone on map 1
MIN_ROOM = 60.0             # square yards of room in a quad before a gap in it counts
GRAIN_PATTERN = 0.035       # contrast (of brightness) of the repeating pattern a window needs
GRAIN_SHARE = 0.10          # share of the picture's windows that must show it
BLOCK_EDGES = 12            # hard chunk edges before a terrain tile is called BLOCKS


BAD_ORDER = ['NOROW', 'BLOCKS', 'HOLE', 'EMPTY', 'NOMAP', 'GREEN', 'WRONG', 'GRAIN']


# -- picture ---------------------------------------------------------------------
def decode(d: bytes):
    """(h x w x 3 float picture, h x w bool opaque) of a DXT minimap tile, None if not DXT."""
    if d[:4] != b'BLP2' or d[8] != 2:
        return None
    w, h = struct.unpack_from('<II', d, 12)
    if w % 4 or h % 4:
        return None
    dxt1, size = d[10] == 0, 8 if d[10] == 0 else 16
    b = np.frombuffer(d, np.uint8, (w // 4) * (h // 4) * size,
                      struct.unpack_from('<I', d, 20)[0]).reshape(-1, size)[:, size - 8:]
    c = b[:, :4].copy().view('<u2').astype(np.int32)
    idx = (b[:, 4:].copy().view('<u4') >> (2 * np.arange(16, dtype=np.uint32))) & 3
    rgb = np.stack([(c >> 11 & 31) * 255 / 31, (c >> 5 & 63) * 255 / 63, (c & 31) * 255 / 31], -1)
    four = (c[:, 0] > c[:, 1]) | (not dxt1)
    f = four[:, None]
    pal = np.zeros((len(b), 4, 3), np.float32)
    pal[:, :2] = rgb
    pal[:, 2] = np.where(f, (2 * rgb[:, 0] + rgb[:, 1]) / 3, (rgb[:, 0] + rgb[:, 1]) / 2)
    pal[:, 3] = np.where(f, (rgb[:, 0] + 2 * rgb[:, 1]) / 3, 0)
    im = pal[np.arange(len(b))[:, None], idx].reshape(h // 4, w // 4, 4, 4, 3)
    op = (f | (idx != 3)).reshape(h // 4, w // 4, 4, 4)
    return im.transpose(0, 2, 1, 3, 4).reshape(h, w, 3), op.transpose(0, 2, 1, 3).reshape(h, w)


def _blur(g):
    g = np.pad(g, 1, mode='edge')
    g = (g[:-2] + 2 * g[1:-1] + g[2:]) / 4
    return (g[:, :-2] + 2 * g[:, 1:-1] + g[:, 2:]) / 4


def grain(im, op) -> Optional[float]:
    """Share of the picture (32 px windows) under a regular fine pattern, None if too small.

    Ground textures repeat every 1/8 chunk = 4 px in Open Azeroth's 512 px tiles (2 px in
    Blizzard's 256 px ones). Rendered without smoothing, every repeat shows as the same dark and
    light pixels: a fence or screen over the whole ground. So fold the fine detail of a window
    on a 4 x 4 px cell and average its 64 repeats: painted detail cancels out, the pattern stays.
    Strength of fine detail alone does NOT work, Blizzard's tiles have as much of it (40% flagged).
    Calibrated 2027-01-01 on 600 cells of four continents: Blizzard 3.3.5 6 flagged, Cataclysm 6,
    Open Azeroth's Azeroth + Kalimdor 37 of 272."""
    g = (im[..., 0] + im[..., 1] + im[..., 2]) / 3
    h = g - _blur(_blur(g))
    H, W = g.shape[0] // 32 * 32, g.shape[1] // 32 * 32
    cell = lambda a: a[:H, :W].reshape(H // 32, 32, W // 32, 32).transpose(0, 2, 1, 3).reshape(-1, 32, 32)
    full = cell(op).all((1, 2))
    if full.sum() < 4:
        return None
    fold = cell(h)[full].reshape(-1, 8, 4, 8, 4).mean((1, 3))
    amp = np.sqrt((fold ** 2).mean((1, 2))) / (cell(g)[full].mean((1, 2)) + 10)
    return round(float((amp > GRAIN_PATTERN).mean()), 2)


def block_edges(im) -> int:
    """Hard edges exactly on the 16 x 16 map chunk grid of a terrain tile."""
    n, k = im.shape[0] // 16, np.arange(1, 16)
    hits = 0
    for a in (im, im.transpose(1, 0, 2)):
        d = np.abs(a[1:] - a[:-1])                  # step between neighbouring rows
        d = np.maximum(np.maximum(d[..., 0], d[..., 1]), d[..., 2])[:, :16 * n]
        on, off = d[k * n - 1], np.maximum(d[k * n - 4], d[k * n + 2])
        on, off = np.sort(on.reshape(15, 16, n), -1), np.sort(off.reshape(15, 16, n), -1)
        q = 0.2 * (n - 1)
        low = on[..., int(q)] * (1 - q % 1) + on[..., int(q) + 1] * (q % 1)      # 20th percentile
        mid = lambda x: (x[..., (n - 1) // 2] + x[..., n // 2]) / 2
        far = np.abs(a[k * n + 3] - a[k * n - 4])[:, :16 * n].max(-1)       # and still there 3 px on
        far = mid(np.sort(far.reshape(15, 16, n), -1))                      # (a thin seam line is not)
        hits += ((low > 10) & (mid(on) > 3 * mid(off) + 6) & (far > 10)).sum()
    return int(hits)


# -- world -----------------------------------------------------------------------
class Survey:
    def __init__(self, trs_from_db: bool = False):
        self.by_stem = None
        self.places = {}            # (wmo, name set) -> (map id, MODF position + yaw, yaw)
        from lib.mpq_read import FastFS
        self.w = WmoMinimapAudit(Audit(fs=FastFS()), trs_from_db=trs_from_db)
        self.a, self.fs = self.w.a, self.w.fs

    def zone_of(self, area: int) -> int:
        for _ in range(4):
            r = self.a.AT.get(area)
            if not r or not r[2]:
                break
            area = r[2]
        return area

    def name(self, zone: int) -> str:
        r = self.a.AT.get(zone)
        return self.a.ats(r[11]) if r else '?'

    def stock_path(self, path: str) -> bool:
        return not os.path.basename(self.fs.where(path) or 'PATCH-').startswith('PATCH-')

    def map_tiles(self) -> List[tuple]:
        """[(map id, dir, x, y)] of every ADT of every reachable map, and (id, dir, None, None)
        for a map that is one WMO."""
        dirs = {self.w._ms(r[1]).upper(): (i, self.w._ms(r[1])) for i, r in self.w.maps.items()
                if i not in SKIP_MAPS}
        out, seen = [], set()
        for k in self.fs.index:
            m = re.fullmatch(r'WORLD\\MAPS\\([^\\]+)\\\1_(\d+)_(\d+)\.ADT', k)
            if m and m[1] in dirs:
                out.append(dirs[m[1]] + (int(m[2]), int(m[3])))
                seen.add(m[1])
        return sorted(out) + [v + (None, None) for d, v in sorted(dirs.items()) if d not in seen]

    def read_tile(self, t: tuple) -> dict:
        """Zones (chunk counts) and WMO placements of one ADT / one WMO-only map."""
        mid, mdir, x, y = t
        out = dict(tile=t, zones=defaultdict(int), wmos=set(), at={})
        if x is None:
            d = self.fs.read('WORLD\\MAPS\\%s\\%s.WDT' % (mdir, mdir))
            zone = self.zone_of(self.w.maps[mid][22])
            out['zones'][zone] = 0
            if d:
                out['wmos'] = {(n, ns, zone) for n, ns, p in self._modf(d)}
                out['at'] = {(n, ns): (mid, p, None) for n, ns, p in self._modf(d)}
            return out
        base = 'WORLD\\MAPS\\%s\\%s_%d_%d' % (mdir, mdir, x, y)
        d = self.fs.read(base + '.ADT') or b''
        area = [0] * 256
        for m, o, sz in chunks(d):
            if m == 'MCNK' and sz >= 0x38:
                ix, iy = struct.unpack_from('<II', d, o + 4)
                area[(iy & 15) * 16 + (ix & 15)] = struct.unpack_from('<I', d, o + 0x34)[0]
        for a in area:
            if a:
                out['zones'][self.zone_of(a)] += 1
        od = self.fs.read(base + '_OBJ0.ADT') if self.fs.exists(base + '_OBJ0.ADT') else d
        for name, ns, p in self._modf(od or b''):
            cx, cy = p[0] / (1600 / 3.0) - x, p[2] / (1600 / 3.0) - y
            if 0 <= cx < 1 and 0 <= cy < 1:
                out['at'].setdefault((name, ns), (mid, p, p[3]))
                out['wmos'].add((name, ns, self.zone_of(area[int(cy * 16) * 16 + int(cx * 16)])))
        return out

    @staticmethod
    def _modf(d: bytes):
        names, offs = b'', None
        for m, o, sz in chunks(d):
            if m == 'MWMO':
                names = d[o:o + sz]
            elif m == 'MWID':
                offs = struct.unpack_from('<%dI' % (sz // 4), d, o)
            elif m == 'MODF':
                for k in range(sz // 64):
                    e = struct.unpack_from('<II3f3f6fHHHH', d, o + k * 64)
                    off = offs[e[0]] if offs else 0
                    yield names[off:names.index(b'\0', off)].decode('latin1').upper(), e[16], e[2:5] + e[6:7]

    def go_to(self, r: dict) -> Optional[List[float]]:
        """[x, y, z, map]: a floor spot of this record's room in the first placed copy of its WMO."""
        place = self.places.get((r['wmo'], r['ns']))
        gd = None if r.get('whole') or not place else self.fs.read('%s_%03d.WMO' % (r['wmo'][:-4], r['group']))
        if not gd:
            return None
        o = next(o for m, o, _sz in chunks(gd) if m == 'MOGP')
        bbox, c = struct.unpack_from('<6f', gd, o + 12), {}
        for m, q, sz in chunks(gd[o + 68:]):
            c.setdefault(m, gd[o + 68 + q:o + 68 + q + sz])
        v = np.frombuffer(c['MOVT'], '<f4').reshape(-1, 3)
        t = v[np.frombuffer(c['MOVI'], '<u2').reshape(-1, 3)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        size = np.linalg.norm(n, axis=1)
        mid = t.mean(1)
        x0, y0 = bbox[0] + r['x'] * r['texels'][0] / 2, bbox[1] + r['y'] * r['texels'][1] / 2
        ok = (n[:, 2] > 0.8 * size) & (mid[:, 0] >= x0) & (mid[:, 0] <= x0 + r['texels'][0] / 2) \
            & (mid[:, 1] >= y0) & (mid[:, 1] <= y0 + r['texels'][1] / 2)
        if not ok.any():
            return None
        low = ok & (mid[:, 2] < mid[ok][:, 2].min() + 3)        # the floor, not tables or beams
        lx, ly, lz = mid[low][size[low].argmax()].tolist()
        mid_, p, yaw = place
        if yaw is None:                                          # the map is this one WMO
            return [round(lx, 1), round(ly, 1), round(lz + 1, 1), mid_]
        a = math.radians(yaw) + math.pi
        return [round(17066.667 - p[2] + lx * math.cos(a) - ly * math.sin(a), 1),
                round(17066.667 - p[0] + lx * math.sin(a) + ly * math.cos(a), 1), round(p[1] + lz + 1, 1), mid_]

    # -- terrain -------------------------------------------------------------------
    def terrain(self, t: tuple) -> Optional[dict]:
        mid, mdir, x, y = t
        src = '%s\\map%d_%02d.blp' % (mdir, x, y)
        row = self.w.trs.get(src.lower())
        go = [round((31.5 - y) * 1600 / 3), round((31.5 - x) * 1600 / 3), None, mid]
        rec = dict(go=go, kind='terrain', map=mdir, src=src, stock=src.lower() not in self.w.stock_trs
                   and self.stock_path('WORLD\\MAPS\\%s\\%s_%d_%d.ADT' % (mdir, mdir, x, y)))
        if not row:
            return dict(rec, status='NOROW')
        path = 'TEXTURES\\MINIMAP\\' + row[1]
        rec.update(dst=row[1])
        d = self.fs.read(path) if len(row[1]) <= MD5NAME_MAX else None
        pic = decode(d) if d else None
        if pic is None:
            return dict(rec, status='GREEN')
        rec.update(stock=self.stock_path(path), archive=os.path.basename(self.fs.where(path)),
                   px=pic[0].shape[0], grain=grain(*pic), n=block_edges(pic[0]))
        if rec['n'] >= BLOCK_EDGES:                 # square patches can be the zone's own ground
            rec['own'] = self.ground_squares(mdir, x, y) >= 0.25 * rec['n']
        rec['status'] = ('BLOCKS' if rec['n'] >= BLOCK_EDGES and not rec['own'] else
                         'GRAIN' if (rec['grain'] or 0) >= GRAIN_SHARE else 'OK')
        return rec

    def ground_squares(self, mdir: str, x: int, y: int) -> int:
        """Neighbouring map chunks of an ADT without any ground texture in common: there the
        ground itself changes in squares."""
        d, tex = self.fs.read('WORLD\\MAPS\\%s\\%s_%d_%d.ADT' % (mdir, mdir, x, y)) or b'', {}
        for m, o, _sz in chunks(d):
            if m == 'MCNK':
                ix, iy, n = struct.unpack_from('<III', d, o + 4)
                at = o - 8 + struct.unpack_from('<I', d, o + 0x1C)[0] + 8       # MCLY
                tex[ix, iy] = {struct.unpack_from('<I', d, at + 16 * k)[0] for k in range(n)}
        return sum(not tex[i, j] & tex[k] for i, j in tex for k in ((i + 1, j), (i, j + 1)) if k in tex)

    def own_zone(self, wmo: str, ns: int) -> Optional[int]:
        """The zone most WMOAreaTable rows of this WMO and name set name, None without any."""
        wid = self.w.wmo_id(wmo) if self.fs.exists(wmo) else 0
        rows = [self.zone_of(r[10]) for r in self.a.WA.values()
                if r[1] == wid and r[2] == ns and r[10]] if wid else []
        return max(set(rows), key=rows.count) if rows else None

    # -- interiors -----------------------------------------------------------------
    def untouched(self, wmo: str) -> bool:
        """True when the WMO, its groups, its rows and its tiles are all Blizzard's: whatever is
        wrong there is Blizzard's own, so the default run need not open the building."""
        if self.by_stem is None:
            self.by_stem = defaultdict(set)
            for t in (self.w.trs, self.w.stock_trs):
                for k in t:
                    m = re.fullmatch(r'(.+)_\d{3}_\d\d_\d\d\.blp', k)
                    if m:
                        self.by_stem[m[1]].add(k)
        g = 0
        while self.fs.exists('%s_%03d.WMO' % (wmo[:-4], g)):
            if not self.stock_path('%s_%03d.WMO' % (wmo[:-4], g)):
                return False
            g += 1
        row = lambda t, k: (t.get(k) or (None, ''))[1].lower()
        return self.stock_path(wmo) and all(
            row(self.w.trs, k) == row(self.w.stock_trs, k)
            and self.stock_path('TEXTURES\\MINIMAP\\' + row(self.w.trs, k).upper())
            for k in self.by_stem.get(wmo[len('WORLD\\'):-4].lower(), ()))

    def asked_groups(self, wmo: str, ns: int):
        """(set of group numbers the client can ask a tile for, whole-WMO picture?) for one
        placement, from the rules in the module docstring."""
        root = self.fs.read(wmo)
        if root is None:
            return set(), False
        ng = wid = 0
        refs, info = [], []
        for m, o, sz in chunks(root):
            if m == 'MOHD':
                ng, wid = struct.unpack_from('<I', root, o + 4)[0], struct.unpack_from('<I', root, o + 32)[0]
            elif m == 'MOPR':
                refs = [struct.unpack_from('<HH', root, o + i) for i in range(0, sz - 7, 8)]
            elif m == 'MOGI':
                info = [struct.unpack_from('<I', root, o + i)[0] for i in range(0, sz - 31, 32)]
        rr = self.a.WI.get((wid, ns, -1))
        rflags = rr[9] if rr else 0
        grp = {}
        for g in range(ng):
            d = self.fs.read('%s_%03d.WMO' % (wmo[:-4], g)) or b''
            for m, o, _sz in chunks(d):
                if m == 'MOGP':
                    first, count = struct.unpack_from('<HH', d, o + 36)
                    grp[g] = (struct.unpack_from('<I', d, o + 8)[0], first, count,
                              struct.unpack_from('<i', d, o + 56)[0])
                    break
        out, whole = set(), False
        for mask, inside in ((0, True), (0x40, True), (8, False)):
            seen = set()
            todo = []
            for g, (fl, _f, _c, gid) in grp.items():
                gr = self.a.WI.get((wid, ns, gid))
                if (gr and gr[9] & 0x20) or fl & 0x4000000:     # 'antiportal' = a view blocker, no room
                    continue
                if inside != (not fl & 8) or (not inside and not rflags & 0x19):
                    continue
                if rflags & 0x18:
                    whole = True
                elif not inside or (info[g] if g < len(info) else fl) & 0x40 == mask:
                    todo.append(g)
            while todo:
                g = todo.pop()
                if g in seen or g not in grp or grp[g][0] & (0x48 if inside else 8) != mask:
                    continue
                seen.add(g)
                if grp[g][3] in (23015, 23016):
                    continue
                for _p, tgt in refs[grp[g][1]:grp[g][1] + grp[g][2]]:
                    if tgt < len(info) and not info[tgt] & 0x80:
                        todo.append(tgt)
            out |= seen
        return out, whole

    def interior(self, wmo: str, ns: int) -> List[dict]:
        """Records of one WMO under one name set, without a zone."""
        groups, whole = self.asked_groups(wmo, ns)
        out = []
        if whole:
            out.append(self._whole(wmo))
        for r in self.w.quads(wmo, only=groups) if groups else []:
            if r['status'] == 'NOWMO':
                continue
            gd = self.fs.read('%s_%03d.WMO' % (wmo[:-4], r['group']))
            room = room_mask(gd, r['x'], r['y'], *r['texels'])
            r['yd2'] = round(float(room.mean()) * r['texels'][0] * r['texels'][1] / 4)
            if r['status'] == 'NOROW':
                r['status'] = 'HOLE'
                r['stock'] = self.stock_path(wmo) and r['src'].lower() not in self.w.stock_trs
            elif r['status'] in ('MISSING', 'TRUNCATED', 'BROKEN'):
                r.update(status='GREEN', stock=False)
            else:
                path = 'TEXTURES\\MINIMAP\\' + r['dst']
                r['stock'] = self.stock_path(path) and self.stock_path(wmo)
                pic = decode(self.fs.read(path))
                if pic and r['status'] == 'OK':
                    from PIL import Image
                    lit = (pic[1] & (pic[0] > 6).any(2)).astype(np.uint8) * 255
                    lit = np.asarray(Image.fromarray(lit).resize(room.shape, Image.BOX)) > 60
                    r['lit'] = round(float((lit & room).sum() / max(1, room.sum())), 2)
                    r['grain'] = grain(*pic)
                    if r['yd2'] >= MIN_ROOM and r['lit'] < 0.15:
                        r['status'] = 'EMPTY'
                        r['stock'] = r['stock'] or bool(r.get('own'))   # Blizzard's thin roof frame
                    elif (r['grain'] or 0) >= GRAIN_SHARE:
                        r.update(status='GRAIN', stock=self.stock_path(path))
            out.append(r)
        have = [r for r in out if r['status'] in ('OK', 'GRAIN', 'WRONG')]
        if not have:
            for r in out:
                if r['status'] in ('HOLE', 'EMPTY'):
                    r['status'] = 'NOMAP'
        for r in out:
            r.update(kind='wmo', wmo=wmo, ns=ns)
            if r['status'] in ('HOLE', 'NOMAP') and r.get('yd2', 0) < MIN_ROOM:
                r['status'] = 'OK'
        return out

    def _whole(self, wmo: str) -> dict:
        root = self.fs.read(wmo)
        for m, o, _sz in chunks(root):
            if m == 'MOHD':
                ng, bbox = struct.unpack_from('<I', root, o + 4)[0], struct.unpack_from('<6f', root, o + 36)
        miss = []
        for x, y, _tx, _ty in group_quads(bbox):
            row = self.w.trs.get(('%s_%03d_%02d_%02d.blp' % (wmo[len('WORLD\\'):-4], ng, x, y)).lower())
            if not row or not self.fs.read('TEXTURES\\MINIMAP\\' + row[1]):
                miss.append((x, y))
        n = len(group_quads(bbox))
        return dict(src='%s_%03d_*' % (wmo[len('WORLD\\'):-4], ng), group=ng, whole=True, n=len(miss),
                    yd2=round((bbox[3] - bbox[0]) * (bbox[4] - bbox[1])),
                    status='NOMAP' if len(miss) == n else 'HOLE' if miss else 'OK', stock=self.stock_path(wmo))

    def cata_terrain(self, rec: dict) -> Optional[bytes]:
        """The Cataclysm 4.3.4 tile of the same map cell, for comparing."""
        p = WHITEMANE_MINIMAPS / rec['map'] / rec['src'].split('\\')[-1]
        return p.read_bytes() if p.is_file() else None


def write_sheet(sv: Survey, recs: List[dict], path, most: int = 48, px: int = 256) -> int:
    """Labelled pictures of the worst records that have one. Clear pixels are purple."""
    from PIL import Image, ImageDraw
    key = {'BLOCKS': lambda r: -r['n'], 'GRAIN': lambda r: -r['grain'], 'EMPTY': lambda r: -r['yd2'],
           'WRONG': lambda r: -r['yd2']}
    kinds = [sorted({r['dst']: r for r in recs if r['status'] == s and r.get('dst')}.values(), key=k)
             for s, k in key.items()]
    pick = [r for k in kinds for r in k[:max(8, most // max(1, sum(map(bool, kinds))))]][:most]
    im = Image.new('RGB', (min(8, max(1, len(pick))) * px, max(1, math.ceil(len(pick) / 8)) * (px + 24)))
    d = ImageDraw.Draw(im)
    for i, r in enumerate(pick):
        x, y = i % 8 * px, i // 8 * (px + 24)
        pic, op = decode(sv.fs.read('TEXTURES\\MINIMAP\\' + r['dst']))
        a = pic.astype(np.uint8)
        a[~op] = (90, 0, 90)
        t = Image.fromarray(a)
        if r['status'] == 'GRAIN' and t.width > px:
            t = t.crop((0, 0, px, px))              # full size, or the pattern is lost
        z = px / max(t.size)
        im.paste(t.resize((max(1, int(t.width * z)), max(1, int(t.height * z))), Image.NEAREST), (x, y + 24))
        d.text((x, y), r['src'].split('\\')[-1] if r['kind'] == 'wmo' else r['src'], fill='white')
        d.text((x, y + 12), '%s %s' % (r['status'], ' '.join(
            '%s %s' % (k, r[k]) for k in ('n', 'grain', 'lit', 'fit') if r.get(k) is not None)), fill='yellow')
    im.save(path)
    return len(pick)


_S = None


def _tile(t):
    r = _S.read_tile(t)
    r['zones'] = dict(r['zones'])
    return r, (_S.terrain(t) if t[2] is not None else None)


def _wmo(k):
    return k, _S.own_zone(*k), [] if _S.skip_stock and _S.untouched(k[0]) else _S.interior(*k)


def run(zones: List[int], trs_from_db: bool = False, jobs: int = 5, log=lambda *_: None,
        with_stock: bool = False):
    """Survey `zones` (all when empty): (Survey, [records with 'zones'])."""
    global _S
    from multiprocessing import get_context
    _S = Survey(trs_from_db)
    _S.skip_stock = not with_stock
    tiles = _S.map_tiles()
    if zones:
        ids = {i for i, r in _S.w.maps.items() if any(i == _S.a.AT[z][1] for z in zones)}
        import json
        from lib.wmo_minimap import SWAPS_JSON
        for z in zones:
            ids |= set(json.loads(SWAPS_JSON.read_text()).get(str(z), {}).get('swap_maps', []))
        tiles = [t for t in tiles if t[0] in ids]
        fam = set().union(*(_S.a.family(z) for z in zones))
        for mdir in {t[1] for t in tiles}:          # the server's area grids name the tiles at once
            keep = _S.a._server_tiles(mdir, fam)
            if keep:
                tiles = [t for t in tiles if t[1] != mdir or t[2:] in keep]
    recs, placed = [], defaultdict(set)
    # open the archives once, so the forked workers share the decoded tables
    for p in {_S.fs.index[k] for k in list(_S.fs.index)[::50]}:
        k = next(k for k, v in _S.fs.index.items() if v == p)
        _S.fs.read(k)
    with get_context('fork').Pool(jobs) as pool:
        for r, ter in pool.imap_unordered(_tile, tiles, 8):
            if zones and not set(r['zones']) & set(zones):
                continue
            for name, ns, z in r['wmos']:
                placed[(name, ns)].add(z)
            for k, v in r['at'].items():
                _S.places.setdefault(k, v)
            if ter and r['zones']:
                recs.append(dict(ter, zones=r['zones']))
        log('%d map tiles read, %d buildings' % (len(tiles), len(placed)))
        for k, own, rows in pool.imap_unordered(_wmo, sorted(placed), 2):
            at = placed[k] if own is None or own in placed[k] else {own}
            at = at - {0} or at             # 0 = a chunk without an area id
            for x in rows:
                recs.append(dict(x, zones={z: 0 for z in at}))
    for r in recs:
        if r['status'] in BAD_ORDER:
            r['go'] = _S.go_to(r) if r['kind'] == 'wmo' else r.get('go')
    if zones:
        recs = [r for r in recs if set(r['zones']) & set(zones)]
    return _S, recs
