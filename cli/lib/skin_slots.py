"""ACI-564: creature displays whose LOADED model reads a skin slot the display leaves blank.

A texture record of type 11/12/13 in an M2 is a creature-skin slot: the client draws
<model dir>/<CreatureDisplayInfo.texture_variation_N>.blp there (11 -> _1, 12 -> _2, 13 -> _3).
A blank name, or a name with no BLP next to the model, draws the batch untextured WHITE.

The defect is a pairing that nothing enforces: the M2 ships from one zpak (zep-hd-curated in
PATCH-Q swaps Creature/Ogre02/Ogre02.m2 for an HD mesh with a third, type-13 loincloth slot),
the display row from another (zep-gilneas-start ports the Cata row 30492, whose own stock-shaped
Ogre02 had only slots 11/12, so its texture_variation_3 is legitimately blank in the donor).
memory: reference_hd_model_swap_blank_monster_skins, feedback_m2_texture_type_dbc.

audit() resolves each display the way the client does: the live DBC row, the M2 that wins over
stock (enabled zpaks by patch letter + priority, listed in the served MPQ), and each needed BLP
in the same winners or the stock client.

sibling_fill() is the repair rule used by the gen (goblin_gen/skin_slots.py): fill a blank slot
from the displays on the same model path AS THE OTHER ZPAKS SHIP THEM (shipped_siblings), picking
the sibling whose filled slots match ours (a yellow-skinned ogre takes the yellow ogres' loincloth),
else the most common name tuple.
Trap: pristine stock 3.3.5a is no help - its Ogre02/BatTaxi rows are blank in those slots too, the
stock meshes never read them. The names come from the zpak that swapped the mesh (zep-hd-curated's
own [F-216]_creaturedisplayinfo.sql fills its stock rows: HighOgre_Draenor*2, Taxi1-3).
"""
import json
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from lib import skin_fill as sf

SLOTS = ('texture_variation_1', 'texture_variation_2', 'texture_variation_3')


def names(row: dict) -> Tuple[str, str, str]:
    return tuple(str(row.get(c) or '').strip() for c in SLOTS)


def norm_model(p) -> str:
    p = str(p or '').replace('\\\\', '\\').replace('\\', '/').lower()
    return p.replace('.mdx', '.m2').replace('.mdl', '.m2')


def sibling_fill(ours: Sequence[str], siblings: Iterable[Sequence[str]]) -> Tuple[str, str, str]:
    """Our three names with each blank slot filled from the best-matching sibling (unchanged when none).

    Per blank slot: the siblings that fill it and agree with the most of OUR filled slots
    (case-insensitive); among those the most common whole name tuple wins, so an all-blank row
    takes one sibling's consistent set rather than a per-slot mix."""
    ours = tuple(str(x or '').strip() for x in ours)
    sibs = [tuple(str(x or '').strip() for x in s) for s in siblings]
    out = list(ours)
    for i in range(3):
        if ours[i]:
            continue
        cand = [s for s in sibs if s[i]]
        if not cand:
            continue

        def score(s):
            return sum(1 for j in range(3) if ours[j] and s[j].lower() == ours[j].lower())
        best = max(score(s) for s in cand)
        tup = Counter(s for s in cand if score(s) == best).most_common()
        top = max(n for _, n in tup)
        out[i] = sorted(t for t, n in tup if n == top)[0][i]      # ties: lowest name, deterministic
    return tuple(out)


def shipped_rows(craft_root: Path, exclude: Iterable[str] = (), skip_file: Optional[Path] = None
                 ) -> Tuple[Dict[int, dict], Dict[int, dict]]:
    """(CreatureDisplayInfo, CreatureModelData) rows by id as the SOURCES build them: the stock DBC with
    each ENABLED zpak's dbc/ delta applied in priority order (lower first, like `zep dbc db rebuild`),
    except the zpaks in `exclude` and the one SQL file `skip_file`.

    skip_file is for a generator of that file (`zep model skin-slots --fill-sql`): the live database
    already holds the file's own rows, so a scan of it finds nothing to write for them, and regenerating
    drops them from the file until the next rebuild wipes them (ACI-604: 16 displays lost)."""
    from lib import model_sources as ms
    cdi, cmd = ms.load_stock_dbc()
    zps = []
    for base in (craft_root / 'zpaks', craft_root / 'external'):
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            mf = d / 'zpak.json'
            if not mf.is_file() or not (d / 'dbc').is_dir():
                continue
            man = json.loads(mf.read_text())
            name = man.get('name', d.name)
            if not man.get('enabled', True) or name in set(exclude):
                continue
            zps.append((int(man.get('priority', 100) or 0), name, d / 'dbc'))
    for _, _, dd in sorted(zps):
        delta = ms.parse_zpak_dbc(dd, skip_file)
        cmd = ms.apply_delta(cmd, delta.ops['creaturemodeldata'])
        cdi = ms.apply_delta(cdi, delta.ops['creaturedisplayinfo'])
    return cdi, cmd


def shipped_siblings(craft_root: Path, exclude: Iterable[str] = ()) -> Dict[str, List[Tuple[str, str, str]]]:
    """model path (normalised) -> skin name tuples of every non-character display on it, from
    shipped_rows without the zpaks in `exclude` (the port asking - its own rows are what we are filling)."""
    cdi, cmd = shipped_rows(craft_root, exclude)
    out: Dict[str, List[Tuple[str, str, str]]] = {}
    for row in cdi.values():
        if int(row.get('extended_display_info_id') or 0):
            continue
        m = cmd.get(int(row.get('model_id') or 0))
        if m:
            out.setdefault(norm_model(m.get('model_path')), []).append(names(row))
    return out


def visible(geoset: int, geoset_data: int) -> bool:
    """Is this geoset drawn on a monster display? (wowdecomp CCharacterComponent::ApplyMonsterGeosets:
    creature_geoset_data 0 shows every geoset; else each non-zero nibble N of group G (bits 0-3 = 100s
    ... 28-31 = 800s) hides G00-G99 and shows G+N only.)"""
    g = geoset // 100
    if not geoset_data or not 1 <= g <= 8:
        return True
    n = (geoset_data >> (4 * (g - 1))) & 0xF
    return not n or geoset == g * 100 + n


def effect_only(batches: Sequence[dict]) -> bool:
    """Every visible batch on the slot is a blended overlay pass (material layer > 0, blend mode >= 2:
    alpha / additive over the base). A blank there is still drawn: CM2SceneRender binds the unset
    texture as null and the renderer samples its white default, so the overlay is a white wash, not a
    white hole. Labelled EFFECT so its fill gets a look check of its own."""
    return bool(batches) and all(b['layer'] > 0 and b['blend'] >= 2 for b in batches)


def audit(cdi: Dict[int, dict], cmd: Dict[int, dict], m2_file, has_blp,
          only: Optional[set] = None, skin_file=None) -> List[dict]:
    """Rows whose loaded M2 needs a skin slot that is blank or names a BLP nobody ships.

    cdi/cmd: live CreatureDisplayInfo / CreatureModelData rows by id.
    m2_file(path_n) -> Path | None: the M2 the client loads for a normalised path.
    has_blp(path_n) -> bool: a BLP the client can load at that normalised path.
    skin_file(path_n) -> Path | None: its <name>00.skin. Given, a slot counts only when a batch on a
    geoset this display shows samples it (ACI-604: ~170 of 200 BLANKs were texture records no batch
    reads); a blank slot only overlay passes read is kind EFFECT (still drawn white). Without it every type 11/12/13 record
    counts (the old rule).
    """
    tables: Dict[str, list] = {}
    draws: Dict[str, Optional[dict]] = {}
    out = []
    for did in sorted(cdi):
        if only is not None and did not in only:
            continue
        row = cdi[did]
        if int(row.get('extended_display_info_id') or 0):
            continue                                   # character model: bake, not skin slots
        m = cmd.get(int(row.get('model_id') or 0))
        if not m:
            continue
        path = norm_model(m.get('model_path'))
        if path not in tables:
            f = m2_file(path)
            tables[path] = sf.texture_table(f.read_bytes()) if f else None
        table = tables[path]
        if not table:
            continue
        nm = names(row)
        folder = path.rsplit('/', 1)[0] + '/'
        need = sf.needed(table)
        reads: Dict[int, list] = {}
        if skin_file is not None:
            if path not in draws:
                sk = skin_file(path)
                draws[path] = sf.drawn(m2_file(path).read_bytes(), sk.read_bytes()) if sk else None
            if draws[path] is not None:
                gd = int(row.get('creature_geoset_data') or 0)
                reads = {i: [b for b in bs if visible(b['geoset'], gd)] for i, bs in draws[path].items()}
                need = sorted(i for i, bs in reads.items() if bs)
        for i in need:
            if not nm[i]:
                kind = 'EFFECT' if effect_only(reads.get(i, [])) else 'BLANK'
                out.append({'display': did, 'model': path, 'slot': i + 1, 'kind': kind, 'name': ''})
            elif not has_blp(folder + nm[i].lower() + '.blp'):
                out.append({'display': did, 'model': path, 'slot': i + 1, 'kind': 'MISSING', 'name': nm[i]})
    return out


def _transform(src: str, dst: str):
    """How a sibling's name in one slot becomes its name in another: an appended suffix
    (GnomeMechaStriderSkinBlue -> ...Blue1) or one changed character (DragonSkin1Blue -> DragonSkin2Blue)."""
    a, b = src.lower(), dst.lower()
    if b.startswith(a) and len(b) > len(a):
        return ('suffix', dst[len(src):])
    if len(a) == len(b):
        diff = [k for k in range(len(a)) if a[k] != b[k]]
        if len(diff) == 1:
            return ('sub', a[diff[0]], dst[diff[0]])
    return None


def _apply(t, name: str) -> Optional[str]:
    if t[0] == 'suffix':
        return name + t[1]
    k = name.lower().find(t[1])
    return name[:k] + t[2] + name[k + 1:] if k >= 0 else None


def display_fill(ours: Sequence[str], siblings: Iterable[Sequence[str]], has_name, colour=None,
                 spare: Sequence[str] = (), want: Optional[Iterable[int]] = None
                 ) -> Tuple[Tuple[str, str, str], Dict[int, str]]:
    """ACI-604: fill each blank slot of a STOCK display on a mesh another zpak swapped.

    Per blank slot i (siblings = displays on the same model whose names ship), first rule that gives a
    name wins:
      match   a sibling agreeing with one of OUR filled slots (sibling_fill's rule);
      stem    the siblings' own slot-j -> slot-i naming applied to our slot j, when that BLP ships
              (MechaStriderSkin_BluePurple -> ...BluePurple1, like GnomeMechaStriderSkinBlue -> ...Blue1);
      colour  the sibling whose slot-j texture's mean colour is nearest ours (colour(name) -> rgb | None);
      common  the most common sibling name;
      lone    no sibling fills it: the one BLP in the model dir the mesh does not name itself (`spare`),
              when there is exactly one and this is the only slot asked for (HD Uther: uther_skin).
    want: the slot indices (0..2) to fill, default every blank one.
    has_name(name) -> bool: <model dir>/<name>.blp ships. Returns the names and {slot index: rule}."""
    ours = tuple(str(x or '').strip() for x in ours)
    sibs = [tuple(str(x or '').strip() for x in s) for s in siblings]
    out, how = list(ours), {}
    want = sorted(set(range(3) if want is None else want))
    for i in want:
        if ours[i]:
            continue
        cand = [s for s in sibs if s[i] and has_name(s[i])]
        if not cand:
            if len(spare) == 1 and len(want) == 1:
                out[i], how[i] = spare[0], 'lone'
            continue
        filled = [j for j in range(3) if ours[j] and j != i]
        m = sibling_fill(ours, cand)
        if any(s[i] == m[i] and any(s[j].lower() == ours[j].lower() for j in filled) for s in cand):
            out[i], how[i] = m[i], 'match'
            continue
        stems = Counter()
        for s in cand:
            for j in filled:
                t = s[j] and _transform(s[j], s[i])
                got = t and _apply(t, ours[j])
                if got and has_name(got):
                    stems[got] += 1
        if stems:
            top = max(stems.values())
            out[i], how[i] = sorted(n for n, c in stems.items() if c == top)[0], 'stem'
            continue
        if colour is not None:
            best = None
            for j in filled:
                c0 = colour(ours[j])
                if c0 is None:
                    continue
                for s in cand:
                    c1 = s[j] and colour(s[j])
                    if c1 is not None:
                        d = sum((x - y) ** 2 for x, y in zip(c0, c1))
                        if best is None or (d, s[i]) < best[:2]:
                            best = (d, s[i])
            if best:
                out[i], how[i] = best[1], 'colour'
                continue
        tup = Counter(s[i] for s in cand).most_common()
        top = tup[0][1]
        out[i], how[i] = sorted(n for n, c in tup if c == top)[0], 'common'
    return tuple(out), how


def slot_points(m2: bytes, skin: bytes, slot: int, geoset_data: int = 0):
    """(centres N x 3, UVs N x 2) of the triangles whose base batch (material layer 0) samples skin slot
    `slot` (0..2) on a geoset the display shows."""
    import struct
    import numpy as np
    nv, ov = struct.unpack_from('<II', m2, 0x3C)
    ni, oi, nt, ot, _, _, _, osub, _, ob = struct.unpack_from('<10I', skin, 4)
    vert = np.frombuffer(m2, '<f4', nv * 12, ov).reshape(nv, 12)
    idx, tri = np.frombuffer(skin, '<u2', ni, oi), np.frombuffer(skin, '<u2', nt, ot)
    pos, uv = [], []
    for b in sf.drawn(m2, skin).get(slot, []):
        if b['layer'] or not visible(b['geoset'], geoset_data):
            continue
        sub = struct.unpack_from('<H', skin, ob + 24 * b['batch'] + 4)[0]
        level, _, _, ts, tc = struct.unpack_from('<5H', skin, osub + 48 * sub + 2)
        ts += level << 16
        q = vert[idx[tri[ts:ts + tc]]].reshape(-1, 3, 12)
        pos.append(q[:, :, :3].mean(axis=1))
        uv.append(q[:, :, 8:10].mean(axis=1))
    if not pos:
        return np.zeros((0, 3)), np.zeros((0, 2))
    return np.concatenate(pos), np.concatenate(uv)


def uv_shift(new, old) -> float:
    """How far a body part moved on the texture between two meshes (slot_points of each): the median UV
    distance (wrapped, 0..0.7) between a triangle and the best of the 6 nearest triangles of the other mesh,
    both scaled to a unit box, left and right folded together. 1.0 when either has no triangle.
    Over all 305 curated mesh slots with a stock twin (ACI-604) the values split in two groups: < 0.08 (13
    slots, the stock layout kept) and > 0.12 (a new layout). Comparing only the covered texture AREA does
    not work: the retail and stock ethereal robes both cover the whole sheet."""
    import numpy as np
    (p, u), (q, v) = new, old
    if not len(p) or not len(q):
        return 1.0
    if len(p) > 600:
        k = np.linspace(0, len(p) - 1, 600).astype(int)
        p, u = p[k], u[k]

    def unit(a):
        a = (a - a.min(axis=0)) / np.maximum(np.ptp(a, axis=0), 1e-6)
        a[:, 1] = abs(a[:, 1] - 0.5)
        return a
    near = np.argsort(((unit(p)[:, None] - unit(q)[None]) ** 2).sum(axis=2), axis=1)[:, :6]
    d = np.abs(u[:, None] - v[near])
    d = np.minimum(d % 1, 1 - d % 1)
    return float(np.median(np.hypot(d[..., 0], d[..., 1]).min(axis=1)))


def small_blp(path, side: int = 128):
    """The BLP as an image from its first mip with no edge over `side`: Pillow decodes DXT in pure Python,
    so mip 0 of an HD skin costs up to a second (mip 0 when the file has no such mip or is paletted)."""
    import io
    import struct
    from PIL import Image
    from lib.wardrobe.blp import read_blp
    d = bytearray(Path(path).read_bytes())
    if d[:4] != b'BLP2' or d[8] != 2:
        return read_blp(str(path))
    w, h = struct.unpack_from('<2I', d, 12)
    k = 0
    while max(w >> k, h >> k) > side:
        k += 1
    off, ln = struct.unpack_from('<I', d, 20 + 4 * k)[0], struct.unpack_from('<I', d, 84 + 4 * k)[0]
    if not k or not off or not ln or min(w >> k, h >> k) < 4:
        return read_blp(str(path))
    struct.pack_into('<2I', d, 12, w >> k, h >> k)
    struct.pack_into('<I', d, 20, off)
    struct.pack_into('<I', d, 84, ln)
    return Image.open(io.BytesIO(bytes(d))).convert('RGBA')


def stock_layout(cdi: Dict[int, dict], cmd: Dict[int, dict], m2_file, blp_file, only: Optional[set] = None,
                 swapped=lambda path_n: True, min_shift: float = 0.1, min_corr: float = 0.5) -> List[dict]:
    """ACI-604: displays whose SHIPPED skin still has the stock picture layout on a mesh with another UV layout
    (kind LAYOUT): the name ships, so audit() passes it, but the picture lands on the wrong body parts
    (Defias Strip Miner: a face drawn from the wooden chest of the stock peasant sheet).

    A finding needs both: the mesh draws the body parts elsewhere on the texture than the stock mesh
    (uv_shift over min_shift from every stock slot), and the shipped BLP is the stock picture
    (correlation of 64x64 greys above min_corr; an HD repaint of the stock picture counts as stock).
    It does not see a skin made for ANOTHER new mesh (Nexus-King Salhadaar's EtherialSkinRobeBWhite was such
    a repaint, 23581 slot 1 too). Hint for those: siblings with the same stock name were renamed, this one not.
    It is a candidate list, so look at each one: a small glow batch can move on its texture without harm
    (nightsaber2mountarmored eye glow), and some stock rows name odd skins on purpose (20529 spittle).
    m2_file(path_n) / blp_file(path_n) -> Path | None as the client loads them; swapped(path_n) -> bool."""
    import numpy as np
    from PIL import Image
    from lib import model_sources as ms
    scdi, scmd = ms.load_stock_dbc()
    points, shifts, greys, out = {}, {}, {}, []

    def pts(m2, skin, slot, gd):
        k = (str(m2), slot, gd)
        if k not in points:
            points[k] = slot_points(m2.read_bytes(), skin.read_bytes(), slot, gd)
        return points[k]

    def shift(a, askin, b, bskin, slot, gd):
        k = (str(a), str(b), slot, gd)
        if k not in shifts:
            shifts[k] = min(uv_shift(pts(a, askin, slot, gd), pts(b, bskin, j, gd)) for j in range(3))
        return shifts[k]

    def grey(f):
        if str(f) not in greys:
            a = np.asarray(small_blp(f).convert('L').resize((64, 64), Image.BOX), float)
            greys[str(f)] = a - a.mean()
        return greys[str(f)]

    for did in sorted(cdi):
        row = cdi[did]
        if (only is not None and did not in only) or int(row.get('extended_display_info_id') or 0):
            continue
        m = cmd.get(int(row.get('model_id') or 0))
        path = norm_model(m.get('model_path')) if m else ''
        if not path or not swapped(path):
            continue
        sm = scmd.get(int(scdi[did]['model_id'])) if did in scdi else None
        spath = norm_model(sm['model_path']) if sm else path
        new, old = m2_file(path), ms.stock_asset(spath)
        nskin, oskin = m2_file(path[:-3] + '00.skin'), ms.stock_asset(spath[:-3] + '00.skin')
        if not (new and old and nskin and oskin):
            continue
        gd = int(row.get('creature_geoset_data') or 0)
        for i, name in enumerate(names(row)):
            if not name:
                continue
            f = blp_file(path.rsplit('/', 1)[0] + '/' + name.lower() + '.blp')
            s = ms.stock_asset(spath.rsplit('/', 1)[0] + '/' + name.lower() + '.blp')
            if not f or not s:
                continue
            n = len(pts(new, nskin, i, gd)[0])
            if not n:
                continue
            moved = shift(new, nskin, old, oskin, i, gd)
            if moved <= min_shift:
                continue
            x, y = grey(f), grey(s)
            corr = float((x * y).sum() / max(1e-6, float(np.sqrt((x * x).sum() * (y * y).sum()))))
            if corr > min_corr:
                out.append({'display': did, 'model': path, 'slot': i + 1, 'kind': 'LAYOUT', 'name': name,
                            'shift': moved, 'corr': corr, 'tris': n})
    return out
