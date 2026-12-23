"""Higher-resolution sources for the Cata item textures a port zpak ships (ACI-598).

`zep goblin hd-sources --port <key>` lists every Item\\ObjectComponents and
Item\\TextureComponents BLP under the port zpak's mpq/source-assets, with:

  * shipped   - the size we ship (TextureComponents are cut to the 1x WotLK
                region by item_icons._fit_texture_components, I-486);
  * cata      - the size of the 4.3.4 original in the Whitemane extract;
  * target    - for a TextureComponent the size a section has at
                componentTextureLevel 9 (512 atlas: 2x the WotLK region); stock
                PATCH-Q armour (Project Reforged, 4x files) draws at that size;
  * sources   - every community pack copy (same client path) and the retail
                CASC copy (community listfile path -> FileDataID -> local store),
                with its size.

A texture "has a source" when some copy is at least `target` (TextureComponents)
or larger than the Cata original (ObjectComponents). The Cata original itself
counts: the port shrank it, so a 2x Cata file is already a 2x source.

Nothing is shipped or copied: this is a report (JSON + text).
"""
import json
import os
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .blp_ops import WOTLK_COMPONENT_SIZE

LIB = Path('/workspace/project/Zeppelin-Tools/Asset Library/COMMUNITY')

# (label, roots under LIB) - the community packs we already use or hold (F-216).
# Mados-Azeroth-Remastered (client source) and the WoW-HD zip (PATCH-V renderer
# data) carry no item textures, so they are not scanned.
PACKS: List[Tuple[str, List[str]]] = [
    ('maribeth', ['patch-hd-everything/mpq/parsed-assets', 'patch-hd-everything/mpq/source-assets']),
    ('reforged', ['projectreforged-wotlk-1.5.5/files']),
    ('wotlkhd', ['world of warcraft 3.3.5a hd/files']),
    ('cata-sl', ['cata-sl-retroport-2025-07/files']),
    ('appletrey', ['appletrey-2026-07-27/files']),
]

_ITEM_DIRS = ('item/texturecomponents/', 'item/objectcomponents/')


def blp_size(p) -> Optional[Tuple[int, int]]:
    """(width, height) of a BLP2 file, or None."""
    try:
        with open(p, 'rb') as f:
            h = f.read(20)
    except OSError:
        return None
    if len(h) < 20 or h[:4] != b'BLP2':
        return None
    return struct.unpack_from('<II', h, 12)


def _item_rel(path: str) -> Optional[str]:
    """Lower-case `item/...` client path inside a pack tree, or None."""
    low = path.replace('\\', '/').lower()
    i = low.find('item/')
    while i >= 0:
        rel = low[i:]
        if rel.startswith(_ITEM_DIRS):
            return rel
        i = low.find('item/', i + 1)
    return None


def _index_tree(root: Path) -> Dict[str, str]:
    """item client path (lower) -> abs file, for every item BLP under `root`.
    A pack's PATCH-* folders are walked in name order, so a later patch wins."""
    out: Dict[str, str] = {}
    if not root.exists():
        return out
    tops = sorted(root.iterdir()) if root.is_dir() else []
    for top in tops:
        for dp, _dn, fns in os.walk(top):
            for fn in fns:
                if not fn.lower().endswith('.blp'):
                    continue
                p = os.path.join(dp, fn)
                rel = _item_rel(os.path.relpath(p, root))
                if rel:
                    out[rel] = p
    return out


def pack_indexes() -> Dict[str, Dict[str, str]]:
    idx = {}
    for label, roots in PACKS:
        d: Dict[str, str] = {}
        for r in roots:
            for k, v in _index_tree(LIB / r).items():
                d.setdefault(k, v)
        idx[label] = d
    return idx


def shipped_item_blps(zpak_dir: str) -> List[Tuple[str, str]]:
    """(client path lower, abs file) for every item BLP the zpak ships."""
    root = os.path.join(zpak_dir, 'mpq', 'source-assets')
    out = []
    for dp, _dn, fns in os.walk(root):
        for fn in fns:
            if fn.lower().endswith('.blp'):
                p = os.path.join(dp, fn)
                rel = _item_rel(os.path.relpath(p, root))
                if rel:
                    out.append((rel, p))
    return sorted(out)


def target_size(rel: str) -> Optional[Tuple[int, int]]:
    """Section size at componentTextureLevel 9 for a TextureComponent, else None."""
    parts = rel.split('/')
    if len(parts) > 2 and parts[1] == 'texturecomponents':
        s = WOTLK_COMPONENT_SIZE.get(parts[2])
        if s:
            return (s[0] * 2, s[1] * 2)
    return None


def _retail(rel: str):
    from . import casc_store, retail
    by_path, _ = retail.listfile()
    fd = by_path.get(rel)
    if fd is None:
        return None, None
    p = casc_store.path(fd)
    return fd, (str(p) if p else None)


def report(zpak_dir: str, whitemane_file, stock_has=None, q_has=None) -> List[dict]:
    """One row per shipped item BLP. `whitemane_file(rel)` -> abs path of the
    4.3.4 original or None (goblin _GenCtx.whitemane_file). `q_has(rel)` / `stock_has(rel)`
    -> True when PATCH-Q / stock 3.3.5a carries the path. row['client']:
      'patch-q' - the PATCH-Z build drops our copy (PATCH-Q's HD file wins): nothing to do;
      'stock'   - our Cata copy ships and replaces the stock 1x file;
      None      - Cata-only path."""
    packs = pack_indexes()
    rows = []
    for rel, p in shipped_item_blps(zpak_dir):
        wm = whitemane_file(rel)
        row = {
            'path': rel,
            'bytes': os.path.getsize(p),
            'shipped': blp_size(p),
            'cata': blp_size(wm) if wm else None,
            'target': target_size(rel),
            'sources': [],
        }
        if wm:
            row['sources'].append({'src': 'cata-original', 'file': wm, 'size': row['cata']})
        for label, d in packs.items():
            f = d.get(rel)
            if f:
                row['sources'].append({'src': label, 'file': f, 'size': blp_size(f)})
        fd, f = _retail(rel)
        if fd is not None:
            row['retail_fdid'] = fd
            row['sources'].append({'src': 'retail', 'file': f,
                                   'size': blp_size(f) if f else None})
        row['client'] = ('patch-q' if q_has and q_has(rel) else
                         'stock' if stock_has and stock_has(rel) else None)
        row['best'] = _best(row)
        rows.append(row)
    return rows


def _area(s):
    return s[0] * s[1] if s else 0


def _best(row) -> Optional[dict]:
    """Largest copy that beats what we need: >= target for a TextureComponent,
    > the Cata original for an ObjectComponent (> shipped when no original)."""
    need = row['target']
    floor = _area(row['cata'] or row['shipped'])
    cands = []
    for s in row['sources']:
        sz = s['size']
        if not sz:
            continue
        if need:
            if sz[0] >= need[0] and sz[1] >= need[1]:
                cands.append(s)
        elif _area(sz) > floor:
            cands.append(s)
    if not cands:
        return None
    # prefer the larger file; on a tie the Cata original (our own source, no
    # licence question), then the order sources were listed in
    rank = {s['src']: -i for i, s in enumerate(row['sources'])}
    return max(cands, key=lambda s: (_area(s['size']), rank[s['src']]))


def text(rows: List[dict]) -> str:
    fmt = lambda s: '%dx%d' % tuple(s) if s else '-'
    lines = []
    for r in rows:
        b = r['best']
        others = ' '.join('%s=%s' % (s['src'], fmt(s['size'])) for s in r['sources']
                          if s['src'] != 'cata-original')
        lines.append('%-8s %-80s shipped %-8s cata %-8s target %-8s best %-22s %s' % (
            r.get('client') or '', r['path'], fmt(r['shipped']), fmt(r['cata']), fmt(r['target']),
            ('%s %s' % (b['src'], fmt(b['size']))) if b else 'NO SOURCE', others))
    return '\n'.join(lines)


def write_json(rows, out):
    with open(out, 'w') as f:
        json.dump(rows, f, indent=1)
        f.write('\n')
