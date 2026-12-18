"""Donor-ADT scenery diff: placements a Cataclysm donor tile has that our tile lacks (ACI-566).

Open Azeroth's map-0 Gilneas tiles came from an older Cata map (638 "Gilneas"), not from the
Gilneas2 map (654) the worgen start zone actually plays on, so ~2,000 doodads of the shipped
zone (debris, lit windows, fish, seaweed, both intact stagecoaches) are missing. This module
compares a donor map's `_obj0` MDDF/MODF with our tiles and emits an `adt_placements.json`
recipe (`zep build adt-place`) for what is missing.

Rules (all reported, nothing silently dropped):

match       same model (upper case, `/` -> `\\`, .MDX/.MDL -> .M2) within `tol` yd (3D) of an
            object in our tile or its 8 neighbours = already there. OA renumbered uids/fdids, so
            uids are never used for matching.
moved       same model within `moved` yd but not `tol`: OA/638 has it nudged; skipped, not doubled.
            Our gameobject spawns count as objects of ours (GO ships of Two By Sea sit where the donor
            ADT has the same ships as WMOs).
variant     another model sits within `conflict` yd of the donor pivot (an alternative window,
            crate, ...), or for a WMO any WMO of ours within `wmo_conflict` yd (xy) of its pivot (an
            intact vs destroyed house, another doodad set): skipped.
area        only placements over a chunk of the wanted zones (our MCNK area id), or over open sea
            (our area in `sea_areas`) where the donor chunk is in the wanted zones.
asset       every model (and every WMO group / doodad-set M2) must resolve in client load order:
            enabled zpaks' parsed-assets then the STOCK MPQs (node_overlap.ClientFiles). Missing
            ones are reported, never shipped blind. M2 version must be <= 264.
ground      ground delta = our ground - donor ground under the pivot. |delta| <= ground_tol:
            verbatim. Otherwise a doodad whose pivot sat within snap band of the donor ground is
            moved by delta ("snapped"); anything else (on a roof, afloat, a WMO) is skipped.
uid         donor uid kept unless the uid is used in our map for a different object; then
            900000000 + donor uid (deterministic, so edge-crossing doodads keep one uid in every
            tile they are stored in).
excluded    model name contains an --exclude pattern (default COLLISIONWALL: Cata's invisible
            PvP/quest walls would block our paths).
refs        MCRF radius = the M2 bounding radius * scale (+1 yd), WMO = its MODF extents box.

Coordinates: donor and target share placement space when the swap offset is 0 (Gilneas2 -> map 0).
"""
import hashlib
import json
import math
import struct
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .adt_placement import AdtFile, apply_recipe, world_from_adt

UID_REMAP_BASE = 900_000_000


def norm_model(name: str) -> str:
    n = name.upper().replace('/', '\\')
    if n.endswith('.MDX') or n.endswith('.MDL'):
        n = n[:-4] + '.M2'
    return n


def _names(adt: AdtFile, str_magic: str, id_magic: str) -> List[str]:
    s = bytes(adt.first(str_magic) or b'')
    ids = adt.first(id_magic) or b''
    out = []
    for i in range(len(ids) // 4):
        o = struct.unpack_from('<I', ids, i * 4)[0]
        e = s.find(b'\0', o)
        out.append(s[o:e if e >= 0 else len(s)].decode('latin1'))
    return out


def read_placements(data: bytes) -> Tuple[List[Dict], List[Dict]]:
    """(doodads, wmos) of an ADT or Cata _obj0 file, with world positions."""
    adt = AdtFile(data)
    mm = _names(adt, 'MMDX', 'MMID')
    wm = _names(adt, 'MWMO', 'MWID')
    doodads, wmos = [], []
    md = adt.first('MDDF') or b''
    for i in range(len(md) // 36):
        nid, uid, x, y, z, rx, ry, rz, sc, fl = struct.unpack_from('<II3f3f2H', md, i * 36)
        raw = f'FDID:{nid}' if fl & 0x40 else (mm[nid] if nid < len(mm) else f'BADNAME:{nid}')
        doodads.append({'model': raw, 'key': norm_model(raw), 'uid': uid, 'adt_pos': [x, y, z],
                        'world': world_from_adt((x, y, z)), 'rot': [rx, ry, rz], 'scale': sc,
                        'flags': fl})
    mo = adt.first('MODF') or b''
    for i in range(len(mo) // 64):
        v = struct.unpack_from('<II3f3f6f4H', mo, i * 64)
        raw = wm[v[0]] if v[0] < len(wm) else f'BADNAME:{v[0]}'
        wmos.append({'model': raw, 'key': norm_model(raw), 'uid': v[1], 'adt_pos': list(v[2:5]),
                     'world': world_from_adt(v[2:5]), 'rot': list(v[5:8]), 'extents': list(v[8:14]),
                     'flags': v[14], 'doodad_set': v[15], 'name_set': v[16], 'scale': v[17]})
    return doodads, wmos


def chunk_area(adt: AdtFile, x: float, y: float) -> Optional[int]:
    step = 533.33333 / 16.0
    for p in adt.mcnks():
        px, py = struct.unpack_from('<2f', p, 0x68)
        if px - step <= x <= px and py - step <= y <= py:
            return struct.unpack_from('<I', p, 0x34)[0]
    return None


def ground(adt: Optional[AdtFile], x: float, y: float) -> Optional[float]:
    if adt is None:
        return None
    h, _ = adt._terrain_triangle(x, y)
    return h


class DonorSource:
    """Donor tiles from an extracted dir, falling back to `mpqcli extract` out of the donor MPQ
    into that dir (Cata MPQs list one map under both World\\Maps and World\\maps)."""

    def __init__(self, cache_dir: Path, mpq: Optional[Path], map_dir: str, mpqcli: Optional[Path]):
        self.cache = cache_dir
        self.mpq = mpq
        self.map_dir = map_dir
        self.mpqcli = mpqcli
        self.cache.mkdir(parents=True, exist_ok=True)

    def get(self, name: str) -> Optional[bytes]:
        p = self.cache / name
        if p.exists():
            return p.read_bytes()
        if not (self.mpq and self.mpqcli):
            return None
        for d in ('Maps', 'maps'):
            arc = f'World\\{d}\\{self.map_dir}\\{name}'
            r = subprocess.run([str(self.mpqcli), 'extract', str(self.mpq), '-o', str(self.cache), '-f', arc],
                               capture_output=True, text=True)
            if r.returncode == 0 and p.exists():
                return p.read_bytes()
        return None


class AssetCheck:
    """Resolve a model (and what it pulls in) in client load order; cache verdicts."""

    def __init__(self, files):
        self.f = files
        self.cache: Dict[str, Dict] = {}

    def m2(self, key: str) -> Dict:
        if key in self.cache:
            return self.cache[key]
        p = self.f.find(key.replace('\\', '/'))
        res = {'ok': False, 'radius': 0.0, 'collision': False, 'why': 'not shipped'}
        if p is not None:
            data = p.read_bytes()
            ver = struct.unpack_from('<I', data, 4)[0] if data[:4] == b'MD20' else None
            if data[:4] != b'MD20':
                res['why'] = f'not MD20 ({data[:4]!r})'
            elif ver > 264:
                res['why'] = f'M2 version {ver} (3.3.5 needs <= 264)'
            else:
                bb = struct.unpack_from('<6f', data, 0xA0)
                rad = max(math.hypot(bb[0], bb[1]), math.hypot(bb[3], bb[4]),
                          struct.unpack_from('<f', data, 0xB8)[0])
                n_ci, _, n_cv, _ = struct.unpack_from('<IIII', data, 0xD8)
                skin = self.f.find(key.replace('\\', '/')[:-3] + '00.SKIN')
                if skin is None:
                    res['why'] = 'skin 00 not shipped'
                else:
                    res = {'ok': True, 'radius': rad, 'collision': n_ci >= 3 and n_cv > 0, 'why': ''}
        self.cache[key] = res
        return res

    def wmo(self, key: str) -> Dict:
        if key in self.cache:
            return self.cache[key]
        p = self.f.find(key.replace('\\', '/'))
        res = {'ok': False, 'why': 'root not shipped', 'missing': []}
        if p is not None:
            root = AdtFile(p.read_bytes())          # same chunk framing as an ADT
            mohd = root.first('MOHD')
            n_groups = struct.unpack_from('<I', mohd, 4)[0] if mohd else 0
            base = key[:-4]
            missing = [f'{base}_{g:03d}.WMO' for g in range(n_groups)
                       if self.f.find(f'{base}_{g:03d}.WMO'.replace('\\', '/')) is None]
            modn = bytes(root.first('MODN') or b'')
            for nm in {s.decode('latin1') for s in modn.split(b'\0') if s}:
                k = norm_model(nm)
                if not self.m2(k)['ok']:
                    missing.append(k)
            res = {'ok': not missing, 'why': 'parts not shipped' if missing else '', 'missing': missing}
        self.cache[key] = res
        return res


def tile_name(map_dir: str, x: int, y: int) -> str:
    return f'{map_dir}_{x}_{y}'


def diff_tiles(tiles: Iterable[Tuple[int, int]], *, donor: DonorSource, target_root: Path,
               target_dir: str, areas: Set[int], sea_areas: Set[int], assets: AssetCheck,
               tol: float = 1.0, moved: float = 3.0, conflict: float = 0.75,
               exclude: Iterable[str] = ('COLLISIONWALL',), ground_tol: float = 1.0, wmo_conflict: float = 15.0, snap_band: Tuple[float, float] = (-3.0, 2.0),
               uid_tiles: Iterable[Tuple[int, int]] = (), spawned: Iterable[Dict] = ()) -> Dict:
    """Diff each donor tile against our tile; returns {'entries': {rel: entry}, 'report': ...}.

    spawned: our gameobject spawns as {'key', 'world', 'guid'}; they count as objects of ours for the
    match / variant rules (a ported GO ship or crate where the donor has the ADT copy, ACI-558)."""
    tiles = list(tiles)
    spawned = list(spawned)
    tdir = target_root / 'WORLD' / 'MAPS' / target_dir.upper()

    ours: Dict[Tuple[int, int], Tuple[List[Dict], List[Dict]]] = {}

    def our_tile(x, y):
        if (x, y) not in ours:
            p = tdir / f'{target_dir.upper()}_{x}_{y}.ADT'
            ours[(x, y)] = read_placements(p.read_bytes()) if p.exists() else ([], [])
        return ours[(x, y)]

    # uids in use on our map around the work area -> what they are
    used_uid: Dict[int, Tuple[str, Tuple]] = {}
    for x, y in set(uid_tiles) | {(a, b) for tx, ty in tiles for a in range(tx - 1, tx + 2)
                                  for b in range(ty - 1, ty + 2)}:
        d, w = our_tile(x, y)
        for o in d + w:
            used_uid.setdefault(o['uid'], (o['key'], o['world']))

    entries, report = {}, {'tiles': {}, 'missing_assets': Counter(), 'collision': [],
                           'skipped': defaultdict(list)}
    for tx, ty in tiles:
        rel = f'WORLD/MAPS/{target_dir.upper()}/{target_dir.upper()}_{tx}_{ty}.ADT'
        our_path = target_root / rel
        obj = donor.get(f'{donor.map_dir}_{tx}_{ty}_obj0.adt')
        if obj is None or not our_path.exists():
            report['tiles'][rel] = {'note': 'no donor obj0' if obj is None else 'no target tile'}
            continue
        root_bytes = donor.get(f'{donor.map_dir}_{tx}_{ty}.adt')
        droot = AdtFile(root_bytes) if root_bytes else None
        our_bytes = our_path.read_bytes()
        oadt = AdtFile(our_bytes)
        dd, dw = read_placements(obj)

        near_d = [g for g in spawned if not g['key'].endswith('.WMO')]
        near_w = [g for g in spawned if g['key'].endswith('.WMO')]
        for a in range(tx - 1, tx + 2):
            for b in range(ty - 1, ty + 2):
                d, w = our_tile(a, b)
                near_d += d
                near_w += w
        by_key = defaultdict(list)
        for o in near_d + near_w:
            by_key[o['key']].append(o)
        everything = near_d + near_w

        counts = Counter()
        doodads, wmos = [], []
        for kind, items in (('doodad', dd), ('wmo', dw)):
            for o in items:
                wx, wy, wz = o['world']
                same = [math.dist(o['world'], c['world']) for c in by_key[o['key']]]
                best = min(same) if same else 1e9
                # our copy of a donor placement we snapped earlier: same uid + model + xy, other z
                placed = any(c.get('uid') == o['uid'] and math.dist(o['world'][:2], c['world'][:2]) <= tol
                             for c in by_key[o['key']])
                if best <= tol or placed:
                    counts['matched'] += 1
                    continue
                skip = None
                area = chunk_area(oadt, wx, wy)
                darea = chunk_area(droot, wx, wy) if droot else None
                if area not in areas and not (area in sea_areas and darea in areas):
                    skip = ('area', f'our area {area}, donor area {darea}')
                elif any(x.upper() in o['key'] for x in exclude):
                    skip = ('excluded', 'name matches --exclude')
                elif best <= moved:
                    skip = ('moved', f'same model {best:.1f} yd away')
                else:
                    if kind == 'doodad':
                        other = [c for c in near_d if c['key'] != o['key']
                                 and math.dist(o['world'], c['world']) <= conflict]
                        if other:
                            skip = ('variant', f"{other[0]['key'].rsplit(chr(92), 1)[-1]} "
                                               f"{math.dist(o['world'], other[0]['world']):.2f} yd")
                    else:
                        # a WMO whose pivot is near one of ours is an alternative build of the same
                        # spot (HOUSE_C vs HOUSE_C_DESTROYED, WALL_OPENED vs WALL_DESTROYED, another
                        # doodad set): never stack two buildings
                        other = [c for c in near_w if math.dist(o['world'][:2], c['world'][:2]) <= wmo_conflict]
                        if other:
                            skip = ('variant', f"WMO {other[0]['key'].rsplit(chr(92), 1)[-1]} "
                                               f"{math.dist(o['world'][:2], other[0]['world'][:2]):.1f} yd")
                if skip is None:
                    a = assets.m2(o['key']) if kind == 'doodad' else assets.wmo(o['key'])
                    if not a['ok']:
                        report['missing_assets'][(o['key'], a['why'])] += 1
                        skip = ('asset', a['why'])
                new_pos = list(o['adt_pos'])
                note = 'donor verbatim'
                if skip is None:
                    g_d, g_o = ground(droot, wx, wy), ground(oadt, wx, wy)
                    if g_d is not None and g_o is not None and abs(g_o - g_d) > ground_tol:
                        delta = g_o - g_d
                        rel_z = wz - g_d
                        if kind == 'doodad' and snap_band[0] <= rel_z <= snap_band[1]:
                            new_pos[1] = o['adt_pos'][1] + delta
                            note = f'snapped {delta:+.2f} (ground moved; pivot {rel_z:+.2f} vs donor ground)'
                            counts['snapped'] += 1
                        else:
                            skip = ('ground', f'ground moved {delta:+.2f}, pivot {rel_z:+.2f} above donor ground')
                if skip:
                    counts[f'skip_{skip[0]}'] += 1
                    report['skipped'][skip[0]].append({'tile': f'{tx}_{ty}', 'kind': kind, 'model': o['key'],
                                                       'uid': o['uid'], 'world': [round(v, 1) for v in o['world']],
                                                       'why': skip[1]})
                    continue
                uid = o['uid']
                hit = used_uid.get(uid)
                if hit and not (hit[0] == o['key'] and math.dist(hit[1], o['world']) <= tol):
                    uid = UID_REMAP_BASE + o['uid']
                    counts['uid_remapped'] += 1
                ent = {'model': o['model'], 'adt_pos': [round(v, 5) for v in new_pos],
                       'rot': [round(v, 5) for v in o['rot']], 'scale': o['scale'], 'uid': uid}
                if kind == 'doodad':
                    a = assets.m2(o['key'])
                    ent['flags'] = o['flags'] & 0x3            # 3.3.5 knows biodome/shrubbery only
                    ent['radius'] = round(a['radius'] * o['scale'] / 1024.0 + 1.0, 1)
                    if a['collision']:
                        report['collision'].append({'tile': f'{tx}_{ty}', 'model': o['key'], 'uid': uid,
                                                    'world': [round(v, 1) for v in o['world']]})
                    if note != 'donor verbatim':
                        ent['note'] = note
                    doodads.append(ent)
                else:
                    ent.update({'extents': [round(v, 5) for v in o['extents']], 'flags': o['flags'],
                                'doodad_set': o['doodad_set'], 'name_set': o['name_set']})
                    report['collision'].append({'tile': f'{tx}_{ty}', 'model': o['key'], 'uid': uid,
                                                'world': [round(v, 1) for v in o['world']], 'wmo': True})
                    wmos.append(ent)
                counts[f'add_{kind}'] += 1
        report['tiles'][rel] = dict(counts)
        if not doodads and not wmos:
            continue
        entry = {'base_sha256': hashlib.sha256(our_bytes).hexdigest()}
        if wmos:
            entry['wmo'] = wmos
        if doodads:
            entry['doodad'] = doodads
        out, stats = apply_recipe(our_path, entry)
        entry['result_sha256'] = stats['result_sha256']
        entries[rel] = entry
    report['missing_assets'] = [{'model': k[0], 'why': k[1], 'placements': n}
                                for k, n in report['missing_assets'].most_common()]
    report['skipped'] = dict(report['skipped'])
    return {'entries': entries, 'report': report}


def write_recipe(path: Path, target_zpak: str, comment_key: str, comment: str, entries: Dict) -> None:
    """One placement per line, so the diff of a regenerated recipe stays readable."""
    lines = ['{', f'  "_comment": {{{json.dumps(comment_key)}: {json.dumps(comment)}}},',
             f'  "target_zpak": {json.dumps(target_zpak)},', '  "placements": {']
    rels = sorted(entries)
    for i, rel in enumerate(rels):
        e = entries[rel]
        lines.append(f'    {json.dumps(rel)}: {{')
        lines.append(f'      "base_sha256": {json.dumps(e["base_sha256"])},')
        for k in ('wmo', 'doodad'):
            if k in e:
                lines.append(f'      "{k}": [')
                lines += [f'        {json.dumps(x)}' + (',' if j < len(e[k]) - 1 else '') for j, x in enumerate(e[k])]
                lines.append('      ],')
        lines.append(f'      "result_sha256": {json.dumps(e["result_sha256"])}')
        lines.append('    }' + (',' if i < len(rels) - 1 else ''))
    lines += ['  }', '}']
    path.write_text('\n'.join(lines) + '\n')


# --------------------------------------------------------------------------
# shipping missing models from a v264 retroport library (ACI-566)

def _lib_find(root: Path, rel: str) -> Optional[Path]:
    cur = root
    for part in rel.replace('\\', '/').upper().split('/'):
        if not cur.is_dir():
            return None
        nxt = next((c for c in cur.iterdir() if c.name.upper() == part), None)
        if nxt is None:
            return None
        cur = nxt
    return cur


def _m2_textures(data: bytes) -> List[str]:
    n, o = struct.unpack_from('<II', data, 0x50)
    out = []
    for i in range(n):
        typ, _, ln, off = struct.unpack_from('<IIII', data, o + i * 16)
        if typ == 0 and ln > 1:
            out.append(data[off:off + ln - 1].decode('latin1'))
    return out


def library_closure(key: str, lib_root: Path, files) -> Dict:
    """Files a missing model needs from the library: {'ok', 'why', 'files': [(rel, path)]}.

    Accepts an M2 (v264 + 00.skin) or a WMO root (v17, every group present, no MOBS chunk:
    3.3.5 parses group sub-chunks positionally, see reference_cata_wmo_mobs_positional_parse).
    Every texture / WMO doodad must be shipped already or come from the library too."""
    need: List[Tuple[str, Path]] = []
    rel = key.replace('\\', '/')

    def tex(t):
        if files.find(t.replace('\\', '/')) is not None:
            return None
        p = _lib_find(lib_root, t)
        if p is None:
            return f'texture {t} nowhere'
        need.append((t.replace('\\', '/'), p))
        return None

    p = _lib_find(lib_root, rel)
    if p is None:
        return {'ok': False, 'why': 'not in library', 'files': []}
    data = p.read_bytes()
    if rel.upper().endswith('.M2'):
        if data[:4] != b'MD20' or struct.unpack_from('<I', data, 4)[0] != 264:
            return {'ok': False, 'why': 'library copy is not MD20 v264', 'files': []}
        sk = _lib_find(lib_root, rel[:-3] + '00.skin')
        if sk is None:
            return {'ok': False, 'why': 'library has no 00.skin', 'files': []}
        need += [(rel, p), (rel[:-3] + '00.skin', sk)]
        for t in _m2_textures(data):
            err = tex(t)
            if err:
                return {'ok': False, 'why': err, 'files': []}
    else:
        root = AdtFile(data)
        if struct.unpack_from('<I', root.first('MVER'))[0] != 17:
            return {'ok': False, 'why': 'WMO root not v17', 'files': []}
        need.append((rel, p))
        n_groups = struct.unpack_from('<I', root.first('MOHD'), 4)[0]
        for g in range(n_groups):
            gr = rel[:-4] + f'_{g:03d}.wmo'
            gp = _lib_find(lib_root, gr)
            if gp is None:
                return {'ok': False, 'why': f'group {g} not in library', 'files': []}
            if b'SBOM' in gp.read_bytes():
                return {'ok': False, 'why': f'group {g} carries MOBS (strip first)', 'files': []}
            need.append((gr, gp))
        for t in {s.decode('latin1') for s in bytes(root.first('MOTX') or b'').split(b'\0') if s}:
            err = tex(t)
            if err:
                return {'ok': False, 'why': err, 'files': []}
        for d in {s.decode('latin1') for s in bytes(root.first('MODN') or b'').split(b'\0') if s}:
            if files.find(norm_model(d).replace('\\', '/')) is None:
                return {'ok': False, 'why': f'WMO doodad {d} not shipped', 'files': []}
    return {'ok': True, 'why': '', 'files': need}


def _case_path(root: Path, rel: str) -> Path:
    """root/rel, reusing the case of directories that already exist (one World/, not World/ + WORLD/)."""
    cur = root
    parts = rel.replace('\\', '/').split('/')
    for part in parts[:-1]:
        hit = next((c for c in cur.iterdir() if c.is_dir() and c.name.upper() == part.upper()), None) \
            if cur.is_dir() else None
        cur = hit if hit is not None else cur / part
    return cur / parts[-1]


def ship_library(keys: Iterable[str], lib_root: Path, files, zpak_dir: Path, issue: str,
                 craft_root: Path, dry_run: bool = False) -> Dict:
    """Copy each model's library closure into zpak source- and parsed-assets (parsed = upper case)
    and record it in the zpak's asset_recipes.json as a plain library copy."""
    rec_path = zpak_dir / 'asset_recipes.json'
    recipes = json.loads(rec_path.read_text()) if rec_path.exists() else {'_comment': []}
    shipped, refused = [], {}
    for key in sorted(set(keys)):
        c = library_closure(key, lib_root, files)
        if not c['ok']:
            refused[key] = c['why']
            continue
        for rel, src in c['files']:
            if dry_run:
                shipped.append(rel)
                continue
            data = src.read_bytes()
            for dst in (_case_path(zpak_dir / 'mpq' / 'source-assets', rel),
                        zpak_dir / 'mpq' / 'parsed-assets' / rel.upper()):
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(data)
            recipes[rel] = {'note': f'{issue} - placed by adt-donor-diff, shipped in no patch.',
                            'base': {'kind': 'library', 'source': str(src.relative_to(craft_root.parent)),
                                     'sha256': hashlib.sha256(data).hexdigest()},
                            'edits': []}
            shipped.append(rel)
    if shipped and not dry_run:
        rec_path.write_text(json.dumps(recipes, indent=1) + '\n')
    return {'shipped': shipped, 'refused': refused}
