"""Which terrain each phase of a spawn is drawn on (ACF-170 nodes / nodes-fix / nodes-shot, terrain swaps).

A terrain-swap zone (Gilneas 4714 -> GilneasPhase1 655 / GilneasPhase2 656, Lost Isles 4720 ->
LostIslesPhase1 659 / LostIslesPhase2 661; cli/data/terrain_swaps.json, ACI-562 / ACF-223L) draws a
different ADT set per PLAYER phase mask. A spawn is seen by every player whose mask shares a bit with
the spawn's phaseMask, so one spawn can be drawn over two or three different grounds.

The rule, copied from the two places that decide it:
  - player masks = every phaseMask a phase_definitions row of the map's swap zones names (the
    ACI-562 terrain-only rows list the combined masks PhaseMgr really produces, e.g. Gilneas 6 = 4|2,
    2050 = 2048|2), plus 1 (PhaseMgr's mask when no row matches).
  - terrain of a player mask = core TerrainSwapInfo::Resolve / ALE ZepTerrain.lua resolve(): exact
    rule match; else a mask with bit 1 is base; else the swap every overlapping rule agrees on, else
    base. A swap map with no Map.dbc directory or no client tiles (server-only 653 Two By Sea decks)
    is base terrain for the client.
  - the client keeps the base tile wherever the swap ships none (tile_files in lib.node_overlap), so
    a view whose swap dir has no tile under the spawn is the base view and is merged into it.

Traps:
  - A BIT, not a rule, is what a spawn carries. Gilneas bit 2 alone resolves to base (rule 2 -> 653,
    server-only), but players 6 / 10 / 18 / 26 / 1026 / 2050 carry it too, on 655 / 656. So bit 2 is
    drawn on all three grounds and cannot be split onto one: a bit-2 spawn needs a spot where all
    three agree. goblin_gen SwapTrim (single-bit rules only) cannot see this.
  - A rule mask is not proof a player reaches it. The Gilneas combined masks 6/10/18/26/1026/2050 need
    phase row 6 (14221 NOT rewarded) next to a later stage: only hand-set quest states get there
    (ACI-557 Track A table). Before chasing hits that exist only for such masks, check the chain.
  - `.gps` reports the SELECTED unit's phase: a user's "Phase: 6" next to a quest giver is usually
    the NPC's spawn mask (Lord Godfrey 36290 = 6), not the player's.
  - gameobject.zoneId / areaId are 0 on generated rows: filter by area grid (zep ... --zone), not SQL.
"""
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

MMAPS = Path('/workspace/project/data/mmaps')


def _resolve(rules: List[Tuple[int, int]], mask: int) -> int:
    """TerrainSwapInfo::Resolve: swap map id for a player mask (0 = base)."""
    for pm, sm in rules:
        if pm == mask:
            return sm
    if mask & 1:
        return 0
    found, any_ = 0, False
    for pm, sm in rules:
        if pm & mask:
            if any_ and sm != found:
                return 0
            found, any_ = sm, True
    return found


class PhaseViews:
    """Terrain views per map: {player mask: terrain map id} plus the bit -> terrains table.

    rules_rows: [(zoneId, entry, phaseMask, terrainswapmap)] from phase_definitions;
    zone_map: {zoneId: map id}; map_dirs: Map.dbc {id: Directory}; files: ClientFiles."""

    def __init__(self, rules_rows, zone_map: Dict[int, int], map_dirs: Dict[int, str], files):
        self.map_dirs, self.files = map_dirs, files
        per_map: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
        has_swap = {z for z, _e, _pm, sm in rules_rows if sm}
        for z, _e, pm, sm in sorted(rules_rows, key=lambda r: (r[0], r[1])):
            if z in has_swap and z in zone_map:
                per_map[zone_map[z]].append((pm, sm))
        self.fallback: Dict[int, int] = {}
        self.terrain: Dict[int, Dict[int, int]] = {}     # map -> {player mask: terrain map (base = map)}
        self.rules: Dict[int, List[Tuple[int, int]]] = {}  # map -> client rules (server-only swaps = 0)
        for m, rules in per_map.items():
            client = [(pm, sm if sm and self._has_tiles(sm) else 0) for pm, sm in rules]
            self.rules[m] = client
            masks = sorted({pm for pm, _ in rules if pm} | {1})
            self.terrain[m] = {pm: (_resolve(client, pm) or m) for pm in masks}
            for sm in {sm for _, sm in client if sm}:
                self.fallback[sm] = m
        self._tile_cache: Dict[Tuple[int, int, int], bool] = {}

    def _has_tiles(self, sm: int) -> bool:
        d = self.map_dirs.get(sm)
        return bool(d) and self.files.find(f'WORLD/MAPS/{d}/{d}.WDT') is not None

    def has_tile(self, m: int, x: float, y: float) -> bool:
        """Does map m ship its own client tile under x y (no base fallback)?"""
        from lib.node_overlap import TILE
        tx, ty = int(32 - y / TILE), int(32 - x / TILE)
        k = (m, tx, ty)
        if k not in self._tile_cache:
            d = self.map_dirs.get(m)
            self._tile_cache[k] = bool(d) and self.files.find(f'WORLD/MAPS/{d}/{d}_{tx}_{ty}.ADT') is not None
        return self._tile_cache[k]

    def terrain_of(self, m: int, pmask: int, x: float, y: float) -> int:
        """Terrain map a player with mask pmask is drawn on at x y (any mask, not only listed ones)."""
        if m not in self.rules:
            return m
        return self._local(m, _resolve(self.rules[m], pmask) or m, x, y)

    def name(self, tmap: int) -> str:
        return self.map_dirs.get(tmap, str(tmap)).title().replace('_', '')

    def bit_terrains(self, m: int, mask: int, x: float, y: float) -> Dict[int, frozenset]:
        """{bit: terrain maps the bit is drawn on} for the bits of mask some player mask uses.
        Bits no player mask uses are absent (nobody sees the spawn through them)."""
        out = {}
        tab = self.terrain.get(m)
        if not tab:
            return {b: frozenset([m]) for b in _bits(mask)}
        for b in _bits(mask):
            ts = {self._local(m, t, x, y) for pm, t in tab.items() if pm & b}
            if ts:
                out[b] = frozenset(ts)
        return out

    def _local(self, m: int, t: int, x: float, y: float) -> int:
        return t if t == m or self.has_tile(t, x, y) else m

    def views(self, m: int, mask: int, x: float, y: float) -> List[dict]:
        """[{tmap, terrain, pmasks, bits}] the spawn (map m, phaseMask mask) is drawn on, base first.
        pmasks = the player masks that see it on that terrain; bits = its mask bits drawn there."""
        tab = self.terrain.get(m)
        if not tab:
            return [{'tmap': m, 'terrain': 'base', 'pmasks': [], 'bits': mask}]
        by: Dict[int, dict] = {}
        for pm, t in sorted(tab.items()):
            if not pm & mask:
                continue
            t = self._local(m, t, x, y)
            v = by.setdefault(t, {'tmap': t, 'terrain': 'base' if t == m else self.name(t), 'pmasks': [], 'bits': 0})
            v['pmasks'].append(pm)
            v['bits'] |= pm & mask
        return sorted(by.values(), key=lambda v: (v['tmap'] != m, v['tmap']))

    def nav_map(self, m: int, tmap: int, x: float, y: float) -> int:
        """Navmesh to probe for a view: the swap's own mmaps where built (zep world terrain
        swap-server-maps covers the zone window), else the base map's."""
        if tmap == m:
            return m
        from lib.node_overlap import TILE
        gx, gy = int(32 - x / TILE), int(32 - y / TILE)
        return tmap if (MMAPS / f'{tmap:03d}{gx:02d}{gy:02d}.mmtile').exists() else m

    def player_masks_for(self, m: int, tmap: int) -> List[int]:
        return [pm for pm, t in sorted(self.terrain.get(m, {}).items()) if t == tmap]


def _bits(mask: int):
    b = 1
    while b <= mask:
        if mask & b:
            yield b
        b <<= 1


def load(map_dirs: Dict[int, str], files, run_query, tsv, dbc_query) -> PhaseViews:
    """PhaseViews from the live world DB (phase_definitions) and DBC (areatable zone -> map)."""
    rows = [(int(z), int(e), int(pm), int(sm)) for z, e, pm, sm in tsv(run_query(
        "SELECT zoneId, entry, phaseMask, terrainswapmap FROM phase_definitions"), 'phase_definitions')]
    zones = sorted({r[0] for r in rows if r[3]})
    zone_map = {}
    if zones:
        zone_map = {int(i): int(m) for i, m in tsv(dbc_query(
            f"SELECT id, map_id FROM areatable WHERE id IN ({','.join(map(str, zones))})"), 'AreaTable')}
    return PhaseViews(rows, zone_map, map_dirs, files)


def mask_groups(bit_terr: Dict[int, frozenset], mask: int) -> List[Tuple[frozenset, int]]:
    """Partition mask by terrain signature: [(terrains, bits)], bits drawn on exactly the same set of
    terrains share a group. Bits no player uses ride with the group holding bit 1 (else the first)."""
    groups: Dict[frozenset, int] = defaultdict(int)
    for b, ts in bit_terr.items():
        groups[ts] |= b
    out = sorted(groups.items(), key=lambda g: (not g[1] & 1, len(g[0]), min(g[0])))
    spare = mask & ~sum(bit_terr) if bit_terr else mask
    if out and spare:
        out[0] = (out[0][0], out[0][1] | spare)
    return out
