"""Ground-clutter (terrain ground effect) audit and donor port for ADT tiles (ACI-568).

The 3.3.5 client scatters ground clutter per MCNK cell (8x8 per chunk):
  cell layer  = the chunk's low-res texturing map (MCNK header 0x40, 2 bits per cell)
  skip cell   = the chunk's noEffectDoodad bit (header 0x50, 1 bit per cell)
  effect id   = that layer's MCLY effectId -> GroundEffectTexture.dbc (doodad_id_1..4, weights,
                density) -> GroundEffectDoodad.dbc (model name under WORLD\\NODXT\\DETAIL\\).
An effect id with no GroundEffectTexture row, density 0 or no resolvable doodad draws nothing.

Open Azeroth's map-0 Gilneas tiles come from Cata map 638 "Gilneas". Its effect ids (18230-18260,
18777-18826, ...) are not in any client GroundEffectTexture.dbc, Cata 4.3.4 included, so every
layer that carries one is bare. Map 654 Gilneas2 (the zone that shipped) uses other ids for the same
textures (19106, 19194, 19207, ...), and those rows are in our DBC.

The goblin zones (ACI-568 goblin pass) re-host Cata map 648 LostIsles on Kalimdor at a tile offset
(terrain_swaps.json "4720" tile_shift [24, 1]: our X_Y = donor (X-24)_(Y-1)). Map 648 carries the same dead
ids as OA (18312, 18320, 18382, ...: in no client DBC, Cata 4.3.4 included); its terrain-swap maps
LostIslesPhase1/2 use live ids for the grass, sand and dirt textures (18318, 18319, 18313, 18316, 19777).

Rules (`plan_tile`), all reported:

dead        our layer's effect is not live (no row / density 0 / no doodad model resolves in load
            order). Live layers are never touched, so the port can only add clutter.
donor       a donor tile's chunk with the same index (donor tile = our tile - tile_shift) has a layer
            with the same texture whose effect is live: take it (the first such layer; donor maps are
            tried in the order given, so the base map wins over its swap maps).
texture     no donor match (no donor tile, or the donor chunk lacks the texture): take the live
            effect the donor maps use most for that texture over all their tiles; ties -> lowest id.
            Off with texture_fallback=False.
none        nothing live for the texture anywhere in the donor map (Blizzard gave it no clutter:
            dirt, rock, cobble, sand in Gilneas): left as it is.
area        only chunks whose MCNK area id is in `areas`.

Coverage = share of cells (noEffectDoodad cells excluded) whose dominant layer has a live effect.
"""
import struct
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .adt_placement import AdtFile, sha256


def norm_tex(name: str) -> str:
    return name.lower().replace('\\', '/')


def read_dbc(data: bytes):
    """(rows as int tuples, string getter) of a WDBC file."""
    if data[:4] != b'WDBC':
        raise ValueError('not a WDBC file')
    n, nf, rs, _ = struct.unpack_from('<4I', data, 4)
    rows = [struct.unpack_from('<%di' % nf, data, 20 + i * rs) for i in range(n)]
    strs = data[20 + n * rs:]

    def s(off):
        e = strs.find(b'\0', off)
        return strs[off:e].decode('latin1')
    return rows, s


class EffectTable:
    """GroundEffectTexture/Doodad as the client loads them (ClientFiles load order), with model checks."""

    def __init__(self, files):
        self.files = files
        get = files.find('DBFILESCLIENT/GROUNDEFFECTTEXTURE.DBC')
        ged = files.find('DBFILESCLIENT/GROUNDEFFECTDOODAD.DBC')
        if not get or not ged:
            raise FileNotFoundError('GroundEffectTexture/GroundEffectDoodad.dbc not found in load order')
        self.sources = (str(get), str(ged))
        rows, _ = read_dbc(get.read_bytes())
        self.texture = {r[0]: r for r in rows}
        rows, s = read_dbc(ged.read_bytes())
        self.doodad = {r[0]: s(r[1]) for r in rows}
        self._model: Dict[int, bool] = {}
        self._live: Dict[int, bool] = {}

    def model_ok(self, did: int) -> bool:
        if did not in self._model:
            name = self.doodad.get(did)
            ok = False
            if name:
                stem = name.rsplit('.', 1)[0]
                ok = self.files.find(f'WORLD/NODXT/DETAIL/{stem}.M2') is not None
            self._model[did] = ok
        return self._model[did]

    def live(self, eff: int) -> bool:
        if eff not in self._live:
            r = self.texture.get(eff)
            self._live[eff] = bool(r) and r[9] > 0 and any(d and self.model_ok(d) for d in r[1:5])
        return self._live[eff]

    def models(self, eff: int) -> List[str]:
        r = self.texture.get(eff)
        return [self.doodad.get(d, f'#{d}') for d in r[1:5] if d] if r else []


def chunk_cells(payload: bytes) -> List[Tuple[int, bool]]:
    """64 (dominant layer, no-effect) pairs of one MCNK header (root ADT)."""
    low = payload[0x40:0x50]
    noe = payload[0x50:0x58]
    return [((low[i // 4] >> ((i % 4) * 2)) & 3, bool((noe[i // 8] >> (i % 8)) & 1)) for i in range(64)]


def donor_layers(tex0: bytes) -> List[List[Tuple[str, int, int]]]:
    """Per MCNK, MCLY (texture, flags, effectId) of a Cata split `_tex0.adt`."""
    def walk(d, off, end):
        while off + 8 <= end:
            m = d[off:off + 4][::-1]
            sz = struct.unpack_from('<I', d, off + 4)[0]
            yield m, off + 8, sz
            off += 8 + sz
    tex, out = [], []
    for m, o, sz in walk(tex0, 0, len(tex0)):
        if m == b'MTEX':
            tex = [s.decode('latin1') for s in tex0[o:o + sz].split(b'\0') if s]
        elif m == b'MCNK':
            layers = []
            for m2, o2, sz2 in walk(tex0, o, o + sz):
                if m2 == b'MCLY':
                    for k in range(sz2 // 16):
                        tid, fl, _, eff = struct.unpack_from('<IIIi', tex0, o2 + k * 16)
                        layers.append((tex[tid] if tid < len(tex) else f'#{tid}', fl, eff))
            out.append(layers)
    return out


def coverage(adt: AdtFile, table: EffectTable, areas: Optional[Set[int]], override=None) -> Tuple[int, int]:
    """(cells with live clutter, cells that may carry clutter) over the chunks in `areas`.
    override: {(chunk, layer): effect} applied on top of the tile."""
    live = total = 0
    for ci, (payload, layers) in enumerate(zip(adt.mcnks(), adt.texture_layers())):
        if areas is not None and struct.unpack_from('<I', payload, 0x34)[0] not in areas:
            continue
        for li, skip in chunk_cells(bytes(payload[:0x80])):
            if skip:
                continue
            total += 1
            li = li if li < len(layers) else 0
            if not layers:
                continue
            eff = (override or {}).get((ci, li), layers[li][2])
            live += table.live(eff)
    return live, total


def texture_majority(donor_tiles: Iterable[List[List[Tuple[str, int, int]]]], table: EffectTable) -> Dict[str, int]:
    """texture -> the live effect the donor map uses most with it (ties -> lowest id)."""
    use: Dict[str, Counter] = defaultdict(Counter)
    for tile in donor_tiles:
        for layers in tile:
            for tex, _, eff in layers:
                if table.live(eff):
                    use[norm_tex(tex)][eff] += 1
    return {t: sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] for t, c in use.items()}


def plan_tile(adt: AdtFile, donors, table: EffectTable,
              areas: Optional[Set[int]], majority: Dict[str, int], texture_fallback: bool = True) -> Dict:
    """layer_effects steps for one of our tiles plus a report.
    donors: the matching donor tiles' per-MCNK layers (donor_layers), one per donor map in priority
    order, None for a map without that tile. A single tile (list of chunks) is accepted as before."""
    if donors and donors[0] is not None and (not donors[0] or isinstance(donors[0][0], tuple)):
        donors = [donors]                 # one donor tile, not a list of them
    steps, rep = [], Counter()
    dead_tex = Counter()
    for ci, (payload, layers) in enumerate(zip(adt.mcnks(), adt.texture_layers())):
        if areas is not None and struct.unpack_from('<I', payload, 0x34)[0] not in areas:
            continue
        dl = [lay for d in (donors or []) if d and ci < len(d) for lay in d[ci]]
        for li, (tex, _, eff) in enumerate(layers):
            if table.live(eff):
                rep['live'] += 1
                continue
            nt = norm_tex(tex)
            new, why = None, None
            for dtex, _, deff in dl:
                if norm_tex(dtex) == nt and table.live(deff):
                    new, why = deff, 'donor'
                    break
            if new is None and texture_fallback and nt in majority:
                new, why = majority[nt], 'texture'
            if new is None:
                rep['none'] += 1
                dead_tex[nt.rsplit('/', 1)[-1]] += 1
                continue
            rep[why] += 1
            steps.append({'chunk': ci, 'layer': li, 'texture': tex, 'from': eff, 'to': new, 'why': why})
    before = coverage(adt, table, areas)
    after = coverage(adt, table, areas, {(s['chunk'], s['layer']): s['to'] for s in steps})
    return {'steps': steps, 'counts': dict(rep), 'left_dead': dict(dead_tex.most_common()),
            'coverage_before': before, 'coverage_after': after}


def write_recipe(path: Path, target_zpak: str, issue: str, comment: str, entries: Dict) -> None:
    """adt-place recipe with one layer_effects step per line (reviewable diffs)."""
    import json
    lines = ['{', f'  "_comment": {{{json.dumps(issue)}: {json.dumps(comment)}}},',
             f'  "target_zpak": {json.dumps(target_zpak)},', '  "placements": {']
    rels = sorted(entries)
    for i, rel in enumerate(rels):
        e = entries[rel]
        lines.append(f'    {json.dumps(rel)}: {{')
        lines.append(f'      "base_sha256": {json.dumps(e["base_sha256"])},')
        lines.append('      "layer_effects": [')
        st = e['layer_effects']
        lines += [f'        {json.dumps(x)}' + (',' if j < len(st) - 1 else '') for j, x in enumerate(st)]
        lines.append('      ],')
        lines.append(f'      "result_sha256": {json.dumps(e["result_sha256"])}')
        lines.append('    }' + (',' if i < len(rels) - 1 else ''))
    lines += ['  }', '}']
    path.write_text('\n'.join(lines) + '\n')


def result_sha(adt_bytes: bytes, steps: List[Dict]) -> str:
    adt = AdtFile(adt_bytes)
    for s in steps:
        adt.set_layer_effect(s['chunk'], s['layer'], s['texture'], s['from'], s['to'])
    return sha256(adt.to_bytes())
