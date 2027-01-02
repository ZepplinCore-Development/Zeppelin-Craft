"""ACF-230: rings, piercings and beard bands of the player models keep one colour on every skin.

The HD character models draw this jewellery from the skin's `_Extra` texture (M2 texture type 8, CharSections section 0
texture_2), and the packs paint it gold on some skins and silver, black, red or green on others: the ring changed with
the skin colour. Here the ring triangles move to a texture of their own: one fixed file (type 0), the stock `_Extra`
of skin colour 0, which ships already. Skin, ears, fur and teeth stay on the skin's `_Extra`.

  m2    m2.texture.add (type 0, the fixed file) + m2.texlookup.set (one combo more, at the end)
  skin  skin.uv_split per `_Extra` combo, limited to `geosets`: the triangles in `boxes` / `polys` go to the new combo

Draenei bands are painted on the tendrils and the triangles do not follow their edge, so a cut leaves a fringe of blue
skin: there the band is drawn a second time over the skin (`overlay`) with a texture that is transparent everywhere
else, <Race><Sex>_Bands.blp (zep-skin-expansion, PATCH-L; band_texture() makes it from colour 0's `_Extra`).

  skin  skin.overlay on every `_Extra` submesh in `geosets` with a triangle inside `polys`

The ops are appended to the model's recipe (zep-hd-curated curate_transforms.json + manifest entry, mod-worgoblin
model_transforms.json), so they run after the grafts and relabels, on what ships today. `zep model ring-texture`.
Not here, because their rings do not follow the skin: human, gnome, goblin and dwarf female (hair texture, the same
metal on every hair colour), undead (own texture), orc male nose rings and dwarf male nose rings (own texture).
"""
import hashlib
import json
import struct
from pathlib import Path
from typing import Dict, List, Tuple

CRAFT = Path(__file__).resolve().parents[2]
CURATED = CRAFT / 'zpaks' / 'zep-hd-curated'
WORGOBLIN = CRAFT / 'zpaks' / 'mod-worgoblin'
MARK = 'ACF-230 rings'

HAIR = list(range(1, 21))
FACIAL = list(range(101, 400)) + list(range(1400, 1700))
ALL = [[0.0, 0.0, 1.01, 1.01]]


def _quad(u0, v0, u1, v1):
    return [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]


# folder/sex -> what moves. geosets: submesh ids looked at; boxes: UV boxes an island's centroid lies in (whole pieces);
# polys: UV polygons a triangle's centroid lies in (a band painted on a tendril: the mesh has edge loops along it).
# Hair ties that use the same patch as the beard rings move with them, or the two would differ on one head.
RINGS = {
    'Orc/Male': dict(geosets=HAIR + FACIAL, boxes=ALL),
    'Orc/Female': dict(geosets=HAIR + FACIAL, boxes=ALL),
    'Dwarf/Male': dict(geosets=HAIR + FACIAL, boxes=ALL),
    'BloodElf/Female': dict(geosets=FACIAL, boxes=ALL),
    'Troll/Female': dict(geosets=[702], boxes=[[0.0, 0.30, 0.18, 0.35]]),
    'Tauren/Male': dict(geosets=HAIR + FACIAL, boxes=[[0.0, 0.0, 0.26, 0.63]]),
    'Tauren/Female': dict(geosets=HAIR + FACIAL, boxes=[[0.0, 0.0, 0.26, 0.63]]),
    'Draenei/Male': dict(geosets=[0] + HAIR + FACIAL, overlay=True,
                         polys=[_quad(-0.01, 0.86, 0.03, 1.01), _quad(0.115, 0.86, 0.172, 1.01),
                                _quad(0.25, 0.75, 0.40, 0.94)]),
    'Draenei/Female': dict(geosets=[0], overlay=True,
                           polys=[_quad(-0.01, 0.41, 0.25, 0.49), _quad(-0.01, 0.715, 0.25, 0.785)]),
    'Worgen/Male': dict(geosets=HAIR + FACIAL, boxes=[[0.44, 0.86, 0.84, 1.01]]),
    'Worgen/Female': dict(geosets=HAIR + FACIAL, boxes=[[0.44, 0.86, 0.84, 1.01]]),
}


def fixed_name(who: str) -> str:
    race, sex = who.split('/')
    if RINGS[who].get('overlay'):
        return f'Character\\{race}\\{sex}\\{race}{sex}_Bands.blp'
    return f'Character\\{race}\\{sex}\\{race}{sex}Skin00_00_Extra.blp'


def _tables(m2: bytes) -> Tuple[List[tuple], List[int]]:
    n, o = struct.unpack_from('<II', m2, 0x50)
    tex = [struct.unpack_from('<II', m2, o + 16 * i) for i in range(n)]
    n, o = struct.unpack_from('<II', m2, 0x80)
    return tex, list(struct.unpack_from(f'<{n}H', m2, o))


def model_ops(who: str, m2: bytes) -> List[dict]:
    tex, look = _tables(m2)
    extra = [i for i, t in enumerate(tex) if t[0] == 8]
    if len(extra) != 1:
        raise ValueError(f'{who}: {len(extra)} _Extra textures in the model, expected 1')
    return [{'op': 'm2.texture.add', 'type': 0, 'flags': tex[extra[0]][1], 'name': fixed_name(who),
             'expect_count': len(tex)},
            {'op': 'm2.texlookup.set', 'expect': look, 'values': look + [len(tex)]}]


def _blend_material(m2: bytes) -> int:
    """The model's own blended material without depth writes, one-sided (flags 0x10, blend 2)."""
    n, o = struct.unpack_from('<II', m2, 0x70)
    return [struct.unpack_from('<HH', m2, o + 4 * i) for i in range(n)].index((16, 2))


def _overlay_ops(who: str, m2: bytes, skin: bytes) -> List[dict]:
    from lib.skin_ops import _Skin, point_in_poly
    spec, sk = RINGS[who], _Skin(skin)
    tex, look = _tables(m2)
    ov = struct.unpack_from('<I', m2, 0x40)[0]
    ops, seen = [], set()
    for b in sk.batches:
        j, combo = struct.unpack_from('<H', b, 4)[0], struct.unpack_from('<H', b, 16)[0]
        s = sk.sub(j)
        if s['id'] not in spec['geosets'] or tex[look[combo]][0] != 8 or j in seen:
            continue
        for t in range(s['istart'], s['istart'] + s['icount'], 3):
            uv = [struct.unpack_from('<2f', m2, ov + 48 * sk.lookup[v] + 32) for v in sk.idx[t:t + 3]]
            if any(point_in_poly(sum(q[0] for q in uv) / 3, sum(q[1] for q in uv) / 3, p) for p in spec['polys']):
                seen.add(j)
                ops.append({'op': 'skin.overlay', 'submesh': j, 'expect_id': s['id'], 'variants': [
                    {'id': s['id'], 'batch': {'material': _blend_material(m2), 'texcombo': len(look)}}]})
                break
    return ops


def band_texture(who: str, golds, base):
    """RGBA texture of the painted bands alone. base = colour 0's `_Extra`, golds = the `_Extra` of every skin colour that
    paints them gold (PIL images): where all of them are warm (red well over blue) is band, whatever the skin is."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage as nd
    rgb = np.asarray(base.convert('RGB'))
    h, w = rgb.shape[:2]
    warm = np.min([(lambda a: a[..., 0] - a[..., 2])(np.asarray(g.convert('RGB').resize((w, h))).astype(int))
                   for g in golds], 0) > 8
    zone = np.zeros_like(warm)
    for p in RINGS[who]['polys']:
        u, v = [q[0] for q in p], [q[1] for q in p]
        zone[max(0, int(min(v) * h)):int(max(v) * h) + 1, max(0, int(min(u) * w)):int(max(u) * w) + 1] = True
    lab, n = nd.label(nd.binary_closing(np.pad(warm & zone, 4, mode='edge'), iterations=2)[4:-4, 4:-4])
    size = nd.sum(np.ones_like(lab), lab, range(1, n + 1))
    mask = nd.binary_fill_holes(np.isin(lab, [i + 1 for i, x in enumerate(size) if x > 200 * (w / 512) ** 2]))
    core = nd.binary_erosion(mask, iterations=max(1, w // 512), border_value=1)   # its edge texels mix in the skin
    near = nd.distance_transform_edt(~core, return_distances=False, return_indices=True)
    grow = nd.binary_dilation(mask, iterations=max(1, w // 512))                  # and so do the other skins' edges
    alpha = np.clip(nd.gaussian_filter(grow.astype(float), 0.5) * 255, 0, 255).astype('uint8')
    return Image.fromarray(np.dstack([rgb[near[0], near[1]], alpha]), 'RGBA')


def write_bands(who: str) -> Path:
    """band_texture() from the shipped `_Extra` files of skin colours 0, 1, 2, 7, 8, 9, 11 (the gold ones)."""
    from lib.wardrobe.blp import read_blp, write_blp_dxt
    race, sex = who.split('/')
    d = CURATED / 'mpq' / 'parsed-assets' / 'CHARACTER' / race.upper() / sex.upper()
    im = {c: read_blp(d / f'{race}{sex}SKIN00_{c:02d}_EXTRA.BLP'.upper()) for c in (0, 1, 2, 7, 8, 9, 11)}
    out = CRAFT / 'zpaks' / 'zep-skin-expansion' / 'mpq' / 'source-assets' / fixed_name(who).replace('\\', '/')
    write_blp_dxt(band_texture(who, list(im.values()), im[0]), out, 'DXT5')
    return out


def skin_ops_for(who: str, m2: bytes, skin: bytes) -> List[dict]:
    """m2 = the model BEFORE model_ops."""
    from lib.skin_ops import _Skin
    if RINGS[who].get('overlay'):
        return _overlay_ops(who, m2, skin)
    spec = RINGS[who]
    tex, look = _tables(m2)
    sk, want = _Skin(skin), set(spec['geosets'])
    used = {}
    for b in sk.batches:
        sid = sk.sub(struct.unpack_from('<H', b, 4)[0])['id']
        combo, count = struct.unpack_from('<H', b, 16)[0], struct.unpack_from('<H', b, 14)[0]
        if sid in want and tex[look[combo]][0] == 8:
            if count != 1:
                raise ValueError(f'{who}: geoset {sid} has a {count}-texture batch')
            used.setdefault(combo, set()).add(sid)
    part = {'name': 'rings'}
    for k in ('boxes', 'polys'):
        if k in spec:
            part[k] = spec[k]
    return [{'op': 'skin.uv_split', 'geosets': sorted(ids), 'texcombo': combo,
             'parts': [dict(part, combo_add=len(look) - combo), {'name': 'skin'}]}
            for combo, ids in sorted(used.items())]


def convert(who: str, m2: bytes, skins: Dict[str, bytes]):
    """(new m2, {lod: new skin}, model ops, {lod: skin ops}, log)."""
    from lib import m2_ops, skin_ops
    mo = model_ops(who, m2)
    out, log = m2_ops.apply_ops_bytes(m2, mo)
    out = bytes(out)
    ns, so = {}, {}
    for lod, data in skins.items():
        so[lod] = skin_ops_for(who, m2, data)
        if not so[lod]:
            ns[lod] = data
            continue
        new, lines = skin_ops.apply_ops_bytes(data, out, so[lod])
        ns[lod] = bytes(new)
        log = list(log) + [f'{lod}: {x}' for x in lines]
    return out, ns, mo, so, log


def shipped(who: str) -> Tuple[Path, Dict[str, bytes]]:
    """(folder, {file tail: bytes}) of the model as the last build shipped it."""
    race, sex = who.upper().split('/')
    z = WORGOBLIN if race == 'WORGEN' else CURATED
    d = z / 'mpq' / 'parsed-assets' / 'CHARACTER' / race / sex
    stem = race + sex
    names = [f'{stem}.M2'] + [f'{stem}{i:02d}.SKIN' for i in range(4)]
    return d, {n[len(stem):]: (d / n).read_bytes() for n in names if (d / n).exists()}


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


NOTE = (MARK + ': the rings, piercings and bands move from the skin\'s _Extra texture to a fixed one, so they keep their '
        'colour on every skin (zep model ring-texture, cli/lib/ring_texture.py).')


def _done(rec: dict) -> bool:
    return MARK in (rec.get('note') or '')


def _pack_bodies(who: str, recipes: dict, shipped_source: str) -> List[Tuple[str, bytes, Dict[str, bytes]]]:
    """Other pack files of the same model that carry a recipe (the Hunched orc is built from one, posture_models.py):
    [(source, m2 after its recipe, {lod: skin after its recipe})]."""
    from lib import m2_ops, skin_ops
    from lib.posture_models import LIBRARY, MODELS
    out = []
    for c in MODELS.values():
        if c['src'].lower() != f'character/{who.lower()}/{who.replace("/", "").lower()}' or c['pack'] == shipped_source:
            continue
        stem = LIBRARY / c['pack'] / 'mpq' / 'source-assets' / c['src']

        def ran(tail, model=b''):
            raw = Path(str(stem) + tail).read_bytes()
            r = next(r for r in _as_list(recipes[(c["src"] + tail).lower()])
                     if r.get('source') == c['pack'] and r['base_sha256'] == sha256(raw))
            run = skin_ops if tail.endswith('.skin') else m2_ops
            return bytes(run.apply_ops_bytes(raw, model, r['ops'])[0] if tail.endswith('.skin')
                         else run.apply_ops_bytes(raw, r['ops'])[0])
        m2 = ran('.m2')
        out.append((c['pack'], m2, {f'{i:02d}.SKIN': ran(f'{i:02d}.skin', m2) for i in range(4)}))
    return out


def _append(recs: list, source: str, data: bytes, ops: list, new: bytes) -> None:
    """Add `ops` to the recipe whose result is `data`, or make one on `data`."""
    r = next((x for x in recs if x.get('result_sha256') == sha256(data)), None)
    if r is None:
        r = {'source': source, 'note': '', 'base_sha256': sha256(data), 'ops': [],
             'base_winner': True}              # curate applies it although no pick names the file
        recs.append(r)
    r['note'] = (r.get('note', '') + ' ' + NOTE).strip()
    r['ops'] = r['ops'] + ops
    r['result_sha256'] = sha256(new)


def apply_curated(who: str) -> List[str]:
    """Recipes, parsed-assets and the manifest entries of one PATCH-Q model."""
    tf, mf = CURATED / 'curate_transforms.json', CURATED / 'curate_manifest.json'
    rec, text = json.loads(tf.read_text()), mf.read_text()
    files = json.loads(text)['files']
    d, old = shipped(who)
    stem = who.replace('/', '').upper()
    key = f'CHARACTER/{who.upper()}/{stem}'
    source = files[key + '.M2'][0].split('+')[0]
    if any(_done(r) for r in _as_list(rec.get((key + '.M2').lower()))):
        return [f'{who}: done already']
    for tail, b in old.items():
        if files[key + tail][1] != hashlib.sha1(b).hexdigest():
            raise ValueError(f'{key + tail}: the parsed file is not the one in curate_manifest.json')
    bodies = [(source, old['.M2'], {k: v for k, v in old.items() if k != '.M2'})] + _pack_bodies(who, rec, source)
    log, out = [], {}
    for n, (src, m2, skins) in enumerate(bodies):
        nm, ns, mo, so, lines = convert(who, m2, skins)
        log += [f'{who} ({src}) {x}' for x in lines]
        for tail, data, ops, new in [('.M2', m2, mo, nm)] + [(t, skins[t], so[t], ns[t]) for t in skins]:
            if not ops:
                continue
            k = (key + tail).lower()
            had = rec.get(k)
            recs = list(_as_list(had))
            _append(recs, src, data, ops, new)
            rec[k] = recs if isinstance(had, list) or len(recs) > 1 else recs[0]
            if n == 0:
                out[tail] = (data, new)
    for tail, (data, new) in out.items():
        a = f'"{key + tail}":{_entry(files[key + tail])}'
        if text.count(a) != 1:
            raise ValueError(f'{key + tail}: entry not found once in curate_manifest.json')
        src = files[key + tail][0].split('+')[0] + '+fixed'
        text = text.replace(a, f'"{key + tail}":{_entry([src, hashlib.sha1(new).hexdigest()])}')
    for tail, (_data, new) in out.items():
        (d / (stem + tail)).write_bytes(new)
    tf.write_text(json.dumps(rec, indent=1) + '\n')
    mf.write_text(text)
    return log


def _entry(e: list) -> str:
    return json.dumps(e, indent=0, separators=(',', ':'))             # as the manifest is laid out


def _as_list(r) -> list:
    return [] if r is None else r if isinstance(r, list) else [r]


def apply_worgoblin(who: str) -> List[str]:
    """Recipes only: the next PATCH-G parse build makes the files from source-assets. The file is laid out by hand, so
    the edit is textual: new ops at the end of the entry's list, the new result hash, the note."""
    tf = WORGOBLIN / 'model_transforms.json'
    text = tf.read_text()
    rec = json.loads(text)
    _d, old = shipped(who)
    key = f'CHARACTER/{who.upper()}/{who.replace("/", "").upper()}'
    if _done(rec[key + '.M2']):
        return [f'{who}: done already']
    for tail, b in old.items():
        if rec[key + tail]['result_sha256'] != sha256(b):
            raise ValueError(f'{key + tail}: the parsed file is not the recipe\'s result, build PATCH-G first')
    nm, ns, mo, so, log = convert(who, old['.M2'], {k: v for k, v in old.items() if k != '.M2'})
    for tail, ops, new in [('.M2', mo, nm)] + [(t, so[t], ns[t]) for t in so]:
        at = text.index(f'"{key + tail}"')
        start = text.index('{', at)
        end = start + json.JSONDecoder().raw_decode(text[start:])[1]
        e = text[start:end]
        r = rec[key + tail]
        note = json.dumps(r['note'], ensure_ascii=False)
        if note not in e:
            note = json.dumps(r['note'])
        e = e.replace(note, note[:-1] + ' ' + NOTE + '"', 1).replace(r['result_sha256'], sha256(new), 1)
        o = e.index('[', e.index('"ops"'))
        close = o + json.JSONDecoder().raw_decode(e[o:])[1] - 1
        tailtext = e[:close].rstrip()
        e = tailtext + ''.join(',\n      ' + json.dumps(x) for x in ops) + '\n    ' + e[close:]
        text = text[:start] + e + text[end:]
    chk = json.loads(text)
    for tail, ops in [('.M2', mo)] + list(so.items()):
        assert chk[key + tail]['ops'] == rec[key + tail]['ops'] + ops and NOTE in chk[key + tail]['note']
    tf.write_text(text)
    return log


def apply(who: str) -> List[str]:
    return apply_worgoblin(who) if who.startswith('Worgen') else apply_curated(who)


def check(who: str) -> List[str]:
    """Problems in the files the last build shipped: ring triangles still on the skin's `_Extra`."""
    _d, f = shipped(who)
    m2 = f.pop('.M2')
    if fixed_name(who).encode() not in m2:
        return [f'{who}: the model has no fixed ring texture']
    bad = []
    for lod, s in f.items():
        left = skin_ops_for(who, m2, s)
        if RINGS[who].get('overlay'):
            from lib.skin_ops import _Skin
            tex, look = _tables(m2)
            n = sum(tex[look[struct.unpack_from('<H', b, 16)[0]]][0] == 0 and
                    struct.unpack_from('<H', b, 16)[0] == len(look) - 1 for b in _Skin(s).batches)
            if n != len(left):
                bad.append(f'{who} {lod}: {n} band overlays, expected {len(left)}')
            continue
        for op in left:
            try:
                from lib.skin_ops import apply_ops_bytes
                line = apply_ops_bytes(s, m2, [op])[1][0]
            except ValueError:
                continue                                       # no triangle left to move: as it should be
            if 'rings' in line:
                bad.append(f'{who} {lod}: {line}')
    return bad
