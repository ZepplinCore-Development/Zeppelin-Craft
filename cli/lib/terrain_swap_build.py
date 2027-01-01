"""ACF-223L terrain swaps: zone-parametrised build tooling (Lost Isles ACF-196/I-385, Gilneas ACI-562).

Three jobs, each a `zep world terrain swap-*` command, each driven by one zone entry in
cli/data/terrain_swaps.json plus live data (AreaTable -> base map, Map.dbc -> directories,
phase_definitions -> which phase shows which swap):

  swap_tiles(zone)        Cata split tiles (root + _obj0/_tex0/_tex1 [+ _lod]) and WDT of every swap
                          map -> the zone zpak's mpq/parsed-assets/WORLD/MAPS/<DIR>/, re-tiled by the
                          zone's tile offset (Lost Isles +24/+1; Gilneas 0), doodad AND WMO uniqueIds
                          reconciled against the OA base tiles (same object = base uid, so a swap never
                          double-places one; a doubled WMO hides every unit inside it, ACI-600 Greymane Manor). Packed by `zep build patch-mpq -p T --build`.
  swap_server_maps(zone)  server terrain for the swap maps: data/maps/<swap><YY><XX>.map written
                          straight from the Cata roots (they have no MCIN, map_extractor cannot read
                          them), area copied from the base map's own .map; optional mmaps_generator
                          staging (navmesh is built on the UNRAID host, see stage_navmesh).
  driver_rules()          the per-zone phasemask -> child-map rules for ALE ZepTerrain.lua, in
                          definition order, resolved in Lua exactly like core TerrainSwapInfo::Resolve.

The server .map writer below (CELLS .. read_heights) is build_server_maps.py's, moved here unchanged
(I-385); zpaks/zep-lost-isles-terrain/{retile_phase,build_server_maps}.py are thin wrappers now.
Gate for any edit: `swap-tiles 4720 --out <tmp>` and `swap-server-maps 4720 --data <tmp>` must
reproduce the Lost Isles output byte for byte.
"""
import collections
import json
import os
import re
import shutil
import struct
import sys
from pathlib import Path

CLI = Path(__file__).resolve().parents[1]
CRAFT = CLI.parent
DATA = str(CRAFT.parent / "data")
CONFIG = CLI / "data" / "terrain_swaps.json"
if str(CLI) not in sys.path:
    sys.path.insert(0, str(CLI))

from lib.dbc_utils import DBCConfig, run_sql      # noqa: E402
from lib.terrain_swaps import server_only_swaps, swap_map_dirs   # noqa: E402

OA_MAPS = CRAFT / "zpaks" / "patch-open-azeroth" / "mpq" / "parsed-assets" / "WORLD" / "MAPS"


# --------------------------------------------------------------------------------------------
# zone config
# --------------------------------------------------------------------------------------------
def zones():
    return sorted(int(k) for k in json.loads(CONFIG.read_text()) if not k.startswith("_"))


def zone_config(zone):
    """The zone's terrain_swaps.json entry plus resolved base map / directories."""
    raw = json.loads(CONFIG.read_text())
    if str(zone) not in raw:
        raise SystemExit(f"zone {zone} has no entry in {CONFIG}")
    c = dict(raw[str(zone)])
    c["zone"] = int(zone)
    config = DBCConfig.from_env(CLI / ".env")
    ok, out = run_sql(f"SELECT map_id FROM areatable WHERE id = {int(zone)}", config, config.live)
    lines = [l for l in out.splitlines()[1:] if l.strip()] if ok else []
    if not lines:
        raise SystemExit(f"zone {zone} not in the DBC AreaTable")
    c["base_map"] = int(lines[0])
    c["base_dir"] = swap_map_dirs([c["base_map"]])[c["base_map"]]
    c["swaps"] = swap_map_dirs(c["swap_maps"])                  # {map id: dir}, sorted by id
    c["phases"] = list(c["also_copy"]) + [c["swaps"][m] for m in sorted(c["swaps"])]
    c["zpak_dir"] = CRAFT / "zpaks" / c["zpak"]
    c["source_dir"] = (CRAFT / c["source"]).resolve()
    c["out_dir"] = c["zpak_dir"] / "mpq" / "parsed-assets" / "WORLD" / "MAPS"
    return c


def base_tile(c, x, y):
    """The OA base-map tile the client keeps loaded under swap tile (x, y)."""
    d = c["base_dir"].upper()
    return OA_MAPS / d / f"{d}_{x}_{y}.ADT"


# --------------------------------------------------------------------------------------------
# server .map writer (moved verbatim from zep-lost-isles-terrain/build_server_maps.py, I-385)
# --------------------------------------------------------------------------------------------
CELLS = 16           # ADT_CELLS_PER_GRID
CELL = 8             # ADT_CELL_SIZE
GRID = 128           # ADT_GRID_SIZE
MAP_VERSION = 9
BUILD = 12340
USE_MIN_HEIGHT = -500.0    # CONF_use_minHeight (liquid fill for hidden cells)

LIQ_WATER, LIQ_OCEAN, LIQ_MAGMA, LIQ_SLIME, LIQ_DARK = 0x01, 0x02, 0x04, 0x08, 0x10


def chunks(d, start=0, end=None):
    end = len(d) if end is None else end
    i = start
    while i + 8 <= end:
        tag = d[i:i+4][::-1].decode("ascii", "replace")
        sz = struct.unpack_from("<I", d, i+4)[0]
        yield tag, i + 8, sz
        i += 8 + sz


def liquid_soundbanks():
    """LiquidType id -> type (SoundBank: 0 water, 1 ocean, 2 magma, 3 slime) from OUR dbc."""
    config = DBCConfig.from_env(CLI / ".env")
    ok, out = run_sql("SELECT id, type FROM liquidtype", config, config.live)
    if not ok:
        raise SystemExit(f"liquidtype query failed: {out}")
    res = {}
    for line in out.splitlines():
        p = line.split("\t")
        if len(p) == 2 and p[0].isdigit():
            res[int(p[0])] = int(p[1])
    return res


# Modern MH2O: the instance's second word is a LiquidObject id (>= 42) instead of a vertex format,
# and type ids reach past our LiquidType.dbc. The CLIENT resolves both in WXL's FixupMh2o
# (wxl-modern-adt AdtParse.cpp) from LiquidRemapData.inc; the server must make the SAME choice or
# server liquid != drawn liquid. Mirrored here, reading WXL's own tables.
WXL_LIQUID_REMAP = ("/workspace/project/Zeppelin-Tools/WarcraftXL/wxl-core/extensions/"
                    "wxl-modern-adt/src/load/LiquidRemapData.inc")
LVF_ENTRY_BYTES = (5, 8, 1, 9)


def wxl_liquid_tables():
    import re
    src = open(WXL_LIQUID_REMAP).read()
    obj_part, lvf_part = src.split("kLiquidTypeLvf[", 1)
    redirect = {int(a): (int(b), int(c))
                for a, b, c in re.findall(r"\{(\d+),(\d+),(\d+)\}", obj_part.split("kLiquidObjectRedirect[", 1)[1])}
    type_lvf = {int(a): int(b) for a, b in re.findall(r"\{(\d+),(\d+)\}", lvf_part)}
    return redirect, type_lvf


def resolve_liquid(ltype, lvf, ovd, oeb, w, h, mh2o_size, banks, tables):
    """FixupMh2o, per instance -> (type, lvf, ovd, oeb) exactly as the client will read them."""
    redirect, type_lvf = tables
    if lvf >= 42:
        if lvf == 42:
            lvf = 2
        elif lvf in redirect:
            ltype, lvf = redirect[lvf]
        else:
            lvf = type_lvf.get(ltype, 0 if ovd else 2)
    if ovd == 0:
        lvf = 2
    if ovd:
        per = LVF_ENTRY_BYTES[lvf] if lvf < 4 else 0
        if per == 0 or ovd > mh2o_size or (w + 1) * (h + 1) * per > mh2o_size - ovd:
            ovd, lvf = 0, 2
    if oeb and (oeb > mh2o_size or (w * h + 7) // 8 > mh2o_size - oeb):
        oeb = 0
    if ltype not in banks:                  # all our rows have material 1-3, so "in dbc" == present
        ltype = 3 if lvf == 1 else 1
    return ltype, lvf, ovd, oeb


def read_base_area(path):
    """Return the raw AREA section (header + optional 16x16 ids) of an existing .map."""
    d = open(path, "rb").read()
    hdr = struct.unpack_from("<4sIIIIIIIIII", d, 0)
    off, size = hdr[3], hdr[4]
    return d[off:off+size]


def parse_adt(path):
    d = open(path, "rb").read()
    mcnks, mh2o = {}, None
    for tag, off, sz in chunks(d):
        if tag == "MCNK":
            ix, iy = struct.unpack_from("<II", d, off + 4)
            mcnks[(iy, ix)] = (off, sz)
        elif tag == "MH2O":
            mh2o = (off, sz)
    if len(mcnks) != CELLS * CELLS:
        raise SystemExit(f"{path}: {len(mcnks)} MCNKs, expected 256")
    return d, mcnks, mh2o


def convert(adt_path, area_section, banks, tables):
    d, mcnks, mh2o = parse_adt(adt_path)

    V9 = [[0.0] * (GRID + 1) for _ in range(GRID + 1)]
    V8 = [[0.0] * GRID for _ in range(GRID)]
    holes = [[0] * CELLS for _ in range(CELLS)]
    for (i, j), (off, sz) in mcnks.items():
        flags = struct.unpack_from("<I", d, off)[0]
        base_z = struct.unpack_from("<f", d, off + 0x68 + 8)[0]
        if flags & 0x10000:
            # Cata high-res holes: 8 bytes (1 bit per 1/8 cell) at 0x14 -> classic 4x4 low-res bits
            hr = d[off + 0x14: off + 0x1C]
            lo = 0
            for r in range(4):
                for c in range(4):
                    bits = [(hr[r*2 + dr] >> (c*2 + dc)) & 1 for dr in (0, 1) for dc in (0, 1)]
                    if all(bits):
                        lo |= 1 << (r * 4 + c)
            holes[i][j] = lo
        else:
            holes[i][j] = struct.unpack_from("<H", d, off + 0x3C)[0]
        mcvt = None
        for tag, soff, ssz in chunks(d, off + 128, off + sz):
            if tag == "MCVT":
                mcvt = struct.unpack_from("<145f", d, soff)
                break
        for y in range(CELL + 1):
            for x in range(CELL + 1):
                V9[i*CELL + y][j*CELL + x] = base_z + (mcvt[y*17 + x] if mcvt else 0.0)
        for y in range(CELL):
            for x in range(CELL):
                V8[i*CELL + y][j*CELL + x] = base_z + (mcvt[y*17 + 9 + x] if mcvt else 0.0)

    lo_h = min(min(min(r) for r in V9), min(min(r) for r in V8))
    hi_h = max(max(max(r) for r in V9), max(max(r) for r in V8))

    # ---- liquid (MH2O), same rules as ConvertADT ----
    l_entry = [[0] * CELLS for _ in range(CELLS)]
    l_flags = [[0] * CELLS for _ in range(CELLS)]
    l_show = [[False] * GRID for _ in range(GRID)]
    l_height = [[0.0] * (GRID + 1) for _ in range(GRID + 1)]
    if mh2o:
        b = mh2o[0]
        for i in range(CELLS):
            for j in range(CELLS):
                oi, used, oa = struct.unpack_from("<III", d, b + (i * CELLS + j) * 12)
                if not used or not oi:
                    continue
                ltype, fmt, mn, _mx, ox, oy, w, h, oeb, ovd = struct.unpack_from("<HHffBBBBII", d, b + oi)
                ltype, fmt, ovd, oeb = resolve_liquid(ltype, fmt, ovd, oeb, w, h, mh2o[1], banks, tables)
                deep = 0
                if oa:
                    deep = struct.unpack_from("<Q", d, b + oa + 8)[0]
                elif used:
                    deep = 0xFFFFFFFFFFFFFFFF
                exists = struct.unpack_from("<Q", d, b + oeb)[0] if oeb else 0xFFFFFFFFFFFFFFFF
                count = 0
                for y in range(h):
                    for x in range(w):
                        if exists & 1:
                            l_show[i*CELL + y + oy][j*CELL + x + ox] = True
                            count += 1
                        exists >>= 1
                l_entry[i][j] = ltype
                bank = banks.get(ltype)
                if bank == 0:
                    l_flags[i][j] |= LIQ_WATER
                elif bank == 1:
                    l_flags[i][j] |= LIQ_OCEAN | (LIQ_DARK if deep else 0)
                elif bank == 2:
                    l_flags[i][j] |= LIQ_MAGMA
                elif bank == 3:
                    l_flags[i][j] |= LIQ_SLIME
                else:
                    print(f"  WARN {os.path.basename(adt_path)} chunk {i},{j}: liquid type {ltype} not in our LiquidType.dbc")
                pos = 0
                for y in range(h + 1):
                    for x in range(w + 1):
                        # no height stream (depth-only / flat layer): the layer sits at its min level
                        # (the stock extractor writes 0.0 here, which is only right for sea level)
                        hv = mn
                        if ovd and fmt in (0, 1, 3):
                            hv = struct.unpack_from("<f", d, b + ovd + pos * 4)[0]
                        l_height[i*CELL + y + oy][j*CELL + x + ox] = hv
                        pos += 1

    # ---- assemble ----
    out = bytearray()
    sections = []
    height = struct.pack("<4sIff", b"MHGT", 0 if hi_h != lo_h else 0x1, lo_h, hi_h)
    if hi_h != lo_h:
        height += b"".join(struct.pack(f"<{GRID+1}f", *r) for r in V9)
        height += b"".join(struct.pack(f"<{GRID}f", *r) for r in V8)

    first_t, first_f = l_entry[0][0], l_flags[0][0]
    full_type = any(l_entry[y][x] != first_t or l_flags[y][x] != first_f
                    for y in range(CELLS) for x in range(CELLS))
    liquid = b""
    if first_f != 0 or full_type:
        minX = minY = 255
        maxX = maxY = 0
        lmx, lmn = -20000.0, 20000.0
        for y in range(GRID):
            for x in range(GRID):
                if l_show[y][x]:
                    minX, maxX = min(minX, x), max(maxX, x)
                    minY, maxY = min(minY, y), max(maxY, y)
                    lmx, lmn = max(lmx, l_height[y][x]), min(lmn, l_height[y][x])
                else:
                    l_height[y][x] = USE_MIN_HEIGHT
                    lmn = min(lmn, USE_MIN_HEIGHT)
        w, h = maxX - minX + 2, maxY - minY + 2
        fl = 0
        if lmx == lmn:
            fl |= 0x2
        if not full_type:
            fl |= 0x1
        liquid = struct.pack("<4sBBHBBBBf", b"MLIQ", fl,
                             first_f if not full_type else 0,
                             first_t if not full_type else 0,
                             minX, minY, w, h, lmn)
        if full_type:
            liquid += b"".join(struct.pack(f"<{CELLS}H", *r) for r in l_entry)
            liquid += b"".join(struct.pack(f"<{CELLS}B", *r) for r in l_flags)
        if not fl & 0x2:
            for y in range(h):
                liquid += struct.pack(f"<{w}f", *l_height[y + minY][minX:minX + w])

    hole_bytes = b""
    if any(holes[i][j] for i in range(CELLS) for j in range(CELLS)):
        hole_bytes = b"".join(struct.pack(f"<{CELLS}H", *r) for r in holes)

    hdr_size = 44
    area_off = hdr_size
    height_off = area_off + len(area_section)
    liquid_off = height_off + len(height) if liquid else 0
    holes_off = (height_off + len(height) + len(liquid)) if hole_bytes else 0
    hdr = struct.pack("<4sIIIIIIIIII", b"MAPS", MAP_VERSION, BUILD,
                      area_off, len(area_section), height_off, len(height),
                      liquid_off, len(liquid), holes_off, len(hole_bytes))
    return hdr + area_section + height + liquid + hole_bytes, (lo_h, hi_h)


def map_name(map_id, x, y):
    return f"{map_id:03}{y:02}{x:02}.map"


def read_heights(path):
    """V9 + V8 as floats from a .map (any packing), for --verify-base."""
    d = open(path, "rb").read()
    h = struct.unpack_from("<4sIIIIIIIIII", d, 0)
    off = h[5]
    _, flags, gmin, gmax = struct.unpack_from("<4sIff", d, off)
    p = off + 16
    n9, n8 = (GRID + 1) ** 2, GRID * GRID
    if flags & 0x1:
        return [gmin] * (n9 + n8)
    if flags & 0x2:
        v = struct.unpack_from(f"<{n9+n8}H", d, p)
        step = (gmax - gmin) / 65535
        return [gmin + a * step for a in v]
    if flags & 0x4:
        v = struct.unpack_from(f"<{n9+n8}B", d, p)
        step = (gmax - gmin) / 255
        return [gmin + a * step for a in v]
    return list(struct.unpack_from(f"<{n9+n8}f", d, p))



# --------------------------------------------------------------------------------------------
# client tiles (was zep-lost-isles-terrain/retile_phase.py)
# --------------------------------------------------------------------------------------------
MCNK_POS_OFF = 0x68                      # px,py,pz floats within the MCNK header
UID_REBASE = 0x40000000   # phase-only doodads that would collide with a base uid land here
UID_REBASE_WMO = 0x40100000   # same for phase-only WMOs (MODF), own range so MDDF output is unchanged
# Position tolerance for calling a phase doodad "the same doodad" as a base one. The base tile is
# OA's Noggit-saved conversion, the phase tile the Cata original (shifted), so the floats differ by
# noise. Lost Isles: 2dp matches 1818, 1dp 2600, both with ZERO ambiguous keys; 0dp adds 121 and 5
# ambiguous keys. 1dp is the safe maximum.
POS_DP = 1


def iter_chunks(d):
    i = 0
    while i + 8 <= len(d):
        tag = d[i:i+4][::-1].decode("ascii", "replace")
        sz = struct.unpack_from("<I", d, i+4)[0]
        yield tag, i+8, sz
        i += 8 + sz


# Placement chunks reconciled per swap tile: tag -> (record size, name blob, name offsets).
# MODF matters as much as MDDF (ACI-600 Greymane Manor): the client keys BOTH CMapObjDef and
# CMapDoodadDef by uniqueId, and Cata copies a WMO into every tile it overlaps. A WMO straddling
# the swap edge is then placed by an unswapped OA base tile (OA renumbered uids) AND the swap tile
# (Cata uid) = two CMapObjDefs on top of each other. Units link to one copy, the camera can locate
# in the other (sub-mm float differences pick which), and then every unit in the room is culled
# while both copies draw the walls and doodads.
PLACEMENT_CHUNKS = {"MDDF": (36, "MMDX", "MMID"), "MODF": (64, "MWMO", "MWID")}


def _placement_entries(data: bytes, tag: str = "MDDF"):
    """[(offset_of_entry, name_key, (px,py,pz), uid)] for every MDDF or MODF record."""
    rec, blob, ids = PLACEMENT_CHUNKS[tag]
    d = {}
    for t, off, sz in iter_chunks(data):
        d.setdefault(t, (off, sz))
    if tag not in d:
        return []
    names = []
    if blob in d and ids in d:
        mo, ms = d[blob]; io_, isz = d[ids]
        raw = data[mo:mo+ms]
        for o in struct.unpack_from("<%dI" % (isz // 4), data, io_):
            e = raw.index(b"\0", o)
            n = raw[o:e].decode("ascii", "replace").upper().replace("/", "\\")
            if n.endswith(".MDX"):
                n = n[:-4] + ".M2"
            names.append(n)
    off, sz = d[tag]
    out = []
    for k in range(sz // rec):
        base = off + k * rec
        nid, uid = struct.unpack_from("<II", data, base)
        px, py, pz = struct.unpack_from("<3f", data, base + 8)
        nm = names[nid] if nid < len(names) else "?%d" % nid
        out.append((base, nm, (round(px, POS_DP), round(py, POS_DP), round(pz, POS_DP)), uid))
    return out


def _mddf_entries(data: bytes):
    return _placement_entries(data, "MDDF")


def _keyed(data: bytes, tag: str = "MDDF"):
    """key -> uid for every record of `tag`. Key = (model, position @ POS_DP)."""
    out = {}
    for _, nm, pos, uid in _placement_entries(data, tag):
        out.setdefault((nm, pos), uid)
    return out


class TileBuilder:
    """Re-tiles one zone's phase maps (see module doc). Shifts are skipped when zero, so an
    offset-0 zone's tiles are byte copies apart from the reconciled uids."""

    def __init__(self, c):
        self.c = c
        self.dx, self.dy = c["tile_shift"]
        self.wdx, self.wdy = c["world_shift"]
        self.mdx, self.mdz = c["placement_shift"]
        self.shifted = bool(self.dx or self.dy)
        self._canon = {}

    def shift_root_mcnks(self, data: bytes) -> bytes:
        if not self.shifted:
            return data
        b = bytearray(data)
        for tag, off, sz in iter_chunks(bytes(b)):
            if tag == "MCNK":
                px, py, pz = struct.unpack_from("<fff", b, off + MCNK_POS_OFF)
                struct.pack_into("<fff", b, off + MCNK_POS_OFF, px + self.wdx, py + self.wdy, pz)
        return bytes(b)

    def shift_placements(self, data: bytes) -> bytes:
        """MDDF (doodads) + MODF (WMOs, incl. bounds) by the terrain's world offset, in placement
        space (pos.x += mdx, pos.z += mdz; height unchanged)."""
        if not self.shifted:
            return data
        b = bytearray(data)
        for tag, off, sz in iter_chunks(bytes(b)):
            if tag == "MDDF":
                for k in range(sz // 36):
                    p = off + k*36 + 8                 # id(4) + uid(4), then position(3f)
                    x, y, z = struct.unpack_from("<fff", b, p)
                    struct.pack_into("<fff", b, p, x + self.mdx, y, z + self.mdz)
            elif tag == "MODF":
                for k in range(sz // 64):
                    base = off + k*64
                    for foff in (8, 32, 44):           # position, lower-bounds, upper-bounds
                        x, y, z = struct.unpack_from("<fff", b, base + foff)
                        struct.pack_into("<fff", b, base + foff, x + self.mdx, y, z + self.mdz)
        return bytes(b)

    def rebuild_wdt(self, data: bytes) -> bytes:
        """Move the MAIN present grid by the tile shift. MAIN = 64x64 entries x 8 bytes,
        row-major MAIN[y*64 + x], flag bit0 = present."""
        if not self.shifted:
            return data
        b = bytearray(data)
        for tag, off, sz in iter_chunks(bytes(b)):
            if tag == "MAIN":
                old = bytes(b[off:off+0x8000])
                new = bytearray(0x8000)
                for y in range(64):
                    for x in range(64):
                        e = struct.unpack_from("<I", old, (y*64 + x)*8)[0]
                        if e & 1:
                            nx, ny = x + self.dx, y + self.dy
                            if 0 <= nx < 64 and 0 <= ny < 64:
                                struct.pack_into("<I", new, (ny*64 + nx)*8, e)
                b[off:off+0x8000] = new
                break
        return bytes(b)

    def _canonical_uids(self, x, y, tag="MDDF"):
        """One canonical uniqueId per physical doodad (MDDF) or WMO (MODF) on this tile, across
        base + every swap.

        Transitive on purpose: a doodad in two swaps but not in base has no anchor, so the swaps
        would keep differing uids and double-place on a swap -> swap change (Lost Isles: 8 bamboo
        flickered). The BASE uid wins when the doodad exists in base (the client keeps base tiles
        loaded); otherwise the first swap that has it, in swap-map order, donates its uid.
        MODF also looks in the 8 base neighbours: a WMO straddling the swap edge is placed by the
        unswapped neighbour tiles too, and that uid is the one the client already holds.
        Returns (key -> canonical uid, uids live on this tile and its 8 neighbours)."""
        if (x, y, tag) in self._canon:
            return self._canon[(x, y, tag)]
        canon, near = {}, set()
        bp = base_tile(self.c, x, y)
        if bp.exists():
            canon.update(_keyed(bp.read_bytes(), tag))
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                q = base_tile(self.c, x + ddx, y + ddy)
                if q.exists():
                    qb = q.read_bytes()
                    near.update(e[3] for e in _placement_entries(qb, tag))
                    if tag == "MODF":
                        for k, uid in _keyed(qb, tag).items():
                            canon.setdefault(k, uid)
        for m in sorted(self.c["swaps"]):
            phase = self.c["swaps"][m]
            src = self.c["source_dir"] / phase / ("%s_%d_%d_obj0.adt" % (phase, x - self.dx, y - self.dy))
            if not src.exists():
                continue
            for k, uid in _keyed(self.shift_placements(src.read_bytes()), tag).items():
                canon.setdefault(k, uid)
        self._canon[(x, y, tag)] = (canon, near)
        return canon, near

    def reconcile_uids(self, data: bytes, x: int, y: int, stats) -> bytes:
        """Stamp the canonical uniqueId onto every doodad (MDDF) and WMO (MODF) of a swap tile.
        A swap-only placement whose uid collides with a base uid on this tile or its neighbours
        goes to UID_REBASE instead (a FALSE dedupe would make a genuinely new object invisible).
        Doodad and WMO uids are separate client hashes, so each tag is reconciled on its own."""
        b = bytearray(data)
        for tag, pre in (("MDDF", ""), ("MODF", "wmo_")):
            canon, near = self._canonical_uids(x, y, tag)
            if not canon:
                stats[pre + "no_base"] += 1
                continue
            for off, nm, pos, uid in _placement_entries(data, tag):
                want = canon.get((nm, pos))
                if want is not None:
                    if want != uid:
                        stats[pre + "matched"] += 1
                    struct.pack_into("<I", b, off + 4, want)
                elif uid in near:
                    stats[pre + "rebased"] += 1
                    rebase = UID_REBASE if tag == "MDDF" else UID_REBASE_WMO
                    struct.pack_into("<I", b, off + 4, rebase + stats[pre + "rebased"])
                else:
                    stats[pre + "kept"] += 1
        return bytes(b)


def swap_tiles(zone, out=None, log=print):
    """Write the zone's phase tiles into <out>/<DIR UPPER>/ (default: the zpak's parsed-assets
    WORLD/MAPS). Returns {dir: files written}."""
    c = zone_config(zone)
    out = Path(out) if out else c["out_dir"]
    tb = TileBuilder(c)
    stats = collections.Counter()
    done = {}
    reconcile = set(c["swaps"].values())
    for phase in c["phases"]:
        pdir = c["source_dir"] / phase
        if not pdir.is_dir():
            log(f"skip {phase}: no source dir {pdir}")
            continue
        outdir = out / phase.upper()
        outdir.mkdir(parents=True, exist_ok=True)
        n = 0
        for fn in sorted(os.listdir(pdir)):
            src = pdir / fn
            if not src.is_file():
                continue
            data = src.read_bytes()
            m = re.match(rf"{phase}_(\d+)_(\d+)(.*)$", fn, re.I)   # tile file
            if m:
                x, y, suf = int(m.group(1)), int(m.group(2)), m.group(3)
                name = f"{phase}_{x+tb.dx}_{y+tb.dy}{suf}"
                sl = suf.lower()
                if sl == ".adt":                        # root terrain -> shift MCNK heightmap origin
                    data = tb.shift_root_mcnks(data)
                elif sl in ("_obj0.adt", "_obj1.adt"):  # placements -> shift doodads/WMOs
                    data = tb.shift_placements(data)
                    # after the shift positions are in base-map space, comparable with the base tile
                    if phase in reconcile:
                        data = tb.reconcile_uids(data, x + tb.dx, y + tb.dy, stats)
                # _tex*/_lod copied verbatim under the new name
            elif fn.lower().endswith(".wdt"):
                name = fn
                data = tb.rebuild_wdt(data)
            else:                                       # .wdl / .tex / misc
                name = fn
            (outdir / name).write_bytes(data)
            n += 1
        log(f"{phase}: {n} files -> {outdir}")
        done[phase] = n
    log("uid reconcile: %d matched to the base tile, %d rebased (would have collided), "
        "%d left as-is, %d tiles with no base counterpart"
        % (stats["matched"], stats["rebased"], stats["kept"], stats["no_base"]))
    log("wmo uid reconcile: %d matched to a base tile, %d rebased, %d left as-is, %d tiles with no base WMO"
        % (stats["wmo_matched"], stats["wmo_rebased"], stats["wmo_kept"], stats["wmo_no_base"]))
    return done


# --------------------------------------------------------------------------------------------
# server maps + navmesh staging (was zep-lost-isles-terrain/build_server_maps.py main)
# --------------------------------------------------------------------------------------------
def swap_server_maps(zone, data=DATA, tiles_dir=None, log=print):
    """data/maps/<swap><YY><XX>.map for every root tile of every swap map. Returns [(map, x, y)]."""
    c = zone_config(zone)
    maps_dir = os.path.join(data, "maps")
    src_root = Path(tiles_dir) if tiles_dir else c["out_dir"]
    banks, tables = liquid_soundbanks(), wxl_liquid_tables()
    written = []
    for map_id, name in c["swaps"].items():
        src = src_root / name.upper()
        for f in sorted(os.listdir(src)):
            parts = f[:-4].split("_")
            if not f.lower().endswith(".adt") or len(parts) != 3:
                continue
            x, y = int(parts[1]), int(parts[2])
            base = os.path.join(maps_dir, map_name(c["base_map"], x, y))
            blob, (lo, hi) = convert(str(src / f), read_base_area(base), banks, tables)
            outp = os.path.join(maps_dir, map_name(map_id, x, y))
            open(outp, "wb").write(blob)
            written.append((map_id, x, y))
            log(f"{f} -> {os.path.basename(outp)}  height {lo:.1f}..{hi:.1f}")
    return written


def stage_navmesh(zone, stage, data=DATA, log=print):
    """mmaps_generator input tree for the zone's swap navmeshes (run on the UNRAID host, I-385).

    maps/  : the swapped tiles + a copy of the base tile for every other tile of the zone's navmesh
             window, so the navmesh covers the area and a path can leave a swapped tile. Only the
             swapped tiles go to the LIVE data/maps.
    vmaps/ : the base map's own collision under the swap ids (000.vmtree -> 655.vmtree,
             000_X_Y.vmtile -> 655_X_Y.vmtile) plus every model, all HARD links. vmtile names are
             ADT X_Y order - the OPPOSITE of the .map/.mmtile names ({map}YYXX); mmaps_generator
             bridges it with loadVMap(mapID, tileY, tileX) (I-385 fix 4). The server keeps the base
             vmaps for LoS in every phase, so the swap navmesh must see the same objects.
    mmaps/ : the zone's old outputs are removed (mmaps_generator skips tiles that exist, so a stale
             one would survive a restage, ACI-376); build_navmesh() writes and installs new ones.

    Server-only swaps (c["server_swaps"], ACI-558) are staged over the same window: maps/ = copies
    of the base tiles, vmaps/ = REAL copies (never links: the base files must not change) of the
    base vmtree / vmtiles with the configured gameobject spawns injected (stage_server_swap).
    A client swap listed in c["swap_gameobjects"] (ACI-546) gets the same injection over its own tiles.
    """
    c = zone_config(zone)
    maps_dir, vmaps_dir = os.path.join(data, "maps"), os.path.join(data, "vmaps")
    bm = c["base_map"]
    xs = range(c["navmesh_x"][0], c["navmesh_x"][1] + 1)
    ys = range(c["navmesh_y"][0], c["navmesh_y"][1] + 1)
    # One stage dir serves every zone (data/swapnav = ac-tools /output/swapnav): clear only THIS
    # zone's swap-map files, so staging Gilneas never wipes the Lost Isles 659/661 input.
    for sub in ("maps", "vmaps", "mmaps"):
        os.makedirs(os.path.join(stage, sub), exist_ok=True)
    smaps, svmaps = os.path.join(stage, "maps"), os.path.join(stage, "vmaps")
    server = {int(m): sc for m, sc in c.get("server_swaps", {}).items()}
    prefixes = tuple(f"{m:03}" for m in list(c["swaps"]) + list(server))
    for d in (smaps, svmaps):
        for f in os.listdir(d):
            if f.startswith(prefixes) and f.endswith((".map", ".vmtree", ".vmtile")):
                os.remove(os.path.join(d, f))
    smmaps = os.path.join(stage, "mmaps")
    for f in os.listdir(smmaps):
        if f.startswith(prefixes) and f.endswith((".mmap", ".mmtile")):
            os.remove(os.path.join(smmaps, f))
    for map_id in c["swaps"]:
        for x in xs:
            for y in ys:
                own = os.path.join(maps_dir, map_name(map_id, x, y))
                base = os.path.join(maps_dir, map_name(bm, x, y))
                src = own if os.path.exists(own) else base
                if os.path.exists(src):
                    shutil.copyfile(src, os.path.join(smaps, map_name(map_id, x, y)))
        if str(map_id) in c.get("swap_gameobjects", {}):        # summoned decks on a client swap (ACI-546)
            stage_server_swap(bm, map_id, c["swap_gameobjects"][str(map_id)], svmaps, vmaps_dir, xs, ys, log=log)
            continue
        os.link(os.path.join(vmaps_dir, f"{bm:03}.vmtree"), os.path.join(svmaps, f"{map_id:03}.vmtree"))
        for x in xs:
            for y in ys:
                t = os.path.join(vmaps_dir, f"{bm:03}_{x:02}_{y:02}.vmtile")
                if os.path.exists(t):
                    os.link(t, os.path.join(svmaps, f"{map_id:03}_{x:02}_{y:02}.vmtile"))
    for map_id, sc in sorted(server.items()):
        for x in xs:
            for y in ys:
                base = os.path.join(maps_dir, map_name(bm, x, y))
                if os.path.exists(base):
                    shutil.copyfile(base, os.path.join(smaps, map_name(map_id, x, y)))
        stage_server_swap(bm, map_id, sc, svmaps, vmaps_dir, xs, ys, log=log)
    models = 0
    for f in os.listdir(vmaps_dir):
        if not f.endswith((".vmtree", ".vmtile")):
            dst = os.path.join(svmaps, f)
            if os.path.exists(dst) and os.path.samefile(dst, os.path.join(vmaps_dir, f)):
                models += 1
                continue
            if os.path.exists(dst):
                os.remove(dst)
            os.link(os.path.join(vmaps_dir, f), dst)
            models += 1
    log(f"staged {stage}: {sum(f.startswith(prefixes) for f in os.listdir(smaps))} maps, "
        f"{sum(f.startswith(prefixes) for f in os.listdir(svmaps))} vmap tree/tiles for {', '.join(prefixes)}, {models} models")
    return sorted(list(c["swaps"]) + list(server))


NOBLE_LIBS = "/workspace/project/Zeppelin-Tools/noble-libs"      # get.py there fetches root/
MMAPS_GENERATOR = "/workspace/project/Zeppelin-Core/var/zep-dist/bin/mmaps_generator"


def build_navmesh(zone, stage, data=DATA, threads=3, install=True, log=print):
    """Run mmaps_generator over a staged zone and install the result in data/mmaps (ACI-376).

    The binary is the one of the last core build (Ubuntu 24.04), started through the 24.04 loader
    and libraries in Zeppelin-Tools/noble-libs, so no host step is needed. Every staged .map must
    give a tile with the live tiles' mmap version (none at all is fine where the live set has none
    either: open sea), or nothing is installed. Files are replaced by
    rename; the worldserver reads them at its next boot. Returns the number of installed files."""
    import subprocess
    lib = os.path.join(NOBLE_LIBS, "root/usr/lib/x86_64-linux-gnu")
    if not os.path.exists(os.path.join(lib, "ld-linux-x86-64.so.2")):
        raise SystemExit(f"no Ubuntu 24.04 libraries: cd {NOBLE_LIBS} && python3 get.py")
    c = zone_config(zone)
    smaps, smmaps = os.path.join(stage, "maps"), os.path.join(stage, "mmaps")
    live = os.path.join(data, "mmaps")
    version = lambda p: open(p, "rb").read(12)                   # magic, dtVersion, mmapVersion
    base = next(f for f in sorted(os.listdir(live)) if f.startswith(f"{c['base_map']:03}") and f.endswith(".mmtile"))
    want, files = version(os.path.join(live, base)), []
    for map_id in sorted(list(c["swaps"]) + [int(m) for m in c.get("server_swaps", {})]):
        pre = f"{map_id:03}"
        maps = [f for f in sorted(os.listdir(smaps)) if f.startswith(pre) and f.endswith(".map")]
        if not maps:
            raise SystemExit(f"map {map_id} is not staged in {smaps}")
        r = subprocess.run([os.path.join(lib, "ld-linux-x86-64.so.2"), "--library-path", lib, MMAPS_GENERATOR,
                            str(map_id), "--threads", str(threads), "--silent",
                            "--config", os.path.join(stage, "mmaps-config.yaml")],
                           cwd=stage, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        out = [f[:-4] + ".mmtile" for f in maps]
        # open sea has nothing to walk on: the generator writes no tile, and the live set has none either
        out = [f for f in out if os.path.exists(os.path.join(smmaps, f)) or os.path.exists(os.path.join(live, f))]
        bad = [f for f in out if not os.path.exists(os.path.join(smmaps, f)) or version(os.path.join(smmaps, f)) != want]
        if r.returncode or bad:
            raise SystemExit(f"map {map_id}: exit {r.returncode}, missing or wrong-version tiles {bad}\n"
                             + (r.stdout + r.stderr)[-1500:])
        files += [pre + ".mmap"] + out
        log(f"map {map_id}: {len(out)} tiles built")
    if not install:
        return 0
    for f in files:
        tmp = os.path.join(live, f + ".new")
        shutil.copyfile(os.path.join(smmaps, f), tmp)
        os.replace(tmp, os.path.join(live, f))
    log(f"installed {len(files)} files in {live} (restart the worldserver)")
    return len(files)


# --------------------------------------------------------------------------------------------
# server-only swap maps: gameobject models baked into a navmesh variant (ACI-558)
# --------------------------------------------------------------------------------------------
# vmaps are VMAP_4.8 (src/common/Collision): <map>.vmtree = magic, tiled byte, "NODE" + BIH
# (bounds, tree nodes, objects[] = prim indices), "GOBJ". <map>_<X>_<Y>.vmtile (ADT X_Y order)
# = magic, count, then per spawn a ModelSpawn record + uint32 tree slot. mmaps_generator
# (TerrainBuilder::loadVMap) loads ONE tile's records into iTreeValues[slot] and meshes every
# loaded slot; a slot >= the BIH prim count is skipped. So a new spawn needs its own slot past
# the base count (objects[] grows; the BIH nodes never reference it - only the generator reads
# this tree, the worldserver keeps the base map's vmaps) and a record in every tile its bound
# touches (TileAssembler does the same). Coordinates are the vmap internal rep:
# (MID - x, MID - y, z), yaw iRot.y in degrees = GO orientation + 180 (x/y are mirrored).
VMAP_MAGIC = b"VMAP_4.8"
MID = 32 * 533.3333333
TILE = 533.3333333
MOD_HAS_BOUND = 4


def _go_models(sc, vmaps_dir):
    """A swap config's gameobjects -> [dict(guid, name, pos, ori, scale, lo, hi)] (model-space bound
    from GameObjectModels.dtree, like the worldserver's dynamic tree). sc["gameobjects"] = spawn guids,
    position read live; sc["summoned"] = [{entry, map, pos, ori}] for objects a script raises, which
    have no spawn row (ACI-546; their guid is reported as the entry)."""
    from commands.sql import run_mysql_query
    guids, summoned, rows = sc.get("gameobjects", []), sc.get("summoned", []), []
    if guids:
        ok, out = run_mysql_query(
            "SELECT g.guid, g.map, g.position_x, g.position_y, g.position_z, g.orientation, t.displayId, t.size "
            "FROM gameobject g JOIN gameobject_template t ON t.entry = g.id "
            "WHERE g.guid IN (%s) ORDER BY g.guid" % ",".join(str(int(g)) for g in guids))
        if not ok:
            raise SystemExit(f"gameobject query failed: {out}")
        rows = [l.split("\t") for l in out.splitlines()[1:] if l.strip()]
        if len(rows) != len(set(guids)):
            raise SystemExit(f"swap gameobjects {sorted(guids)}: only {len(rows)} spawn(s) in the world DB")
    for s in summoned:
        ok, out = run_mysql_query("SELECT displayId, size FROM gameobject_template WHERE entry = %d" % int(s["entry"]))
        t = [l.split("\t") for l in out.splitlines()[1:] if l.strip()] if ok else []
        if not t:
            raise SystemExit(f"summoned gameobject {s['entry']}: no gameobject_template row")
        rows.append([s["entry"], s["map"], *s["pos"], s["ori"], *t[0]])
    dtree = {}
    d = open(os.path.join(vmaps_dir, "GameObjectModels.dtree"), "rb").read()
    p = 8
    while p < len(d):
        did, = struct.unpack_from("<I", d, p)
        nl, = struct.unpack_from("<I", d, p + 5)
        name = d[p + 9:p + 9 + nl].decode()
        p += 9 + nl
        dtree[did] = (name, struct.unpack_from("<3f", d, p), struct.unpack_from("<3f", d, p + 12))
        p += 24
    out = []
    for guid, m, x, y, z, o, disp, size in rows:
        if int(disp) not in dtree:
            raise SystemExit(f"gameobject {guid}: display {disp} has no model in GameObjectModels.dtree")
        name, lo, hi = dtree[int(disp)]
        if not os.path.exists(os.path.join(vmaps_dir, name + ".vmo")):
            raise SystemExit(f"gameobject {guid}: {name}.vmo missing from {vmaps_dir}")
        out.append(dict(guid=int(guid), map=int(m), name=name, pos=(float(x), float(y), float(z)),
                        ori=float(o), scale=float(size), lo=lo, hi=hi))
    return out


def _world_bound(g):
    """World-space AABB of a GO model (yaw + scale + position)."""
    import math
    c, sn = math.cos(g["ori"]), math.sin(g["ori"])
    pts = []
    for bx in (g["lo"][0], g["hi"][0]):
        for by in (g["lo"][1], g["hi"][1]):
            for bz in (g["lo"][2], g["hi"][2]):
                pts.append((g["pos"][0] + g["scale"] * (c * bx - sn * by),
                            g["pos"][1] + g["scale"] * (sn * bx + c * by),
                            g["pos"][2] + g["scale"] * bz))
    return tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3))


def _vmtree_with_slots(src, extra):
    """(vmtree bytes with `extra` more BIH prims, first new slot)."""
    d = open(src, "rb").read()
    if d[:8] != VMAP_MAGIC or d[9:13] != b"NODE":
        raise SystemExit(f"{src}: not a {VMAP_MAGIC.decode()} vmtree")
    p = 13 + 24
    ts, = struct.unpack_from("<I", d, p)
    p += 4 + 4 * ts
    cnt, = struct.unpack_from("<I", d, p)
    end = p + 4 + 4 * cnt
    new = (d[:p] + struct.pack("<I", cnt + extra) + d[p + 4:end]
           + struct.pack("<%dI" % extra, *range(cnt, cnt + extra)) + d[end:])
    return new, cnt


def _spawn_record(g, slot):
    """vmtile ModelSpawn record (+ tree slot) for a GO model in vmap internal coordinates."""
    import math
    (x0, y0, z0), (x1, y1, z1) = _world_bound(g)
    yaw = (math.degrees(g["ori"]) + 180.0) % 360.0
    name = g["name"].encode()
    return (struct.pack("<IHI", MOD_HAS_BOUND, 0, slot + 1)
            + struct.pack("<3f", MID - g["pos"][0], MID - g["pos"][1], g["pos"][2])
            + struct.pack("<3f", 0.0, yaw, 0.0) + struct.pack("<f", g["scale"])
            + struct.pack("<3f", MID - x1, MID - y1, z0) + struct.pack("<3f", MID - x0, MID - y0, z1)
            + struct.pack("<I", len(name)) + name + struct.pack("<I", slot))


def _tiles_of(g):
    """ADT (X, Y) tiles a GO's world bound touches (X from world y, Y from world x)."""
    import math
    (x0, y0, _), (x1, y1, _) = _world_bound(g)
    xs = range(int(math.floor(32 - y1 / TILE)), int(math.floor(32 - y0 / TILE)) + 1)
    ys = range(int(math.floor(32 - x1 / TILE)), int(math.floor(32 - x0 / TILE)) + 1)
    return [(x, y) for x in xs for y in ys]


def stage_server_swap(base_map, map_id, sc, svmaps, vmaps_dir, xs, ys, log=print):
    """Write <map_id>.vmtree + <map_id>_X_Y.vmtile into the stage: the base map's vmaps with the
    server swap's gameobject models injected. Tiles without an injection are hard links."""
    gos = _go_models(sc, vmaps_dir)
    for g in gos:
        if g["map"] != base_map:
            raise SystemExit(f"gameobject {g['guid']} is on map {g['map']}, not {base_map}")
    tree, first = _vmtree_with_slots(os.path.join(vmaps_dir, f"{base_map:03}.vmtree"), len(gos))
    with open(os.path.join(svmaps, f"{map_id:03}.vmtree"), "wb") as f:
        f.write(tree)
    inject = {}
    for i, g in enumerate(gos):
        for t in _tiles_of(g):
            inject.setdefault(t, []).append(_spawn_record(g, first + i))
    for t in inject:
        if t[0] not in xs or t[1] not in ys:
            raise SystemExit(f"server swap {map_id}: a gameobject reaches tile {t[0]}_{t[1]}, outside the navmesh window")
    for x in xs:
        for y in ys:
            src = os.path.join(vmaps_dir, f"{base_map:03}_{x:02}_{y:02}.vmtile")
            dst = os.path.join(svmaps, f"{map_id:03}_{x:02}_{y:02}.vmtile")
            recs = inject.get((x, y))
            if not recs:
                if os.path.exists(src):
                    os.link(src, dst)
                continue
            if os.path.exists(src):
                d = open(src, "rb").read()
                if d[:8] != VMAP_MAGIC:
                    raise SystemExit(f"{src}: not a vmtile")
                n, body = struct.unpack_from("<I", d, 8)[0], d[12:]
            else:
                n, body = 0, b""
            with open(dst, "wb") as f:              # a NEW file: never write through a base link
                f.write(VMAP_MAGIC + struct.pack("<I", n + len(recs)) + body + b"".join(recs))
    for i, g in enumerate(gos):
        tiles = " ".join(f"{x}_{y}" for x, y in _tiles_of(g))
        log(f"server swap {map_id}: GO {g['guid']} {g['name']} slot {first + i} -> vmtiles {tiles}")
    return gos


def read_vmo(path):
    """[(vertices [(x,y,z)], triangles [(a,b,c)])] per group of a .vmo (WorldModel::readFile)."""
    d = open(path, "rb").read()
    if d[:8] != VMAP_MAGIC or d[8:12] != b"WMOD":
        raise SystemExit(f"{path}: not a vmo")
    p = 12 + 4 + 4
    groups = []
    if d[p:p + 4] != b"GMOD":
        return groups
    count, = struct.unpack_from("<I", d, p + 4)
    p += 8
    for _ in range(count):
        p += 24 + 4 + 4                              # bound, mogp flags, group wmo id
        assert d[p:p + 4] == b"VERT"
        nv, = struct.unpack_from("<I", d, p + 8)
        p += 12
        verts = [struct.unpack_from("<3f", d, p + 12 * i) for i in range(nv)]
        p += 12 * nv
        if not nv:
            groups.append(([], []))
            continue
        assert d[p:p + 4] == b"TRIM"
        nt, = struct.unpack_from("<I", d, p + 8)
        p += 12
        tris = [struct.unpack_from("<3I", d, p + 12 * i) for i in range(nt)]
        p += 12 * nt
        assert d[p:p + 4] == b"MBIH"
        p += 4 + 24
        ts, = struct.unpack_from("<I", d, p)
        p += 4 + 4 * ts
        oc, = struct.unpack_from("<I", d, p)
        p += 4 + 4 * oc
        assert d[p:p + 4] == b"LIQU"
        ls, = struct.unpack_from("<I", d, p + 4)
        p += 8 + ls
        groups.append((verts, tris))
    return groups


def record_floor_z(rec_pos, rec_yaw, scale, groups, x, y):
    """Floors (world z list) of a vmap-placed model under world (x, y), with the transform
    mmaps_generator uses (TerrainBuilder::loadVMap + transform): v * R + iPos - MID, x/y mirrored."""
    import math
    a = math.radians(-rec_yaw)                     # fromEulerAnglesXYZ(0, 0, -yaw), row vector
    c, sn = math.cos(a), math.sin(a)
    out = []
    for verts, tris in groups:
        w = []
        for vx, vy, vz in verts:
            rx, ry = vx * c + vy * sn, -vx * sn + vy * c   # row-vector v * Rz(a)
            w.append((-(rx * scale + rec_pos[0] - MID), -(ry * scale + rec_pos[1] - MID), vz * scale + rec_pos[2]))
        for i, j, k in tris:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = w[i], w[j], w[k]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            l1 = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den
            l2 = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) >= -1e-6:
                out.append(l1 * az + l2 * bz + l3 * cz)
    return out


def deck_check(zone, stage, data=DATA, log=print):
    """Every server swap of the zone: the world-DB creature spawns inside one of its gameobjects'
    bounds whose phaseMask resolves to that swap (core TerrainSwapInfo::Resolve over the zone's
    phase_definitions - the units that walk its navmesh) must stand on an injected floor in the
    staged vmtiles (placement proof: a wrong yaw or slot misses by metres). Returns (ok, total)."""
    from commands.sql import run_mysql_query
    c = zone_config(zone)
    ok, out = run_mysql_query("SELECT phaseMask, terrainswapmap FROM phase_definitions "
                              "WHERE zoneId = %d ORDER BY entry" % int(zone))
    if not ok:
        raise SystemExit(f"phase_definitions query failed: {out}")
    rules = [tuple(int(v) for v in l.split("\t")) for l in out.splitlines()[1:] if l.strip()]
    ok_all = tot_all = 0
    for map_id, sc in sorted((int(m), v) for m, v in c.get("server_swaps", {}).items()):
        pts = []
        for g in _go_models(sc, os.path.join(data, "vmaps")):
            (x0, y0, z0), (x1, y1, z1) = _world_bound(g)
            ok, out = run_mysql_query(
                "SELECT guid, id, position_x, position_y, position_z, phaseMask FROM creature WHERE map = %d "
                "AND position_x BETWEEN %f AND %f AND position_y BETWEEN %f AND %f AND position_z BETWEEN %f AND %f "
                "ORDER BY guid" % (g["map"], x0, x1, y0, y1, z0, z1))
            if not ok:
                raise SystemExit(f"creature query failed: {out}")
            for l in out.splitlines()[1:]:
                if l.strip():
                    guid, cid, x, y, z, pm = l.split("\t")
                    if (resolve(rules, int(pm)) or 0) == map_id:
                        pts.append((f"{cid}/{guid}", float(x), float(y), float(z)))
        if not pts:
            log(f"server swap {map_id}: no creature spawn in its phases stands inside its gameobjects")
        ok, tot = check_server_swap(stage, map_id, c["base_map"], pts, data=data, log=log)
        ok_all, tot_all = ok_all + ok, tot_all + tot
    return ok_all, tot_all


def _prim_count(vmtree):
    d = open(vmtree, "rb").read()
    ts, = struct.unpack_from("<I", d, 13 + 24)
    return struct.unpack_from("<I", d, 13 + 24 + 4 + 4 * ts)[0]


def check_server_swap(stage, map_id, base_map, points, data=DATA, log=print):
    """Read the staged injected records back (slot >= the base vmtree's prim count) and report,
    for each (label, x, y, z) point, the injected-model floor at or just under it, with the
    transform mmaps_generator applies. The phase's crew spawns must all stand on a deck."""
    svmaps = os.path.join(stage, "vmaps")
    base_prims = _prim_count(os.path.join(data, "vmaps", f"{base_map:03}.vmtree"))
    recs = {}
    for f in sorted(os.listdir(svmaps)):
        if not (f.startswith(f"{map_id:03}_") and f.endswith(".vmtile")):
            continue
        d = open(os.path.join(svmaps, f), "rb").read()
        n, = struct.unpack_from("<I", d, 8)
        p = 12
        for _ in range(n):
            fl, = struct.unpack_from("<I", d, p)
            pos, rot = struct.unpack_from("<3f", d, p + 10), struct.unpack_from("<3f", d, p + 22)
            sc, = struct.unpack_from("<f", d, p + 34)
            p += 38 + (24 if fl & MOD_HAS_BOUND else 0)
            nl, = struct.unpack_from("<I", d, p)
            name = d[p + 4:p + 4 + nl].decode()
            slot, = struct.unpack_from("<I", d, p + 4 + nl)
            p += 4 + nl + 4
            if slot >= base_prims:
                recs[slot] = (name, pos, rot[1], sc)
    models, ok, over = {}, 0, 0
    for label, x, y, z in points:
        best, hit = None, False
        for name, pos, yaw, sc in recs.values():
            if name not in models:
                models[name] = read_vmo(os.path.join(svmaps, name + ".vmo"))
            for fz in record_floor_z(pos, yaw, sc, models[name], x, y):
                hit = True
                if fz <= z + 1.0 and (best is None or fz > best):
                    best = fz
        if not hit:
            continue                                    # beside the model (shore, open sea)
        over += 1
        good = best is not None and z - best <= 1.0
        ok += good
        log(f"  {label} ({x:.1f}, {y:.1f}, {z:.2f}): floor {'%.2f' % best if best is not None else '-'}"
            f"{'' if good else '  <-- NO DECK'}")
    log(f"server swap {map_id}: {len(recs)} injected spawn(s); {ok}/{over} spawns over an injected "
        f"model stand on its floor (<= 1 yd); {len(points) - over} beside it")
    return ok, over


# --------------------------------------------------------------------------------------------
# ALE driver rules (ZepTerrain.lua)
# --------------------------------------------------------------------------------------------
def driver_rules(zone_ids=None):
    """{zone: [(phasemask, dir or None)]} in definition order: every phase_definitions row of a
    configured zone that swaps at all, None = that row shows the base terrain. The Lua side then
    resolves a player's mask exactly like core TerrainSwapInfo::Resolve."""
    from commands.sql import run_mysql_query
    zone_ids = list(zone_ids or zones())
    ok, out = run_mysql_query(
        "SELECT zoneId, phaseMask, terrainswapmap FROM phase_definitions WHERE zoneId IN (%s) "
        "ORDER BY zoneId, entry" % ",".join(map(str, zone_ids)))
    if not ok:
        raise SystemExit(f"phase_definitions query failed: {out}")
    defs = [tuple(int(v) for v in l.split("\t")) for l in out.splitlines()[1:] if l.strip()]
    # server-only swaps (ACI-558 navmesh variants) have no client tiles: the client keeps base
    server = set(server_only_swaps())
    dirs = swap_map_dirs({m for _, _, m in defs if m and m not in server})
    rules = {}
    for z, pm, m in defs:
        rules.setdefault(z, []).append((pm, dirs[m] if m and m not in server else None))
    return {z: r for z, r in rules.items() if any(d for _, d in r)}


def resolve(rules, mask):
    """Core TerrainSwapInfo::Resolve over one rule list; None = base terrain."""
    for pm, d in rules:
        if pm == mask:
            return d
    if mask & 1:
        return None
    found, any_ = None, False
    for pm, d in rules:
        if not pm & mask:
            continue
        if any_ and d != found:
            return None
        found, any_ = d, True
    return found


DRIVER_LUA = CRAFT / "zpaks" / "zep-terrain" / "ale" / "ZepTerrain.lua"
_BEGIN = "-- >>> BEGIN GENERATED TERRAIN MAP"
_END = "-- <<< END GENERATED TERRAIN MAP"


def driver_block(rules):
    labels = {z: json.loads(CONFIG.read_text()).get(str(z), {}).get("label", "") for z in rules}
    lines = [_BEGIN, "local TERRAIN = {"]
    for z in sorted(rules):
        lines.append("    [%d] = {   -- %s" % (z, labels[z]))
        for pm, d in rules[z]:
            lines.append("        { %-6d, %s }," % (pm, '"%s"' % d if d else "false"))
        lines.append("    },")
    lines.append("}")
    lines.append(_END)
    return "\n".join(lines)


def write_driver(lua=DRIVER_LUA, check=False):
    """Regenerate the rule block in ZepTerrain.lua. check=True: return whether it is current."""
    rules = driver_rules()
    block = driver_block(rules)
    src = Path(lua).read_text(encoding="utf8")
    pat = re.compile(re.escape(_BEGIN) + r".*?" + re.escape(_END), re.S)
    if not pat.search(src):
        raise SystemExit("markers not found in %s" % lua)
    new = pat.sub(lambda _: block, src, count=1)
    if check:
        return new == src, rules
    Path(lua).write_text(new, encoding="utf8")
    return True, rules
