"""ACI-565 / ACF-223L: world-map art that follows the terrain swap.

A terrain swap (ZepTerrainPhase, `WarcraftXL_SetTerrainPhase(dir)`) re-streams the ground and the
minimap only. Cataclysm swaps the whole WorldMapArea instead (Gilneas 545 -> 678/679, Lost Isles
544 -> 681/682): same bounds, same overlay names, different art. We keep our one WorldMapArea row
per zone and swap the ART: ZepTerrainRecv (PATCH-A) secure-hooks SetTexture on the world map / zone
map textures and rewrites `Interface\\WorldMap\\<base>\\<piece>` to
`Interface\\WorldMap\\<Dir>\\<Dir>_<piece>` for exactly the pieces listed in the generated
ZepTerrainMapData.lua, while `WarcraftXL_GetTerrainPhase()` returns <Dir>.

build(zone) per terrain_swaps.json "<zone>".worldmap:
  - our base WorldMapArea row (area_name = base) and its worldmapoverlay rows give the piece list:
    detail tiles <base>1..12 + every overlay's 256-px pieces <texture_name><n>;
  - the Cata variant's art (whitemane-15595 extract, Interface/WorldMap/<CataDir>/) is compared
    with the base art the client resolves today (asset_index: stock < PATCH letters); only pieces
    that differ ship, with unique stems (same-stem-new-folder trap, MPQ guidance note);
  - refuses a variant whose Cata bounds differ from the Cata base row (the player arrow and
    coordinates would be wrong: the hook swaps art, never the projection).
write_lua() regenerates ZepTerrainMapData.lua from every configured zone.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

CLI = Path(__file__).resolve().parents[1]
CRAFT = CLI.parent
CONFIG = CLI / "data" / "terrain_swaps.json"
CATA = CRAFT.parent / "Zeppelin-Tools" / "whitemane-15595" / "extracted"
CATA_WM = CATA / "Interface" / "WorldMap"
LUA = (CRAFT / "zpaks" / "zep-terrain" / "mpq" / "source-assets" / "Interface" / "AddOns"
       / "ZepTerrainRecv" / "ZepTerrainMapData.lua")
TILES = 12
if str(CLI) not in sys.path:
    sys.path.insert(0, str(CLI))


# ------------------------------------------------------------------------------- Cata DBCs
def _dbc(path):
    b = path.read_bytes()
    _, n, f, rs, _ = struct.unpack("<4s4I", b[:20])
    strs = b[20 + n * rs:]

    def s(o):
        return strs[o:strs.index(b"\0", o)].decode("latin1")
    return [(struct.unpack("<%di" % f, b[20 + i * rs:20 + (i + 1) * rs]),
             struct.unpack("<%df" % f, b[20 + i * rs:20 + (i + 1) * rs])) for i in range(n)], s


def cata_areas():
    """{id: dict(map, area, name, bounds)} from Cata 4.3.4 WorldMapArea.dbc."""
    rows, s = _dbc(CATA / "DBFilesClient" / "WorldMapArea.dbc")
    return {v[0]: dict(map=v[1], area=v[2], name=s(v[3]), bounds=tuple(round(x, 2) for x in fl[4:8]))
            for v, fl in rows}


def cata_overlays(area_id):
    """{texture name lower: (w, h, ox, oy)} of a Cata WorldMapArea (4.3.4 WorldMapOverlay)."""
    rows, s = _dbc(CATA / "DBFilesClient" / "WorldMapOverlay.dbc")
    return {s(v[6]).lower(): v[7:11] for v, _ in rows if v[1] == area_id and s(v[6])}


# ------------------------------------------------------------------------------- our side
def _q(sql):
    from lib.dbc_utils import DBCConfig, run_sql
    config = DBCConfig.from_env(CLI / ".env")
    ok, out = run_sql(sql, config, config.live)
    if not ok:
        raise SystemExit(f"dbc query failed: {out}")
    lines = [l.split("\t") for l in out.splitlines() if l.strip()]
    return [dict(zip(lines[0], r)) for r in lines[1:]] if lines else []


def base_pieces(base):
    """(WorldMapArea row, [(piece, overlay name or None)]) of our base world map."""
    rows = _q(f"SELECT * FROM worldmaparea WHERE area_name = '{base}'")
    if len(rows) != 1:
        raise SystemExit(f"worldmaparea area_name={base!r}: {len(rows)} rows, need exactly 1")
    area = rows[0]
    pieces = [(f"{base}{i}", None) for i in range(1, TILES + 1)]
    for o in _q(f"SELECT texture_name, texture_width, texture_height FROM worldmapoverlay "
                f"WHERE map_area_id = {area['id']} AND texture_name <> '' ORDER BY id"):
        w, h = int(o["texture_width"]), int(o["texture_height"])
        n = -(-w // 256) * -(-h // 256)
        pieces += [(f"{o['texture_name']}{k}", o["texture_name"]) for k in range(1, n + 1)]
    return area, pieces


def _ci(folder: Path, name: str):
    if not folder.is_dir():
        return None
    want = name.lower()
    for p in folder.iterdir():
        if p.name.lower() == want:
            return p
    return None


def zone_worldmap(zone):
    raw = json.loads(CONFIG.read_text())
    c = raw.get(str(zone), {}).get("worldmap")
    if not c:
        raise SystemExit(f"terrain_swaps.json zone {zone} has no worldmap entry")
    return c


def zones_with_worldmap():
    raw = json.loads(CONFIG.read_text())
    return sorted(int(k) for k, v in raw.items() if not k.startswith("_") and v.get("worldmap"))


def art_dir(c, d):
    z = CRAFT / "zpaks" / c["art_zpak"] / "mpq"
    if c.get("art_tree", "source") == "parsed":
        return z / "parsed-assets" / "INTERFACE" / "WORLDMAP" / d.upper()
    return z / "source-assets" / "Interface" / "WorldMap" / d


def art_name(c, d, piece):
    n = f"{d}_{piece}.blp"
    return n.upper() if c.get("art_tree", "source") == "parsed" else n


def plan(zone, log=print):
    """{dir: {piece: cata file}} - the pieces of each swap dir that differ from today's base art."""
    from lib.quest_render import asset_index
    c = zone_worldmap(zone)
    base = c["base"]
    area, pieces = base_pieces(base)
    idx = asset_index()
    cata = cata_areas()
    cbase = [a for a in cata.values() if a["name"].lower() == base.lower()]
    if len(cbase) != 1:
        raise SystemExit(f"Cata WorldMapArea has {len(cbase)} rows named {base}")
    cbase = cbase[0]
    base_id = next(i for i, a in cata.items() if a is cbase)
    out = {}
    for d, cid in c["variants"].items():
        v = cata.get(int(cid))
        if not v:
            raise SystemExit(f"{d}: Cata WorldMapArea {cid} not found")
        if v["bounds"] != cbase["bounds"] or v["area"] != cbase["area"]:
            raise SystemExit(f"{d}: Cata {cid} {v['name']} bounds/area {v['bounds']}/{v['area']} differ from "
                             f"base {cbase['bounds']}/{cbase['area']} - art swap would misplace the player arrow")
        src = CATA_WM / v["name"]
        cov, bov = cata_overlays(int(cid)), cata_overlays(base_id)
        for name, geo in sorted(cov.items()):
            if bov.get(name) and bov[name] != geo:
                log(f"  note {d}: Cata {v['name']} overlay {name} {geo} vs base {bov[name]} "
                    f"(kept our base layout; the pieces are cut for it)")
        diff, same, missing = {}, 0, []
        for piece, ovl in pieces:
            cname = f"{v['name']}{piece[len(base):]}" if ovl is None else piece
            f = _ci(src, cname + ".blp")
            if f is None:
                missing.append(cname)
                continue
            b = idx.get(f"interface/worldmap/{base.lower()}/{piece.lower()}.blp")
            if b is not None and b.read_bytes() == f.read_bytes():
                same += 1
                continue
            diff[piece] = f
        log(f"{d} <- Cata {cid} {v['name']}: {len(diff)} pieces differ "
            f"({sum(1 for p in diff if p.lower().startswith(base.lower()) and p[len(base):].isdigit())} detail tiles), "
            f"{same} same as base" + (f", {len(missing)} missing in Cata: {', '.join(missing)}" if missing else ""))
        out[d] = diff
    return c, out


def build(zone, check=False, log=print):
    """Write (or with check, compare) the zone's swap art. Returns the number of stale files."""
    c, p = plan(zone, log=log)
    stale = 0
    for d, pieces in p.items():
        folder = art_dir(c, d)
        want = {art_name(c, d, piece): f for piece, f in pieces.items()}
        have = {q.name: q for q in folder.iterdir()} if folder.is_dir() else {}
        for name, f in want.items():
            q = have.get(name)
            if q is None or q.read_bytes() != f.read_bytes():
                stale += 1
                if not check:
                    folder.mkdir(parents=True, exist_ok=True)
                    (folder / name).write_bytes(f.read_bytes())
                    log(f"  wrote {folder / name}")
        for name, q in have.items():
            if name not in want:
                stale += 1
                if not check:
                    q.unlink()
                    log(f"  removed {q}")
                    # a source-assets removal must drop the parsed copy too, or the next
                    # parse-build keeps packing it (the parser only adds/updates)
                    if c.get("art_tree", "source") != "parsed":
                        pq = (CRAFT / "zpaks" / c["art_zpak"] / "mpq" / "parsed-assets" / "INTERFACE"
                              / "WORLDMAP" / d.upper() / name.upper())
                        if pq.exists():
                            pq.unlink()
                            log(f"  removed {pq}")
    return stale


def lua_text():
    lines = ["-- GENERATED by `zep world terrain swap-worldmap` (ACI-565) from cli/data/terrain_swaps.json.",
             "-- Do not edit. Per terrain-swap dir: the base world-map folder it re-arts and the pieces",
             "-- (lower-case, no extension) that ship as Interface\\WorldMap\\<Dir>\\<Dir>_<piece>.",
             "ZEP_TERRAIN_WORLDMAP = {"]
    for z in zones_with_worldmap():
        c, p = plan(z, log=lambda *_: None)
        for d in sorted(p):
            pieces = sorted(k.lower() for k in p[d])
            lines.append(f'    {d} = {{ base = "{c["base"]}", pieces = {{   -- {len(pieces)}')
            for k in range(0, len(pieces), 4):
                lines.append("        " + " ".join(f'["{x}"] = true,' for x in pieces[k:k + 4]))
            lines.append("    } },")
    lines.append("}")
    return "\n".join(lines) + "\n"


def write_lua(check=False):
    text = lua_text()
    cur = LUA.read_text() if LUA.exists() else None
    if check:
        return cur == text
    LUA.write_text(text)
    return True
