"""ACF-247 offline scene renderer: a map scene - terrain, ADT doodads/WMOs, and the world DB's gameobject and creature
spawns - drawn by the ACF-216 viewer engine (WebWowViewerCpp) in headless Chromium, from our own files. No client,
no worldserver: a spawn shows as soon as its SQL is applied, before any restart.

A local HTTP server presents one virtual client folder to the viewer page (cli/assets/modelviewer/pane.html,
?scene=map):

  /mv/files/scene/<path>   any client file in client load order (lib.node_overlap.ClientFiles: enabled zpaks'
                           parsed-assets, highest patch letter first, then STOCK patch-3..common)
  /mv/<anything else>      the page and engine: cli/assets/modelviewer, else the deployed viewer

Engine facts the server works around (each cost a probe):
  * setScene(2, name) wants an ADT file name and locks to that one tile; setMap(mapId, wdtFileId, x, y, z) streams
    tiles around the camera. The page calls setMap with a fake WDT id (WDT_FDID + map); the server answers it with
    the map's .wdt, and the tile names the engine then asks for come with NO map name ("world/maps//_37_41.adt").
  * The engine loads five files per tile and drops the tile on any 404: lib.adt_split makes them from the 3.3.5
    root, and adds our spawns to _obj0 as doodads.
  * Creature skins are display data (texture types 11-13), which a doodad never gets: a creature is placed as
    zepscene/creature/<display>/model.m2, a copy of its model with those textures rewritten to the skin files.
  * Character-model NPCs (character/<race>/<sex>/*.m2 + CreatureDisplayInfoExtra) get the same treatment: the .m2
    has texture types 1 (NPC bake), 2 (cape), 6 (hair) and 8 (extra skin) rewritten to their files, and the
    00.skin has the submeshes of unchosen geosets cut to 0 indices (the engine's own geoset filter, m_meshIds,
    only exists for a page's main model). Textures and geosets come from the ACF-216 picker's rules
    (lib.model_viewer_deploy._char_mesh / CharSections). The engine cannot attach one
    model to another, so helmet, shoulders and held weapons are merged into the served .m2 and .skin, bound to
    the attachment's bone (dress, lib.m2_attach): no item animation, particles or glows.
  * Terrain layers drew as flat colour: the prebuilt engine's GL2 ADT shader samples each layer at
    animationMat[i] * chunkUV, and the engine never fills animationMat (adtObject.cpp:1008 is commented out), so
    the zero matrix pinned every pixel to texel (0,0). The server patches engine/project.data (the shader bundle)
    as it serves it: tcLayerN = chunk UV, padded to the same byte length (the packager's file offsets are fixed).
    Terrain texture animation is lost, but the engine never applied it anyway.
  * Sunlit ground glared white (looked like bloom; the engine's glow pass is not the cause): the ADT shader adds
    specular weighted by each layer texture's alpha, which in 3.3.5 tilesets is not a specular mask. engine_data
    zeroes the ADT specTerm (28% of pixels clipped -> 0.3%).
  * No lighting data: the web build has no database (apiContainer->databaseHandler = nullptr), so it has one
    default light and no fog. lib.scene_light computes the zone's Light.dbc blend for a time of day and the served
    shader bundle reads those values as constants instead of the scene uniform block.
"""
from __future__ import annotations

import json
import math
import os
import mimetypes
import re
import struct
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlencode, urlparse

from lib import adt_split
from lib.node_overlap import ClientFiles

CRAFT = Path(__file__).resolve().parents[2]
ASSETS = CRAFT / 'cli' / 'assets' / 'modelviewer'
DEPLOYED = CRAFT.parent / 'nginx' / 'wow' / 'modelviewer'
STOCK = CRAFT.parent / 'Zeppelin-Tools' / 'Asset Library' / 'STOCK' / 'files'
FILES = '/mv/files/scene/'
WDT_FDID = 2000000000          # + map id: the fake WDT file id the page passes to setMap
CREATURE_DIR = 'zepscene/creature/'
DRIVER = Path(__file__).with_name('scene_render.js')


def _q(sql, dbc=False):
    from lib.display_reach import _q as q
    return q(sql, dbc=dbc)


def _path(p: str) -> str:
    return p.replace('\\\\', '/').replace('\\', '/')


_MAP_DIRS: dict = {}


def map_dir(map_id: int) -> str:
    if map_id not in _MAP_DIRS:
        r = _q(f"SELECT ID, Directory FROM map WHERE ID = {map_id}", dbc=True)
        if not r:
            raise LookupError(f'map {map_id}: no Map.dbc row')
        _MAP_DIRS[map_id] = r[0][1]
    return _MAP_DIRS[map_id]


# --------------------------------------------------------------------------- spawns

def gameobject_spawns(map_id: int, x: float, y: float, radius: float) -> list[dict]:
    """World-DB gameobject spawns near (x, y) whose display is an M2 (WMO displays are skipped)."""
    rows = _q(f"SELECT g.guid, t.displayId, t.size, g.position_x, g.position_y, g.position_z, g.orientation "
              f"FROM gameobject g JOIN gameobject_template t ON t.entry = g.id WHERE g.map = {map_id} "
              f"AND POW(g.position_x - ({x}), 2) + POW(g.position_y - ({y}), 2) < {radius * radius}")
    disp = {}
    ids = sorted({int(r[1]) for r in rows})
    if ids:
        for r in _q(f"SELECT id, model_name FROM gameobjectdisplayinfo WHERE id IN ({','.join(map(str, ids))})", dbc=True):
            disp[int(r[0])] = _path(r[1])
    out = []
    for g, d, size, px, py, pz, o in rows:
        m = disp.get(int(d), '')
        if m.lower().endswith(('.mdx', '.m2')):
            out.append(dict(kind='go', guid=int(g), display=int(d), model=m, x=float(px), y=float(py), z=float(pz),
                            o=float(o), scale=float(size)))
    return out


def creature_displays(ids) -> dict:
    """{display id: {model, skins, scale, character, tex, mesh, scalp}} from the DBC database. A character-model
    display with a CreatureDisplayInfoExtra row gets tex {M2 texture type: file} and mesh (visible geoset per
    group); one without (character model, no extra) has character=True and no tex."""
    ids = sorted(set(ids))
    if not ids:
        return {}
    rows = _q("SELECT d.id, d.extended_display_info_id, d.creature_model_scale, m.model_path, d.texture_variation_1, "
              "d.texture_variation_2, d.texture_variation_3, m.flags FROM creaturedisplayinfo d JOIN creaturemodeldata m "
              f"ON m.id = d.model_id WHERE d.id IN ({','.join(map(str, ids))})", dbc=True)
    out = {}
    for r in rows:
        r += [''] * (8 - len(r))
        model = _path(r[3])
        out[int(r[0])] = dict(model=model, skins=[s for s in r[4:7]], flags=int(r[7] or 0), scale=float(r[2] or 1), extra=int(r[1] or 0),
                              character=int(r[1] or 0) > 0 or model.lower().startswith('character/'))
    extras = {d['extra'] for d in out.values() if d['character'] and d['extra']}
    looks = character_looks(extras)
    for d in out.values():
        if d['character'] and d['extra'] in looks:
            d.update(looks[d['extra']])
    return out


_EXTRA_COLS = ('id', 'race', 'gender', 'skin_color', 'face_type', 'hair_style', 'hair_color', 'facial_hair', 'helm_id',
               'shoulders_id', 'shirt_id', 'chest_id', 'belt_id', 'legs_id', 'boots_id', 'wrists_id', 'gloves_id',
               'tabard_id', 'cape_id', 'texture')


def character_looks(extra_ids) -> dict:
    """{extra id: {tex, mesh, scalp, look}} for CreatureDisplayInfoExtra rows (live DBC database).
    tex = M2 texture type -> client path: 1 bake, 2 cape, 6 hair (CharSections hair row texture_1),
    8 extra skin (CharSections skin row texture_2). mesh = visible geoset (0-99) per group 0-19, by the picker's
    rules (hair style, facial hair, gear geoset groups, helmet hiding)."""
    extra_ids = sorted(set(extra_ids))
    if not extra_ids:
        return {}
    from lib import model_viewer_deploy as mvd
    xs = {}
    for r in _q(f"SELECT {', '.join(_EXTRA_COLS)} FROM creaturedisplayinfoextra WHERE id IN "
                f"({','.join(map(str, extra_ids))})", dbc=True):
        r += [''] * (len(_EXTRA_COLS) - len(r))
        x = dict(zip(_EXTRA_COLS, r))
        for k in _EXTRA_COLS[:-1]:
            x[k] = int(x[k] or 0)
        xs[x['id']] = x
    pairs = {(x['race'], x['gender']) for x in xs.values()}
    secs = []
    if pairs:
        cond = ' OR '.join(f'(race = {a} AND gender = {b})' for a, b in pairs)
        secs = _q(f"SELECT race, gender, base_section, type, color_index, texture_1, texture_2 FROM charsections "
                  f"WHERE base_section IN (0, 3) AND ({cond})", dbc=True)
    out = {}
    for eid, x in xs.items():
        tex = {}
        if x['texture']:
            tex[1] = 'textures/bakednpctextures/' + x['texture'].lower()
        cape = mvd._load_char_lookups()[3].get(x['cape_id']) if x['cape_id'] else None
        if cape:
            tex[2] = 'item/objectcomponents/cape/' + cape.lower() + '.blp'
        for r in secs:
            r += [''] * (7 - len(r))
            race, sex, base, typ, col = (int(v or 0) for v in r[:5])
            if (race, sex) != (x['race'], x['gender']):
                continue
            if base == 3 and typ == x['hair_style'] and col == x['hair_color'] and r[5]:
                tex.setdefault(6, _path(r[5]))
            if base == 0 and typ == 0 and col == x['skin_color'] and r[6]:
                tex.setdefault(8, _path(r[6]))
        pane = {}
        mesh = mvd._char_mesh(x, 'effective', pane)
        out[eid] = dict(tex=tex, mesh=mesh, scalp=bool(pane.get('scalp')), look=x)
    return out


def creature_spawns(map_id: int, x: float, y: float, radius: float) -> tuple[list[dict], list[dict]]:
    """(placed, skipped) creature spawns near (x, y). Model = the template's first display (Idx 0). Each has its
    virtual items (creature_equip_template by the spawn's equipment_id; -1 = random in game, set 1 here) and sheath
    state (addon bytes2 byte 0, the spawn's addon before the template's; no addon = 1, weapon in hand), as the core
    sets them (Creature::InitEntry, UpdateEntry, LoadCreaturesAddon)."""
    rows = _q(f"SELECT c.guid, c.id, c.position_x, c.position_y, c.position_z, c.orientation, m.CreatureDisplayID, "
              f"m.DisplayScale, c.equipment_id, COALESCE(a.bytes2, t.bytes2, 1) & 255, COALESCE(e.ItemID1, 0), "
              f"COALESCE(e.ItemID2, 0), COALESCE(e.ItemID3, 0) FROM creature c "
              f"JOIN creature_template_model m ON m.CreatureID = c.id AND m.Idx = 0 "
              f"LEFT JOIN creature_addon a ON a.guid = c.guid LEFT JOIN creature_template_addon t ON t.entry = c.id "
              f"LEFT JOIN creature_equip_template e ON e.CreatureID = c.id AND c.equipment_id <> 0 "
              f"AND e.ID = IF(c.equipment_id < 0, 1, c.equipment_id) "
              f"WHERE c.map = {map_id} AND POW(c.position_x - ({x}), 2) + POW(c.position_y - ({y}), 2) < {radius * radius}")
    disp = creature_displays(int(r[6]) for r in rows)
    placed, skipped = [], []
    for g, entry, px, py, pz, o, d, dscale, _, sheath, i1, i2, i3 in rows:
        info = disp.get(int(d))
        s = dict(kind='creature', guid=int(g), entry=int(entry), display=int(d), x=float(px), y=float(py),
                 z=float(pz), o=float(o))
        if info is None or (info['character'] and 'tex' not in info):
            skipped.append(dict(s, why='no display row' if info is None else 'character model without a '
                                'CreatureDisplayInfoExtra row'))
            continue
        hold = (int(sheath), int(i1), int(i2), int(i3))
        key = f'{int(d)}' + ('_' + '_'.join(map(str, hold)) if any(hold[1:]) else '')
        placed.append(dict(s, key=key, hold=hold, model=f'{CREATURE_DIR}{key}/model.m2', scale=info['scale'] * float(dscale or 1)))
    return placed, skipped


def dress(placed: list[dict], files: ClientFiles) -> tuple[dict, list[dict]]:
    """({variant key: display info}, [{key, slot, model, status}]) for the placed creatures: one variant per display +
    held items. Each info gets items = [{a, m2, skin, tex, slot, col?}], the models lib.m2_attach merges in: helmet and
    shoulders (and wxl-equip-extension parts) from CreatureDisplayInfoExtra, weapons from the spawn's equipment."""
    from lib import m2_attach, m2_tbc
    from lib import model_viewer_deploy as mvd
    want = {c['key']: c for c in placed}
    disp = creature_displays(c['display'] for c in want.values())
    ids = sorted({i for c in want.values() for i in c['hold'][1:] if i})
    recs = {}
    if ids:
        for r in _q(f"SELECT id, class, subclass, display_id, inventory_type, sheath FROM item WHERE id IN "
                    f"({','.join(map(str, ids))})", dbc=True):
            i, cls, sub, did, inv, sh = (int(v or 0) for v in r)
            recs[i] = {'display': did, 'class': cls, 'subclass': sub, 'inv': inv, 'sheath': sh}
    idi = mvd._load_item_lookups()[0]
    out, report = {}, []
    for key, c in want.items():
        info = out[key] = dict(disp[c['display']], items=[])
        specs = mvd._items_for(info.get('look'), None)
        sheath, *held = c['hold']
        for i in held:
            if i and i not in recs:
                report.append(dict(key=key, slot='Held', model=f'item {i}', status='not drawn: no Item.dbc row'))
        if not info['flags'] & 0x10:            # CreatureModelData 0x10: the client gives the model no hand items
            for h in m2_attach.hand_items([recs.get(i) for i in held], sheath):
                d = idi.get(h['display'])
                if d and d[1]:
                    specs.append({'slot': h['slot'], 'a': h['a'], 'm': f"item/objectcomponents/{h['folder']}/{mvd._stem(d[1])}.m2",
                                  't': f"item/objectcomponents/{h['folder']}/{d[3].lower()}.blp" if d[3] else ''})
        cols = {}
        for sp in specs:
            line = dict(key=key, slot=sp['slot'], model=sp['m'], status='drawn')
            report.append(line)
            if sp.get('col'):      # one collection model can serve several slots: merge it once, all their geosets
                first = cols.get((sp['m'], sp['t']))
                if first:
                    first['col'] = sorted(set(first['col']) | set(sp['col']))
                    continue
            mf = files.find(sp['m'])
            if not mf:
                line['status'] = 'not drawn: model missing'
                continue
            m2 = mf.read_bytes()
            if 256 <= int.from_bytes(m2[4:8], 'little') < 264:
                m2, skins, _ = m2_tbc.convert(m2)
                sk = skins[0] if skins else None
            else:
                sf = files.find(sp['m'][:-3] + '00.skin')
                sk = sf.read_bytes() if sf else None
            if not sk or m2[:4] != b'MD20':
                line['status'] = 'not drawn: no .skin' if not sk else 'not drawn: not an MD20 model'
                continue
            if sp['t'] and not files.find(sp['t']):
                line['status'] = f"not drawn: texture missing ({sp['t']})"
                continue
            it = dict(slot=sp['slot'], a=sp['a'], m2=m2, skin=sk, tex=sp['t'], line=line)
            if sp.get('col'):
                it['col'] = list(sp['col'])
                cols[sp['m'], sp['t']] = it
            info['items'].append(it)
        if info['items']:
            base = _stem_path(info['model'])
            bf = files.find(base + '.m2')
            body = creature_m2(bf.read_bytes(), base.rsplit('/', 1)[0], info['skins'], info.get('tex')) if bf else b''
            info['m2'], info['plan'], notes = m2_attach.merge_m2(body, info['items'])
            for i, why in notes.items():
                info['items'][i]['line']['status'] = 'not drawn: ' + why
        del info['items']
    return out, report


def _stem_path(model: str) -> str:
    return model[:-4] if model.lower().endswith(('.mdx', '.mdl')) else model[:-3]


def creature_m2(data: bytes, model_dir: str, skins: list[str], tex: dict | None = None) -> bytes:
    """The model with its display textures rewritten to hardcoded files: creature skins (types 11, 12, 13 ->
    <model_dir>/<skin>.blp), and for a character model tex {type: client path} (1 bake, 2 cape, 6 hair, 8 extra)."""
    if len(data) < 0x58 or data[:4] != b'MD20':
        return data
    n, ofs = struct.unpack_from('<II', data, 0x50)
    out = bytearray(data)
    for i in range(n):
        at = ofs + 16 * i
        ttype = struct.unpack_from('<I', out, at)[0]
        if ttype in (11, 12, 13) and skins[ttype - 11]:
            file = f'{model_dir}/{skins[ttype - 11]}.blp'
        elif tex and ttype in tex:
            file = tex[ttype]
        else:
            continue
        name = file.encode('latin1') + b'\0'
        while len(out) % 16:
            out.append(0)
        pos = len(out)
        out += name
        struct.pack_into('<IIII', out, at, 0, struct.unpack_from('<I', out, at + 4)[0], len(name), pos)
    return bytes(out)


def character_skin(data: bytes, mesh: list[int], scalp: bool = False) -> bytes:
    """The .skin with every submesh of an unchosen geoset cut to 0 indices. Submesh id g*100+v is drawn when v is
    mesh[g] (the engine's own rule, m2Object.cpp prepearMaterial); id 0 always; id 1 too under a show_scalp hair
    style. 3.3.5 skin: 'SKIN', M2Arrays vertices/indices/bones/submeshes at 4/12/20/28; submesh 48 bytes, id at 0,
    indexCount at 10."""
    if data[:4] != b'SKIN':
        return data
    n, ofs = struct.unpack_from('<II', data, 28)
    out = bytearray(data)
    for i in range(n):
        at = ofs + 48 * i
        sid = struct.unpack_from('<H', out, at)[0]
        g, v = divmod(sid, 100)
        show = sid == 0 or (scalp and sid == 1) or g >= len(mesh) or mesh[g] == v
        if not show:
            struct.pack_into('<H', out, at + 10, 0)
    return bytes(out)


_ANIM_UV = re.compile(rb'\((_\d+[._]animationMat\[\d\]) \* vec4\(vTexCoord, 0\.0, 1\.0\)\)\.xy')


_ADT_SPEC = re.compile(rb'vec3 specTerm = \(vec3\(specBlend\) \* lSpecular\) \* _\d+[._]scene[._]extLight[._]adtSpecMult\.x;')


def engine_data(data: bytes) -> bytes:
    """project.data with the ADT layer UVs freed from the never-filled animationMat, and no terrain specular
    (the shader reads each layer texture's alpha as a specular mask; 3.3.5 tileset alpha is not one, so sunlit
    ground blew out to white glare). Same length."""
    data = _ANIM_UV.sub(lambda m: b'vTexCoord'.ljust(len(m[0])), data)
    return _ADT_SPEC.sub(lambda m: b'vec3 specTerm = vec3(0.0);'.ljust(len(m[0])), data)


def _tile_of(d: dict) -> tuple[int, int]:
    ax, _, az = adt_split.adt_pos(d['x'], d['y'], d['z'])
    return int(ax // adt_split.TILE), int(az // adt_split.TILE)


# --------------------------------------------------------------------------- server

class _Handler(SimpleHTTPRequestHandler):
    files: ClientFiles = None
    log: list = None
    map_id: int = 0
    spawns: list = []
    displays: dict = {}
    splits: dict = None
    last: list = None

    light: dict | None = None
    water_at: tuple | None = None
    water: dict = None
    bundle: list = None
    busy: list = None
    lock = None

    def _bundle(self, engine_dir: Path):
        """(project.data, project.js) with the terrain UV fix and, with a zone light, its shader constants
        (lib.scene_light.patch_bundle). Built once per server."""
        if not self.bundle:
            from lib import scene_light
            self.bundle.append(scene_light.patch_bundle((engine_dir / 'project.data').read_bytes(),
                                                        (engine_dir / 'project.js').read_text('latin1'),
                                                        self.light, also=engine_data))
        return self.bundle[0]

    def _water(self, rest: str):
        """water.js data (lib.scene_water): .json = meshes + colours + fog, /<n>.bin = a mesh, /tex/<path>.png."""
        from lib import scene_water
        if self.water_at is None:
            return None
        with self.lock:
            if 'meta' not in self.water:
                meta, bins = scene_water.payload(self.files, self.map_id, self.water_at, self.light)
                self.water.update(meta=json.dumps(meta).encode(), bins=bins)
        if rest == '.json':
            return self.water['meta']
        if rest.startswith('/tex/') and rest.endswith('.png'):
            return scene_water.texture_png(self.files, rest[5:-4])
        return self.water['bins'].get(rest.lstrip('/'))

    def log_message(self, *a):
        pass

    def _send(self, data: bytes, ctype: str = 'application/octet-stream'):
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(data)

    def _creature(self, rel: str):
        """zepscene/creature/<display[_held items]>/model<suffix> -> bytes: the model's own file (<model>00.skin, .anim...),
        the .m2 with skins hardcoded and its helmet, shoulders and weapons merged in (dress). A folder per display: the engine asks for <name>00.skin, which would run
        into a bare display id."""
        m = re.match(r'(\w+)/model(.*)$', rel[len(CREATURE_DIR):])
        info = m and self.displays.get(m[1])
        if not info:
            return None
        base = _stem_path(info['model'])
        suffix = m[2]
        f = self.files.find(base + suffix)
        if f is None:
            return None
        data = f.read_bytes()
        if suffix.lower() == '.m2':
            data = info.get('m2') or creature_m2(data, base.rsplit('/', 1)[0], info['skins'], info.get('tex'))
        elif suffix.lower().endswith('.skin'):
            if 'mesh' in info:
                data = character_skin(data, info['mesh'], info.get('scalp', False))
            if info.get('plan'):
                from lib import m2_attach
                data = m2_attach.merge_skin(data, info['plan'])
        return data

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == '/mv/__stats':   # the driver's gate: requests so far, seconds idle, responses still sending
            return self._send(json.dumps(dict(n=len(self.log), idle=time.time() - self.last[0],
                                              busy=self.busy[0])).encode(), 'application/json')
        # a request counts as busy until its response is fully written: big HD bakes were still in transfer
        # while the request count looked settled, and stills caught the dwarves black
        with self.lock:
            self.busy[0] += 1
            self.last[0] = time.time()
        try:
            self._get(path)
        finally:
            with self.lock:
                self.busy[0] -= 1
                self.last[0] = time.time()

    def _get(self, path: str):
        hit = data = None
        if path.startswith(FILES):
            rel = path[len(FILES):]
            mdir = map_dir(self.map_id)
            if re.fullmatch(rf'fdid/{WDT_FDID + self.map_id}', rel):
                rel = f'world/maps/{mdir}/{mdir}.wdt'
            e = re.match(r'(?i)world/(maps|maptextures)//(_.*)$', rel)     # setMap tiles come without a map name
            if e:
                rel = f'world/{e[1]}/{mdir}/{mdir}{e[2]}'
            if rel.lower().endswith(('.mdx', '.mdl')):
                rel = rel[:-4] + '.m2'
            sp = re.match(r'(?i)(.*)_(tex0|obj0|obj1|lod)\.adt$', rel)
            if rel.lower().startswith(CREATURE_DIR):
                data = self._creature(rel.lower())
            elif sp:
                root = self.files.find(sp[1] + '.adt')
                if root:
                    parts = self.splits.get(root)
                    if parts is None:
                        t = re.search(r'_(\d+)_(\d+)$', sp[1])
                        tile = (int(t[1]), int(t[2])) if t else None
                        mine = [d for d in self.spawns if tile and _tile_of(d) == tile]
                        parts = self.splits[root] = adt_split.split(root.read_bytes(), tile, mine)
                    data = parts[sp[2].lower()]
            else:
                hit = self.files.find(rel)
        elif path.startswith('/mv/__water'):
            data = self._water(path[len('/mv/__water'):])
            if data is not None and path.endswith('.json'):
                self.log.append((path, True))
                return self._send(data, 'application/json')
        elif path.startswith('/mv/'):
            rel = path[4:] or 'index.html'
            for root in (ASSETS, DEPLOYED):
                if (root / rel).is_file():
                    hit = root / rel
                    break
        self.log.append((path, bool(hit or data)))
        if data is not None:
            return self._send(data)
        if not hit:
            return self.send_error(404)
        if hit.parent.name == 'engine' and hit.name in ('project.data', 'project.js'):
            data, js = self._bundle(hit.parent)
            return self._send(data) if hit.name == 'project.data' else self._send(js.encode('latin1'),
                                                                                    'application/javascript')
        ctype = 'application/wasm' if str(hit).endswith('.wasm') else (mimetypes.guess_type(str(hit))[0] or
                                                                        'application/octet-stream')
        self._send(hit.read_bytes(), ctype)


def serve(map_id: int, spawns: list, displays: dict | None = None, port: int = 0, light: dict | None = None,
          water_at: tuple | None = None, files: ClientFiles | None = None):
    """Start the server in a thread -> (server, base url, request log [(path, found)])."""
    log: list = []
    h = type('H', (_Handler,), dict(files=files or ClientFiles(STOCK), log=log, map_id=map_id, spawns=spawns,
                                    displays=displays or {}, splits={}, last=[time.time()],
                                    light=light, water_at=water_at, water={}, bundle=[], busy=[0],
                                    lock=threading.Lock()))
    srv = ThreadingHTTPServer(('127.0.0.1', port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/mv/', log


# --------------------------------------------------------------------------- render

def arc_yaws(facing: float, turn_deg: float, frames: int, bounce: bool) -> list[float]:
    """Camera yaws (pane convention: direction target -> camera = view direction + pi) for an eased arc of
    turn_deg centred on `facing` (the direction the camera looks, as `zep client scene --facing`)."""
    centre, turn = facing + math.pi, math.radians(turn_deg)
    out = []
    for k in range(frames):
        ph = k / frames if bounce else k / max(1, frames - 1)   # bounce loops: the last frame leads back to the first
        s = (ph * 2 if ph < 0.5 else 2 - ph * 2) if bounce else ph
        out.append(centre - turn / 2 + turn * (0.5 - 0.5 * math.cos(math.pi * s)))
    return out


def camera_path(at: tuple[float, float, float], facing: float, turn_deg: float, slide: float, frames: int,
                bounce: bool) -> tuple[list[float], list[list[float]]]:
    """(yaws, targets) per frame: the eased arc of arc_yaws plus a slide of the orbit target by `slide` yd along the
    view's right-hand side at the centre yaw (centred on `at`, so the middle frame frames `at`). The slide runs
    AGAINST the orbit: the camera's path flattens towards a dolly while the view still turns, and the subject stays
    framed (with both the same way the camp drifted off the edge by the last frame)."""
    yaws = arc_yaws(facing, turn_deg, frames, bounce)
    centre = facing + math.pi
    rx, ry = -math.sin(centre), math.cos(centre)          # pane's right vector at the centre yaw
    turn = math.radians(turn_deg) or 1.0
    out = []
    for yw in yaws:
        f = (yw - (centre - math.radians(turn_deg) / 2)) / turn - 0.5 if turn_deg else 0.0   # -0.5 .. 0.5, eased
        out.append([at[0] - rx * slide * f, at[1] - ry * slide * f, at[2]])
    return yaws, out


RADV_ICD = Path.home() / '.local' / 'vulkan' / 'radv_icd.json'


def gpu_env() -> dict:
    """Environment for the Chromium driver. Default: WebGL on the host iGPU (ANGLE Vulkan on RADV, the Radeon 610M;
    scene_render.js picks the flags). ZEP_SCENE_GPU=cpu = SwiftShader (software, ~1 s a 720p frame on a busy host).
    Only the RADV ICD is offered: never an nvidia one (an MX550 Vulkan client crashed its GPU, ACF-219)."""
    env = dict(os.environ)
    if env.get('ZEP_SCENE_GPU') != 'cpu' and RADV_ICD.is_file():
        env['VK_ICD_FILENAMES'] = str(RADV_ICD)
    else:
        env['ZEP_SCENE_GPU'] = 'cpu'
    return env


FFMPEG = Path.home() / '.cache' / 'ms-playwright' / 'ffmpeg-1011' / 'ffmpeg-linux'   # Playwright's build: VP8 only


def write_webm(pngs: list[Path], out: Path, fps: int, max_mb: float) -> dict:
    """VP8 WebM from the frames (Playwright's ffmpeg has libvpx VP8 and no H.264). Bitrate = the size budget spread
    over the clip (at most 12 Mbit/s); full colour, no palette. Discord plays WebM inline."""
    secs = len(pngs) / fps
    kbps = int(min(12000, max_mb * 8000 * 0.9 / max(secs, 0.1)))
    # Playwright's ffmpeg has no image2 file demuxer and no PNG/raw decoder - only image2pipe + MJPEG: frames go in
    # on stdin as quality-95 JPEGs
    import io
    from PIL import Image
    cmd = [str(FFMPEG), '-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', str(fps),
           '-i', 'pipe:0', '-c:v', 'libvpx', '-b:v', f'{kbps}k', '-crf', '6', '-qmin', '0', '-qmax', '40',
           '-deadline', 'good', '-cpu-used', '1', '-auto-alt-ref', '0', '-pix_fmt', 'yuv420p', '-an', str(out)]
    feed = bytearray()
    for f in pngs:
        b = io.BytesIO()
        Image.open(f).convert('RGB').save(b, 'JPEG', quality=95, subsampling=0)
        feed += b.getvalue()
    r = subprocess.run(cmd, input=bytes(feed), capture_output=True)
    if r.returncode:
        raise RuntimeError(f'ffmpeg failed: {r.stderr.decode(errors="replace")[-800:]}')
    w, h = Image.open(pngs[0]).size
    return dict(video=str(out), frames=len(pngs), width=w, height=h, size=out.stat().st_size, kbps=kbps)


def write_gif(pngs: list[Path], out: Path, fps: int, max_mb: float, colours: int = 192) -> dict:
    """GIF with one shared palette (sampled frames); over max_mb it drops colours, then every other frame, then
    scales by 0.85 until it fits."""
    from PIL import Image
    frames = [Image.open(p).convert('RGB') for p in pngs]
    step, scale = 1, 1.0
    while True:
        fr = frames[::step]
        if scale < 1:
            fr = [f.resize((int(f.width * scale), int(f.height * scale)), Image.LANCZOS) for f in fr]
        picks = fr[::max(1, len(fr) // 8)][:8]
        sample = Image.new('RGB', (fr[0].width, fr[0].height * len(picks)))
        for i, f in enumerate(picks):
            sample.paste(f, (0, i * f.height))
        pal = sample.quantize(colors=colours, method=Image.Quantize.MEDIANCUT)
        q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in fr]
        q[0].save(out, save_all=True, append_images=q[1:], duration=round(1000 * step / fps), loop=0, optimize=True)
        size = out.stat().st_size
        if not max_mb or size <= max_mb * 1e6 or fr[0].width < 200:
            return dict(gif=str(out), frames=len(fr), size=size, colours=colours, step=step,
                        width=fr[0].width, height=fr[0].height)
        if colours > 96:
            colours = 96
        elif step == 1 and len(frames) > 16:
            step = 2
        else:
            scale *= 0.85


def render(map_id: int, at: tuple[float, float, float], out: Path, *, facing: float = 0.0, distance: float = 22,
           pitch_deg: float = 20, turn_deg: float = 90, bounce: bool = True, seconds: float = 4, fps: int = 8,
           slide: float = 0.0, light_time: str | None = '12:00', water: bool = True,
           width: int = 800, height: int = 500, radius: float = 150, still: bool = False, max_mb: float = 9.5,
           load_timeout: int = 180, creatures: bool = True, pane_args: dict | None = None, log=print) -> dict:
    """Render the scene around `at` to a GIF, a WebM (out ends .webm) or one PNG (still=True). Returns a report dict.
    light_time: 'HH:MM' for the zone's Light.dbc light and fog (lib.scene_light), None = the engine's default light.
    slide: yd the camera target travels sideways over the clip, with the orbit (camera_path).
    pane_args: extra pane.html query flags (debug switches such as nomips)."""
    x, y, z = at
    spawns = gameobject_spawns(map_id, x, y, radius)
    skipped, displays, attached, files = [], {}, [], ClientFiles(STOCK)
    if creatures:
        placed, skipped = creature_spawns(map_id, x, y, radius)
        displays, attached = dress(placed, files)
        spawns += placed
    log(f'{sum(s["kind"] == "go" for s in spawns)} gameobjects, {sum(s["kind"] == "creature" for s in spawns)} '
        f'creatures placed; {len(skipped)} creatures skipped; '
        f'{sum(a["status"] == "drawn" for a in attached)} attached items (helmets, shoulders, weapons)')
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fdir = out.parent / (out.stem + '_frames')
    fdir.mkdir(exist_ok=True)
    for f in fdir.glob('f*.png'):
        f.unlink()
    n = 1 if still else max(2, round(seconds * fps))
    if still:
        yaws, targets = [facing + math.pi], [[x, y, z]]
    else:
        yaws, targets = camera_path((x, y, z), facing, turn_deg, slide, n, bounce)
    light = None
    if light_time:
        from lib import scene_light
        light = scene_light.zone_light(map_id, x, y, light_time)
        log(f"zone light {light_time}: Light {', '.join(map(str, light['lights']))}; fog {light['fog_start']:.0f}-"
            f"{light['fog_end']:.0f} yd")
    srv, base, reqlog = serve(map_id, spawns, displays, light=light, water_at=(x, y, z) if water else None,
                               files=files)
    jf = fdir / 'job.json'
    try:
        # pane's ?cam dist is multiplied by 1.15 (its square-pane margin); ?view sets yaw, pitch, dist outright
        url = base + 'pane.html?' + urlencode(dict(src='scene', scene='map', model=str(map_id), stepped='1',
                                                   setmap=str(WDT_FDID + map_id), cam=f'{x},{y},{z},{distance}',
                                                   view=f'{yaws[0]},{math.radians(pitch_deg)},{distance}',
                                                   **({'water': '1'} if water else {}), **(pane_args or {})))
        jf.write_text(json.dumps(dict(url=url, outdir=str(fdir), width=width, height=height, yaws=yaws, targets=targets, dt=1 / fps,
                                      load_timeout=load_timeout)))
        from lib.rare_render import CHROME
        # settle: up to 30 rounds of 10 engine frames + 1.5 s; SwiftShader (ZEP_SCENE_GPU=cpu) runs ~1-2 fps on a busy host
        # on a timeout: SIGTERM first - puppeteer's handler closes Chromium, which it launches DETACHED (its own
        # process group); a SIGKILL to node alone orphans the browser (~0.8 GB each)
        proc = subprocess.Popen(['node', str(DRIVER), CHROME, str(jf)], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, env=gpu_env())
        try:
            stdout, stderr = proc.communicate(timeout=load_timeout + 480 + 10 * n)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            raise RuntimeError(f'scene render timed out (load gate {load_timeout} s + settle + {n} frames); the '
                               f'host may be overloaded - see /proc/loadavg')
        res = subprocess.CompletedProcess(proc.args, proc.returncode, stdout, stderr)
        if os.environ.get('SCENE_DEBUG'):
            log(stderr[-4000:])
        if res.returncode:
            raise RuntimeError(f'scene render failed: {res.stderr[-1200:]}')
        info = json.loads([ln for ln in res.stdout.splitlines() if ln.startswith('{')][-1])
    finally:
        srv.shutdown()
    pngs = sorted(fdir.glob('f*.png'))
    missing = sorted({p[len(FILES):] for p, ok in reqlog if not ok and p.startswith(FILES)
                      and not re.search(r'(?i)maptextures/|\.anim$', p)})
    rep = dict(spawns=spawns, skipped=skipped, missing=missing, attached=attached, load=info, requests=len(reqlog), light=light)
    if os.environ.get('SCENE_DEBUG'):
        rep['reqlog'] = list(reqlog)
    if still:
        out.write_bytes(pngs[0].read_bytes())
        rep.update(png=str(out), size=out.stat().st_size)
    else:
        rep.update(write_webm(pngs, out, fps, max_mb) if out.suffix.lower() == '.webm'
                   else write_gif(pngs, out, fps, max_mb))
    for f in pngs:
        f.unlink()
    jf.unlink(missing_ok=True)
    try:
        fdir.rmdir()
    except OSError:
        pass
    return rep
