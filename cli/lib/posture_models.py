"""ACI-458: the second body of a character race (orc male: Hunched), shipped next to the normal one.

The upright orc male is Project Reforged's (PATCH-Q). The hunched body is the HD retail rig of the
patch-hd-creatures-mounts pack: same head, skin layout, hair atlas and geoset numbers, its own skeleton and
animations. The client loads it instead of the race's model when the player's posture slot says so
(`model` record in Zeppelin\\CharCustomizations.txt, facial_split.py), so it needs its own path. It carries the
same facial-hair grafts as the upright body, from the pack's own recipe in zep-hd-curated/curate_transforms.json.
"""
import copy
import hashlib
from pathlib import Path
from typing import Dict

from lib import m2_ops, skin_ops
from lib.hd_curate_fixes import recipes

CRAFT = Path(__file__).resolve().parents[2]
LIBRARY = CRAFT.parent / 'Zeppelin-Tools' / 'Asset Library' / 'COMMUNITY'
OUT = CRAFT / 'zpaks' / 'zep-skin-expansion' / 'mpq'

# name -> pack, source stem, shipped stem (no extension), textures the recipe names that no patch ships -> a shipped twin
MODELS = {
    'orc-male-hunched': dict(
        pack='patch-hd-creatures-mounts', src='Character/Orc/Male/OrcMale', dst='Character/Orc/Male/OrcMaleHunched',
        textures={'Character\\Orc\\Male\\OrcMale_Rings.blp': 'Creature\\Maghar_Male\\orcmale_hd_3623305.blp'}),
}


def _recipe(path: str, pack: str, data: bytes) -> list:
    rs = recipes().get(path.lower()) or []
    rs = rs if isinstance(rs, list) else [rs]
    sha = hashlib.sha256(data).hexdigest()
    for r in rs:
        if r.get('source') == pack and r.get('base_sha256') == sha:
            return copy.deepcopy(r['ops'])
    raise ValueError(f'{path}: no {pack} recipe for sha256 {sha[:12]} in curate_transforms.json')


def build(name: str) -> Dict[str, bytes]:
    """{client path: bytes} of one body: the M2, every LOD skin and every external .anim."""
    c = MODELS[name]
    base = LIBRARY / c['pack'] / 'mpq' / 'source-assets'
    folder, stem = (base / c['src']).parent, Path(c['src']).name
    raw = (folder / f'{stem}.m2').read_bytes()
    ops = _recipe(c['src'] + '.m2', c['pack'], raw)
    for op in ops:
        if op.get('name') in c['textures']:
            op['name'] = c['textures'][op['name']]
    m2, _ = m2_ops.apply_ops_bytes(raw, ops)
    out = {c['dst'] + '.m2': bytes(m2)}
    for f in sorted(folder.iterdir()):
        low = f.name.lower()
        if not low.startswith(stem.lower()):
            continue
        tail = f.name[len(stem):]
        if low.endswith('.anim'):
            out[c['dst'] + tail] = f.read_bytes()
        elif low.endswith('.skin'):
            data = f.read_bytes()
            skin, _ = skin_ops.apply_ops_bytes(data, bytes(m2), _recipe(c['src'] + tail, c['pack'], data))
            out[c['dst'] + tail] = bytes(skin)
    return out


def write(files: Dict[str, bytes], check: bool = False) -> int:
    """Write source-assets and parsed-assets (uppercase); the number of files that differed."""
    changed = 0
    for path, data in files.items():
        for p in (OUT / 'source-assets' / path, OUT / 'parsed-assets' / path.upper()):
            if p.exists() and p.read_bytes() == data:
                continue
            changed += 1
            if not check:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
    return changed
