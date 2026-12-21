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
  * NOROW quads are reported, not fixed: Cata itself ships no tile for them (black there
    too). Use `zep build minimap-gen` to render one where the black is a problem.
"""
import hashlib
import math
import os
import struct
from pathlib import Path
from typing import Dict, List, Optional

from lib.zone_audio import Audit, chunks, norm, parse_wdbc

WHITEMANE_MINIMAPS = Path('/workspace/project/Zeppelin-Tools/whitemane-15595/extracted/World/Minimaps')
MD5NAME_MAX = 39            # MINIMAPMD5NAME::m_md5Name[40] incl. the NUL
QUAD = 128.0                # s_minimapTexelSize 0.5 * 256
SWAPS_JSON = Path(__file__).resolve().parent.parent / 'data' / 'terrain_swaps.json'
GREEN = ('MISSING', 'TRUNCATED', 'BROKEN')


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
        self.a = audit or Audit()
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
        self._cata = None

    def cata_tile(self, src: str) -> Optional[Path]:
        if self._cata is None:
            self._cata = _cata_index()
        return self._cata.get(norm('WORLD\\MINIMAPS\\' + src))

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

    def placed(self, zone: int) -> Dict[tuple, List[str]]:
        """{(WMO name, map dir): [tiles]} for every WMO placed on the zone's tiles of its base
        map (server AREA grid holds the zone) and on every tile of its swap dirs."""
        fam = set(self.a.family(zone))
        out = {}
        for i, mdir in enumerate(self.map_dirs(zone)):
            pre = 'WORLD\\MAPS\\%s\\%s_' % (mdir.upper(), mdir.upper())
            tiles = sorted({k for k in self.fs.index if k.startswith(pre) and k.endswith('.ADT')
                            and '_OBJ' not in k and '_TEX' not in k and '_LOD' not in k})
            keep = self.a._server_tiles(mdir, fam) if i == 0 else None
            if keep is not None:
                tiles = [t for t in tiles if tuple(int(x) for x in t[len(pre):-4].split('_')[:2]) in keep]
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
        return out

    # -- per quad ------------------------------------------------------------------
    def quads(self, wmo: str) -> List[dict]:
        """Every quad the client can ask for inside `wmo` (non-exterior groups), classified."""
        root = self.fs.read(wmo)
        if root is None:
            return [dict(wmo=wmo, status='NOWMO')]
        ng = 0
        for m, o, sz in chunks(root):
            if m == 'MOHD':
                ng = struct.unpack_from('<I', root, o + 4)[0]
        stem = wmo[len('WORLD\\'):-len('.WMO')]
        out = []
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
            if flags & 0x8:
                continue
            for x, y, tx, ty in group_quads(bbox):
                src = '%s_%03d_%02d_%02d.blp' % (stem, g, x, y)
                row = self.trs.get(src.lower())
                rec = self.classify(row) if row else dict(src=src.lower(), dst=None, dir=None, status='NOROW')
                rec.update(wmo=wmo, group=g, x=x, y=y, texels=(tx, ty), indoor=bool(flags & 0x2000))
                rec['cata'] = str(self.cata_tile(rec['src']) or '') or None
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
def repair(records: List[dict], fs, zpak_dir: Path, sql_path: Path, task: str,
           dry: bool = False, log=print) -> List[tuple]:
    """For every GREEN row: ship the tile it was meant to show under the stock name
    Textures/Minimap/<md5(src)>.blp in zpak_dir source-assets, and write md5translate rows
    re-pointing src at it. Tile source: the file the row names (load order, full name),
    else the Cata 4.3.4 original."""
    from lib.trs_utils import emit_sql
    rows, seen = [], set()
    for r in records:
        if r['status'] not in GREEN or r['src'].lower() in seen:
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
        rows.append((r['src'], dst, r.get('dir') or ''))
    if rows and not dry:
        hdr = ['-- ' + '=' * 70,
               '-- %s  minimap tiles the client could not load, re-pointed at stock names' % task,
               '-- Generated by `zep build wmo-minimap-check --fix` (cli/lib/wmo_minimap.py);',
               '-- do not hand-edit: re-run the command. Each tile ships from this zpak as',
               '-- Textures/Minimap/<md5(src)>.blp (36 chars: m_md5Name[40] truncates longer',
               '-- names); the .trs is regenerated by trs-generate on the PATCH-Z build.',
               '-- ' + '=' * 70]
        sql_path.parent.mkdir(parents=True, exist_ok=True)
        sql_path.write_text(emit_sql(rows, hdr))
    return rows
