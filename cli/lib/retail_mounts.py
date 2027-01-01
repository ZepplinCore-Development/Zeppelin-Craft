"""ACF-068: survey of the retail mount models - what each would take to run in our client, with a render.

Source: retail's Mount / MountXDisplay / CreatureDisplayInfo / CreatureModelData tables (wago.tools csv) and the
local CASC store (lib.casc_store). Every model goes through retail.convert, the converter that made the models we
ship, in a private folder that is removed again: nothing lands in the shared retail cache or in a zpak.

What a mount needs here (client source, Unit_C.cpp): Stand 0, Walk 4, Run 5, WalkBackwards 13, JumpStart/Jump/
JumpEnd 37-39, MountSpecial 94 (space bar while standing); in water AND in the air the client plays the swim set,
SwimIdle 41, Swim 42, strafes 43/44, SwimBackwards 45 (stock drakes and gryphons carry exactly those, no Fly ids).
The rider sits on attachment 0.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
import shutil
import struct
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional

from lib import retail

GROUND = {0: 'Stand', 4: 'Walk', 5: 'Run', 13: 'WalkBackwards', 37: 'JumpStart', 38: 'Jump', 39: 'JumpEnd',
          94: 'MountSpecial'}
AIR = {41: 'SwimIdle', 42: 'Swim'}
TYPE_GROUND = {230, 241, 284, 291, 408, 409, 442}
TYPE_WATER = {231, 232, 254, 407, 412}
BIG_MB, HEAVY_TRIS = 40, 40000
COLUMNS = ['no', 'model', 'fdid', 'kind', 'mounts', 'name', 'display', 'source', 'status', 'mb', 'tris', 'bones',
           'particles', 'missing', 'risks', 'grade']


def _clean(text: str) -> str:
    """A retail SourceText without colour codes and icons: 'Drop: X; Zone: Y'."""
    t = re.sub(r'\|T.*?\|t|\|c[0-9A-Fa-f]{8}|\|r|\|H.*?\|h|\|h', '', text or '')
    return re.sub(r'\s+', ' ', t.replace('|n', '; ').replace('\n', ' ')).strip(' ;')


def catalog() -> List[dict]:
    """One row per retail mount model file: its mounts, and the display of its first real mount."""
    mounts = {int(r['ID']): r for r in retail._csv('Mount')}
    _, by_id = retail.listfile()
    fourth = {int(r['ID']): int(r.get('TextureVariationFileDataID_3') or 0) for r in retail._csv('CreatureDisplayInfo')}
    models: Dict[int, List[tuple]] = defaultdict(list)
    for r in retail._csv('MountXDisplay'):
        m, did = mounts.get(int(r['MountID'])), int(r['CreatureDisplayInfoID'])
        fd, tex = retail.display_row(did)
        if m and fd:
            models[fd].append((int(r['MountID']), did, m, tex))
    out = []
    for fd, rows in models.items():
        rows.sort(key=lambda x: (bool(re.search(r'DND|TEST|UNUSED|DEPRECATED|\[PH\]', x[2]['Name_lang'], re.I)),
                                 not any(x[3]), x[0]))
        _mid, did, m, tex = rows[0]
        types = {int(x[2]['MountTypeID']) for x in rows}
        kind = 'ground' if types <= TYPE_GROUND else 'water' if types <= TYPE_WATER | TYPE_GROUND else 'flying'
        names = list(dict.fromkeys(x[2]['Name_lang'] for x in rows))
        out.append(dict(fdid=fd, model=by_id.get(fd, f'unnamed/{fd}.m2'), kind=kind, mounts=len(names),
                        name=m['Name_lang'], names=names, display=did, tex=list(tex[:3]), tex4=fourth.get(did, 0),
                        source=_clean(m['SourceText_lang'])))
    out.sort(key=lambda r: r['model'])
    return out


def our_mounts() -> Dict[str, int]:
    """{model path: displays} that a mount spell of ours already uses."""
    from lib.display_reach import _q
    ents = {int(r[1]) for k in (1, 2, 3) for r in _q(
        f'SELECT id, effect_misc_value_a_{k} FROM spell WHERE effect_apply_aura_name_{k} = 78', dbc=True)}
    dis = {int(r[1]) for r in _q('SELECT CreatureID, CreatureDisplayID FROM creature_template_model '
                                 f"WHERE CreatureID IN ({','.join(map(str, ents))})")}
    out: Dict[str, int] = defaultdict(int)
    for _i, p in _q('SELECT d.id, m.model_path FROM creaturedisplayinfo d JOIN creaturemodeldata m '
                    f"ON m.id = d.model_id WHERE d.id IN ({','.join(map(str, dis))})", dbc=True):
        p = p.replace('\\\\', '/').replace('\\', '/').lower()
        out[re.sub(r'\.md[xl]$', '.m2', p)] += 1
    return dict(out)


def _private(tmp: Path) -> None:
    """Point retail.convert at a private cache folder; the lookup tables are links to the shared ones."""
    shared = retail.CACHE
    tmp.mkdir(parents=True, exist_ok=True)
    for f in list(shared.glob('*.pkl')) + [shared / 'build.json', shared / 'raw']:
        if f.exists() and not (tmp / f.name).exists():
            (tmp / f.name).symlink_to(f)
    retail.CACHE = tmp


def _camera(m2: bytes, skin: bytes, loader, yaw: float):
    from lib import portrait_camera as pc
    from lib.portrait_render import skin_data
    idx, tri, subs, _b = skin_data(skin)
    verts = pc.stand_pose(m2, loader, t=0.0).verts
    import numpy as np
    v = np.array(verts, float)[np.unique(np.array(idx)[np.array(tri)])]
    lo, hi = np.percentile(v, 0.5, axis=0), np.percentile(v, 99.5, axis=0)
    c, fov = (lo + hi) / 2, 0.7
    r = float(np.linalg.norm(hi - lo)) / 2 or 1.0
    dist = r / math.sin(fov / math.sqrt(2) / 2) * 1.02
    a, e = math.radians(yaw), math.radians(14)
    pos = c + dist * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    return pc.Camera(0, 0, fov, 0.05, dist * 4, tuple(pos), tuple(c)), (hi - lo)


def name_fourth_skin(m2: bytes, path: str) -> bytes:
    """Retail's fourth skin (texture type 5, TextureVariationFileDataID_3) has no column in our CreatureDisplayInfo:
    write its file name into the model instead (type 0). One copy of the model per colour that changes it."""
    b = bytearray(m2)
    n, o = struct.unpack_from('<II', b, 0x50)
    for i in range(n):
        if struct.unpack_from('<I', b, o + 16 * i)[0] == 5:
            name = path.replace('/', '\\').encode() + b'\0'
            struct.pack_into('<I', b, o + 16 * i, 0)
            struct.pack_into('<II', b, o + 16 * i + 8, len(name), len(b))
            b += name + bytes(-len(name) % 16)
    return bytes(b)


def measure(row: dict, tmp: Path, png: Optional[Path] = None, yaw: float = 38.0, size: int = 280) -> dict:
    """Convert one model in the private cache `tmp`, fill in size / animations / risks, draw it, clean up."""
    from lib import m2_tracks
    from lib.portrait_render import render, skin_data
    row = dict(row, status='ok', mb=0, tris=0, bones=0, particles=0, missing='', risks='', grade='C', size_yd='')
    path, risks, notes = row['model'], [], []
    raw = retail.fetch(row['fdid'])
    if not raw:
        return dict(row, status='no file', risks='file not downloadable (not in the local store, wago.tools refused it)', grade='X')
    files = retail.convert(path, log=notes.append, fdid=row['fdid'])
    try:
        if not files:
            return dict(row, status='convert failed', risks=(notes or ['not a modern model'])[-1].strip()[:120], grade='X')
        m2 = files[path].read_bytes()
        stem = path[:-3]
        skin = files.get(stem + '00.skin')
        if not skin:
            return dict(row, status='no skin', risks='skin file missing', grade='X')
        skin = skin.read_bytes()
        mb = sum(p.stat().st_size for p in files.values())
        tex, by_id = {}, retail.listfile()[1]
        for t in row['tex']:
            blob = retail.fetch(t) if t else None
            if blob:
                tex[t] = blob
                mb += len(blob)
            elif t:
                risks.append('skin texture missing')
        fourth = retail.fetch(row['tex4']) if row.get('tex4') else None
        if fourth:
            named4 = name_fourth_skin(m2, stem + '_skin4.blp')
            if named4 != m2:
                m2, mb = named4, mb + len(fourth)
                risks.append('fourth skin: write its name into the model file')
        u = lambda o: struct.unpack_from('<I', m2, o)[0]
        idx, tri, subs, _ = skin_data(skin)
        row.update(mb=round(mb / 1e6, 1), tris=len(tri) // 3, bones=u(0x2C), particles=u(0x128))
        have = set(m2_tracks.anim_ids(m2))
        need = {**GROUND, **(AIR if row['kind'] != 'ground' else {})}
        missing = [n for i, n in need.items() if i not in have]
        row['missing'] = ', '.join(missing)
        # --- risks
        if retail.skin00_overflow(files, path):
            risks.append('over 65,535 triangle indices: parts vanish')
        if u(0x3C) > 65535:
            risks.append('over 65,535 vertices')
        if row['bones'] > 255:
            risks.append(f"{row['bones']} bones, over 255: needs a split")
        ntx, otx = struct.unpack_from('<II', m2, 0x50)
        types = [u(otx + 16 * i) for i in range(ntx)]
        named = [u(otx + 16 * i + 8) > 1 for i in range(ntx)]
        if any(t and not 11 <= t <= 13 and not n for t, n in zip(types, named)):
            risks.append('texture slot filled by customisation choices: must be fixed to one look')
        if sum(1 for k, t in enumerate(sorted({t for t in types if 11 <= t <= 13})) if not (row['tex'] + [0] * 3)[t - 11]):
            risks.append('display skin slot empty')
        natt, oatt = struct.unpack_from('<II', m2, 0xF0)
        if 0 not in {u(oatt + 40 * i) for i in range(natt)}:
            risks.append('no rider seat (attachment 0)')
        if mb > BIG_MB * 1e6:
            risks.append('large download')
        if row['tris'] > HEAVY_TRIS:
            risks.append('heavy mesh')
        if row['particles'] > 20:
            risks.append('many particle emitters')
        seqs, oseq = struct.unpack_from('<II', m2, 0x1C)
        fl = [u(oseq + 64 * i + 12) for i in range(seqs)]
        nxt = [struct.unpack_from('<H', m2, oseq + 64 * i + 62)[0] for i in range(seqs)]
        for i in range(seqs):                          # an alias chain without an end hangs the client (I-364)
            k, n = i, 0
            while fl[k] & 0x40 and nxt[k] < seqs and nxt[k] != k and n < seqs:
                k, n = nxt[k], n + 1
            if fl[k] & 0x40:
                risks.append('animation alias without an end: client hang, flags need a fix')
                break
        # --- picture
        store = {k: p for k, p in files.items()}
        names = []
        folder = path.rsplit('/', 1)[0] + '/'
        for k, t in enumerate((row['tex'] + [0] * 3)[:3]):
            names.append(f'_skin{k}' if t in tex else '')
        skins = {folder + f'_skin{k}.blp': tex[t] for k, t in enumerate((row['tex'] + [0] * 3)[:3]) if t in tex}
        if fourth:
            skins[stem + '_skin4.blp'] = fourth
        read = lambda p: skins.get(p) or (store[p].read_bytes() if p in store else None)
        loader = lambda a, v: read(f'{stem}{a:04d}-{v:02d}.anim')
        nib = retail.to_335_nibbles(retail.geoset_data(row['display']), retail.mesh_geosets(row['fdid']))
        from lib.portrait_render import geoset_filter
        show = geoset_filter(retail.pack_nibbles(nib), [x[0] for x in subs])
        if sum(x[2] for x in subs if show(x[0])) < 0.5 * sum(x[2] for x in subs):
            nib = [0] * 8                              # the display sets no parts, yet the body is one: draw all
        try:
            cam, ext = _camera(m2, skin, loader, yaw)
            row['size_yd'] = 'x'.join(f'{x:.1f}' for x in ext)
            if png:
                img, _info = render(m2, skin, read, path, names, retail.pack_nibbles(nib), (size, size),
                                    anim_loader=loader, retail_alpha_key=True, camera=cam, ss=2)
                img.save(png)
        except Exception as e:                         # noqa: BLE001 - reported per model
            risks.append(f'render failed: {type(e).__name__}')
        row['risks'] = '; '.join(risks)
        hard = [r for r in risks if not re.search('skin slot empty|large|heavy|particle|fourth skin', r)]
        base = {'Stand', 'Walk', 'Run'} & set(missing)
        row['grade'] = 'C' if hard or base else 'B' if risks or missing else 'A'
        return row
    finally:
        for p in (files or {}).values():
            Path(p).unlink(missing_ok=True)
        shutil.rmtree((retail.CACHE / 'out' / path).parent, ignore_errors=True)


def _init(root: str):
    for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
        os.environ[k] = '1'
    _private(Path(root) / f'w{os.getpid()}')


def _one(job):
    row, png = job
    try:
        return measure(row, retail.CACHE, Path(png) if png else None)
    except Exception as e:                             # noqa: BLE001 - one bad model must not end the survey
        return dict(row, status='error', mb=0, tris=0, bones=0, particles=0, missing='',
                    risks=f'{type(e).__name__}: {e}'[:120], grade='X', size_yd='')


def survey(out: Path, match: str = '', workers: int = 4, log=print) -> List[dict]:
    """Measure every retail mount model we do not have as a mount yet -> out/mounts.json, mounts.tsv, png/<no>.png."""
    import gc
    from multiprocessing import get_context
    rows, ours = catalog(), our_mounts()
    from lib.portrait_render import Files
    files = Files()
    have = [r for r in rows if r['model'] in ours]
    rows = [r for r in rows if r['model'] not in ours]
    # a classic model, or one a zpak ships: no retroport needed, only mount rows
    here = [r for r in rows if files.path(r['model'])]
    rows = [r for r in rows if r not in here]
    (out / 'here.json').parent.mkdir(parents=True, exist_ok=True)
    (out / 'here.json').write_text(json.dumps(dict(mounts=have, files=here), indent=1))
    for n, r in enumerate(rows, 1):
        r['no'] = n
    if match:
        rows = [r for r in rows if match.lower() in r['model'] + ' '.join(r['names']).lower()]
    log(f'{len(have)} models are mounts here already, {len(here)} more are in our client files; {len(rows)} to survey')
    (out / 'png').mkdir(parents=True, exist_ok=True)
    jobs = [(r, str(out / 'png' / f"{r['no']}.png")) for r in rows]
    retail.build()
    retail.geoset_data(0)
    # the workers only name textures: a small listfile keeps the whole run under 2 GB
    by_path, by_id = retail.listfile()
    retail._lf = ({r['model']: r['fdid'] for r in rows}, {k: v for k, v in by_id.items() if v.endswith('.blp') and not
                  v.startswith(('interface/', 'world/minimaps', 'world/maps', 'character/', 'tileset/'))})
    del by_path, by_id, files
    gc.collect()
    gc.freeze()
    done = []
    with tempfile.TemporaryDirectory(prefix='mounts-') as tmp:
        with get_context('fork').Pool(workers, _init, (tmp,), maxtasksperchild=60) as pool:
            for r in pool.imap_unordered(_one, jobs):
                done.append(r)
                if len(done) % 50 == 0:
                    log(f'  {len(done)}/{len(jobs)}')
    save(done, out)
    return done


def save(done: List[dict], out: Path) -> None:
    done.sort(key=lambda r: r['no'])
    (out / 'mounts.json').write_text(json.dumps(done, indent=1))
    with (out / 'mounts.tsv').open('w', newline='') as fh:
        w = csv.DictWriter(fh, COLUMNS + ['size_yd'], delimiter='\t', extrasaction='ignore')
        w.writeheader()
        w.writerows(done)


def _fit(img, tile: int):
    """The render cropped square around the model, at tile size."""
    from PIL import Image, ImageChops
    bg = Image.new('RGB', img.size, img.getpixel((0, 0)))
    box = ImageChops.difference(img, bg).convert('L').point(lambda v: 255 if v > 12 else 0).getbbox()
    if box:
        half = max(box[2] - box[0], box[3] - box[1]) / 2 + 4
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        bg = Image.new('RGB', (int(2 * half),) * 2, img.getpixel((0, 0)))
        bg.paste(img, (int(half - cx), int(half - cy)))
        img = bg
    return img.resize((tile, tile), Image.LANCZOS)


def sheets(rows: List[dict], out: Path, cols: int = 10, per: int = 100, tile: int = 150) -> List[Path]:
    """Numbered contact sheets; the number is the row's `no`, its colour the grade (green A, yellow B, red C)."""
    from PIL import Image, ImageDraw, ImageFont
    from lib import quest_render as qr
    f, f2 = ImageFont.truetype(str(qr.FONT), 15), ImageFont.truetype(str(qr.FONT), 11)
    col = {'A': (120, 220, 120), 'B': (240, 210, 90), 'C': (240, 110, 100), 'X': (150, 150, 150)}
    paths = []
    for s in range(0, len(rows), per):
        part = rows[s:s + per]
        im = Image.new('RGB', (cols * tile, -(-len(part) // cols) * (tile + 18)), (24, 24, 28))
        d = ImageDraw.Draw(im)
        for k, r in enumerate(part):
            x, y = k % cols * tile, k // cols * (tile + 18)
            p = out / 'png' / f"{r['no']}.png"
            if p.exists():
                im.paste(_fit(Image.open(p).convert('RGB'), tile), (x, y))
            d.text((x + 4, y + 2), str(r['no']), font=f, fill=col[r['grade']])
            d.text((x + 4, y + tile + 1), r['name'][:25], font=f2, fill=(220, 210, 180))
        p = out / f'sheet{s // per + 1}.jpg'
        im.save(p, quality=86)
        paths.append(p)
    return paths
