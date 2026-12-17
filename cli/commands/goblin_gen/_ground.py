"""Shared helper: ported spawns vs OUR terrain (ACI-549).

Leading underscore -> not a gen domain; loaded by creatures.py via its sibling loader.

Donor spawns keep their donor z. Where our map's terrain differs from the donor's, a spawn
ends up under the ground. Gilneas is the big case: the donor's Duskhaven is flooded (Cata
map 654 phase spawns + the 655 flood terrain swap), our OA map-0 Duskhaven is dry farmland,
so the Drowning Watchmen 36440 of 14395 "Gasping for Breath" stood 3-38 yd under a corn
field (ACI-549).

Two parts:

  spawn_moves(ctx)  the spawn_moves<sfx> fixture (go_spawn_moves<sfx> for gameobjects):
                    donor guid -> final map coords
                    {"x","y","z"[,"o"]} or {"drop": true}, plus a "why". A drop still uses
                    up its sequential guid, so no other spawn's guid moves.
  buried(rows)      [(guid, entry, depth)] for emitted rows that sit under our ground:
                    server heightmap (data/maps) > z + BURY, no liquid over the ground there,
                    and no navmesh floor (cave / WMO / bridge) within NAV_SLACK above z.
                    Printed by creatures.py (and gameobjects.py) as a WARN every run, so a new
                    buried port is a known to-do; fix each with a spawn_moves entry.
                    A row with a phaseMask is measured on the terrain the SERVER gives that
                    phase: F-196/I-385 terrain swaps (Lost Isles 659/661) resolved exactly like
                    core TerrainSwapInfo::Resolve, swap-map .map/.mmtile where the swap has a
                    tile, base terrain elsewhere.
"""
import importlib.util
import os
import sys
from pathlib import Path

BURY = 2.0          # yd under the heightmap before a spawn counts as buried
NAV_SLACK = 2.0     # a navmesh floor no more than this above z = standing in a cave / WMO

_CLI = Path(__file__).resolve().parents[2]
_CRAFT = _CLI.parent
_MAPS = _CRAFT.parent / "data" / "maps"


def spawn_moves(ctx, name="spawn_moves"):
    """{donor guid: move dict} for the current zone pass (empty when there is no fixture).
    name: "spawn_moves" (creatures) or "go_spawn_moves" (gameobjects; donor GO guids are a
    separate key space)."""
    try:
        rows = ctx.fixture(name + ctx.sfx)
    except FileNotFoundError:
        return {}
    return {int(k): v for k, v in rows.items() if not k.startswith("_")}


def _liquid():
    spec = importlib.util.spec_from_file_location(
        "liquid_at", str(_CRAFT / "Scripts" / "F-094" / "liquid_at.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.liquid


def _swap_rules():
    """{map id: [(phasemask, swap map id)]} from the live phase_definitions, built like
    ObjectMgr::LoadPhaseDefinitions: every definition of a zone that swaps terrain at all,
    in table order (0 = that definition shows the base terrain). {} if the DB is unreachable."""
    try:
        if str(_CLI) not in sys.path:
            sys.path.insert(0, str(_CLI))
        from commands.sql import run_mysql_query
        from lib.dbc_utils import DBCConfig, run_sql
        ok, out = run_mysql_query(
            "SELECT zoneId, phaseMask, terrainswapmap FROM phase_definitions WHERE zoneId IN "
            "(SELECT zoneId FROM phase_definitions WHERE terrainswapmap <> 0) ORDER BY zoneId, entry")
        if not ok:
            return {}
        defs = [tuple(int(v) for v in l.split("\t")) for l in out.splitlines()[1:] if l.strip()]
        if not defs:
            return {}
        config = DBCConfig.from_env(_CLI / ".env")
        zones = sorted({d[0] for d in defs})
        ok, out = run_sql("SELECT id, map_id FROM areatable WHERE id IN (%s)" % ",".join(map(str, zones)),
                          config, config.live)
        if not ok:
            return {}
        zmap = {int(a): int(b) for a, b in (l.split("\t") for l in out.splitlines()[1:] if l.strip())}
    except Exception:                   # a WARN helper never breaks the gen
        return {}
    rules = {}
    for z, pm, sm in defs:
        if z in zmap:
            rules.setdefault(zmap[z], []).append((pm, sm))
    return rules


def _resolve(rules, mask):
    """Core TerrainSwapInfo::Resolve (PhaseMgr.cpp, I-385): swap map id for a phase mask, 0 = base."""
    for pm, sm in rules:
        if pm == mask:
            return sm
    if mask & 1:
        return 0
    found, any_ = 0, False
    for pm, sm in rules:
        if not pm & mask:
            continue
        if any_ and sm != found:
            return 0
        found, any_ = sm, True
    return found


def buried(rows):
    """rows: dicts with guid id map position_x/y/z [phaseMask] (the emitted spawn rows).
    Returns [(guid, entry, depth under the heightmap)]; [] when the server maps are absent."""
    if not _MAPS.is_dir() or not rows:
        return []
    if str(_CLI) not in sys.path:
        sys.path.insert(0, str(_CLI))
    from lib.terrain_reader import MapHeightReader
    from lib.node_relocate import mesh_probe
    rd = MapHeightReader(_MAPS, cache_size=512)
    liquid = _liquid()
    rules = _swap_rules() if any("phaseMask" in r for r in rows) else {}
    cand = []
    for r in rows:
        m, x, y, z = int(r["map"]), float(r["position_x"]), float(r["position_y"]), float(r["position_z"])
        sm = _resolve(rules[m], int(r["phaseMask"])) if m in rules and "phaseMask" in r else 0
        if sm and rd.get_grid_file(sm, *rd.world_to_grid(x, y)[:2]).exists():
            m = sm                      # the server walks the swap tile in this phase (I-385)
        try:
            g = rd.get_height(m, x, y)
        except (OSError, ValueError):
            continue
        if g is None or g < -1000 or g - z <= BURY:
            continue
        lv = liquid(rd, m, x, y)
        if lv is not None and lv > g:
            continue                    # under water: the bed is the heightmap, fine
        cand.append((r, m, x, y, z, g))
    if not cand:
        return []
    out = []
    for (r, m, x, y, z, g), mp in zip(cand, mesh_probe([(m, x, y, z) for _r, m, x, y, z, _g in cand])):
        if mp is not None and mp[3] - z <= NAV_SLACK:
            continue                    # a floor at its feet: cave, cellar, WMO
        out.append((int(r["guid"]), int(r["id"]), round(g - z, 1)))
    return out
