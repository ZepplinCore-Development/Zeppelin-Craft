"""Edit ops for WotLK .skin files, replayed from model_transforms.json (I-392).

A .skin recipe key is the skin's parsed-assets path; the ops get the skin bytes plus
the bytes of the model it belongs to (vertex positions and bone weights live there).

  {"op": "skin.lod_rebase"}
      Retail LOD skins (01-03) store a global vertex offset at header 0x2C, the slot
      WotLK reads as boneCountMax. Add it to the vertex lookup and zero the slot, so a
      retail LOD skin can ship as a WotLK skin00. With "add": false the slot is only zeroed,
      for a model whose vertex array m2.vertices.slice cut to start at that offset.

  {"op": "skin.geoset.split", "group": 1, "parts": {"5": [6, 49], ...}, "majority": 0.75}
      Split every submesh of geoset group `group` into one submesh per part. A vertex
      belongs to the part listing the key bone its heaviest bone hangs under (walked up
      the parent chain to the first bone with a key-bone id). Mesh islands (triangles
      joined through vertices welded by position) go whole to the part owning at least
      `majority` of their vertices; mixed islands are split per triangle. Part submesh
      id = part_group * 100 + the source variant (102 -> 502, 602, ...). Each part keeps
      the source submesh's vertex range and bone combo; its batches are copied per part.
      Optional "mixed": per source variant, what a mixed island does instead of a plain per-triangle
      split. A part number sends the whole island there (dragonspawn2 102/103/106/107: the sash and
      the straps over the shoulders ride on the shoulder bones; cut by bone they became fake pads).
      A map {"6": 1} still splits per triangle but moves those parts' triangles (105: the hood is
      welded to the helmet, collar and shoulders; only the helmet comes out of it).
      Optional "drop": {"105": [6, 7]}: a source variant's parts left out (105's circlets, the same
      pieces 604/704 already offer).

  {"op": "skin.geoset.remap", "map": {"402": -1, "105": 100}}
      Submesh ids renamed; -1 drops the submesh and its batches.

  {"op": "skin.geoset.relabel", "relabel": [{"from": 209, "tex_type": 6, "to": 1402}, ...]}
      Submeshes moved to another geoset id IN PLACE: the skin's bytes are patched, never repacked
      (only the 2-byte id changes; layout, size and every other byte stay as the donor had them).
      Each entry renames every submesh with id `from` whose batches all draw a texture of type
      `tex_type` (the model's texture table via the batch's textureComboIndex; omit it to take every
      submesh with that id). An entry that matches nothing, or a submesh whose batches mix the wanted
      type with others, is an error. F-230: the jewellery that shared a geoset id with the ear / nose /
      beard it was modelled on (goblin 209 = ear t1 + earring t6) moves to its own group 14xx / 16xx,
      so a geoset slot can pick it independently. LOD skins split a piece into several submeshes; the
      same entry renames all of them.
      An entry may add "submesh": n (the submesh's index in the skin) to rename just that one submesh,
      for a piece that shares its id and texture type with the body (ACF-229 female fel orc: the
      built-in helmet is submesh 6, id 0, on texture type 0 like the skin).

  {"op": "skin.geoset.island_split", "from": [102, 103], "rules": [
       {"to": 2, "box": [null, null, 0.875, null, null, null]}, {"to": 3, "key": 6, "majority": 0.5}]}
      Facial pieces bundled in one geoset split into geosets of their own by MESH ISLAND (triangles
      joined through vertices welded by position, as skin.geoset.split). Each island of a submesh
      whose id is in `from` goes to the first rule it meets: "box" = [x0, y0, z0, x1, y1, z1] the
      island's vertex centroid must lie in (null = unbounded), "key" = the key bone its vertices'
      dominant bones hang under for at least "majority" of them; an island meeting no rule keeps the
      source id. The pieces become submesh `to` * 100 + the source variant (gnome 102 -> brows 202,
      moustache 302, beard stays 102), keeping the source's vertex range, bone combo and batches.
      Every LOD skin is split by the same rules. F-230: gnome / draenei / night elf facial hair
      shipped brows, moustache, beard and sideburns as one geoset each.

  {"op": "skin.geoset.copy", "from": 401, "to": [402, 403]}
      Every submesh with id `from` (and its batches) copied under each id in `to`: a piece that
      shows with every variant of the group (I-392: the one ear set kept on each wing variant).
      Optional "submesh": n copies just that submesh (its index in the skin; its id must be `from`).
      ACI-433: undead female 1702 = eyeball + stock glow; 1703 (a chosen eye's glow) needs the eyeball alone.

  {"op": "skin.triangles.add", "submesh": 1, "expect_id": 0, "tris": [[a, b, c], ...]}
      Add triangles between model vertices the submesh already uses: closes T-junction cracks (ACF-049).

  {"op": "skin.import_rigid", "donor_model", "donor_skin", "submesh": 1, "bones": [27], ...}
      Triangles of a donor submesh whose dominant bone is under `bones`, as rigid pieces bound to
      this model's key bone `bind_key`, on the vertices the model op m2.import_rigid wrote (same
      cfg). One submesh per entry of "variants" ({"id": 402, "texcombo": 9}), all sharing those
      vertices; "material" names this model's material. See import_rigid for the placement.

  {"op": "skin.batch.set", "match": {"shader": 32768}, "set": {"shader": 32769, "flags": 16, "coord": 1}}
      Batch fields rewritten on every batch matching `match` ("replace": [{...}, {...}] makes each
      matching batch one batch per entry: the classic two-pass form of a modern multi-layer batch) (fields: flags, priority, shader, color,
      material, layer, textures, texcombo, coord, weight, transform). I-392: retail
      dragonspawn2darkshade's armour kept the modern runtime shader 0x8000 + flags 0x90, which 3.3.5
      draws invisibly (memory: offline downport 0x8000); the classic env-armour pattern renders.

  {"op": "skin.import", "donor_model": ..., "donor_skin": ..., "at": 36539, "variant": 8,
   "parts": {"5": [6, 49], "6": [2, 0], "7": [3, 1]},
   "submeshes": [{"submesh": 2, "batch": {"material": 2, "texcombo": 4}}, ...]}
      Pieces of ANOTHER model on the same rig (dragonspawn2boss's pads and helm) as new geosets
      (part * 100 + variant), on the vertices and bone combos the model op m2.import_vertices
      wrote (same donor, submeshes and `at`; checked here). Each triangle goes to the part owning
      its vertices' key bones. Batch fields name this model's tables: material, texcombo, coord,
      weight, transform (the model ops m2.texture.add / m2.texlookup.set / m2.table.append add
      what the donor needs).

  {"op": "skin.uv_split", "parts": [{"name": "stem", "combo_add": 0, "boxes": [[u0, v0, u1, v1], ...]},
                                    ..., {"name": "flower", "combo_add": 2}]}
      Split every submesh into one submesh per part by TEXTURE REGION, so each part can sample its
      own creature skin slot (I-396 lasher: stem/roots, flower, beak on skins 1/2/3). Triangles are
      grouped into UV islands (joined through shared vertex indices); an island goes to the first
      part with a box containing its UV centroid (wrapped to 0..1), or to the first part with no
      boxes. Part submeshes keep the source's geoset id, vertex range and bone combo (they all
      show together); the source's batches are copied per part with textureComboIndex +=
      combo_add, so the model's texture lookup must hold each part's (skin, layer...) run at that
      offset (m2.texlookup.set).
      Optional "texcombo": n restricts the split to the batches drawing textureComboIndex n: a submesh
      with no such batch passes through whole, and combo_add changes only those batches (F-030 worgen:
      the mane's _Extra batches move to a hair texture while the body, mouth and hair ties keep theirs).
      Optional "geosets": [104, ...] restricts the split to submeshes with those ids, the same way (ACF-230 rings).
      A part may carry "polys": [[[u, v], [u, v], ...], ...] (UV polygons): every TRIANGLE whose own UV centroid
      lies in one goes to that part, whatever its island says - a cut through the middle of a welded island
      (ACI-460 worgen: the throat ruff is welded to the mane; its triangles sample the skin-tone patch of the
      _Extra and stay on it). Islands are still classified from all their triangles. Preview a cut with
      `zep model colour-split --cut`.

  {"op": "skin.overlay", "submesh": 2, "expect_id": 0,
   "variants": [{"id": 101}, {"id": 102, "batch": {"material": 4, "texcombo": 6}}, ...]}
      Selectable layers drawn over one submesh (I-396 lasher petal spots / stripes): each variant
      is a new submesh on the SAME index range (same vertices, so the same depth; a blended pass
      over it draws like a material layer) with one single-texture batch built from the fields
      given (material, texcombo, coord, weight, transform, priority, flags, shader). A variant
      without "batch" is an empty submesh: the "no layer" choice a display's
      creature_geoset_data can name. Variant ids should share one geoset group (101/102/103),
      so a display picks exactly one.

  {"op": "skin.submesh.vertex_count", "submeshes": [5, 7]}
      Submeshes that declare 0 vertices but do draw triangles get their real count, IN PLACE (ACI-669 lich).
      The client copies vertices into its buffer submesh by submesh (CM2Shared::SetVertices), so a zero
      count leaves that range unwritten and its triangles stretch across the screen; the model viewer draws
      from the index list and looks fine. The count comes from the submesh's own triangles, which must start
      at its vertexStart and end where the next submesh begins; anything else is an error.

  {"op": "skin.geoset.cut", "from": 0, "tex_type": 1, "rules": [{"to": 0, "plane": [a, b, c, d]}, ..., {"to": 2101}]}
      Cut the submeshes of geoset `from` that draw texture type `tex_type` along planes: a triangle goes to the
      first rule whose a*x + b*|y| + c*z >= d holds for its centre (no plane = the rest). Nothing moves and no triangle
      is added or lost; each part gets its own run of vertex lookups (ACF-230G: gnome body into head 0, torso 2101,
      arms 2102, feet 2103; the client hides 0-2000 first, so ids above 2000 always draw).
"""
import collections
import struct
from typing import Any, Dict, List, Tuple

_HDR = 0x30


def _arr(b: bytes, at: int) -> Tuple[int, int]:
    return struct.unpack_from('<II', b, at)


class _Skin:
    def __init__(self, data: bytes):
        if data[:4] != b'SKIN':
            raise ValueError('not a SKIN file')
        self.d = data
        n, o = _arr(data, 4)
        self.lookup = list(struct.unpack_from('<%dH' % n, data, o))
        n, o = _arr(data, 12)
        self.idx = list(struct.unpack_from('<%dH' % n, data, o))
        n, o = _arr(data, 20)
        self.props = data[o:o + 4 * n]
        n, o = _arr(data, 28)
        self.subs = [bytearray(data[o + 48 * j:o + 48 * j + 48]) for j in range(n)]
        n, o = _arr(data, 36)
        self.batches = [bytearray(data[o + 24 * j:o + 24 * j + 24]) for j in range(n)]
        self.x2c = struct.unpack_from('<I', data, 0x2C)[0]

    def sub(self, j: int) -> dict:
        f = struct.unpack_from('<10H', self.subs[j])
        return {'id': f[0], 'istart': f[4] | (f[1] << 16), 'icount': f[5]}

    def pack(self) -> bytes:
        # vertex lookups and submesh vertex starts stay u16; the index list may run past 65,535: the x64 client
        # reads a submesh's index start as (level << 16) | indexStart (wowdecomp patch 0022, F-223)
        if len(self.lookup) > 0xFFFF + 1 or max(self.lookup, default=0) > 0xFFFF:
            raise ValueError('skin exceeds WotLK u16 vertex limits')
        if len(self.idx) > 0xFFFF + 1:
            for raw in self.subs:
                f = struct.unpack_from('<10H', raw)
                if (f[4] | (f[1] << 16)) + f[5] > len(self.idx):
                    raise ValueError('a submesh index range runs past the index list (level = high half of the start)')
        body = bytearray()

        def put(blob: bytes) -> int:
            off = _HDR + len(body)
            body.extend(blob)
            body.extend(b'\0' * (-len(body) % 16))
            return off
        oL = put(struct.pack('<%dH' % len(self.lookup), *self.lookup))
        oI = put(struct.pack('<%dH' % len(self.idx), *self.idx))
        oP = put(self.props)
        oS = put(b''.join(self.subs))
        oB = put(b''.join(self.batches))
        hdr = b'SKIN' + struct.pack('<10II', len(self.lookup), oL, len(self.idx), oI, len(self.props) // 4, oP,
                                    len(self.subs), oS, len(self.batches), oB, self.x2c)
        return hdr + bytes(body)


class _Model:
    """Just what the split needs from an MD20 v264 model: vertices and the bone tree."""
    def __init__(self, data: bytes):
        if data[:4] != b'MD20' or struct.unpack_from('<I', data, 4)[0] != 264:
            raise ValueError('model is not a WotLK MD20 v264')
        n, o = _arr(data, 0x3C)
        self.pos = [struct.unpack_from('<3f', data, o + 48 * i) for i in range(n)]
        self.dom = []
        for i in range(n):
            w = data[o + 48 * i + 12:o + 48 * i + 16]
            bi = data[o + 48 * i + 16:o + 48 * i + 20]
            self.dom.append(bi[max(range(4), key=lambda k: w[k])])
        n, o = _arr(data, 0x2C)
        self.key, self.parent = [], []
        for i in range(n):
            kb, _fl, par = struct.unpack_from('<iIh', data, o + 88 * i)
            self.key.append(kb)
            self.parent.append(par)

    def key_of(self, bone: int) -> int:
        for _ in range(len(self.key)):
            if bone < 0:
                return -1
            if self.key[bone] >= 0:
                return self.key[bone]
            bone = self.parent[bone]
        return -1


def _op_lod_rebase(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    off = sk.x2c
    if not off:
        return 'lod_rebase: offset already 0'
    if cfg.get('add') is False:
        # the model's vertex array was cut to start at this offset (m2.vertices.slice): lookups stand
        sk.x2c = 0
        return f'lod_rebase: offset {off} dropped (model vertices sliced to start there)'
    sk.lookup = [v + off for v in sk.lookup]
    sk.x2c = 0
    return f'lod_rebase: vertex offset {off} baked into {len(sk.lookup)} lookups'


def _op_geoset_split(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    m = _Model(model)
    group = int(cfg['group'])
    owner = {}                                     # key-bone id -> part group
    for g, keys in cfg['parts'].items():
        for k in keys:
            owner[int(k)] = int(g)
    majority = float(cfg.get('majority', 0.75))
    mixed_to = {int(k): (int(g) if not isinstance(g, dict) else {int(a): int(b) for a, b in g.items()})
                for k, g in (cfg.get('mixed') or {}).items()}
    drop = {int(k): {int(g) for g in v} for k, v in (cfg.get('drop') or {}).items()}

    def vpart(v: int) -> int:
        k = m.key_of(m.dom[sk.lookup[v]])
        if k not in owner:
            raise ValueError(f'vertex {v}: key bone {k} is in no part')
        return owner[k]

    def islands(tris: List[tuple]) -> List[List[tuple]]:
        par: Dict[tuple, tuple] = {}

        def find(x):
            while par.setdefault(x, x) != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        weld = lambda v: tuple(round(c, 4) for c in m.pos[sk.lookup[v]])
        for t in tris:
            a = find(weld(t[0]))
            for v in t[1:]:
                par[find(weld(v))] = a
        out = collections.defaultdict(list)
        for t in tris:
            out[find(weld(t[0]))].append(t)
        return list(out.values())

    by_sub = collections.defaultdict(list)
    for b in sk.batches:
        by_sub[struct.unpack_from('<H', b, 4)[0]].append(b)
    subs, idx, batches, made = [], [], [], []

    def emit(raw: bytearray, gid: int, tris: List[tuple], src: int):
        f = list(struct.unpack_from('<10H', raw))
        start = len(idx)
        # past 65,535 the high half goes in the level field (x64 client, see _Skin.pack)
        f[0], f[1], f[4], f[5] = gid, start >> 16, start & 0xFFFF, 3 * len(tris)
        for t in tris:
            idx.extend(t)
        nr = bytearray(raw)
        struct.pack_into('<10H', nr, 0, *f)
        subs.append(nr)
        for b in by_sub[src]:
            nb = bytearray(b)
            struct.pack_into('<H', nb, 4, len(subs) - 1)
            batches.append(nb)

    for j in range(len(sk.subs)):
        s = sk.sub(j)
        tris = [tuple(sk.idx[t:t + 3]) for t in range(s['istart'], s['istart'] + s['icount'], 3)]
        if s['id'] // 100 != group:
            emit(sk.subs[j], s['id'], tris, j)
            continue
        parts = collections.defaultdict(list)
        for isl in islands(tris):
            c = collections.Counter(vpart(v) for t in isl for v in t)
            top, n = c.most_common(1)[0]
            if n >= majority * sum(c.values()):
                parts[top] += isl
            elif isinstance(mixed_to.get(s['id']), int):
                parts[mixed_to[s['id']]] += isl
            else:
                remap = mixed_to.get(s['id']) or {}
                for t in isl:
                    g = collections.Counter(vpart(v) for v in t).most_common(1)[0][0]
                    parts[remap.get(g, g)].append(t)
        for g in drop.get(s['id'], ()):
            if parts.pop(g, None):
                made.append(f'{s["id"]}->{g * 100 + s["id"] % 100}:dropped')
        for g in sorted(parts):
            gid = g * 100 + s['id'] % 100
            emit(sk.subs[j], gid, parts[g], j)
            made.append(f'{s["id"]}->{gid}:{len(parts[g])}')
    sk.subs, sk.idx, sk.batches = subs, idx, batches
    return f'geoset.split group {group}: {len(made)} parts ({" ".join(made)})'


def point_in_poly(u: float, v: float, poly: List[List[float]]) -> bool:
    """Even-odd ray cast: is (u, v) inside the polygon [[u, v], ...]?"""
    inside = False
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        if (v0 > v) != (v1 > v) and u < u0 + (v - v0) * (u1 - u0) / (v1 - v0):
            inside = not inside
    return inside


def _op_uv_split(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    parts = cfg['parts']
    default = [i for i, p in enumerate(parts) if not p.get('boxes') and not p.get('polys')]
    if len(default) != 1:
        raise ValueError('skin.uv_split needs exactly one part without boxes or polys (the default)')
    if model[:4] != b'MD20':
        raise ValueError('skin.uv_split: model is not an MD20')
    n, o = _arr(model, 0x3C)
    if max(sk.lookup, default=0) >= n:
        raise ValueError('skin.uv_split: skin indexes past the model\'s vertices (wrong model?)')
    uv = [struct.unpack_from('<2f', model, o + 48 * i + 32) for i in range(n)]
    only = int(cfg['texcombo']) if 'texcombo' in cfg else None
    ids = {int(g) for g in cfg['geosets']} if 'geosets' in cfg else None

    polys = [(i, poly) for i, p in enumerate(parts) for poly in p.get('polys') or []]

    def tri_part(t: tuple):
        if not polys:
            return None
        cu = sum(uv[sk.lookup[v]][0] for v in t) / 3 % 1.0
        cv = sum(uv[sk.lookup[v]][1] for v in t) / 3 % 1.0
        for i, poly in polys:
            if point_in_poly(cu, cv, poly):
                return i
        return None

    def part_of(island: List[tuple]) -> int:
        pts = [uv[sk.lookup[v]] for t in island for v in t]
        cu = sum(p[0] for p in pts) / len(pts) % 1.0
        cv = sum(p[1] for p in pts) / len(pts) % 1.0
        for i, p in enumerate(parts):
            if any(b[0] <= cu < b[2] and b[1] <= cv < b[3] for b in p.get('boxes') or []):
                return i
        return default[0]

    by_sub = collections.defaultdict(list)
    for b in sk.batches:
        by_sub[struct.unpack_from('<H', b, 4)[0]].append(b)
    subs, idx, batches = [], [], []
    count = collections.Counter()
    for j in range(len(sk.subs)):
        s = sk.sub(j)
        tris = [tuple(sk.idx[t:t + 3]) for t in range(s['istart'], s['istart'] + s['icount'], 3)]
        par: Dict[int, int] = {}

        def find(x):
            while par.setdefault(x, x) != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        for t in tris:
            a = find(t[0])
            for v in t[1:]:
                par[find(v)] = a
        islands = collections.defaultdict(list)
        for t in tris:
            islands[find(t[0])].append(t)
        split = collections.defaultdict(list)
        through = (ids is not None and s['id'] not in ids) or \
            (only is not None and not any(struct.unpack_from('<H', b, 16)[0] == only for b in by_sub[j]))
        if through:
            split[default[0]] = tris            # not a submesh this split is about: through whole, combos kept
        else:
            for isl in islands.values():
                home = part_of(isl)
                for t in isl:
                    k = tri_part(t)
                    split[home if k is None else k].append(t)
        for i in sorted(split):
            start = len(idx)
            f = list(struct.unpack_from('<10H', sk.subs[j]))
            f[1], f[4], f[5] = start >> 16, start & 0xFFFF, 3 * len(split[i])
            for t in split[i]:
                idx.extend(t)
            nr = bytearray(sk.subs[j])
            struct.pack_into('<10H', nr, 0, *f)
            subs.append(nr)
            for b in by_sub[j]:
                nb = bytearray(b)
                combo = struct.unpack_from('<H', nb, 16)[0]
                if (only is None or combo == only) and not (through and ids is not None):
                    combo += int(parts[i].get('combo_add', 0))
                struct.pack_into('<H', nb, 4, len(subs) - 1)
                if struct.unpack_from('<H', b, 6)[0] == j:       # geosetIndex mirrors the submesh
                    struct.pack_into('<H', nb, 6, len(subs) - 1)
                struct.pack_into('<H', nb, 16, combo)
                batches.append(nb)
            count['through' if through else parts[i].get('name', str(i))] += len(split[i])
    sk.subs, sk.idx, sk.batches = subs, idx, batches
    return 'uv_split: ' + ', '.join(f'{k} {v} tris' for k, v in count.items())


def _pivots(model: bytes) -> List[tuple]:
    n, o = _arr(model, 0x2C)
    return [struct.unpack_from('<3f', model, o + 88 * i + 76) for i in range(n)]


def bone_map(donor: bytes, model: bytes) -> List[int]:
    """donor bone -> model bone, for two models on one rig (dragonspawn2boss on dragonspawn2):
    the model bone with the same pivot and key-bone ancestor; a donor-only bone (the boss's pad
    flap bones) takes its nearest ancestor that has a twin, so its vertices ride rigidly."""
    dm, mm = _Model(donor), _Model(model)
    dp, mp = _pivots(donor), _pivots(model)
    twin = {}
    for b in range(len(dp)):
        c = [j for j in range(len(mp)) if sum((dp[b][i] - mp[j][i]) ** 2 for i in range(3)) < 1e-8
             and mm.key_of(j) == dm.key_of(b)]
        if c:
            twin[b] = min(c, key=lambda j: abs(j - b))
    out = []
    for b in range(len(dp)):
        a = b
        while a >= 0 and a not in twin:
            a = dm.parent[a]
        out.append(twin.get(a, 0))
    return out


def _import_plan(donor_skin: bytes, subs: List[int]):
    """The donor vertices the listed submeshes draw (sorted) and each submesh's (raw fields,
    props reach): shared by m2.import_vertices and skin.import so both lay things out alike."""
    sk = _Skin(donor_skin)
    verts, info = set(), []
    for j in subs:
        f = struct.unpack_from('<10H', sk.subs[j])
        vs, vc = f[2] | (f[1] << 16), f[3]
        verts |= {v + sk.x2c for v in sk.lookup[vs:vs + vc]}
        info.append((j, f, vs, vc, max(sk.props[4 * vs:4 * (vs + vc)]) + 1))
    return sk, sorted(verts), info


def vertices_slice(data: bytearray, cfg: Dict[str, Any]) -> str:
    """MODEL op m2.vertices.slice {"start": 20030, "count": 19531, "expect_vertices": 86091}: the
    vertex array header repointed at that run (the rest stays in the file, unused). A retail model
    shipped with one LOD skin carries every LOD's vertices (dragonspawn2: 86k); the picker merges
    item meshes into the model as extra vertices, which a u16 skin lookup cannot reach past 65,535,
    so weapons vanished from the previews (I-392). Skins then use lookups relative to `start`."""
    nv, ov = _arr(data, 0x3C)
    if 'expect_vertices' in cfg and nv != int(cfg['expect_vertices']):
        raise ValueError(f"model has {nv} vertices, expected {cfg['expect_vertices']} - refusing")
    start, count = int(cfg['start']), int(cfg['count'])
    if start + count > nv:
        raise ValueError(f'm2.vertices.slice: {start}+{count} is past the {nv} vertices')
    struct.pack_into('<II', data, 0x3C, count, ov + 48 * start)
    return f'vertices.slice: {nv} -> {count} (from {start})'


def import_vertices(data: bytearray, cfg: Dict[str, Any]) -> str:
    """MODEL op m2.import_vertices {"donor_model", "donor_skin", "submeshes": [2, 3], "at": 36539}:
    the donor vertices those submeshes draw, bones remapped (bone_map), written over this model's
    vertices from `at` on (vertices no skin of this one-view model draws: past its LOD skin's
    range; a skin lookup is u16, so they cannot go at the end), and each submesh's bone combo
    (as far as its props reach) remapped and appended to the bone lookup (0x78, moved to the end).
    patch_builder passes the donor files' bytes as cfg['_donor_model'] / cfg['_donor_skin']."""
    from lib.m2_ops import _relocate_array
    if bytes(data[:4]) != b'MD20' or struct.unpack_from('<I', data, 4)[0] != 264:
        raise ValueError('m2.import_vertices: model is not a WotLK MD20 v264')
    donor = cfg['_donor_model']
    bmap = bone_map(donor, bytes(data))
    sk, verts, info = _import_plan(cfg['_donor_skin'], [int(j) for j in cfg['submeshes']])
    at = int(cfg['at'])
    nv, ov = _arr(data, 0x3C)
    if at + len(verts) > min(nv, 0x10000):
        raise ValueError(f'm2.import_vertices: no room for {len(verts)} vertices at {at} ({nv} in the model)')
    dn, do = _arr(donor, 0x3C)
    out = bytearray()
    for v in verts:
        r = bytearray(donor[do + 48 * v:do + 48 * v + 48])
        r[16:20] = bytes(bmap[b] for b in r[16:20])
        out += r
    data[ov + 48 * at:ov + 48 * (at + len(verts))] = out
    dl, dlo = _arr(donor, 0x78)
    dlook = struct.unpack_from('<%dH' % dl, donor, dlo)
    nl, ol = _arr(data, 0x78)
    look = list(struct.unpack_from('<%dH' % nl, data, ol))
    for j, f, vs, vc, reach in info:
        look += [bmap[b] for b in dlook[f[7]:f[7] + reach]]
    _relocate_array(data, 0, 0x78, struct.pack('<%dH' % len(look), *look), len(look))
    flap = sorted({b for b in range(len(bmap)) if _pivots(donor)[b] != _pivots(bytes(data))[bmap[b]]} &
                  {b for j, f, vs, vc, r in info for b in dlook[f[7]:f[7] + r]})
    return (f"import_vertices: donor submeshes {cfg['submeshes']}: {len(verts)} vertices -> {at}..{at + len(verts) - 1}, "
            f"bone combos -> {nl}..{len(look) - 1}" + (f", donor-only bones {flap} ride their parents" if flap else ''))


_TABLES = {'materials': (0x70, '<HH'), 'texunit_lookup': (0x88, '<h')}


def table_append(data: bytearray, cfg: Dict[str, Any]) -> str:
    """MODEL op m2.table.append {"table": "materials" | "texunit_lookup", "values": [...],
    "expect_count": n}: entries added at the end of the table (it moves to the end of the file).
    materials values are [flags, blend] pairs."""
    from lib.m2_ops import _relocate_array
    at, fmt = _TABLES[cfg['table']]
    size = struct.calcsize(fmt)
    n, o = _arr(data, at)
    if 'expect_count' in cfg and n != int(cfg['expect_count']):
        raise ValueError(f"{cfg['table']} has {n} entries, expected {cfg['expect_count']} - refusing")
    blob = bytes(data[o:o + size * n]) + b''.join(
        struct.pack(fmt, *(v if isinstance(v, (list, tuple)) else [v])) for v in cfg['values'])
    _relocate_array(data, 0, at, blob, n + len(cfg['values']))
    return f"{cfg['table']}: {n} -> {n + len(cfg['values'])} entries"


def _op_import(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.import: see the module doc."""
    donor = cfg['_donor_model']
    dm = _Model(donor)
    bmap = bone_map(donor, model)
    items = cfg['submeshes']
    dsk, verts, info = _import_plan(cfg['_donor_skin'], [int(x['submesh']) for x in items])
    rank = {v: i for i, v in enumerate(verts)}
    at = int(cfg['at'])
    owner = {int(k): int(g) for g, keys in cfg['parts'].items() for k in keys}
    nl, ol = _arr(model, 0x78)
    look = struct.unpack_from('<%dH' % nl, model, ol)
    dl, dlo = _arr(donor, 0x78)
    dlook = struct.unpack_from('<%dH' % dl, donor, dlo)
    # this import's combos sit together in the bone lookup (later ops may append after them): find them
    want = [bmap[b] for j, f, vs, vc, r in info for b in dlook[f[7]:f[7] + r]]
    combo = next((i for i in range(nl - len(want), -1, -1) if list(look[i:i + len(want)]) == want), None)
    if combo is None:
        raise ValueError('skin.import: bone combos not found (the .M2 recipe needs m2.import_vertices)')
    nv, ov = _arr(model, 0x3C)
    dn, do = _arr(donor, 0x3C)
    for v in verts[::max(1, len(verts) // 16)]:          # the model must carry m2.import_vertices
        if model[ov + 48 * (at + rank[v]):ov + 48 * (at + rank[v]) + 12] != donor[do + 48 * v:do + 48 * v + 12]:
            raise ValueError('skin.import: model vertices differ from the donor (the .M2 recipe needs m2.import_vertices)')
    made = []
    for item, (j, f, vs, vc, reach) in zip(items, info):
        if list(look[combo:combo + reach]) != [bmap[b] for b in dlook[f[7]:f[7] + reach]]:
            raise ValueError('skin.import: bone combo mismatch (the .M2 recipe needs m2.import_vertices)')
        nstart = len(sk.lookup)
        sk.lookup += [at + rank[v + dsk.x2c] for v in dsk.lookup[vs:vs + vc]]
        sk.props += dsk.props[4 * vs:4 * (vs + vc)]
        ds = dsk.sub(j)
        parts = collections.defaultdict(list)
        for t in range(ds['istart'], ds['istart'] + ds['icount'], 3):
            tri = dsk.idx[t:t + 3]
            g = collections.Counter(owner.get(dm.key_of(dm.dom[dsk.lookup[x] + dsk.x2c]), -1) for x in tri).most_common(1)[0][0]
            if g < 0:
                raise ValueError(f'skin.import: donor submesh {j} has a triangle on no part')
            parts[g] += [x - vs + nstart for x in tri]
        for g in sorted(parts):
            raw = bytearray(dsk.subs[j])
            fl = list(f)
            fl[0], fl[1], fl[2], fl[4], fl[5], fl[7], fl[9] = (g * 100 + int(cfg['variant']), 0, nstart, len(sk.idx),
                                                               len(parts[g]), combo, bmap[f[9]])
            struct.pack_into('<10H', raw, 0, *fl)
            sk.idx += parts[g]
            sk.subs.append(raw)
            b = item['batch']
            si = len(sk.subs) - 1
            sk.batches.append(bytearray(struct.pack('<BbHHHhHHHHHHH', int(b.get('flags', 16)), 0, int(b.get('shader', 32769)),
                                                    si, si, -1, int(b['material']), 0, int(b.get('textures', 2)),
                                                    int(b['texcombo']), int(b.get('coord', 0)), int(b.get('weight', 0)),
                                                    int(b.get('transform', 0)))))
            made.append(f'{j}->{g * 100 + int(cfg["variant"])}:{len(parts[g]) // 3}')
        combo += reach
    return f'import: {" ".join(made)}'


def _op_overlay(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.overlay: see the module doc."""
    j = int(cfg['submesh'])
    if j >= len(sk.subs):
        raise ValueError(f'skin.overlay: submesh {j} but the skin has {len(sk.subs)}')
    src = sk.sub(j)
    if 'expect_id' in cfg and src['id'] != int(cfg['expect_id']):
        raise ValueError(f'skin.overlay: submesh {j} is geoset {src["id"]}, expected {cfg["expect_id"]} - refusing')
    made = []
    for v in cfg['variants']:
        f = list(struct.unpack_from('<10H', sk.subs[j]))
        f[0] = int(v['id'])
        b = v.get('batch')
        if not b:                                            # the empty "no layer" choice
            f[3], f[1], f[4], f[5] = 0, 0, len(sk.idx) & 0xFFFF, 0
        raw = bytearray(sk.subs[j])
        struct.pack_into('<10H', raw, 0, *f)
        sk.subs.append(raw)
        si = len(sk.subs) - 1
        if b:
            sk.batches.append(bytearray(struct.pack(
                '<BbHHHhHHHHHHH', int(b.get('flags', 16)), int(b.get('priority', 0)), int(b.get('shader', 0)),
                si, si, -1, int(b['material']), 0, 1, int(b['texcombo']), int(b.get('coord', 0)),
                int(b.get('weight', 0)), int(b.get('transform', 0)))))
        made.append(f'{v["id"]}' + (f' (material {b["material"]}, combo {b["texcombo"]})' if b else ' (empty)'))
    return f'overlay on submesh {j}: ' + ', '.join(made)


def _op_geoset_remap(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    m = {int(k): int(v) for k, v in cfg['map'].items()}
    keep, renamed, dropped = [], 0, 0
    for j in range(len(sk.subs)):
        sid = sk.sub(j)['id']
        if m.get(sid, sid) < 0:
            dropped += 1
            continue
        if sid in m:
            struct.pack_into('<H', sk.subs[j], 0, m[sid])
            renamed += 1
        keep.append(j)
    idx_of = {j: n for n, j in enumerate(keep)}
    batches = []
    for b in sk.batches:
        j = struct.unpack_from('<H', b, 4)[0]
        if j in idx_of:
            nb = bytearray(b)
            struct.pack_into('<HH', nb, 4, idx_of[j], idx_of[j])
            batches.append(nb)
    sk.subs, sk.batches = [sk.subs[j] for j in keep], batches
    return f'geoset.remap: {renamed} renamed, {dropped} dropped'


def _op_geoset_copy(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    src, to = int(cfg['from']), [int(x) for x in cfg['to']]
    only = int(cfg['submesh']) if 'submesh' in cfg else None
    js = [j for j in range(len(sk.subs)) if sk.sub(j)['id'] == src and only in (None, j)]
    if not js:
        raise ValueError(f'geoset.copy: no submesh {src}' + (f' at index {only}' if only is not None else ''))
    by_sub = collections.defaultdict(list)
    for b in sk.batches:
        by_sub[struct.unpack_from('<H', b, 4)[0]].append(b)
    for t in to:
        for j in js:
            raw = bytearray(sk.subs[j])
            struct.pack_into('<H', raw, 0, t)
            sk.subs.append(raw)
            si = len(sk.subs) - 1
            for b in by_sub[j]:
                nb = bytearray(b)
                struct.pack_into('<HH', nb, 4, si, si)
                sk.batches.append(nb)
    return f'geoset.copy: {src} ({len(js)} submesh) -> {to}'


def _op_geoset_island_split(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.geoset.island_split: see the module doc. Rebuilds the index and submesh arrays."""
    m = _Model(model)
    src_ids = {int(x) for x in cfg['from']}
    rules = cfg['rules']
    have_src = {sk.sub(j)['id'] for j in range(len(sk.subs))} & src_ids
    if not have_src:
        raise ValueError(f'geoset.island_split: no submesh {sorted(src_ids)}')

    def rule_of(isl: List[tuple]) -> int:
        vs = [sk.lookup[v] for t in isl for v in t]
        c = [sum(m.pos[v][k] for v in vs) / len(vs) for k in range(3)]
        keys = collections.Counter(m.key_of(m.dom[v]) for v in vs)
        for r in rules:
            box = r.get('box')
            if box and not all((box[k] is None or c[k] >= box[k]) and (box[k + 3] is None or c[k] <= box[k + 3])
                               for k in range(3)):
                continue
            if 'key' in r and keys.get(int(r['key']), 0) < float(r.get('majority', 0.5)) * len(vs):
                continue
            return int(r['to'])
        return -1

    def islands(tris: List[tuple]) -> List[List[tuple]]:
        par: Dict[tuple, tuple] = {}

        def find(x):
            while par.setdefault(x, x) != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        weld = lambda v: tuple(round(c, 4) for c in m.pos[sk.lookup[v]])
        for t in tris:
            a = find(weld(t[0]))
            for v in t[1:]:
                par[find(weld(v))] = a
        out = collections.defaultdict(list)
        for t in tris:
            out[find(weld(t[0]))].append(t)
        return list(out.values())

    by_sub = collections.defaultdict(list)
    for b in sk.batches:
        by_sub[struct.unpack_from('<H', b, 4)[0]].append(b)
    subs, idx, batches, made = [], [], [], collections.Counter()

    def emit(raw: bytearray, gid: int, tris: List[tuple], src: int):
        f = list(struct.unpack_from('<10H', raw))
        start = len(idx)
        # past 65,535 the high half goes in the level field (x64 client, see _Skin.pack)
        f[0], f[1], f[4], f[5] = gid, start >> 16, start & 0xFFFF, 3 * len(tris)
        for t in tris:
            idx.extend(t)
        nr = bytearray(raw)
        struct.pack_into('<10H', nr, 0, *f)
        subs.append(nr)
        for b in by_sub[src]:
            nb = bytearray(b)
            struct.pack_into('<H', nb, 4, len(subs) - 1)
            if struct.unpack_from('<H', b, 6)[0] == src:      # geosetIndex mirrors the submesh
                struct.pack_into('<H', nb, 6, len(subs) - 1)
            batches.append(nb)

    for j in range(len(sk.subs)):
        s = sk.sub(j)
        tris = [tuple(sk.idx[t:t + 3]) for t in range(s['istart'], s['istart'] + s['icount'], 3)]
        if s['id'] not in src_ids:
            emit(sk.subs[j], s['id'], tris, j)
            continue
        parts = collections.defaultdict(list)
        for isl in islands(tris):
            g = rule_of(isl)
            parts[s['id'] if g < 0 else g * 100 + s['id'] % 100] += isl
        for gid in sorted(parts, key=lambda g: (g != s['id'], g)):
            emit(sk.subs[j], gid, parts[gid], j)
            made[f'{s["id"]}->{gid}'] += len(parts[gid])
    sk.subs, sk.idx, sk.batches = subs, idx, batches
    return 'geoset.island_split: ' + ' '.join(f'{k}:{v}' for k, v in sorted(made.items()))


def _op_geoset_relabel(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.geoset.relabel: see the module doc. Only edits submesh ids (in place in sk.subs)."""
    types = None
    if any('tex_type' in e for e in cfg['relabel']):
        if not model:
            raise ValueError('skin.geoset.relabel: tex_type needs the model')
        nt, ot = _arr(model, 0x50)
        ttype = [struct.unpack_from('<I', model, ot + 16 * i)[0] for i in range(nt)]
        nl, ol = _arr(model, 0x80)
        tlook = struct.unpack_from('<%dH' % nl, model, ol)
        types = collections.defaultdict(set)
        for b in sk.batches:
            si, tci = struct.unpack_from('<H', b, 4)[0], struct.unpack_from('<H', b, 16)[0]
            types[si].add(ttype[tlook[tci]] if tci < len(tlook) and tlook[tci] < len(ttype) else -1)
    out = []
    for e in cfg['relabel']:
        src, dst, tt = int(e['from']), int(e['to']), e.get('tex_type')
        hit = []
        only = int(e['submesh']) if 'submesh' in e else None
        for j in range(len(sk.subs)):
            if sk.sub(j)['id'] != src or (only is not None and j != only):
                continue
            if tt is not None:
                have = types.get(j, set())
                if int(tt) not in have:
                    continue
                if have != {int(tt)}:
                    raise ValueError(f'skin.geoset.relabel: submesh {j} ({src}) mixes texture types {sorted(have)}')
            hit.append(j)
        if not hit:
            raise ValueError(f'skin.geoset.relabel: no submesh {src}' + (f' with texture type {tt}' if tt is not None else '')
                             + (f' at index {only}' if only is not None else ''))
        for j in hit:
            struct.pack_into('<H', sk.subs[j], 0, dst)
        out.append(f'{src}' + (f'#{only}' if only is not None else '') + (f'/t{tt}' if tt is not None else '')
                   + f'->{dst} x{len(hit)}')
    return 'geoset.relabel: ' + ', '.join(out)


def _rigid_plan(cfg: Dict[str, Any]):
    """The donor triangles and vertices import_rigid places (shared by the model and skin ops)."""
    donor = cfg['_donor_model']
    dm, dsk = _Model(donor), _Skin(cfg['_donor_skin'])
    kids = collections.defaultdict(list)
    for i in range(len(dm.parent)):
        kids[dm.parent[i]].append(i)
    under, todo = set(), [int(b) for b in cfg['bones']]
    while todo:
        b = todo.pop()
        under.add(b)
        todo += kids[b]
    s = dsk.sub(int(cfg['submesh']))
    # a classic donor's header 0x2C is its boneCountMax, not a retail LOD vertex offset: lookups as they are
    tris = [tuple(dsk.lookup[x] for x in dsk.idx[t:t + 3]) for t in range(s['istart'], s['istart'] + s['icount'], 3)]
    tris = [t for t in tris if collections.Counter(dm.dom[v] for v in t).most_common(1)[0][0] in under]
    if cfg.get('trim_flaps'):
        # skin-bridge flaps: a triangle with a body-weighted tip no other kept triangle uses (the classic
        # wing root's seam into the back; spikes across the spine once the root stands proud, I-392)
        uses = collections.Counter(v for t in tris for v in t)
        tris = [t for t in tris if not any(dm.dom[v] not in under and uses[v] == 1 for v in t)]
    verts = sorted({v for t in tris for v in t})
    return donor, tris, verts


def _strut_split(donor: bytes, tris, cfg: Dict[str, Any]):
    """cfg "strut": the donor triangles that are wing arm / claw (not membrane), found by their UVs:
    within `width` of the leading-edge `line` (`above` on the far side) or inside `box`; each such
    vertex gets a UV on this model's body skin along a tapering strip ("to": u range, centre v and
    half-width at both ends), so the strut takes the display's own body skin (I-392: the tail
    scales). -> (strut triangle flags, {donor vertex: (u, v)})"""
    st = cfg.get('strut')
    if not st:
        return [False] * len(tris), {}
    dn, do = _arr(donor, 0x3C)
    uv = lambda v: struct.unpack_from('<2f', donor, do + 48 * v + 32)
    (ax, ay), (bx, by) = st['line']
    L = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    dx, dy = (bx - ax) / L, (by - ay) / L
    nx, ny = -dy, dx
    w, above = float(st['width']), float(st.get('above', st['width']))
    (x0, y0), (x1, y1) = st['box']
    def side(u):
        return (u[0] - ax) * nx + (u[1] - ay) * ny
    flags = []
    for t in tris:
        us = [uv(v) for v in t]
        flags.append(all(x0 <= u[0] <= x1 and y0 <= u[1] <= y1 for u in us) or all(-w < side(u) < above for u in us))
    to = st['to']
    out = {}
    for t, f in zip(tris, flags):
        if not f:
            continue
        for v in t:
            u = uv(v)
            a = min(1.0, max(0.0, ((u[0] - ax) * dx + (u[1] - ay) * dy) / L))
            sd = max(-1.0, min(1.0, side(u) / w))
            cu = to['u'][0] + a * (to['u'][1] - to['u'][0])
            cv = to['centre'][0] + a * (to['centre'][1] - to['centre'][0])
            hw = to['half'][0] + a * (to['half'][1] - to['half'][0])
            out[v] = (cu, cv + sd * hw)
    return flags, out


def _decomp_quat(raw: bytes):
    out = []
    for v in struct.unpack('<4h', raw):
        out.append((v + 32768) / 32767.0 if v < 0 else (v - 32767) / 32767.0)
    return out


def _comp_quat(q) -> bytes:
    """A unit quaternion (x, y, z, w) as the WotLK M2CompQuat (int16 x4)."""
    out = []
    for f in q:
        v = int(round(f * 32767))
        out.append(max(-32768, min(-1, v - 32768)) if f >= 0 else max(0, min(32767, v + 32767)))
    return struct.pack('<4h', *out)


def _wing_quat(ax: float, az: float):
    """Rotation about x (raise / droop) then about z (sweep back), as (x, y, z, w)."""
    import math
    x2, y2, z2, w2 = math.sin(ax / 2), 0.0, 0.0, math.cos(ax / 2)
    x1, y1, z1, w1 = 0.0, 0.0, math.sin(az / 2), math.cos(az / 2)
    return (w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2)


def _rig_plan(donor: bytes, cfg: Dict[str, Any]):
    """"rig": the donor's bone subtree under `bones` (parents first) - the bones the piece is
    re-rigged on, its animation copied from the donor's sequences."""
    dm = _Model(donor)
    kids = collections.defaultdict(list)
    for i in range(len(dm.parent)):
        kids[dm.parent[i]].append(i)
    order, todo = [], [int(b) for b in cfg['bones']]
    while todo:
        b = todo.pop(0)
        order.append(b)
        todo += kids[b]
    return dm, order


def _add_rig_bones(data: bytearray, donor: bytes, order, bind: int, sides: int, place, death=None) -> int:
    """Copies of the donor bones `order` (one set per side; side 1 mirrored y -> -y), the root's parent
    = this model's `bind` bone, pivots placed by `place(point, side)`. Rotation tracks only (the
    classic wing has no translation / scale keys): for each of this model's sequences kept in the file,
    the donor sequence with the same animation id and variation (else variation 0, else stand) is
    stretched to this sequence's length; .anim-file sequences get no keys. Returns the first new bone."""
    from lib.m2_ops import _relocate_array
    dm = _Model(donor)
    ns, osq = _arr(data, 0x1C)
    seqs = [struct.unpack_from('<HHIfI', data, osq + 64 * i) for i in range(ns)]
    dns, dsq = _arr(donor, 0x1C)
    dseq = [struct.unpack_from('<HHI', donor, dsq + 64 * i) for i in range(dns)]
    def pick(aid, var):
        for want in ((aid, var), (aid, 0), (0, 0)):
            for i, (a, v, _) in enumerate(dseq):
                if (a, v) == want:
                    return i
        return 0
    dnb, dob = _arr(donor, 0x2C)
    nb, ob = _arr(data, 0x2C)
    first = nb
    newidx = {(b, side): nb + side * len(order) + i for side in range(sides) for i, b in enumerate(order)}

    def blob(b: bytes) -> int:
        while len(data) % 16:
            data.append(0)
        at = len(data)
        data.extend(b)
        return at
    table = bytes(data[ob:ob + 88 * nb])
    empty = struct.pack('<HhIIII', 0, -1, 0, 0, 0, 0)
    for side in range(sides):
        for b in order:
            o = dob + 88 * b
            it, gs, tn, to, vn, vo = struct.unpack_from('<HhIIII', donor, o + 36)
            ts, vs = [], []
            for sid, var, dur, _speed, fl in seqs:
                if not fl & 0x20 or not tn:
                    ts.append((0, 0)); vs.append((0, 0)); continue
                j = pick(sid, var)
                kn, ko = struct.unpack_from('<II', donor, to + 8 * j)
                _, vo2 = struct.unpack_from('<II', donor, vo + 8 * j)
                if not kn:
                    ts.append((0, 0)); vs.append((0, 0)); continue
                if sid == 1 and death and b == order[0]:
                    # death: the root folds the wing back along the body and down (the classic death
                    # keys suit the classic body's fall, not this one); the finger joints keep theirs
                    import math
                    sgn = -1.0 if side else 1.0
                    if place(struct.unpack_from('<3f', donor, o + 76), 0)[1] < 0:
                        sgn = -sgn
                    q = _comp_quat(_wing_quat(sgn * math.radians(death['fold']), sgn * math.radians(death['sweep'])))
                    rest = _comp_quat((0.0, 0.0, 0.0, 1.0))
                    keys = [(0, rest), (int(dur * 0.5), q), (dur, q)]
                    ts.append((3, blob(struct.pack('<3I', *(k for k, _ in keys)))))
                    vs.append((3, blob(b''.join(v for _, v in keys))))
                    continue
                scale = dur / max(1, dseq[j][2])
                times = [int(round(t * scale)) for t in struct.unpack_from('<%dI' % kn, donor, ko)]
                vals = []
                for k in range(kn):
                    raw = donor[vo2 + 8 * k:vo2 + 8 * k + 8]
                    if side:
                        x, y, z, w = _decomp_quat(raw)
                        raw = _comp_quat((-x, y, -z, w))     # mirrored across the y = 0 plane
                    vals.append(raw)
                ts.append((kn, blob(struct.pack('<%dI' % kn, *times))))
                vs.append((kn, blob(b''.join(vals))))
            tso = blob(b''.join(struct.pack('<II', *x) for x in ts))
            vso = blob(b''.join(struct.pack('<II', *x) for x in vs))
            rot = struct.pack('<HhIIII', it, -1, ns, tso, ns, vso)
            scl = empty
            if death and death.get('shrink') and b == order[0]:
                # death: the wing also shrinks into the back while it folds, so the corpse lies clean
                sts, svs = [], []
                for sid, var, dur, _speed, fl in seqs:
                    if sid == 1 and fl & 0x20:
                        k = float(death['shrink'])
                        sts.append((3, blob(struct.pack('<3I', 0, int(dur * 0.5), dur))))
                        svs.append((3, blob(struct.pack('<9f', 1, 1, 1, k, k, k, k, k, k))))
                    else:
                        sts.append((0, 0)); svs.append((0, 0))
                scl = struct.pack('<HhIIII', 1, -1, ns, blob(b''.join(struct.pack('<II', *x) for x in sts)),
                                  ns, blob(b''.join(struct.pack('<II', *x) for x in svs)))
            par = dm.parent[b]
            parent = newidx.get((par, side), bind)
            piv = place(struct.unpack_from('<3f', donor, o + 76), side)
            table += struct.pack('<iIhHI', -1, 0x200, parent, 0, 0) + empty + rot + scl + struct.pack('<3f', *piv)
    _relocate_array(data, 0, 0x2C, table, nb + sides * len(order))
    return first


def import_rigid(data: bytearray, cfg: Dict[str, Any]) -> str:
    """MODEL op m2.import_rigid: donor triangles under `bones` (a bone subtree of donor submesh
    `submesh`), moved by `offset`, each side pulled `inward` toward the midline, and with "mirror"
    a mirrored copy (y -> -y) of the same piece, all bound 100% to this model's key bone
    `bind_key`. Written over this model's vertices from `at` (the vertex count grows to cover them:
    the run past a sliced LOD skin is unused) and the bone appended to the bone lookup (0x78).
    I-392: the classic dragonspawngreater's spread wing, mirrored, on dragonspawn2's upper spine."""
    from lib.m2_ops import _relocate_array
    donor, tris, verts = _rigid_plan(cfg)
    m = _Model(bytes(data))
    bind = m.key.index(int(cfg['bind_key']))
    dx, dy, dz = (float(v) for v in cfg.get('offset', (0, 0, 0)))
    inward = float(cfg.get('inward', 0))
    dn, do = _arr(donor, 0x3C)
    nv, ov = _arr(data, 0x3C)
    at = int(cfg['at'])
    flags, suv = _strut_split(donor, tris, cfg)
    svs = sorted(suv)
    out = []
    for mirror in ((False, True) if cfg.get('mirror') else (False,)):
        for v in verts + svs:
            r = bytearray(donor[do + 48 * v:do + 48 * v + 48])
            if len(out) % (len(verts) + len(svs)) >= len(verts):
                struct.pack_into('<2f', r, 32, *suv[v])         # strut copy: a UV on the body skin
            x, y, z = struct.unpack_from('<3f', r, 0)
            y += dy
            y = y + inward if y < 0 else y - inward
            if mirror:
                y = -y
                nx, ny, nz = struct.unpack_from('<3f', r, 20)
                struct.pack_into('<3f', r, 20, nx, -ny, nz)
            struct.pack_into('<3f', r, 0, x + dx, y, z + dz)
            r[12:16] = bytes([255, 0, 0, 0])
            r[16:20] = bytes([bind, 0, 0, 0])
            out.append(bytes(r))
    if at + len(out) > 0x10000 or ov + 48 * (at + len(out)) > len(data):
        raise ValueError(f'm2.import_rigid: no room for {len(out)} vertices at {at}')
    conf = cfg.get('conform')
    if conf:
        # pieces on `bones` that land inside this model's body (vertices 0..`until`) are pushed out along
        # the nearest body vertex's normal to `margin` above the skin: a classic wing root runs down a
        # bulkier HD back (I-392: the user's stock comparison - the root goes into the lower back)
        nvb = int(conf.get('until', at))
        body = [struct.unpack_from('<3f', data, ov + 48 * i) + struct.unpack_from('<3f', data, ov + 48 * i + 20)
                for i in range(nvb)]
        cb = set(conf['bones'])
        _, order_ = _rig_plan(donor, {'bones': conf['bones']})
        cb = set(order_)
        dmm = _Model(donor)
        margin = float(conf.get('margin', 0.03))
        half_ = len(verts) + len(svs)
        moved = 0
        for i, r in enumerate(out):
            v = (verts + svs)[i % half_]
            if dmm.dom[v] not in cb:
                continue
            x, y, z = struct.unpack_from('<3f', r, 0)
            p = min(body, key=lambda b: (b[0] - x) ** 2 + (b[1] - y) ** 2 + (b[2] - z) ** 2)
            nx, ny, nz = p[3:]
            ln = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
            nx, ny, nz = nx / ln, ny / ln, nz / ln
            dpt = (x - p[0]) * nx + (y - p[1]) * ny + (z - p[2]) * nz
            if dpt < margin:
                k = margin - dpt
                rb = bytearray(r)
                struct.pack_into('<3f', rb, 0, x + nx * k, y + ny * k, z + nz * k)
                out[i] = bytes(rb)
                moved += 1
    extra = [bind]
    if cfg.get('rig'):
        # re-rig on copies of the donor's own bones (both sides), animated from the donor's sequences
        _, order = _rig_plan(donor, cfg)
        sides = 2 if cfg.get('mirror') else 1
        def place(pt, side):
            x, y, z = pt
            y += dy
            y = y + inward if y < 0 else y - inward
            return (x + dx, -y if side else y, z + dz)
        first = _add_rig_bones(data, donor, order, bind, sides, place, cfg.get('death_fold'))
        combo = [bind] + [first + i for i in range(sides * len(order))]
        half = len(verts) + len(svs)
        pos = {b: i for i, b in enumerate(order)}
        for i, r in enumerate(out):
            side = i // half
            v = (verts + svs)[i % half]
            rb = bytearray(r)
            w = donor[do + 48 * v + 12:do + 48 * v + 16]
            bi = donor[do + 48 * v + 16:do + 48 * v + 20]
            rb[12:16] = w
            rb[16:20] = bytes((first + side * len(order) + pos[x]) if x in pos else bind for x in bi)
            out[i] = bytes(rb)
        extra = combo
    data[ov + 48 * at:ov + 48 * (at + len(out))] = b''.join(out)
    if at + len(out) > nv:
        struct.pack_into('<I', data, 0x3C, at + len(out))
    nl, ol = _arr(data, 0x78)
    look = list(struct.unpack_from('<%dH' % nl, data, ol)) + extra
    _relocate_array(data, 0, 0x78, struct.pack('<%dH' % len(look), *look), len(look))
    return (f'import_rigid: {len(tris)} donor tris ({sum(flags)} strut) x{2 if cfg.get("mirror") else 1}, '
            f'{len(out)} vertices -> {at}.., bound to bone {bind}')


def _cap_loops(donor: bytes, tris, cap) -> List[tuple]:
    """cfg "cap": {"max_size": 0.6}: triangles closing each open boundary loop of the piece smaller than
    max_size across (the classic wing root's end, open where it sank into the classic body - hollow once
    it stands proud of an HD back, I-392); the membrane's outer edge is far larger and stays open. A fan
    from the loop's first vertex, wound to face away from the piece's centre."""
    if not cap:
        return []
    dm = _Model(donor)
    weld = lambda v: tuple(round(c, 4) for c in dm.pos[v])
    rep, edges = {}, collections.Counter()
    for t in tris:
        for v in t:
            rep.setdefault(weld(v), v)
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges[frozenset((weld(a), weld(b)))] += 1
    adj = collections.defaultdict(list)
    for e, c in edges.items():
        if c == 1 and len(e) == 2:
            a, b = tuple(e)
            adj[a].append(b)
            adj[b].append(a)
    allp = [dm.pos[v] for t in tris for v in t]
    centre = [sum(p[i] for p in allp) / len(allp) for i in range(3)]
    # walk unused boundary edges: two loops can share a vertex (a figure-eight on the classic root end).
    # Start at the shared vertex so each walk closes on it; started elsewhere, a walk ran through it
    # into the other loop and fanned one self-crossing loop (spiky, half-open cap)
    used, out = set(), []
    loops = []
    for start in sorted(adj, key=lambda p: -len(adj[p])):
        for first in adj[start]:
            if frozenset((start, first)) in used:
                continue
            loop, cur = [start], first
            used.add(frozenset((start, first)))
            while cur != start:
                loop.append(cur)
                nxt = next((x for x in adj[cur] if frozenset((cur, x)) not in used), None)
                if nxt is None:
                    break
                used.add(frozenset((cur, nxt)))
                cur = nxt
            if cur == start:
                loops.append(loop)
    for loop in loops:
        size = max(max(p[i] for p in loop) - min(p[i] for p in loop) for i in range(3))
        if len(loop) < 3 or size > float(cap.get('max_size', 0.6)):
            continue
        lc = [sum(p[i] for p in loop) / len(loop) for i in range(3)]
        out_dir = [lc[i] - centre[i] for i in range(3)]
        for k in range(1, len(loop) - 1):
            a, b, c = loop[0], loop[k], loop[k + 1]
            u = [b[i] - a[i] for i in range(3)]; w = [c[i] - a[i] for i in range(3)]
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            tri = (rep[a], rep[b], rep[c])
            if sum(n[i] * out_dir[i] for i in range(3)) < 0:
                tri = (tri[0], tri[2], tri[1])
            out.append(tri)
    return out


def _fill_tris(donor: bytes, tris, cap) -> List[tuple]:
    """cfg "cap": {"fill": [[p, p, p], ...]}: extra membrane triangles between donor vertices given by
    position (donor model space, nearest within 0.005), wound like the piece triangle sharing their
    first edge. I-392: the classic wing's trailing-edge notch between the root and the first finger
    sat inside the classic body; on the HD back it showed as a forked gap at the root."""
    if not cap or not cap.get('fill'):
        return []
    dm = _Model(donor)
    vs = {v for t in tris for v in t}
    def find(p):
        v = min(vs, key=lambda v: sum((dm.pos[v][i] - p[i]) ** 2 for i in range(3)))
        if sum((dm.pos[v][i] - p[i]) ** 2 for i in range(3)) > 0.005 ** 2:
            raise ValueError(f'skin.import_rigid: cap fill: no piece vertex at {p}')
        return v
    weld = lambda v: tuple(round(c, 4) for c in dm.pos[v])
    out = []
    for tri in cap['fill']:
        a, b, c = (find(p) for p in tri)
        wa, wb = weld(a), weld(b)
        for t in tris:
            w = [weld(v) for v in t]
            if wa in w and wb in w:
                # the neighbour runs a->b: this triangle must run b->a
                if (w.index(wb) - w.index(wa)) % 3 == 1:
                    a, b = b, a
                break
        out.append((a, b, c))
    return out


def _op_import_rigid(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    donor, tris, verts = _rigid_plan(cfg)
    flags, suv = _strut_split(donor, tris, cfg)
    svs = sorted(suv)
    rank = {v: i for i, v in enumerate(verts)}
    srank = {v: len(verts) + i for i, v in enumerate(svs)}
    n, at = len(verts) + len(svs), int(cfg['at'])
    sides = 2 if cfg.get('mirror') else 1
    m = _Model(model)
    bind = m.key.index(int(cfg['bind_key']))
    nl, ol = _arr(model, 0x78)
    rig = bool(cfg.get('rig'))
    if rig:
        dm_, order = _rig_plan(donor, cfg)
        first = _arr(model, 0x2C)[0] - sides * len(order)
        want = [bind] + [first + i for i in range(sides * len(order))]
    else:
        want = [bind]
    nbones = len(want)
    tail = list(struct.unpack_from('<%dH' % nbones, model, ol + 2 * (nl - nbones)))
    if tail != want:
        raise ValueError(f'skin.import_rigid: the bone lookup ends {tail}, not {want} (the .M2 needs m2.import_rigid)')
    nstart = len(sk.lookup)
    sk.lookup += list(range(at, at + n * sides))
    # props index this piece's combo: [bind] + side 0 bones + side 1 bones
    if rig:
        dn_, do_ = _arr(donor, 0x3C)
        pos = {b: i for i, b in enumerate(order)}
        props = b''
        for side in range(sides):
            for v in verts + svs:
                bi = donor[do_ + 48 * v + 16:do_ + 48 * v + 20]
                props += bytes((1 + side * len(order) + pos[x]) if x in pos else 0 for x in bi)
        sk.props += props
    else:
        sk.props += bytes(4 * n * sides)
    caps = _cap_loops(donor, tris, cfg.get('cap'))
    fills = _fill_tris(donor, tris, cfg.get('cap'))
    # placing / conforming can fold a triangle over (neighbours pushed out by different amounts):
    # compare its facing as placed (side 0 in the model) with the donor's and re-wind a flipped one
    dmd = _Model(donor)
    nvm, ovm = _arr(model, 0x3C)
    placed = lambda v: struct.unpack_from('<3f', model, ovm + 48 * (at + rank[v]))
    def _n(a, b, c):
        u = [b[i] - a[i] for i in range(3)]; w = [c[i] - a[i] for i in range(3)]
        return (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    fixed = []
    for t in tris:
        n0, n1 = _n(*[dmd.pos[v] for v in t]), _n(*[placed(v) for v in t])
        fixed.append((t[0], t[2], t[1]) if sum(n0[i] * n1[i] for i in range(3)) < 0 else t)
    rewound = sum(1 for a, b in zip(tris, fixed) if a != b)
    idx, sidx = [], []
    for t, f in zip(fixed + caps + fills, flags + [True] * len(caps) + [False] * len(fills)):
        a, b, c = (nstart + (srank if f and v in srank else rank)[v] for v in t)
        dst = sidx if f else idx
        dst += [a, b, c]
        if sides == 2:
            dst += [a + n, c + n, b + n]          # mirrored copy: winding flipped
    base = bytearray(sk.subs[0])
    istart = len(sk.idx)                          # one index range shared by every variant (submesh starts are u16)
    if istart + len(idx) > 0xFFFF:
        raise ValueError('skin.import_rigid: index start past 65535')
    sk.idx += idx + sidx
    st = cfg.get('strut') or {}

    def add(gid, start, count, texcombo):
        f = list(struct.unpack_from('<10H', base))
        f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8], f[9] = (gid, 0, nstart, n * sides, start, count, nbones,
                                                                      nl - nbones, 4 if rig else 1, bind)
        raw = bytearray(base)
        struct.pack_into('<10H', raw, 0, *f)
        sk.subs.append(raw)
        si = len(sk.subs) - 1
        sk.batches.append(bytearray(struct.pack('<BbHHHhHHHHHHH', 16, 0, 0, si, si, -1, int(cfg['material']), 0, 1,
                                                int(texcombo), 0, 0, 0)))
    for var in cfg['variants']:
        add(int(var['id']), istart, len(idx), var['texcombo'])
        if sidx:
            add(int(var['id']), istart + len(idx), len(sidx), st.get('texcombo', 0))   # strut: the body skin
    return (f'import_rigid: {len(idx) // 3} membrane + {len(sidx) // 3} strut tris as {[v["id"] for v in cfg["variants"]]}'
            + (f', {rewound} folded triangle(s) re-wound' if rewound else ''))


_BATCH = ('flags', 'priority', 'shader', 'skin', 'geoset', 'color', 'material', 'layer', 'textures', 'texcombo',
          'coord', 'weight', 'transform')


def _op_batch_set(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    # "set": fields changed in place; "replace": each matching batch becomes one batch per entry
    match = cfg.get('match') or {}
    news = cfg['replace'] if 'replace' in cfg else [cfg['set']]
    out, n = [], 0
    for b in sk.batches:
        f = dict(zip(_BATCH, struct.unpack_from('<BbHHHhHHHHHHH', b, 0)))
        if not all(f[k] == v for k, v in match.items()):
            out.append(b)
            continue
        n += 1
        for new in news:
            g = dict(f, **new)
            out.append(bytearray(struct.pack('<BbHHHhHHHHHHH', *(g[k] for k in _BATCH))) + b[24:])
    sk.batches = out
    return f'batch.set: {n} batches {match} -> {news}'


# ---- m2.graft / skin.graft (F-230 facial geometry): retail pieces on the same rig ---------------------------------
def _retail_bytes(fdid: int, sha: str = None) -> bytes:
    import hashlib
    from lib import retail
    # A pinned graft keeps the donor bytes it was made from (retail_cache/pins/<sha256>): a retail store update
    # replaces the file at that FileDataID (12.1.5 -> 12.1.7 changed draeneimale_hd, 1005887, ACI-490), and the
    # graft must still rebuild the exact shipped file.
    pin = retail.CACHE / 'pins' / sha if sha else None
    if pin is not None and pin.is_file():
        return pin.read_bytes()
    b = retail.fetch(int(fdid))
    if not b:
        raise ValueError(f'graft: retail file {fdid} not available (zep model retail-casc)')
    if sha and hashlib.sha256(b).hexdigest() != sha:
        raise ValueError(f'graft: retail file {fdid} changed (sha256 {hashlib.sha256(b).hexdigest()}), '
                         f'expected {sha}: fetch the pinned build into {pin} (wago.tools casc/<fdid>?version=<old '
                         f'build>), or re-check the graft and re-pin')
    if pin is not None:
        pin.parent.mkdir(parents=True, exist_ok=True)
        pin.write_bytes(b)
    return b


def _md20(b: bytes) -> bytes:
    if b[:4] != b'MD21':
        return b
    o = 0
    while o + 8 <= len(b):
        t, n = b[o:o + 4], struct.unpack_from('<I', b, o + 4)[0]
        if t == b'MD21':
            return b[o + 8:o + 8 + n]
        o += 8 + n
    raise ValueError('MD21 without its MD21 chunk')


def _chunk(b: bytes, tag: bytes) -> bytes:
    o = 0
    while o + 8 <= len(b):
        t, n = b[o:o + 4], struct.unpack_from('<I', b, o + 4)[0]
        if t == tag:
            return b[o + 8:o + 8 + n]
        o += 8 + n
    return b''


def _bones_of(blob: bytes, at: int) -> List[tuple]:
    """(key, parent, pivot) per bone of an M2Array of 88-byte bones whose header sits at blob[at]."""
    n, o = _arr(blob, at)
    return [(struct.unpack_from('<i', blob, o + 88 * i)[0], struct.unpack_from('<h', blob, o + 88 * i + 8)[0],
             struct.unpack_from('<3f', blob, o + 88 * i + 76)) for i in range(n)]


def _key_of(bones, b):
    for _ in range(len(bones)):
        if b < 0:
            return -1
        if bones[b][0] >= 0:
            return bones[b][0]
        b = bones[b][1]
    return -1


def _donor_sub_textypes(dm: bytes, dsk: '_Skin') -> Dict[int, set]:
    """donor submesh -> the texture types its batches draw"""
    nt, ot = _arr(dm, 0x50)
    nl, ol = _arr(dm, 0x80)
    look = struct.unpack_from('<%dh' % nl, dm, ol)
    out: Dict[int, set] = {}
    for b in dsk.batches:
        f = struct.unpack_from('<BbHHHhHHHHHHH', b)
        for x in range(f[8]):
            if f[9] + x < nl and 0 <= look[f[9] + x] < nt:
                out.setdefault(f[3], set()).add(struct.unpack_from('<I', dm, ot + 16 * look[f[9] + x])[0])
    return out


def _donor_sub_blends(dm: bytes, dsk: '_Skin') -> Dict[int, set]:
    """donor submesh -> the blend modes of its batches"""
    _n, om = _arr(dm, 0x70)
    out: Dict[int, set] = {}
    for b in dsk.batches:
        f = struct.unpack_from('<BbHHHhHHHHHHH', b)
        out.setdefault(f[3], set()).add(struct.unpack_from('<H', dm, om + 4 * f[6] + 2)[0])
    return out


def _graft_plan(model: bytes, cfg: Dict[str, Any]):
    """Shared by m2.graft and skin.graft so both lay out alike. -> dict: donor md20 + skin, the donor submeshes per
    graft entry, each entry's sorted donor vertices, the donor->model bone map, each entry's bone combo."""
    raw = _retail_bytes(cfg['donor_fdid'], cfg.get('donor_sha256'))
    dm = _md20(raw)
    dsk = _Skin(_retail_bytes(cfg['donor_skin_fdid'], cfg.get('donor_skin_sha256')))
    if cfg.get('skel_fdid'):
        sk = _retail_bytes(cfg['skel_fdid'], cfg.get('skel_sha256'))
        b1 = _chunk(sk, b'SKB1')
        dbones = _bones_of(b1, 0)
    else:
        dbones = _bones_of(dm, 0x2C)
    mbones = _bones_of(model, 0x2C)
    tol = float(cfg.get('pivot_tolerance', 1e-4))
    nv, ov = _arr(dm, 0x3C)

    sc = float(cfg.get('scale', 1.0))   # the donor is our rig scaled (retail tauren 27/20, gnome 23/20 of ours)

    fixed = {int(k): int(v) for k, v in (cfg.get('bone_map') or {}).items()}

    def twin(b):
        if b in fixed:
            return fixed[b]
        p = tuple(x * sc for x in dbones[b][2])
        c = [j for j, mb in enumerate(mbones) if sum((p[i] - mb[2][i]) ** 2 for i in range(3)) < tol * tol]
        if not c and cfg.get('bone_fallback') and dbones[b][1] >= 0:
            return twin(dbones[b][1])       # a donor-only bone (retail brow bones): its vertices ride the parent's twin
        if not c:
            raise ValueError(f'graft: donor bone {b} (key {_key_of(dbones, b)}) has no twin in the model')
        same = [j for j in c if _key_of(mbones, j) == _key_of(dbones, b)]
        return min(same or c, key=lambda j: abs(j - b))
    bmap = {}
    entries = []
    types = _donor_sub_textypes(dm, dsk)
    tt = cfg.get('tex_types') or []
    for src, dst in cfg['geosets']:
        allowed = set(tt.get(str(dst), tt.get('default', [])) if isinstance(tt, dict) else tt)
        subs = [j for j in range(len(dsk.subs)) if dsk.sub(j)['id'] == int(src)]
        if not subs:
            raise ValueError(f'graft: donor has no geoset {src}')
        if allowed:     # only the donor submeshes drawing these texture types (hair 6): skin / jewellery parts stay out
            subs = [j for j in subs if types.get(j) and types[j] <= allowed]
            if not subs:
                raise ValueError(f'graft: donor geoset {src} has no submesh drawing only {sorted(allowed)}')
        verts = set()
        for j in subs:
            u = dsk.sub(j)
            for t in range(u['istart'], u['istart'] + u['icount']):
                verts.add(dsk.lookup[dsk.idx[t]] + dsk.x2c)
        verts = sorted(verts)
        bones = set()
        for v in verts:
            w = dm[ov + 48 * v + 12:ov + 48 * v + 16]
            bi = dm[ov + 48 * v + 16:ov + 48 * v + 20]
            for k in range(4):
                if w[k]:
                    if bi[k] not in bmap:
                        bmap[bi[k]] = twin(bi[k])
                    bones.add(bmap[bi[k]])
        entries.append(dict(src=int(src), dst=int(dst), subs=subs, verts=verts, combo=sorted(bones)))
    return dict(dm=dm, dsk=dsk, ov=ov, bmap=bmap, entries=entries)


def _graft_uv(u: float, cfg: Dict[str, Any], dst: int = 0) -> float:
    uv = cfg.get('uv') or {}
    if 'by' in uv:          # {"by": {"<our_id or group>": {...}}, ...defaults}: a texture other than the hair's
        uv = uv['by'].get(str(dst), uv['by'].get(str(dst // 100), uv))
    if u >= float(uv.get('u_from', -1e9)):
        return u * float(uv.get('u_scale', 1.0)) + float(uv.get('u_offset', 0.0))
    return u


def _drop_tail(data: bytearray, header_at: int, stride: int) -> None:
    """Cut the array at header_at off the file when nothing but padding follows it (the caller has read it and
    writes it again)."""
    n, o = _arr(data, header_at)
    if n and 0 <= len(data) - (o + stride * n) < 16 and not any(data[o + stride * n:]):
        del data[o:]


def graft_model(data: bytearray, cfg: Dict[str, Any]) -> str:
    """MODEL op m2.graft: see skin.graft. "reuse_tail": true writes the vertices over the copy an earlier graft left
    at the end of the file (each graft writes the whole array again: three of them doubled the model, ACF-230G)."""
    from lib.m2_ops import _relocate_array
    if bytes(data[:4]) != b'MD20' or struct.unpack_from('<I', data, 4)[0] != 264:
        raise ValueError('m2.graft: model is not a WotLK MD20 v264')
    nv, ov = _arr(data, 0x3C)
    nl, ol = _arr(data, 0x78)
    if nv != int(cfg['expect_vertices']) or nl != int(cfg['expect_bone_lookup']):
        raise ValueError(f"m2.graft: model has {nv} vertices / {nl} bone lookups, expected "
                         f"{cfg['expect_vertices']} / {cfg['expect_bone_lookup']} - refusing")
    plan = _graft_plan(bytes(data), cfg)
    dm, dov, bmap = plan['dm'], plan['ov'], plan['bmap']
    verts = bytearray(data[ov:ov + 48 * nv])
    look = list(struct.unpack_from('<%dH' % nl, data, ol))
    for e in plan['entries']:
        for v in e['verts']:
            r = bytearray(dm[dov + 48 * v:dov + 48 * v + 48])
            r[16:20] = bytes(bmap[r[16 + k]] if r[12 + k] else 0 for k in range(4))
            if 'scale' in cfg:
                struct.pack_into('<3f', r, 0, *(x * float(cfg['scale']) for x in struct.unpack_from('<3f', r, 0)))
            u, w = struct.unpack_from('<2f', r, 32)
            w += float(((cfg.get('uv') or {}).get('v_add') or {}).get(str(e['dst']), 0.0))
            struct.pack_into('<2f', r, 32, _graft_uv(u, cfg, e['dst']), w)
            verts += r
        look += e['combo']
    if len(verts) // 48 > 0x10000:
        raise ValueError('m2.graft: more than 65,536 vertices')
    if cfg.get('reuse_tail'):
        _drop_tail(data, 0x78, 2)       # a graft before this one wrote the vertices, then the lookup, at the end
        _drop_tail(data, 0x3C, 48)
    _relocate_array(data, 0, 0x3C, bytes(verts), len(verts) // 48)
    _relocate_array(data, 0, 0x78, struct.pack('<%dH' % len(look), *look), len(look))
    return (f'graft: {len(plan["entries"])} donor geosets, vertices {nv} -> {len(verts) // 48}, '
            f'bone lookup {nl} -> {len(look)}')


def _graft_at(model: bytes, plan: Dict[str, Any], cfg: Dict[str, Any], base_v: int) -> bool:
    """The first and last vertex of every grafted geoset stand in the model from base_v on."""
    _, ov = _arr(model, 0x3C)
    sc, at = float(cfg.get('scale', 1.0)), base_v
    for e in plan['entries']:
        for i in (0, len(e['verts']) - 1):
            want = struct.unpack_from('<3f', plan['dm'], plan['ov'] + 48 * e['verts'][i])
            have = struct.unpack_from('<3f', model, ov + 48 * (at + i))
            if any(abs(a * sc - b) > 1e-5 for a, b in zip(want, have)):
                return False
        at += len(e['verts'])
    return True


def _op_graft(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.graft {"donor_fdid", "donor_sha256", "donor_skin_fdid", "donor_skin_sha256", "skel_fdid", "skel_sha256",
    "geosets": [[donor_id, our_id], ...], "template": 102 | {"<our_id or group>": geoset, "default": geoset},
    "uv": {"u_from", "u_scale", "u_offset", "v_add": {"<our_id>": dv} (slide a piece down the hair strands: tone)}, "scale": s (donor = our rig scaled by 1/s), "bone_fallback": true (a donor-only bone rides its parent's twin),
    "bone_map": {"<donor bone>": our bone} (a model with the same rest pose but its own bones: pairs read off vertices
    both rigs share; wins over the pivot twin),
    "batch": {"<our_id or group>": {"texcombo": n, "material": n}} (the cloned batches draw another texture),
    "tex_types": [6] | {"<our_id>": [6, 20], "default": [6]} (only donor submeshes drawing these texture types),
    "expect_vertices": n, "expect_bone_lookup": n}
    Retail pieces (F-230 facial hair) on a model of the SAME rig: the model op m2.graft appends the donor geosets'
    vertices (bones mapped by pivot twin, UVs mapped to our texture layout) and one bone combo per geoset; this
    op appends their triangles as new submeshes (id our_id) drawing like our `template` geoset's batches. Works on
    every LOD skin. Pass the model before or after its m2.graft (and any later ones): the new vertices start at
    expect_vertices. "template" and "batch" also take "blend<n>": the donor submeshes drawn with that blend mode
    (retail eyewear: lenses 1, metal 0), looked up before the texture type."""
    if not model:
        raise ValueError('skin.graft needs its model')
    mb = bytes(model)
    nv, _ = _arr(mb, 0x3C)
    nl, _ = _arr(mb, 0x78)
    base_v, base_l = int(cfg['expect_vertices']), int(cfg['expect_bone_lookup'])
    if (nv, nl) != (base_v, base_l):
        # the model already carries its m2.graft: check from the base counts on
        pass
    plan = _graft_plan(mb, cfg)
    dsk = plan['dsk']
    dtypes = _donor_sub_textypes(plan['dm'], dsk)
    dblend = _donor_sub_blends(plan['dm'], dsk)

    def pick(table, dst, j):
        """a per-graft map's entry: by the donor submesh's texture type ("tex0" = its jewellery texture), then by
        our destination id, then by group, then the "default" entry"""
        if not isinstance(table, dict):
            return table
        for n in sorted(dblend.get(j, ())):
            if f'blend{n}' in table:
                return table[f'blend{n}']
        for t in sorted(dtypes.get(j, ())):
            if f'tex{t}' in table:
                return table[f'tex{t}']
        return table.get(str(dst), table.get(str(dst // 100), table.get('default')))

    def template_batches(dst, j):
        """our batches the grafted geoset draws like: "template" = a geoset id, or a map (see pick); the first
        submesh with that id lends its batches"""
        t = pick(cfg['template'], dst, j)
        tm = [j for j in range(len(sk.subs)) if sk.sub(j)['id'] == int(t)]
        if not tm:
            raise ValueError(f'skin.graft: no template submesh {t}')
        return [bytearray(b) for b in sk.batches if struct.unpack_from('<H', b, 4)[0] == tm[0]]
    added_v = sum(len(e['verts']) for e in plan['entries'])
    added_l = sum(len(e['combo']) for e in plan['entries'])
    if (nv, nl) != (base_v, base_l):
        # the finished model: this graft's vertices and bone combos must sit where it put them (more may follow)
        combos = [b for e in plan['entries'] for b in e['combo']]
        if nv < base_v + added_v or nl < base_l + added_l or \
                list(struct.unpack_from('<%dH' % added_l, mb, _arr(mb, 0x78)[1] + 2 * base_l)) != combos or \
                not _graft_at(mb, plan, cfg, base_v):
            raise ValueError(f'skin.graft: model has {nv} vertices / {nl} bone lookups: neither the base nor the grafted model')
    vbase, cstart = base_v, base_l
    dm, dov = plan['dm'], plan['ov']
    made = []
    for e in plan['entries']:
        rank = {v: i for i, v in enumerate(e['verts'])}
        combo = e['combo']
        lstart = len(sk.lookup)
        if lstart + len(e['verts']) > 0x10000:
            raise ValueError('skin.graft: vertex lookup past 65,536')
        for v in e['verts']:
            sk.lookup.append(vbase + rank[v])
            w = dm[dov + 48 * v + 12:dov + 48 * v + 16]
            bi = dm[dov + 48 * v + 16:dov + 48 * v + 20]
            sk.props += bytes(combo.index(plan['bmap'][bi[k]]) if w[k] else 0 for k in range(4))
        for j in e['subs']:
            u = dsk.sub(j)
            tri = [lstart + rank[dsk.lookup[dsk.idx[t]] + dsk.x2c] for t in range(u['istart'], u['istart'] + u['icount'])]
            istart = len(sk.idx)
            sk.idx += tri
            raw = bytearray(dsk.subs[j])
            f = struct.unpack_from('<10H', raw)
            infl = max(sum(1 for k in range(4) if dm[dov + 48 * v + 12 + k]) for v in e['verts'])
            root = plan['bmap'].get(f[9], combo[0])
            struct.pack_into('<10H', raw, 0, e['dst'], istart >> 16, lstart, len(e['verts']), istart & 0xFFFF,
                             len(tri), len(combo), cstart, infl, root)
            sk.subs.append(raw)
            si = len(sk.subs) - 1
            bo = pick(cfg.get('batch') or {}, e['dst'], j) or {}
            for b in template_batches(e['dst'], j):
                nb = bytearray(b)
                struct.pack_into('<HH', nb, 4, si, si)
                if 'texcombo' in bo:        # a texture of its own (m2.texture.add + m2.texlookup.set before the graft)
                    struct.pack_into('<HH', nb, 14, 1, int(bo['texcombo']))
                if 'material' in bo:
                    struct.pack_into('<H', nb, 10, int(bo['material']))
                sk.batches.append(nb)
        made.append(f"{e['src']}->{e['dst']}:{len(e['verts'])}v")
        vbase += len(e['verts'])
        cstart += len(combo)
    return 'graft: ' + ' '.join(made)


def _op_geoset_cut(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.geoset.cut: see the module doc. Rebuilds the submesh and batch arrays; appends vertex lookups."""
    _n, ov = _arr(model, 0x3C)
    nt, ot = _arr(model, 0x50)
    nl, ol = _arr(model, 0x80)
    look = struct.unpack_from('<%dh' % nl, model, ol)
    want = int(cfg['from'])
    by_sub = collections.defaultdict(list)
    for b in sk.batches:
        by_sub[struct.unpack_from('<H', b, 4)[0]].append(b)

    def draws(j):
        t = look[struct.unpack_from('<H', by_sub[j][0], 16)[0]] if by_sub[j] else -1
        return struct.unpack_from('<I', model, ot + 16 * t)[0] if 0 <= t < nt else -1

    def part(tri):
        p = [struct.unpack_from('<3f', model, ov + 48 * sk.lookup[v]) for v in tri]
        x, y, z = (sum(q[k] for q in p) / 3 for k in range(3))
        for r in cfg['rules']:
            a, b, c, d = r.get('plane') or (0, 0, 0, 0)
            if a * x + b * abs(y) + c * z >= d:
                return int(r['to'])
        raise ValueError('geoset.cut: the last rule needs no plane')
    subs, batches, made = [], [], collections.Counter()
    order = {id(b): n for n, b in enumerate(sk.batches)}
    for j, raw in enumerate(sk.subs):
        s = sk.sub(j)
        if s['id'] != want or draws(j) != int(cfg['tex_type']):
            new = [raw]
        else:
            parts = collections.defaultdict(list)
            for t in range(s['istart'], s['istart'] + s['icount'], 3):
                tri = sk.idx[t:t + 3]
                parts[part(tri)].append(tri)
            new, at = [], s['istart']
            for gid in sorted(parts):
                # its own vertex run (a client draws a submesh's whole run), its triangles inside the source's range
                old = sorted({v for tri in parts[gid] for v in tri})
                rank = {v: len(sk.lookup) + i for i, v in enumerate(old)}
                sk.lookup += [sk.lookup[v] for v in old]
                sk.props += b''.join(sk.props[4 * v:4 * v + 4] for v in old)
                flat = [rank[v] for tri in parts[gid] for v in tri]
                nr = bytearray(raw)
                f = list(struct.unpack_from('<10H', raw))
                f[:6] = gid, at >> 16, rank[old[0]], len(old), at & 0xFFFF, len(flat)
                struct.pack_into('<10H', nr, 0, *f)
                new.append((nr, flat, at))
                made[gid] += len(flat) // 3
                at += len(flat)
            for _nr, flat, a in new:
                sk.idx[a:a + len(flat)] = flat
            new = [n[0] for n in new]
        for nr in new:
            subs.append(nr)
            for b in by_sub[j]:
                nb = bytearray(b)
                mirror = struct.unpack_from('<H', b, 6)[0] == j
                struct.pack_into('<H', nb, 4, len(subs) - 1)
                if mirror:
                    struct.pack_into('<H', nb, 6, len(subs) - 1)
                batches.append((order[id(b)], len(subs), nb))
    if not made:
        raise ValueError(f'geoset.cut: no submesh {want} draws texture type {cfg["tex_type"]}')
    if len(sk.lookup) > 0x10000:
        raise ValueError('geoset.cut: vertex lookup past 65,536')
    sk.subs, sk.batches = subs, [b for _o, _s, b in sorted(batches, key=lambda q: q[:2])]
    return 'geoset.cut: ' + ' '.join(f'{want}->{k}:{v}' for k, v in sorted(made.items()))


def _op_submesh_vertex_count(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """skin.submesh.vertex_count: see the module doc. Only edits vertexCount (in place in sk.subs)."""
    out = []
    starts = sorted({struct.unpack_from('<H', raw, 4)[0] for raw in sk.subs} | {len(sk.lookup)})
    for j in cfg['submeshes']:
        if not 0 <= int(j) < len(sk.subs):
            raise ValueError(f'skin.submesh.vertex_count: submesh {j} but the skin has {len(sk.subs)}')
        raw, s = sk.subs[int(j)], sk.sub(int(j))
        vstart, vcount = struct.unpack_from('<2H', raw, 4)
        tri = sk.idx[s['istart']:s['istart'] + s['icount']]
        if vcount or not tri:
            raise ValueError(f'skin.submesh.vertex_count: submesh {j} has {vcount} vertices, {len(tri)} indices - refusing')
        nxt = next((x for x in starts if x > vstart), None)
        if min(tri) != vstart or max(tri) + 1 != nxt:
            raise ValueError(f'skin.submesh.vertex_count: submesh {j} draws vertices {min(tri)}..{max(tri)}, '
                             f'not {vstart}..{nxt} (exclusive) - refusing')
        struct.pack_into('<H', raw, 6, nxt - vstart)
        out.append(f'#{j} 0->{nxt - vstart}')
    return 'submesh.vertex_count: ' + ', '.join(out)


def _op_triangles_add(sk: _Skin, model: bytes, cfg: Dict[str, Any]) -> str:
    """Add triangles between vertices a submesh already uses: {submesh, expect_id, tris: [[a, b, c], ...]} with MODEL
    vertex numbers.

    ACF-049: closes T-junctions. Where one side of a seam has a vertex in the middle of the other side's edge, the two
    meet in the bind pose and part by a hair when the bones move, and the sky shows through. A flat triangle (edge
    start, middle, edge end) fills that; give both windings, because it can open to either side. The triangles go to
    the end of the submesh's own index range, so the later ranges move and no bone palette changes.
    """
    j = int(cfg['submesh'])
    if j >= len(sk.subs) or sk.sub(j)['id'] != int(cfg['expect_id']):
        raise ValueError(f'skin.triangles.add: submesh {j} is not geoset {cfg["expect_id"]} - refusing')
    s = sk.sub(j)
    end = s['istart'] + s['icount']
    local = {sk.lookup[i]: i for i in sk.idx[s['istart']:end]}
    try:
        add = [local[int(v)] for t in cfg['tris'] for v in t]
    except KeyError as e:
        raise ValueError(f'skin.triangles.add: submesh {j} does not use vertex {e} - refusing')
    if s['icount'] + len(add) > 0xFFFF:
        raise ValueError(f'skin.triangles.add: submesh {j} would hold more than 65535 indices')
    sk.idx[end:end] = add
    for k, raw in enumerate(sk.subs):
        start = sk.sub(k)['istart']
        if k != j and start >= end:
            struct.pack_into('<H', raw, 2, (start + len(add)) >> 16)
            struct.pack_into('<H', raw, 8, (start + len(add)) & 0xFFFF)
        elif k != j and start + sk.sub(k)['icount'] > s['istart'] and start < end and sk.sub(k)['icount']:
            raise ValueError(f'skin.triangles.add: submesh {k} shares the index range of {j} - refusing')
    struct.pack_into('<H', sk.subs[j], 10, s['icount'] + len(add))
    return f'triangles.add: {len(add) // 3} in submesh {j}'


OPS = {
    'skin.submesh.vertex_count': _op_submesh_vertex_count,
    'skin.graft': _op_graft,
    'skin.overlay': _op_overlay,
    'skin.lod_rebase': _op_lod_rebase,
    'skin.geoset.split': _op_geoset_split,
    'skin.uv_split': _op_uv_split,
    'skin.import': _op_import,
    'skin.import_rigid': _op_import_rigid,
    'skin.geoset.remap': _op_geoset_remap,
    'skin.geoset.copy': _op_geoset_copy,
    'skin.geoset.relabel': _op_geoset_relabel,
    'skin.geoset.island_split': _op_geoset_island_split,
    'skin.batch.set': _op_batch_set,
    'skin.triangles.add': _op_triangles_add,
    'skin.geoset.cut': _op_geoset_cut,
}


def apply_ops_bytes(skin: bytes, model: bytes, ops: List[Dict[str, Any]]) -> Tuple[bytes, List[str]]:
    sk = _Skin(skin)
    log = []
    for cfg in ops:
        fn = OPS.get(cfg.get('op'))
        if fn is None:
            raise ValueError(f'unknown skin op {cfg.get("op")!r} (known: {", ".join(OPS)})')
        log.append(fn(sk, model, cfg))
    if ops and all(cfg.get('op') in _IN_PLACE for cfg in ops):
        # nothing changed the skin's arrays: write the submeshes back where they were, keep every other byte
        out = bytearray(skin)
        n, o = _arr(skin, 28)
        if len(sk.subs) != n:
            raise ValueError('in-place skin ops changed the submesh count')
        for j, raw in enumerate(sk.subs):
            out[o + 48 * j:o + 48 * j + 48] = raw
        return bytes(out), log
    return sk.pack(), log


# ops that only rewrite submesh records in place: a recipe made only of these keeps the donor's layout
_IN_PLACE = {'skin.geoset.relabel', 'skin.submesh.vertex_count'}
