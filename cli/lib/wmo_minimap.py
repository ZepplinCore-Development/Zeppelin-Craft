"""Minimap tile audit and repair (ACF-217): what the client draws inside every WMO placed on a
zone's tiles, and which md5translate rows can never load, decoded from the SERVED MPQs.

Client rules (wowdecomp Ui/MinimapFrame.cpp, WorldClient/MapObj.cpp, Services/Texture.cpp):
  * Inside a WMO (WMOAreaTable group row flags not 0x20) the minimap draws one quad texture
    per group quad: src = '<MWMO name minus "World\\", no ext>_%03d_%02d_%02d.blp'
    (group index, quad x along the group bbox X, quad y along Y), looked up
    case-insensitively in Textures\\Minimap\\md5translate.trs. The row's right side is a
    path under Textures\\Minimap\\.
  * Quads come from the CURRENT group plus every group reached through portals whose
    (flags & 0x48) matches; exterior groups (0x8) are never asked for while inside.
  * Quad grid: 128 yd cells from the group bbox minimum (MOGP header bbox);
    count = ceil(size / 128) per axis; texels per quad = next pow2 of size * 2,
    clamped to 32..256 (the BLP's own size does not change the area it covers).
  * NO trs row -> 'No minimap texture' SysMsg, the quad is skipped: BLACK, not green.
  * Row present but the file does not load -> Texture.cpp FillInSolidTexture(0xFF00FF00):
    solid GREEN quad.
  * LoadMD5Names copies the right side into MINIMAPMD5NAME::m_md5Name[40]: a destination
    longer than 39 characters is silently TRUNCATED ('...\\x_51_29.bl') and draws GREEN.
    Blizzard's names are '<32 hex>.blp' = 36. Open Azeroth and our own swap rows have
    hundreds of longer ones (296 on 2026-12-20). The same cap applies to terrain tiles.
  * LoadMD5Names stops BEFORE the file's last line (it breaks when the cursor reaches the
    end): a row appended at the very end of a hand-made .trs is ignored. trs-generate output
    ends in a stock ZulAman row, so this only bites test overlays.

Traps:
  * The tile resolves in CLIENT LOAD ORDER over the served PATCH-*.MPQ files, never from a
    zpak tree. A terrain-swap zone streams its swap dirs' split tiles (_obj0 = placements),
    which can place a different WMO at the same spot (Allen Farmstead: GILNEAS_HOUSE_F on
    Azeroth, GILNEAS_HOUSE_F_DESTROYED on GilneasPhase1), so scan the swap dirs too.
  * Repairs ship the SAME tile bytes under the stock naming, Textures\\Minimap\\<md5(src)>.blp
    (36 chars), and re-point the row. Never invent a longer folder scheme for fixed tiles.
    md5translate is a DBC-style table (ACF-201): the rows go in a zpak dbc/ SQL file and only
    reach the client through `zep build patch-mpq -p Z --parse-build`.
  * 'layout' = DXT1 block layout of a 1-bit-alpha tile. Open Azeroth's re-encodes mix c0 > c1
    blocks (~35%); Blizzard's are (almost) all c0 <= c1. Reported for information only: it is
    NOT shown to cause green (Cata originals with the same bytes structure still drew green in
    the ACI-595 cellar test, and the Vulkan/D3D BC1 paths decode both modes).
  * WRONG = the tile loads but shows another room. A patch that replaces a WMO can store the
    same rooms under other group numbers while the rows and tiles stay stock: Open Azeroth's
    Undercity (PATCH-O) has stock group 205 as group 15, 204 as 16 and so on, so every room
    drew a different room's picture (ACI-371's Orgrimmar "+9" was the same thing). Two tests:
      - lineage: the row is still the stock row, and the stock WMO's group of that number is
        a different room (floor box differs). Certain; 'want' names the stock tile that
        belongs to the room, None when stock has no such room (new geometry).
      - fit: overlap (intersection / union) of the tile's opaque pixels with the group's own
        geometry seen from above. Undercity, stock tiles on the stock WMO: 0.8-1.0; the same
        tiles on the served WMO: almost all under 0.7. Works for any WMO, stock or not.
        A tile rendered with neighbours (minimap-gen --composite) covers more than its own
        group, so only the group's uncovered part counts against it when the row is not stock;
        it is WRONG all the same when a stock tile of this very room fits and it does not
        (Orgrimmar: 13 rooms were hidden by a larger room's picture, ACI-371).
    A row that points at the stock tile of the same room is right WHATEVER its fit ('own'):
    Blizzard draws roofs and lofts as a thin frame (fit 0.1-0.6) on purpose. The client draws
    the quads from low to high with the current group last (RenderInsideSortQuads), so a solid
    roof picture would cover the room under it. Never render those "better" with minimap-gen.
  * NOROW quads also name the stock tile of that room when the stock WMO had it ('want').
  * An added building can be a stock one under another folder with more rooms and other group
    numbers (Open Azeroth's OPEN_SILVERMOON, ACI-726): stock_twin finds it by file name, and
    --fix gives its rooms rows that point at the stock tiles. same_building finds the ones that
    were renamed as well (Open Azeroth's BLASTEDLAND_BARRACKS is WESTFALL_BARRACKS).
  * --fix re-points WRONG and NOROW quads at the stock tile named by 'want' (a row only, the
    stock file already ships). It leaves alone what has no usable stock tile: want None (new
    geometry) or want_fit under MIN_INK (Undercity's throne dome: the stock tile is blank).
    A stock tile one pow2 size too large (Stormwind 169-172: room 15.98 yd, stock 16.03) is
    cropped to the quad and shipped; re-pointing alone would draw it squeezed.
    Render the rest with `zep build minimap-gen`, or accept the black. NOROW without a want is
    normal: Cata itself ships no tile for many quads.
  * A Cataclysm building that was added without rows has no picture at all (ACI-726: 61 of them,
    Vashj'ir, Uldum, Hyjal, Kezan ...). Its Cata 4.3.4 tiles fit as they are, same group numbers
    and sizes: add_cata marks them, --cata --fix ships them. Thin-framed ones (chains, lofts,
    glass floors) have a low fit on Blizzard's own WMO too, so the Cata WMO's floor box decides
    first and the fit only where that file is missing or differs.
"""
import functools
import hashlib
import math
import os
import re
import struct
from pathlib import Path
from typing import Dict, List, Optional

from lib.zone_audio import Audit, chunks, norm, parse_wdbc

WHITEMANE_MINIMAPS = Path('/workspace/project/Zeppelin-Tools/whitemane-15595/extracted/World/Minimaps')
MD5NAME_MAX = 39            # MINIMAPMD5NAME::m_md5Name[40] incl. the NUL
QUAD = 128.0                # s_minimapTexelSize 0.5 * 256
SWAPS_JSON = Path(__file__).resolve().parent.parent / 'data' / 'terrain_swaps.json'
GREEN = ('MISSING', 'TRUNCATED', 'BROKEN')
BAD = GREEN + ('WRONG',)
MIN_FIT = 0.70              # tile / room overlap below this = another room's picture
MIN_INK = 0.10              # a stock tile of the same room with less than this is blank
FIT_N = 64                  # both shapes are compared on a 64 x 64 grid
SAME_ROOM = 2.0             # yards a floor box may differ between two builds of one room


def _pow2_texels(size: float) -> int:
    t = 1 << max(0, math.ceil(math.log2(max(size, 1e-3) * 2.0)))
    return max(32, min(256, t))


def group_quads(bbox) -> List[tuple]:
    """(x, y, texels_x, texels_y) for every quad the client builds over a group bbox."""
    sx, sy = bbox[3] - bbox[0], bbox[4] - bbox[1]
    tx, ty = _pow2_texels(sx), _pow2_texels(sy)
    return [(x, y, tx, ty) for y in range(max(1, math.ceil(sy / QUAD)))
            for x in range(max(1, math.ceil(sx / QUAD)))]


def blp_layout(data: bytes) -> str:
    """'ok', 'mixed' (1-bit-alpha DXT1 with any c0 > c1 block), 'short' or 'notblp'."""
    if data[:4] != b'BLP2' or len(data) < 148:
        return 'notblp'
    comp, adepth, atype = data[8], data[9], data[10]
    off, size = struct.unpack_from('<I', data, 20)[0], struct.unpack_from('<I', data, 84)[0]
    if off + size > len(data):
        return 'short'
    if comp == 2 and adepth == 1 and atype == 0:
        for b in range(off, off + size, 8):
            c0, c1 = struct.unpack_from('<HH', data, b)
            if c0 > c1:
                return 'mixed'
    return 'ok'


def opaque_mask(data: bytes):
    """FIT_N x FIT_N bool grid of a DXT1 minimap tile's opaque texels, None if not DXT1."""
    import numpy as np
    from PIL import Image
    if data[8] != 2 or data[10] != 0:
        return None
    w, h = struct.unpack_from('<II', data, 12)
    if w % 4 or h % 4:
        return None
    b = np.frombuffer(data, np.uint8, (w // 4) * (h // 4) * 8,
                      struct.unpack_from('<I', data, 20)[0]).reshape(-1, 8)
    c, bits = b[:, :4].copy().view('<u2'), b[:, 4:].copy().view('<u4')
    idx = (bits >> (2 * np.arange(16, dtype=np.uint32))) & 3
    op = ~((c[:, :1] <= c[:, 1:]) & (idx == 3))         # index 3 is clear only when c0 <= c1
    op = op.reshape(h // 4, w // 4, 4, 4).transpose(0, 2, 1, 3).reshape(h, w)
    return np.asarray(Image.fromarray(op.astype(np.uint8) * 255).resize((FIT_N, FIT_N), Image.BOX)) > 127


@functools.lru_cache(maxsize=64)
def room_mask(group: bytes, x: int, y: int, tx: int, ty: int):
    """FIT_N x FIT_N bool grid of a group's drawn triangles seen from above, over quad (x, y):
    columns = world X, rows = world Y with +Y up, from the MOGP bbox minimum."""
    import numpy as np
    from PIL import Image, ImageDraw
    im = Image.new('1', (FIT_N, FIT_N))
    for m, o, sz in chunks(group):
        if m == 'MOGP':
            bbox = struct.unpack_from('<6f', group, o + 12)
            sub = group[o + 68:o + sz]
            break
    c = {}
    for m, o, sz in chunks(sub):
        c.setdefault(m, sub[o:o + sz])
    if not all(k in c for k in ('MOVT', 'MOVI', 'MOPY')):
        return np.asarray(im)
    v = np.frombuffer(c['MOVT'], '<f4').reshape(-1, 3)
    tri = np.frombuffer(c['MOVI'], '<u2').reshape(-1, 3)
    mat = np.frombuffer(c['MOPY'], np.uint8).reshape(-1, 2)[:, 1]
    cw, ch = tx / 2.0, ty / 2.0
    px = (v[:, 0] - bbox[0] - x * cw) / cw * FIT_N
    py = (1 - (v[:, 1] - bbox[1] - y * ch) / ch) * FIT_N
    p = np.stack([px, py], -1)[tri[mat != 0xFF]]        # 0xFF = collision only
    p = p[((p.max(1) >= -1) & (p.min(1) <= FIT_N)).all(1)]      # the quad's own triangles
    p = np.unique(np.round(p.reshape(-1, 6) * 4).astype(np.int32), axis=0) / 4.0
    ink = ImageDraw.Draw(im).draw
    for t in p.tolist():
        ink.draw_polygon(t, 1, 1)
    return np.asarray(im)


def tile_fit(tile: bytes, group: bytes, x: int, y: int, tx: int, ty: int):
    """(overlap 0..1, share of the room the tile covers 0..1), or None when either shape is
    (nearly) empty or the tile is not DXT1."""
    a = opaque_mask(tile)
    if a is None:
        return None
    r = room_mask(group, x, y, tx, ty)
    if r.mean() < 0.02 or (a | r).mean() < 0.02:
        return None
    both = float((a & r).sum())
    return round(both / float((a | r).sum()), 2), round(both / float(r.sum()), 2)


def crop_tile(data: bytes, tx: int, ty: int) -> Optional[bytes]:
    """The tx x ty texels at the bbox minimum (left, bottom) of a larger DXT1 tile, block for
    block; None when the tile is not DXT1 or not larger. For a room whose replaced group is a
    hair smaller and so falls in the next lower pow2 size: the client would squeeze the tile."""
    if data[:4] != b'BLP2' or data[8] != 2 or data[10] != 0:
        return None
    w, h = struct.unpack_from('<II', data, 12)
    if w % 4 or h % 4 or tx > w or ty > h or (tx, ty) == (w, h):
        return None
    off, row = struct.unpack_from('<I', data, 20)[0], w // 4 * 8
    px = b''.join(data[off + y * row:off + y * row + tx // 4 * 8]
                  for y in range((h - ty) // 4, h // 4))
    hdr = bytearray(data[:148]) + bytes(1024)
    hdr[11] = 0                                         # no mip levels
    struct.pack_into('<II', hdr, 12, tx, ty)
    struct.pack_into('<32I', hdr, 20, len(hdr), *[0] * 15, len(px), *[0] * 15)
    return bytes(hdr) + px


def same_room(p, q) -> bool:
    return max(abs(a - b) for a, b in zip(p, q)) <= SAME_ROOM


def stock_name(src: str) -> str:
    """Blizzard-style destination for a src key: '<md5 of lower-case src>.blp' (36 chars)."""
    return hashlib.md5(src.lower().encode('latin1')).hexdigest() + '.blp'


def _cata_index() -> Dict[str, Path]:
    out = {}
    root = WHITEMANE_MINIMAPS / 'WMO'
    if root.is_dir():
        for dp, _dn, fns in os.walk(root):
            for f in fns:
                p = Path(dp) / f
                out[norm(str(p.relative_to(WHITEMANE_MINIMAPS.parent.parent)))] = p
    return out


class WmoMinimapAudit:
    def __init__(self, audit: Optional[Audit] = None, trs_from_db: bool = False):
        if audit is None:
            from lib.mpq_read import FastFS
            audit = Audit(fs=FastFS())
        self.a = audit
        self.fs = self.a.fs
        from lib.trs_utils import parse_trs
        if trs_from_db:
            # the live dbc.md5translate table = what the NEXT PATCH-Z build ships
            import tempfile
            from lib.trs_utils import export_trs_from_db
            from lib.patch_builder import DBCConfig
            cfg = DBCConfig.from_env(Path(__file__).resolve().parent.parent / '.env')
            with tempfile.TemporaryDirectory() as td:
                out = Path(td) / 'md5translate.trs'
                export_trs_from_db(cfg, cfg.live, out)
                self.trs = parse_trs(out.read_bytes())
        else:
            self.trs = parse_trs(self.fs.read('TEXTURES\\MINIMAP\\MD5TRANSLATE.TRS'))
        self.maps, self._ms = parse_wdbc(self.fs.read('DBFilesClient\\Map.dbc'))
        self._cata = self._cata_wmo = None
        self._by_name = self._by_box = None
        # the stock layer: what the client had before our (PATCH-*) archives
        self._stock = {}
        rank = {m: i for i, m in enumerate(self.fs.order)}
        for (mpq, k) in self.fs.orig:
            if not os.path.basename(mpq).startswith('PATCH-') and rank[mpq] >= rank.get(self._stock.get(k), -1):
                self._stock[k] = mpq
        self.stock_trs = parse_trs(self.stock_read('TEXTURES\\MINIMAP\\MD5TRANSLATE.TRS') or b'')

    def warm(self, paths) -> None:
        """Extract files into the cache four at a time (one mpqcli run per file; first runs of
        a city are otherwise minutes of waiting). Nothing to do for lib.mpq_read.FastFS."""
        if hasattr(self.fs, '_mpq'):
            return
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as pool:
            for _ in pool.map(lambda p: self.fs.read(p) and None, {norm(p) for p in paths}):
                pass

    def stock_read(self, path: str) -> Optional[bytes]:
        """The stock archives' copy of a file, whatever our patches put over it."""
        k = norm(path)
        if k not in self._stock:
            return None
        saved = self.fs.index[k]
        self.fs.index[k] = self._stock[k]
        try:
            return self.fs.read(k)
        finally:
            self.fs.index[k] = saved

    def stock_twin(self, wmo: str) -> str:
        """The stock WMO whose rooms and tiles `wmo` may share: itself when the stock client has
        it, else the stock building of the same file name in another folder (Open Azeroth's
        OPEN_SILVERMOON\\SILVERMOON_CITY_01 is SILVERMOON\\SILVERMOON_CITY_01 with more groups).
        Rooms are still matched one by one on their floor box, so a mere namesake gives none."""
        k = norm(wmo)
        if k in self._stock:
            return wmo
        if self._by_name is None:
            self._by_name = {}
            for f in sorted(self._stock):
                if f.endswith('.WMO'):
                    self._by_name.setdefault(f.split('\\')[-1], f)
        return self._by_name.get(k.split('\\')[-1]) or self.same_building(wmo) or wmo

    @functools.lru_cache(None)
    def same_building(self, wmo: str) -> Optional[str]:
        """The stock WMO with the very same building box and room count under another file name
        (Open Azeroth's BLASTEDLAND_BARRACKS is WESTFALL_BARRACKS, ACI-726); of several, the one
        that shares most textures. None when stock has no such building."""
        def head(d):
            c = {m: (o, z) for m, o, z in chunks(d or b'')}
            if 'MOHD' not in c:
                return None, set()
            o, (t, z) = c['MOHD'][0], c.get('MOTX', (0, 0))
            box = struct.unpack_from('<6f', d, o + 36)
            return (struct.unpack_from('<I', d, o + 4)[0], *(round(v, 1) for v in box)), set(d[t:t + z].upper().split(b'\0'))
        if self._by_box is None:
            self._by_box = {}
            for f in sorted(self._stock):
                if f.endswith('.WMO') and not re.search(r'_\d{3}\.WMO$', f):
                    key, tex = head(self.stock_read(f))
                    if key:
                        self._by_box.setdefault(key, []).append((tex, f))
        key, tex = head(self.fs.read(wmo))
        twins = self._by_box.get(key, ())
        return max(twins, key=lambda t: len(t[0] & tex))[1] if twins else None

    def stock_boxes(self, wmo: str, twin: bool = False) -> Dict[int, tuple]:
        """{group number: MOGP bbox} of the stock WMO a patch replaced ({} if not replaced).
        twin=True: wmo is the stock_twin of an added building, replaced or not."""
        where = self._stock.get(norm(wmo))
        if where is None or (where == self.fs.where(wmo) and not twin):
            return {}
        out = {}
        for g in range(1000):
            d = self.stock_read('%s_%03d.WMO' % (wmo[:-4], g))
            if d is None:
                break
            for m, o, sz in chunks(d):
                if m == 'MOGP':
                    out[g] = struct.unpack_from('<6f', d, o + 12)
                    break
        return out

    def judge_art(self, rec: dict, bbox, gd: bytes, boxes: Dict[int, tuple], stem: str) -> None:
        """Turn an OK record into WRONG when its tile shows another room (module docstring)."""
        srow = self.stock_trs.get(rec['src'].lower())
        is_stock = bool(srow) and srow[1].lower() == rec['dst'].lower()
        fit = tile_fit(self.fs.read('TEXTURES\\MINIMAP\\' + rec['dst']), gd, rec['x'], rec['y'], *rec['texels'])
        rec['fit'] = fit[0] if fit else None
        home = next((g for g, b in boxes.items() if same_room(b, bbox)), None)
        hrow = home is not None and self.stock_trs.get(
            ('%s_%03d_%02d_%02d.blp' % (stem, home, rec['x'], rec['y'])).lower())
        if hrow and hrow[1].lower() == rec['dst'].lower() and not (fit and fit[0] < MIN_INK):
            rec['own'] = True
            return
        if rec.get('cata') and fit and min(fit) < MIN_FIT:     # Blizzard's Cata tile, shipped by --cata
            box = self.cata_box(rec['wmo'], rec['group'])
            if box and same_room(box, bbox) and Path(rec['cata']).read_bytes() == \
                    self.fs.read('TEXTURES\\MINIMAP\\' + rec['dst']):
                rec['own'] = True
                return
        if is_stock and rec['group'] in boxes:
            if same_room(boxes[rec['group']], bbox):
                return
            rec.update(status='WRONG', why='tile of another room (stock numbering)')
        elif fit and fit[0 if is_stock else 1] < MIN_FIT:
            rec.update(status='WRONG', why='picture does not fit the room')
        elif fit and fit[0] < MIN_FIT and hrow:
            q = dict(rec)
            self.find_want(q, bbox, gd, boxes, stem)
            if (q.get('want_fit') or 0) >= MIN_FIT:
                rec.update(q, status='WRONG', why='picture of a larger room')
            return
        else:
            return
        self.find_want(rec, bbox, gd, boxes, stem)

    def find_want(self, rec: dict, bbox, gd: bytes, boxes: Dict[int, tuple], stem: str) -> None:
        """Name the stock tile drawn for this room (same floor box in the replaced stock WMO)
        and how well it fits."""
        rec['want'] = None
        for g, b in boxes.items():
            if same_room(b, bbox):
                w = self.stock_trs.get(('%s_%03d_%02d_%02d.blp' % (stem, g, rec['x'], rec['y'])).lower())
                rec['want'], rec['want_dst'], rec['want_dir'] = w or (None, None, None)
                wt = w and self.stock_read('TEXTURES\\MINIMAP\\' + w[1])
                wf = wt and tile_fit(wt, gd, rec['x'], rec['y'], *rec['texels'])
                rec['want_fit'] = wf[0] if wf else None
                cut = crop_tile(wt, *rec['texels']) if wf and wf[0] < MIN_FIT else None
                cf = cut and tile_fit(cut, gd, rec['x'], rec['y'], *rec['texels'])
                if cf and cf[0] >= MIN_FIT:
                    rec.update(want_crop=True, want_fit=cf[0])
                elif cut and wf[0] < MIN_FIT:
                    rec['want_squeezed'] = True
                break

    def cata_tile(self, src: str) -> Optional[Path]:
        if self._cata is None:
            self._cata = _cata_index()
        return self._cata.get(norm('WORLD\\MINIMAPS\\' + src))

    def cata_box(self, wmo: str, g: int) -> Optional[tuple]:
        """MOGP bbox of a group in the Cata 4.3.4 WMO, None when that file is not extracted."""
        if self._cata_wmo is None:
            self._cata_wmo = {}
            for dp, _dn, fns in os.walk(WHITEMANE_MINIMAPS.parent / 'wmo'):
                for f in fns:
                    p = Path(dp) / f
                    self._cata_wmo[norm('WORLD\\' + str(p.relative_to(WHITEMANE_MINIMAPS.parent)))] = p
        p = self._cata_wmo.get(norm('%s_%03d.WMO' % (wmo[:-4], g)))
        for m, o, _sz in chunks(p.read_bytes()) if p else ():
            if m == 'MOGP':
                return struct.unpack_from('<6f', p.read_bytes(), o + 12)
        return None

    def add_cata(self, recs: List[dict]) -> None:
        """Set 'cata_ok' on the NOROW quads whose Cata tile shows this very room, in buildings
        none of whose rooms has a row (a partly mapped one is left as its maker mapped it)."""
        mapped = {r['wmo'] for r in recs if r['status'] not in ('NOROW', 'NOWMO')}
        for r in recs:
            if r['status'] != 'NOROW' or not r.get('cata') or r.get('want') or r['wmo'] in mapped:
                continue
            gd, tile = self.fs.read('%s_%03d.WMO' % (r['wmo'][:-4], r['group'])), Path(r['cata']).read_bytes()
            bbox = next(struct.unpack_from('<6f', gd, o + 12) for m, o, _s in chunks(gd) if m == 'MOGP')
            box = self.cata_box(r['wmo'], r['group'])
            fit = tile_fit(tile, gd, r['x'], r['y'], *r['texels'])
            r['fit'] = fit[0] if fit else None
            r['cata_ok'] = blp_layout(tile) in ('ok', 'mixed') and (
                bool(box and same_room(box, bbox)) or bool(fit and fit[0] >= MIN_FIT))

    def classify(self, row) -> dict:
        """Status of one trs row (src, dst, dir) as the client will see it."""
        rec = dict(src=row[0], dst=row[1], dir=row[2])
        if len(row[1]) > MD5NAME_MAX:
            rec['status'] = 'TRUNCATED'
            path = 'TEXTURES\\MINIMAP\\' + row[1]
            rec['archive'] = os.path.basename(self.fs.where(path)) if self.fs.exists(path) else None
            return rec
        path = 'TEXTURES\\MINIMAP\\' + row[1]
        data = self.fs.read(path)
        if data is None:
            rec['status'] = 'MISSING'
            return rec
        lay = blp_layout(data)
        rec['archive'] = os.path.basename(self.fs.where(path))
        rec['layout'] = lay
        rec['status'] = 'OK' if lay in ('ok', 'mixed') else 'BROKEN'
        return rec

    def long_rows(self) -> List[dict]:
        """Every served trs row whose destination the client truncates (any map, any WMO)."""
        return [self.classify(r) for r in self.trs.values() if len(r[1]) > MD5NAME_MAX]

    # -- placements ----------------------------------------------------------------
    def map_dirs(self, zone: int) -> List[str]:
        import json
        base = self.a.AT[zone][1]
        dirs = [self._ms(self.maps[base][1])]
        swaps = json.loads(SWAPS_JSON.read_text()).get(str(zone), {}).get('swap_maps', [])
        dirs += [self._ms(self.maps[m][1]) for m in swaps if m in self.maps]
        return dirs

    def interior_tiles(self, zone: int, mdir: str):
        """(ADT tiles, wmoIDs) of a zone that is nothing but a WMO: no terrain chunk carries
        its area id (Undercity 1497 lies under Tirisfal's), so take the tiles under its world
        map rectangle and only the WMOs whose WMOAreaTable rows name the zone."""
        fam = set(self.a.family(zone))
        wids = {r[1] for r in self.a.WA.values() if r[10] in fam}
        recs, _s = parse_wdbc(self.fs.read('DBFilesClient\\WorldMapArea.dbc'))
        keep = set()
        for r in recs.values():
            if r[2] == zone and r[1] == self.a.AT[zone][1]:
                left, right, top, bottom = struct.unpack('<4f', struct.pack('<4I', *[v & 0xFFFFFFFF for v in r[4:8]]))
                cell = lambda v: int(32 - v / (1600 / 3.0))
                keep |= {(x, y) for x in range(cell(left), cell(right) + 1)
                         for y in range(cell(top), cell(bottom) + 1)}
        return keep, wids

    def wmo_id(self, wmo: str) -> int:
        for m, o, sz in chunks(self.fs.read(wmo) or b''):
            if m == 'MOHD':
                return struct.unpack_from('<I', self.fs.read(wmo), o + 32)[0]
        return 0

    def placed(self, zone: int) -> Dict[tuple, List[str]]:
        """{(WMO name, map dir): [tiles]} for every WMO placed on the zone's tiles of its base
        map (server AREA grid holds the zone) and on every tile of its swap dirs."""
        fam = set(self.a.family(zone))
        out, wids = {}, None
        for i, mdir in enumerate(self.map_dirs(zone)):
            pre = 'WORLD\\MAPS\\%s\\%s_' % (mdir.upper(), mdir.upper())
            tiles = sorted({k for k in self.fs.index if k.startswith(pre) and k.endswith('.ADT')
                            and '_OBJ' not in k and '_TEX' not in k and '_LOD' not in k})
            keep = self.a._server_tiles(mdir, fam) if i == 0 else None
            if keep is not None and not keep:
                keep, wids = self.interior_tiles(zone, mdir)
            if keep is not None:
                tiles = [t for t in tiles if tuple(int(x) for x in t[len(pre):-4].split('_')[:2]) in keep]
            self.warm(t[:-4] + '_OBJ0.ADT' if self.fs.exists(t[:-4] + '_OBJ0.ADT') else t for t in tiles)
            for t in tiles:
                od = self.fs.read(t[:-4] + '_OBJ0.ADT') if self.fs.exists(t[:-4] + '_OBJ0.ADT') else self.fs.read(t)
                if not od:
                    continue
                mwmo, offs = b'', ()
                for m, o, sz in chunks(od):
                    if m == 'MWMO':
                        mwmo = od[o:o + sz]
                    elif m == 'MWID':
                        offs = struct.unpack_from('<%dI' % (sz // 4), od, o)
                    elif m == 'MODF':
                        for k in range(sz // 64):
                            off = offs[struct.unpack_from('<I', od, o + k * 64)[0]]
                            name = mwmo[off:mwmo.index(b'\0', off)].decode('latin1').upper()
                            out.setdefault((name, mdir), [])
                            if os.path.basename(t) not in out[(name, mdir)]:
                                out[(name, mdir)].append(os.path.basename(t))
        if wids is not None:
            out = {k: v for k, v in out.items() if self.wmo_id(k[0]) in wids}
        return out

    # -- per quad ------------------------------------------------------------------
    def quads(self, wmo: str, only=None) -> List[dict]:
        """Every quad the client can ask for inside `wmo` (non-exterior groups, or exactly the
        group numbers in `only`), classified."""
        root = self.fs.read(wmo)
        if root is None:
            return [dict(wmo=wmo, status='NOWMO')]
        ng = 0
        for m, o, sz in chunks(root):
            if m == 'MOHD':
                ng = struct.unpack_from('<I', root, o + 4)[0]
        stem = wmo[len('WORLD\\'):-len('.WMO')]
        twin = self.stock_twin(wmo)
        tstem = twin[len('WORLD\\'):-len('.WMO')]
        out, boxes = [], self.stock_boxes(twin, twin != wmo)
        self.warm('%s_%03d.WMO' % (wmo[:-4], g) for g in range(ng))
        self.warm('TEXTURES\\MINIMAP\\' + r[1] for k, r in self.trs.items()
                  if re.fullmatch(re.escape(stem.lower()) + r'_\d{3}_\d\d_\d\d\.blp', k))
        for g in range(ng):
            gd = self.fs.read('%s_%03d.WMO' % (wmo[:-4], g))
            if gd is None:
                continue
            for m, o, sz in chunks(gd):
                if m == 'MOGP':
                    flags = struct.unpack_from('<I', gd, o + 8)[0]
                    bbox = struct.unpack_from('<6f', gd, o + 12)
                    break
            else:
                continue
            if flags & 0x8 if only is None else g not in only:
                continue
            for x, y, tx, ty in group_quads(bbox):
                src = '%s_%03d_%02d_%02d.blp' % (stem, g, x, y)
                row = self.trs.get(src.lower())
                rec = self.classify(row) if row else dict(src=src.lower(), dst=None, dir=None, status='NOROW')
                rec.update(wmo=wmo, group=g, x=x, y=y, texels=(tx, ty), indoor=bool(flags & 0x2000))
                rec['cata'] = str(self.cata_tile(rec['src']) or '') or None
                if rec['status'] == 'OK':
                    self.judge_art(rec, bbox, gd, boxes, tstem)
                elif rec['status'] == 'NOROW':
                    self.find_want(rec, bbox, gd, boxes, tstem)
                out.append(rec)
        return out

    def scan(self, zones: List[int]) -> List[dict]:
        seen, out = set(), []
        for z in zones:
            for (wmo, mdir), tiles in sorted(self.placed(z).items()):
                for r in ([] if wmo in seen else self.quads(wmo)):
                    r.update(zone=z, map=mdir, tiles=tiles)
                    out.append(r)
                seen.add(wmo)
        return out


# -- repair ------------------------------------------------------------------------
def sql_rows(path: Path) -> Dict[str, tuple]:
    """{src lower: (src, dst, dir)} of an md5translate SQL file emit_sql wrote ({} if none)."""
    un = lambda v: v.replace("''", "'").replace('\\\\', '\\')
    if not path.is_file():
        return {}
    rows = re.findall(r"^\('(.*)', '(.*)', '(.*)'\)[,;]$", path.read_text(), re.M)
    return {un(r[0]).lower(): tuple(un(v) for v in r) for r in rows}


def repair(records: List[dict], fs, zpak_dir: Path, sql_path: Path, task: str,
           dry: bool = False, log=print) -> List[tuple]:
    """Write the md5translate rows that repair `records`, and ship tiles where needed.

    GREEN row: ship the tile it was meant to show under the stock name
    Textures/Minimap/<md5(src)>.blp in zpak_dir source-assets and re-point src at it. Tile
    source: the file the row names (load order, full name), else the Cata 4.3.4 original.
    WRONG / NOROW quad with a fitting stock tile ('want'): row only, src -> that tile's file.
    NOROW quad with 'cata_ok' (add_cata): the Cata tile under the stock name, and its row.
    'want_crop' (the stock tile is one pow2 size larger than the quad): ship the cropped tile.
    Rows an earlier run left in sql_path are kept, so a second run on what is left over (or
    on another zone, same task) adds to the file."""
    from lib.trs_utils import emit_sql
    rows, seen = [], set()
    for r in records:
        if r['src'].lower() in seen:
            continue
        if r['status'] == 'WRONG' or (r['status'] == 'NOROW' and r.get('want')):
            seen.add(r['src'].lower())
            fit = r.get('want_fit')         # None = quad (nearly) empty in the room itself
            least = MIN_FIT if r.get('want_squeezed') else MIN_INK
            if not r.get('want') or (fit is not None and fit < least):
                log('  SKIP %s (%s): %s, render one with minimap-gen' % (
                    r['src'], r['status'], 'stock tile does not fit (%.2f)' % fit if r.get('want')
                    else 'no stock tile'))
                continue
            if not fs.exists('TEXTURES\\MINIMAP\\' + r['want_dst']):
                log('  SKIP %s: %s is not shipped' % (r['src'], r['want_dst']))
                continue
            # the stock row's own spelling with this room's group number (and folder: stock_twin)
            cased = {c.lower(): c for c in r['want'][:-len('_000_00_00.blp')].split('\\')}
            src = '\\'.join(cased.get(c.lower(), c.title()) for c in
                            r['src'][:-len('_000_00_00.blp')].split('\\')) + r['src'][-len('_000_00_00.blp'):]
            log('  %-9s row     %s -> %s (stock group %s)' % (
                r['status'], src, r['want_dst'], r['want'][-len('000_00_00.blp'):][:3]))
            dst = r['want_dst']
            if r.get('want_crop'):
                dst = stock_name(src)
                log('            cropped to %dx%d as %s' % (*r['texels'], dst))
                if not dry:
                    out = zpak_dir / 'mpq' / 'source-assets' / 'Textures' / 'Minimap' / dst
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(crop_tile(fs.read('TEXTURES\\MINIMAP\\' + r['want_dst']), *r['texels']))
            rows.append((src, dst, r['want_dir']))
            continue
        if r['status'] not in GREEN and not r.get('cata_ok'):
            continue
        seen.add(r['src'].lower())
        data = fs.read('TEXTURES\\MINIMAP\\' + r['dst']) if r.get('dst') else None
        how = 'shipped'
        if data is None and r.get('cata'):
            data, how = Path(r['cata']).read_bytes(), 'cata'
        if data is None:
            log('  SKIP %s (%s): no tile to ship' % (r['src'], r['status']))
            continue
        dst = stock_name(r['src'])
        if not dry:
            out = zpak_dir / 'mpq' / 'source-assets' / 'Textures' / 'Minimap' / dst
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        log('  %-9s %-7s %s -> %s' % (r['status'], how, r['src'], dst))
        src, sdir = r['src'], r.get('dir') or ''
        if r.get('cata_ok'):                            # Blizzard's spelling, section = its folder
            src = str(Path(r['cata']).relative_to(WHITEMANE_MINIMAPS)).replace('/', '\\')
            sdir = src.rsplit('\\', 1)[0]
        rows.append((src, dst, sdir))
    if rows and not dry:
        hdr = ['-- ' + '=' * 70,
               '-- %s  minimap tiles the client drew wrong or not at all, re-pointed' % task,
               '-- Generated by `zep build wmo-minimap-check --fix` (cli/lib/wmo_minimap.py);',
               '-- do not hand-edit: re-run the command. A tile shipped by this zpak is',
               '-- Textures/Minimap/<md5(src)>.blp (36 chars: m_md5Name[40] truncates longer',
               '-- names); any other destination is a stock tile of the same room under its',
               '-- stock group number. The .trs is regenerated on the PATCH-Z build.',
               '-- ' + '=' * 70]
        keep = sql_rows(sql_path)
        keep.update({r[0].lower(): r for r in rows})
        sql_path.parent.mkdir(parents=True, exist_ok=True)
        sql_path.write_text(emit_sql(list(keep.values()), hdr))
    return rows
