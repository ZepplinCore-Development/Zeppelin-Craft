"""Where a model_transforms.json recipe starts from (ACT-203, "Base resolution").

A recipe may name its base file outside its own zpak:

  "base": { "kind": "library", "path": "COMMUNITY/<pack>/files/<MPQ>/WORLD/...", "sha256": "..." }

  kind      path is relative to                                             extra field
  library   the Asset Library root (COMMUNITY/..., STOCK/...)
  zpak      zpaks/<zpak>/mpq/source-assets, else zpaks/<zpak>/              "zpak": name
            (write mpq/parsed-assets/... for a file that only exists there)
  pack      Asset Library COMMUNITY pack: its folder, else its game files   "pack": source.json name
            (every `files` folder of source.json)
  client    the stock 3.3.5a client, a game path (last MPQ in load order)
  self      this zpak's source-assets, else the zpak folder (donors/...)

Paths match case-insensitively. `sha256` is required: a missing file, or no candidate with that hash,
raises BaseError and the build stops. `note` is free text. Nothing is ever written to the base.

The base goes straight into parsed-assets, after the resource parser ran, so a parse build does not pull
the file's textures and doodads into the zpak: ship what the edited file needs yourself (an override of a
file another patch ships needs nothing).
"""
import hashlib
from pathlib import Path
from typing import List, Optional

KINDS = ('library', 'zpak', 'client', 'pack', 'self')
_FIELDS = {'kind', 'path', 'sha256', 'note', 'zpak', 'pack'}


class BaseError(ValueError):
    """The recipe's base cannot be used (bad block, missing file, wrong hash)."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def find_ci(root: Path, rel: str) -> Optional[Path]:
    """The file `rel` under `root`, matching every path part case-insensitively."""
    level = [Path(root)]
    for part in rel.replace('\\', '/').split('/'):
        nxt = []
        for d in level:                    # two folders may differ only in case (Maps/ and maps/)
            if (d / part).exists():
                nxt.append(d / part)
            if d.is_dir():
                nxt += [c for c in d.iterdir() if c.name != part and c.name.lower() == part.lower()]
        level = nxt
        if not level:
            return None
    return next((p for p in level if p.is_file()), None)


def _roots(base: dict, zpak_path: Path) -> List[Path]:
    from lib import model_sources as ms
    kind = base['kind']
    if kind == 'library':
        return [ms.COMMUNITY_LIBRARY.parent]
    if kind == 'client':
        return [ms.STOCK_FILES / m for m in reversed(ms.STOCK_MPQ_ORDER)]
    if kind == 'pack':
        d = ms.library_dirs().get(base['pack'])
        if not d:
            raise BaseError(f"base: no Asset Library pack named {base['pack']}")
        import json
        subs = json.loads((d / 'source.json').read_text()).get('files') or []
        return [d] + [d / s for s in reversed(subs)]           # later folder wins in the client
    root = zpak_path if kind == 'self' else Path(zpak_path).parent / base['zpak']
    if not root.is_dir():
        raise BaseError(f'base: no zpak folder {root}')
    return [root / 'mpq' / 'source-assets', root]


def check_block(base: dict) -> None:
    """Raise BaseError unless the block has a known kind and every field that kind needs."""
    if not isinstance(base, dict) or base.get('kind') not in KINDS:
        raise BaseError(f"base: kind must be one of {', '.join(KINDS)}")
    kind = base['kind']
    need = ['path', 'sha256'] + ([kind] if kind in ('zpak', 'pack') else [])
    missing = [k for k in need if not base.get(k)]
    if missing:
        raise BaseError(f"base ({kind}): missing {', '.join(missing)}")
    unknown = sorted(set(base) - _FIELDS)
    if unknown:
        raise BaseError(f"base ({kind}): unknown field {', '.join(unknown)}")
    path = base['path'].replace('\\', '/')
    if path.startswith('/') or '..' in path.split('/'):
        raise BaseError(f'base ({kind}): path must be relative, without ..')


def resolve_base(base: dict, zpak_path: Path) -> Path:
    """The file a recipe's `base` block names, checked against its sha256."""
    check_block(base)
    want, seen = base['sha256'].lower(), []
    for root in _roots(base, Path(zpak_path)):
        f = find_ci(root, base['path'])
        if f:
            got = sha256_file(f)
            if got == want:
                return f
            seen.append(f'{got}  {f}')
    if not seen:
        raise BaseError(f"base ({base['kind']}): {base['path']} not found")
    raise BaseError(f"base ({base['kind']}) sha256 mismatch\n          expected {want}\n          actual   "
                    + '\n          actual   '.join(seen))
