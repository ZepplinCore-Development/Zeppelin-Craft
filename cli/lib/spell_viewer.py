"""ACT-216A spell viewer: the data file behind the picker's Spells tab (data/v2/spells.json).

Every SpellVisual row of the DBC database with the models its kits name, resolved once per source:

  live     the DBC database (what the client gets), files from the enabled zpaks
  stock    the clean 3.3.5a tables and files
  <pack>   an Asset Library pack: its own SpellVisual* tables where it ships them (stock's for the
           tables it does not), its own files
  retail   no rows (retail's visuals work differently): only which of the same paths retail still has

Rules taken from the client source (wowdecomp):
  * SpellVisual.missile_model < 0 is not a row id: -1 / -2 / -3 = the caster's main-hand / off-hand / ranged
    weapon, -4 / -5 = the ammo; 0 = the ammo when the spell has any (Unit_C.cpp, missile creation).
  * has_missile 0 does not stop a missile: a spell that uses ammo still fires one (Spell_C.cpp:8940).
  * a kit with char_proc 9 on a persistent area rains SpellVisualKitAreaModel models; char_param_0 is the
    INDEX of the row in that table, not its id (DynamicObject_C::ObjectVisKitProc).
  * ids are signed: the database stores -1 as 4294967295.

File layout (sources are stored as differences: live in full, stock against live, a pack against stock;
null = that source has no such row):
  files    [model path]                          referenced by index everywhere below
  have     {source: {file: [size, 1 = the same bytes as stock]}}, retail: {file: FileDataID}
  owner    {file: who ships it in game}          absent = stock's file
  stages   [[key, label]]                        the order of a visual row's kit ids
  visuals  {source: {id: [kit id per stage..., has_missile, missile, attach, dest attach]}}
           missile = null or [file | -1, effect id, scale]
  kits     {source: {id: [start anim, anim, sound, [[slot, file | -1, effect id, scale, turn]]]}}
           turn = [offset x y z, yaw, pitch, roll] of a SpellVisualKitModelAttach row, absent when all 0
  spells   [[id, name, subtext, visual 1, visual 2, speed, 1 = not a stock spell, cast time in ms]]
  fallback {animation id: the one a model without it plays}
  flight   {live | stock: {id: [motion, cast offset x y z, impact offset x y z, 1 = raw attachment ids,
           1 = follows the ground, 1 = its hit does not play the wound animation]}}  only visuals with a
           missile and a value set
  motions  {SpellMissileMotion id: [name, missile count]}

spell_files.json next to it = {path: name in files/cas/}: the stock files a spell scene is built from
(assets/modelviewer/spellscene.js): every missile model of the live and stock rows and every model of their
SCENE_STAGES kits, its first skin, the textures and models it names, and the stand-in (SCENE_ACTOR) with its skins.
"""
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from lib import model_sources as ms

STAGES = [('precast_kit', 'Precast'), ('cast_kit', 'Cast'), ('impact_kit', 'Impact'),
          ('caster_impact_kit', 'Impact on caster'), ('target_impact_kid', 'Impact on target'),
          ('channel_kit', 'Channel'), ('state_kit', 'State (aura)'), ('state_done_kit', 'State end'),
          ('missile_targeting_kit', 'Targeting'), ('instant_area_kit', 'Area, on cast'),
          ('impact_area_kit', 'Area, on impact'), ('persistent_area_kit', 'Area, lasting')]
SLOTS = [('head_effect', 'head'), ('chest_effect', 'chest'), ('base_effect', 'base'),
         ('left_hand_effect', 'left hand'), ('right_hand_effect', 'right hand'), ('breath_effect', 'breath'),
         ('left_weapon_effect', 'left weapon'), ('right_weapon_effect', 'right weapon'),
         ('special_effect_1', 'special 1'), ('special_effect_2', 'special 2'), ('special_effect_3', 'special 3'),
         ('world_effect', 'world')]
AREA_PROC = 9
# the kits a scene plays
SCENE_STAGES = ('precast_kit', 'cast_kit', 'impact_kit', 'target_impact_kid', 'instant_area_kit', 'impact_area_kit')
# table -> (DBC file, string columns, float columns)
TABLES = {
    'spellvisual': ('SpellVisual.dbc', (), ()),
    'spellvisualkit': ('SpellVisualKit.dbc', (), tuple(f'char_param_{a}_{b}' for a in range(4) for b in range(1, 5))),
    'spellvisualkitmodelattach': ('SpellVisualKitModelAttach.dbc', (), ()),
    'spellvisualeffectname': ('SpellVisualEffectName.dbc', ('name', 'file_name'),
                              ('area_effect_size', 'scale', 'min_allowed_scale', 'max_allowed_scale')),
    'spellvisualkitareamodel': ('SpellVisualKitAreaModel.dbc', ('name',), ()),
}
SCENE_ACTOR = 'creature/humanmalewarriorlight/humanmalewarriorlight.m2'
SCENE_EXTRA = [SCENE_ACTOR, 'creature/humanmalewarriorlight/humanmalewarriorlight_skin01.blp',
               'creature/humanmalewarriorlight/humanmalewarriorlight_skin02.blp',
               'item/objectcomponents/ammo/arrowflight_01.m2']      # the last: ammo and thrown weapons
_ESC = {'\\\\': '\\', '\\t': '\t', '\\n': '\n', '\\0': '\0'}


def _unescape(s: str) -> str:
    if '\\' not in s:
        return s
    out, i = [], 0
    while i < len(s):
        two = s[i:i + 2]
        out.append(_ESC.get(two, two if len(two) == 2 and two[0] == '\\' else s[i]))
        i += 2 if two[:1] == '\\' and len(two) == 2 else 1
    return ''.join(out)


def _query(craft_root: Path, sql: str) -> Tuple[List[str], List[List[str]]]:
    """(columns, rows) of a read-only query on the live DBC database, through `zep dbc info query`."""
    r = subprocess.run([sys.executable, '-m', 'cli.zep', 'dbc', 'info', 'query', sql],
                       cwd=str(craft_root), capture_output=True, text=True, errors='replace')
    lines = [l for l in r.stdout.split('\n') if '\t' in l]
    if r.returncode or not lines:
        raise RuntimeError(f'DBC query failed: {(r.stderr or r.stdout).strip()[:300]}')
    rows = [[_unescape(c) for c in l.split('\t')] for l in lines]
    return rows[0], rows[1:]


def _signed(v: int) -> int:
    return v - 0x100000000 if v > 0x7fffffff else v


def _live_table(craft_root: Path, table: str) -> Tuple[List[str], Dict[int, dict]]:
    _, strings, _ = TABLES[table]
    cols, rows = _query(craft_root, f'SELECT * FROM {table} ORDER BY id')
    out = {}
    for r in rows:
        if len(r) != len(cols):
            raise RuntimeError(f'{table}: a row has {len(r)} of {len(cols)} columns')
        d = {}
        for c, v in zip(cols, r):
            d[c] = ('' if v == 'NULL' else v) if c in strings else 0 if v == 'NULL' else \
                float(v) if '.' in v or 'E' in v else _signed(int(v))
        out[d['id']] = d
    return cols, out


def _wdbc_table(f: Path, table: str, cols: List[str]) -> Dict[int, dict]:
    """A binary DBC's rows under the database's column names (same order as the file's fields)."""
    _, strings, floats = TABLES[table]
    n_fields = struct.unpack_from('<I', f.read_bytes(), 8)[0]
    if n_fields != len(cols):
        raise RuntimeError(f'{f}: {n_fields} fields, the database has {len(cols)}')
    ix = {c: i for i, c in enumerate(cols)}
    is_f = {ix[c] for c in floats} | {i for c, i in ix.items() if 'offset_' in c or c in ('yaw', 'pitch', 'roll')}
    rows = ms._read_wdbc(f, [ix[c] for c in strings], cols, is_f)
    for r in rows.values():
        for k, v in r.items():
            if isinstance(v, int):
                r[k] = _signed(v)
    return {r['id']: r for r in rows.values()}


def pack_tables(files_roots: List[Path]) -> Dict[str, Path]:
    """table -> the SpellVisual* DBC a pack ships (its folders in load order, the last one wins)."""
    want = {v[0].lower(): t for t, v in TABLES.items()}
    out = {}
    for root in files_roots:
        for d in (root / 'DBFilesClient', root / 'DBFILESCLIENT'):
            if d.is_dir():
                for f in d.iterdir():
                    if f.name.lower() in want:
                        out[want[f.name.lower()]] = f
    return out


class _Files:
    def __init__(self):
        self.list: List[str] = []
        self.ix: Dict[str, int] = {}

    def __call__(self, raw: str) -> int:
        p = ms.norm(raw or '')
        if not p:
            return -1
        if p not in self.ix:
            self.ix[p] = len(self.list)
            self.list.append(p)
        return self.ix[p]


def _resolve(tb: Dict[str, Dict[int, dict]], files: _Files) -> Tuple[Dict[int, list], Dict[int, list]]:
    """(visuals, kits) of one source's tables, in the file's compact form."""
    names, areas = tb['spellvisualeffectname'], sorted(tb['spellvisualkitareamodel'].items())

    def effect(eid: int) -> list:
        e = names.get(eid)
        return [files(e['file_name']) if e else -1, eid,
                round(min(float(e['scale']), float(e['max_allowed_scale']) or 100), 3) if e else 1]

    extra: Dict[int, list] = {}
    for _, a in sorted(tb['spellvisualkitmodelattach'].items()):
        turn = [round(float(a[c]), 3) for c in ('offset_x', 'offset_y', 'offset_z', 'yaw', 'pitch', 'roll')]
        extra.setdefault(a['parent_spell_vis_kit_id'], []).append(
            [f"attachment {a['attachment_id']}", *effect(a['spell_vis_effect_name_id']), *([turn] if any(turn) else [])])
    kits = {}
    for kid, k in tb['spellvisualkit'].items():
        parts = [[label, *effect(k[c])] for c, label in SLOTS if k[c] > 0]
        for i in range(1, 5):
            if k[f'char_proc_{i}'] == AREA_PROC and areas:
                n = int(k[f'char_param_0_{i}']) & 0xff
                aid, a = areas[n] if n < len(areas) else areas[0]
                parts.append(['area rain', files(a['name']), aid, 1])
        kits[kid] = [k['start_anim_id'], k['anim_id'], k['sound_id'], parts + extra.get(kid, [])]
    visuals = {}
    for vid, v in tb['spellvisual'].items():
        m = v['missile_model']
        mis = None if not (v['has_missile'] or m) else effect(m) if m > 0 or m < -5 else [-1, m, 1]
        visuals[vid] = [*(v[c] for c, _ in STAGES), int(bool(v['has_missile'])), mis,
                        v['missile_attachment'], v['missile_dest_attachment']]
    return visuals, kits


def _diff(rows: Dict[int, list], base: Dict[int, list]) -> Dict[int, Optional[list]]:
    d = {i: r for i, r in rows.items() if base.get(i) != r}
    d.update({i: None for i in base if i not in rows})
    return d


def _same_bytes(a: Optional[Path], b: Optional[Path]) -> bool:
    if a is None or b is None:
        return a is b
    return a.stat().st_size == b.stat().st_size and a.read_bytes() == b.read_bytes()


def _stock_spell_ids() -> set:
    data = (ms.STOCK_DBC_DIR / 'Spell.dbc').read_bytes()
    n, _, rs, _ = struct.unpack_from('<4I', data, 4)
    return {struct.unpack_from('<I', data, 20 + i * rs)[0] for i in range(n)}


def _flight(rows: Dict[int, dict]) -> Dict[int, list]:
    """What the missile's path needs beyond the visual row's compact form (see the docstring)."""
    out = {}
    for vid, v in rows.items():
        if v['has_missile'] or v['missile_model']:
            f = [v['missile_motion'], *(round(float(v[f'missile_{k}_offset_{a}']), 3) for k in ('cast', 'impact') for a in 'xyz'),
                 int(bool(v['flags'] & 0x200)), v['missile_follow_ground_flags'] & 1, int(bool(v['flags'] & 0x40))]
            if any(f):
                out[vid] = f
    return out


def _motions(craft_root: Path) -> Dict[int, list]:
    _, rows = _query(craft_root, 'SELECT id, name, missile_count FROM spellmissilemotion ORDER BY id')
    return {int(r[0]): [r[1], int(r[2])] for r in rows}


def _m2_names(b: bytes) -> List[str]:
    """Files a v264 model names: its textures, and the models its particle emitters use."""
    u = lambda o: struct.unpack_from('<I', b, o)[0]
    if len(b) < 0x130 or b[:4] != b'MD20':
        return []
    at = [u(0x54) + 16 * i + 8 for i in range(u(0x50))] + [u(0x12C) + 476 * i + k for i in range(u(0x128)) for k in (24, 32)]
    raw = [b[u(o + 4):u(o + 4) + u(o)].split(b'\0')[0].decode('latin-1') for o in at if u(o) > 1]
    return [ms.norm(n) for n in raw if n]


def publish_scene_files(paths: List[str], out_root: Path, out_dir: Path) -> Tuple[int, List[str]]:
    """Copy the stock files of `paths` into files/cas/ and write out_dir/spell_files.json. -> (files, missing)"""
    cas, out, missing = out_root / 'files' / 'cas', {}, []
    todo, seen = list(paths), set(paths)
    while todo:
        p = todo.pop()
        f = ms.stock_asset(p)
        if f is None:
            missing.append(p)
            continue
        b = f.read_bytes()
        name = hashlib.sha1(b).hexdigest()[:20] + f.suffix.lower()      # viewer_v2.Store's naming
        if not (cas / name).exists():
            (cas / name).write_bytes(b)
        out[p] = name
        if p.endswith('.m2'):
            for n in [p[:-3] + '00.skin', *_m2_names(b)]:
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
    tmp = out_dir / 'spell_files.json.tmp'
    tmp.write_text(json.dumps(out, separators=(',', ':')))
    tmp.replace(out_dir / 'spell_files.json')
    return len(out), missing


def _live_owner(craft_root: Path, sources: list, paths: List[str]) -> Dict[str, str]:
    """path -> who ships the file in game: the enabled zpaks in client load order (zep-hd-curated names the
    pack it took the file from). Asset Library packs reach the game only through zep-hd-curated."""
    cur = craft_root / 'zpaks' / 'zep-hd-curated'
    man = json.loads((cur / 'zpak.json').read_text())
    origin = json.loads((cur / 'curate_manifest.json').read_text())['files'] if (cur / 'curate_manifest.json').exists() else {}
    ranked = [(ms._patch_order(s), s.name, s.assets) for s in sources if s.kind == 'zpak' and s.enabled]
    if man.get('enabled', True):
        shipped = {p: 1 for p in paths if (cur / 'mpq' / 'parsed-assets' / p.upper()).exists()}
        ranked.append((((man.get('client_patch') or '').upper(), int(man.get('priority') or 0)), 'zep-hd-curated', shipped))
    out = {}
    for _, name, assets in sorted(ranked, key=lambda x: x[0]):
        for p in paths:
            if p in assets:
                src = (origin.get(p.upper()) or [''])[0] if name == 'zep-hd-curated' else ''
                out[p] = f'{name} ({src})' if src else name
    return out


def build(craft_root: Path, sources: list, out_dir: Path, log: Callable = print) -> dict:
    """Write out_dir/spells.json from the live DBC database and the scan's Source list."""
    files = _Files()
    live, cols, stock = {}, {}, {}
    for t, (fname, _, _) in TABLES.items():
        cols[t], live[t] = _live_table(craft_root, t)
        stock[t] = _wdbc_table(ms.STOCK_DBC_DIR / fname, t, cols[t])
    lv, lk = _resolve(live, files)
    sv, sk = _resolve(stock, files)
    visuals = {'live': lv, 'stock': _diff(sv, lv)}
    kits = {'live': lk, 'stock': _diff(sk, lk)}
    packs, tables = [s for s in sources if s.kind == 'library'], {}
    dirs = ms.library_dirs()
    for s in packs:
        d = dirs[s.name]
        own = pack_tables([d / x for x in json.loads((d / 'source.json').read_text()).get('files', [])])
        if not own:
            continue
        pv, pk = _resolve({t: _wdbc_table(own[t], t, cols[t]) if t in own else stock[t] for t in TABLES}, files)
        visuals[s.name], kits[s.name] = _diff(pv, sv), _diff(pk, sk)
        tables[s.name] = sorted(own)
        log(f'    {s.name}: own tables ({len(own)}), {len(visuals[s.name]):,} visuals and {len(kits[s.name]):,} kits differ from stock')

    have: Dict[str, Dict[int, list]] = {'stock': {}}
    st = {p: ms.stock_asset(p) for p in files.list}
    skin = lambda p: p[:-3] + '00.skin'
    for i, p in enumerate(files.list):
        if st[p]:
            have['stock'][i] = [st[p].stat().st_size, 1]
    for s in packs:
        h = {i: [s.assets[p].stat().st_size,
                 int(_same_bytes(s.assets[p], st[p]) and _same_bytes(s.assets.get(skin(p)) or ms.stock_asset(skin(p)),
                                                                     ms.stock_asset(skin(p))))]
             for i, p in enumerate(files.list) if p in s.assets}
        if h:
            have[s.name] = h
    retail = ms.load_retail_listfile()
    own = _live_owner(craft_root, sources, files.list)

    known = _stock_spell_ids()
    _, rows = _query(craft_root, 'SELECT id, spell_name_enus, spell_subtext_enus, spell_visual_1, spell_visual_2, '
                                 'speed, time FROM spell LEFT JOIN (SELECT id AS ct, time FROM spellcasttimes) c ON ct = cast_time_index ORDER BY id')
    spells = [[int(r[0]), r[1] if r[1] != 'NULL' else '', r[2] if r[2] != 'NULL' else '', int(r[3] or 0), int(r[4] or 0),
               round(float(r[5]), 2), int(int(r[0]) not in known), int(r[6]) if r[6] != 'NULL' else 0] for r in rows]
    _, rows = _query(craft_root, 'SELECT id, fallback_anim_id FROM animationdata')
    fallback = {int(a): int(b) for a, b in rows if b not in ('NULL', '0') and a != b}
    n_at = len(STAGES) + 1
    mis = {r[n_at][0] for t in (lv, sv) for r in t.values() if r[n_at] and r[n_at][0] >= 0}
    at = [i for i, (c, _) in enumerate(STAGES) if c in SCENE_STAGES]
    mis |= {p[1] for vt, kt in ((lv, lk), (sv, sk)) for r in vt.values() for i in at for p in (kt.get(r[i]) or [0, 0, 0, []])[3] if p[1] >= 0}
    n_files, gone = publish_scene_files(sorted({files.list[i] for i in mis if st[files.list[i]]} | set(SCENE_EXTRA)),
                                        out_dir.parent.parent, out_dir)
    log(f'  spell scenes: {n_files:,} stock files' + (f', {len(gone)} named but not in stock: {", ".join(sorted(gone)[:6])}' if gone else ''))
    data = {'flight': {'live': _flight(live['spellvisual']), 'stock': _flight(stock['spellvisual'])}, 'motions': _motions(craft_root),
            'files': files.list, 'have': have, 'owner': {files.ix[p]: o for p, o in own.items()},
            'retail': {i: retail[p] for i, p in enumerate(files.list) if p in retail},
            'packs': [s.name for s in packs if s.name in have or s.name in tables], 'tables': tables,
            'stages': [[c, label] for c, label in STAGES], 'visuals': visuals, 'kits': kits, 'spells': spells,
            'fallback': fallback}
    tmp = out_dir / 'spells.json.tmp'
    tmp.write_text(json.dumps(data, separators=(',', ':')))
    tmp.replace(out_dir / 'spells.json')
    missing = sum(1 for i, p in enumerate(files.list) if p not in own and not st[p])
    log(f'  spells: {len(lv):,} visuals, {len(lk):,} kits, {len(files.list):,} models ({missing:,} without a file in game), '
        f'{len(spells):,} spells')
    return {'visuals': len(lv), 'spells': len(spells)}
