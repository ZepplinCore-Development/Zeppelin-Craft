"""ACF-230G: retail's mechagnome parts on our gnome models (PATCH-Q), hidden until the client shows them.

Our HD gnomes are the retail gnome rig at 20/23 scale, so the parts of retail's two mechagnome models per sex (the
"collections" model with the metal limbs and the body model with torso, hair and beards) graft on by bone pivot.
The result is a recipe in zep-hd-curated/curate_transforms.json (`zep model curate` replays it), the files in
parsed-assets and their manifest entries.

Geoset ids (the client hides 0-2000 first, then shows what a character wears: nothing names these yet)
  20-27      hairstyles, retail 2-9 (male 20-25)            112-116  beards, male, retail 102-106
  1911-1914  arms with hands, retail 2901-2904              1921/1922 legs 3001/3002, 1923/1924 feet 3101/3102
  1931-1933  ears 703-705                                   1941-1943 eyewear 2402-2404, 1944 chin piece 1603
  1951/1952  torso 2201 and waist 1801 that end at the limbs (skin texture)
The skin-textured geoset 0 is cut: 0 head (to retail's own neck line), 2101 torso, 2102 arms and hands, 2103 feet
(female only: the male feet are 2001, and the legs are 501 / 1301 on both). Above 2000 they draw for everyone.
Metal draws texture type 20 (retail's accessory slot; no 3.3.5 model uses it): the client fills it with the paint.
"""
import hashlib
import importlib.util
import json
import struct
from pathlib import Path
from typing import Dict, List, Tuple

from lib import hd_curate_fixes as hcf, m2_ops, retail, skin_ops as so

CRAFT = Path(__file__).resolve().parents[2]
ZPAK = CRAFT / 'zpaks' / 'zep-hd-curated'
TAG = 'mechagnome'
NOTE = ('ACF-230G: mechagnome parts grafted as hidden geosets (limbs, ears, eyewear, torso 19xx, hair 20-27, beards 112-116; '
        'metal = texture type 20) and geoset 0 cut into head 0, torso 2101, arms 2102, feet 2103 (zep build mechagnome-models).')
PAINT_TYPE = 20
SCALE = 20 / 23
PARTS = [[2901, 1911], [2902, 1912], [2903, 1913], [2904, 1914], [3001, 1921], [3002, 1922], [3101, 1923], [3102, 1924],
         [703, 1931], [704, 1932], [705, 1933], [2402, 1941], [2403, 1942], [2404, 1943], [1603, 1944]]
BODY = [[2201, 1951], [1801, 1952]]
# head plane: runs between the centres of retail's own head (geoset 3202) and torso triangles, every one on its side
SEXES = {
    'male': dict(parts=2628212, body=2622502, hair=[[g, g + 18] for g in range(2, 8)] + [[g, g + 10] for g in range(102, 107)],
                 head=[0.54958, -0.36773, 1.0, 0.70981], arm=0.17),
    'female': dict(parts=2628213, body=2564806, hair=[[g, g + 18] for g in range(2, 10)],
                   head=[0.42476, -0.20643, 1.0, 0.65197], arm=0.14),
}
H = lambda b: hashlib.sha256(b).hexdigest()


def _pack_file(rel: str) -> Tuple[bytes, str]:
    spec = importlib.util.spec_from_file_location('facial_graft', CRAFT / 'Scripts' / 'Character Skins' / 'facial_graft.py')
    fg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fg)
    return fg.pack_file(rel)


def _count(m: bytes, at: int) -> int:
    return struct.unpack_from('<I', m, at)[0]


def _donor(fdid: int) -> dict:
    raw = retail.fetch(fdid)
    skin = struct.unpack_from('<I', so._chunk(raw, b'SFID'))[0]
    d = dict(donor_fdid=fdid, donor_sha256=H(raw), donor_skin_fdid=skin, donor_skin_sha256=H(retail.fetch(skin)))
    skel = so._chunk(raw, b'SKID')
    if skel and struct.unpack_from('<I', skel)[0]:
        d['skel_fdid'] = struct.unpack_from('<I', skel)[0]
        d['skel_sha256'] = H(retail.fetch(d['skel_fdid']))
    return d


def ops(sex: str, m: bytes) -> Tuple[List[dict], List[dict], bytes]:
    """(model ops, skin ops, model) for a model that already carries its earlier recipe ops."""
    c = SEXES[sex]
    n, o = so._arr(m, 0x80)
    look = list(struct.unpack_from('<%dH' % n, m, o))
    n, o = so._arr(m, 0x70)
    mats = [list(struct.unpack_from('<HH', m, o + 4 * i)) for i in range(n)]
    ntex, metal = _count(m, 0x50), mats.index([0, 0])
    paint = {'texcombo': len(look), 'material': metal}
    lens = {'texcombo': len(look), 'material': len(mats)}
    grafts = [
        (c['parts'], PARTS, {'blend1': 1502, 'default': 401}, {'blend1': lens, 'default': paint}, {}),
        (c['body'], BODY, 401, {}, {'u_scale': 2.0}),
        # three female styles carry a metal piece (texture type 8 in retail)
        (c['body'], c['hair'], {'tex8': 401, 'default': 2}, {'tex8': paint}, {}),
    ]
    mops, sops = [], []
    for fdid, geosets, template, batch, uv in grafts:
        op = dict(tag=TAG, **_donor(fdid), geosets=geosets, template=template, batch=batch, uv=uv, scale=SCALE,
                  bone_fallback=True, reuse_tail=True, expect_vertices=_count(m, 0x3C), expect_bone_lookup=_count(m, 0x78))
        m, _ = m2_ops.apply_ops_bytes(m, [dict(op='m2.graft', **op)])
        mops.append(dict(op='m2.graft', **op))
        del op['reuse_tail']
        sops.append(dict(op='skin.graft', **op))
    more = [dict(op='m2.texture.add', tag=TAG, type=PAINT_TYPE, expect_count=ntex),
            dict(op='m2.table.append', tag=TAG, table='materials', values=[[1, 1]], expect_count=len(mats)),
            dict(op='m2.texlookup.set', tag=TAG, expect=look, values=look + [ntex])]
    m, _ = m2_ops.apply_ops_bytes(m, more)
    sops.append(dict(op='skin.geoset.cut', tag=TAG, **{'from': 0}, tex_type=1, rules=[
        {'to': 0, 'plane': c['head']}, {'to': 2103, 'plane': [0, 0, -1, -0.1]},
        {'to': 2102, 'plane': [0, 1, 0, c['arm']]}, {'to': 2101}]))
    return mops + more, sops, m


def _tris(skin: bytes, m: bytes) -> Dict[int, list]:
    """{geoset: sorted triangles}, each triangle = its model vertices + the batches drawing it, for the proof"""
    k = so._Skin(skin)
    bat: Dict[int, list] = {}
    for b in k.batches:
        f = struct.unpack_from('<BbHHHhHHHHHHH', b)
        bat.setdefault(f[3], []).append(f[:3] + f[5:])
    _, ol = so._arr(m, 0x78)
    _, ov = so._arr(m, 0x3C)
    out: Dict[int, list] = {}
    for j, raw in enumerate(k.subs):
        s, f = k.sub(j), struct.unpack_from('<10H', raw)
        for t in range(s['istart'], s['istart'] + s['icount'], 3):
            tri = []
            for v in k.idx[t:t + 3]:
                if not f[2] <= v < f[2] + f[3]:
                    raise ValueError(f'geoset {s["id"]}: a triangle uses a vertex outside its submesh')
                g = k.lookup[v]
                w = m[ov + 48 * g + 12:ov + 48 * g + 16]
                bones = [struct.unpack_from('<H', m, ol + 2 * (f[7] + k.props[4 * v + i]))[0] for i in range(4) if w[i]]
                if bones != [m[ov + 48 * g + 16 + i] for i in range(4) if w[i]]:
                    raise ValueError(f'geoset {s["id"]}: a vertex palette names other bones than the model')
                tri.append(g)
            out.setdefault(s['id'], []).append((tuple(tri), tuple(bat.get(j, ()))))
    return {g: sorted(v) for g, v in out.items()}


def prove(old: Tuple[bytes, bytes], new: Tuple[bytes, bytes]) -> Dict[int, int]:
    """{new geoset: triangles}. Raises unless every old geoset draws the same triangles, vertices, bones and batches, geoset 0
    counted with its parts, and everything else is an id the client hides until something names it."""
    (m0, s0), (m1, s1) = old, new
    nv, o0 = so._arr(m0, 0x3C)
    if m0[o0:o0 + 48 * nv] != m1[so._arr(m1, 0x3C)[1]:][:48 * nv]:
        raise ValueError('an old vertex changed')
    a, b = _tris(s0, m0), _tris(s1, m1)
    whole = sorted(b[0] + [t for g in (2101, 2102, 2103) for t in b.get(g, [])])
    if whole != a[0]:
        raise ValueError('geoset 0 and its parts do not draw what geoset 0 drew')
    for g in a:
        if g and a[g] != b.get(g):
            raise ValueError(f'geoset {g} changed')
    extra = {g: len(v) for g, v in b.items() if g not in a}
    loud = [g for g in extra if g > 2000 and g not in (2101, 2102, 2103)]
    if loud:
        raise ValueError(f'geosets {loud} would always draw')
    return extra


def build(sex: str) -> dict:
    """{recipes: {key: recipe}, files: {REL: bytes}, old: {REL: bytes}} of one sex: pack file + earlier ops + ours."""
    stem = f'CHARACTER/GNOME/{sex.upper()}/GNOME{sex.upper()}'
    out = dict(recipes={}, files={}, old={})
    have = hcf.recipes()

    def earlier(rel):
        data, source = _pack_file(rel)
        rs = have.get(rel.lower()) or []
        rs = rs if isinstance(rs, list) else [rs]
        if len(rs) > 1:
            raise ValueError(f'{rel}: several recipes; this builder knows one')
        if rs and rs[0].get('base_sha256') != H(data):
            raise ValueError(f'{rel}: the recipe is not for the pack file')
        note = rs[0].get('note', '').split(' ACF-230G: ')[0] if rs else ''
        note = '' if note.startswith('ACF-230G: ') else note
        return data, source, [x for x in (rs[0]['ops'] if rs else []) if x.get('tag') != TAG], note

    def put(rel, data, source, ops_, note, result):
        out['recipes'][rel.lower()] = dict(source=source, note=(note + ' ' + NOTE).strip(), base_sha256=H(data), ops=ops_,
                                           result_sha256=H(result))
        out['files'][rel] = result
    rel = stem + '.M2'
    data, source, pre, note = earlier(rel)
    m0, _ = m2_ops.apply_ops_bytes(data, pre)
    mops, sops, _ = ops(sex, m0)
    m1, _ = m2_ops.apply_ops_bytes(data, pre + mops)
    out['old'][rel] = m0
    put(rel, data, source, pre + mops, note, m1)
    for v in range(_count(m0, 0x44)):
        rel = f'{stem}0{v}.SKIN'
        data, source, pre, note = earlier(rel)
        out['old'][rel], _ = so.apply_ops_bytes(data, m0, pre) if pre else (data, None)
        new, _ = so.apply_ops_bytes(data, m1, pre + sops)
        put(rel, data, source, pre + sops, note, new)
    return out


def run(write: bool = False, check: bool = False, preview: str = None, sexes=tuple(SEXES)) -> List[str]:
    report, recipes, files = [], {}, {}
    pa = ZPAK / 'mpq' / 'parsed-assets'
    for sex in sexes:
        b = build(sex)
        recipes.update(b['recipes'])
        files.update(b['files'])
        m2 = next(r for r in b['files'] if r.endswith('.M2'))
        m = b['files'][m2]
        report.append(f'{sex}: {_count(m, 0x3C)} vertices, {len(b["old"][m2]):,} -> {len(m):,} bytes')
        for r, d in b['files'].items():
            if r == m2:
                continue
            extra = prove((b['old'][m2], b['old'][r]), (m, d))
            k = so._Skin(d)
            big = max(struct.unpack_from('<10H', x)[6] for x in k.subs)
            report.append(f'  {Path(r).name}: same picture; {len(k.subs)} submeshes, {len(k.lookup)} lookups, {len(k.idx)} indices, '
                          f'largest bone set {big}; new {" ".join(f"{g}:{n}" for g, n in sorted(extra.items()))}')
    if preview:
        for r, d in files.items():
            p = Path(preview) / r.split('/')[2] / Path(r).name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(d)
    if check:
        have = hcf.recipes()
        bad = [r for r, d in files.items() if not (pa / r).is_file() or (pa / r).read_bytes() != d
               or have.get(r.lower()) != recipes[r.lower()]]
        report += [f'DIFFERS: {r}' for r in bad] or ['shipped files and recipes match']
    if write:
        j = json.loads(hcf.RECIPES.read_text())
        j.update(recipes)
        hcf.RECIPES.write_text(json.dumps(j, indent=1) + '\n')
        hcf._cache = None
        mf = ZPAK / 'curate_manifest.json'
        man = json.loads(mf.read_text())
        for r, d in files.items():
            (pa / r).write_bytes(d)
            man['files'][r] = [recipes[r.lower()]['source'] + '+fixed', hashlib.sha1(d).hexdigest()]
        mf.write_text(json.dumps(man, indent=0, separators=(',', ':')))
        report.append(f'wrote {len(files)} files, their recipes and manifest entries')
    return report
