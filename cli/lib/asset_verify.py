"""Check every asset recipe against the files on disk (ACT-203, `zep build asset-mods --verify`).

Two recipe files are read from each zpak:

  model_transforms.json      replayed by the build. Each recipe is replayed here into a scratch folder
                             (base hash, ops, result hash) and compared with the file in parsed-assets.
  asset_recipes*.json        provenance of files converted or copied once, not replayed by the build:
                             base.sha256 against the base file, result.sha256 (base.sha256 when `edits`
                             is empty) against the copies in source-assets and parsed-assets.

A base in asset_recipes*.json is `path` (see lib/asset_base.py) or `source`, relative to the project folder.

Problems fail the check. Recipes that record no base or result hash are only listed: they cannot be
checked for that half. Nothing in a zpak is written.
"""
import json
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional

from lib.asset_base import BaseError, find_ci, resolve_base, sha256_file

WORKERS = 4            # texture recolours are pure Python, up to a minute each
CRAFT = Path(__file__).resolve().parents[2]


@dataclass
class Report:
    checked: int = 0
    problems: List[dict] = field(default_factory=list)     # where, recipe, problem, origin
    no_base_hash: List[str] = field(default_factory=list)
    no_result_hash: List[str] = field(default_factory=list)


def _line_of(text: str, key: str) -> int:
    """Line number of a recipe's key in its JSON file."""
    at = text.find(json.dumps(key, ensure_ascii=False) + ':')
    if at < 0:
        at = text.find(json.dumps(key) + ':')
    return text.count('\n', 0, at) + 1 if at >= 0 else 1


def _origin(cfg: dict) -> str:
    """Where to get the base file again, for the reader of a report."""
    b = cfg.get('base') or {}
    parts = [b.get('kind'), b.get('client'), b.get('pack') or b.get('zpak'), b.get('path') or b.get('source')]
    text = ' '.join(p for p in parts if p) or (f"copy of {cfg['copy_from']}" if cfg.get('copy_from')
                                               else 'this zpak\'s source-assets')
    again = cfg.get('regenerate') or cfg.get('command')
    return text + (f'; again: {again}' if again else '')


def _shipped(zpak: Path, rel: str, want: str) -> Optional[str]:
    """Problem with the parsed-assets copy, or None when it has the wanted hash."""
    f = zpak / 'mpq' / 'parsed-assets' / rel.upper()
    if not f.is_file():
        return 'shipped file missing from parsed-assets'
    got = sha256_file(f)
    return None if got == want else f'shipped file in parsed-assets differs: expected {want}, actual {got}'


def _replay(job: tuple) -> tuple:
    """(recipe, problem or None, seconds): one recipe replayed into the scratch folder (worker process)."""
    from lib.patch_builder import replay_recipe
    zpak, rel, cfg, scratch = job
    start = time.time()
    status, message = replay_recipe(zpak, rel, cfg, scratch, model_dir=zpak / 'mpq' / 'parsed-assets')
    out = scratch / rel.upper()
    if status == 'ERR' or not out.is_file():
        bad = 'replay failed: ' + ' '.join(message.split())
    else:
        bad = _shipped(zpak, rel, sha256_file(out))
    return rel, bad, time.time() - start


def _check_transforms(zpak: Path, recipes: dict, scratch: Path, pool) -> Iterable[tuple]:
    # two rounds: a skin recipe reads the model its own recipe wrote (patch_builder.recipe_order)
    for skins in (False, True):
        jobs = [(zpak, rel, cfg, scratch) for rel, cfg in recipes.items()
                if rel.upper().endswith('.SKIN') == skins]
        for rel, bad, secs in pool.map(_replay, jobs):
            if os.environ.get('ASSET_VERIFY_TIMES'):
                print(f'{secs:7.1f} s  {zpak.name}  {rel}', file=sys.stderr)
            if bad:
                yield rel, bad


def _check_records(zpak: Path, recipes: dict) -> Iterable[tuple]:
    for rel, cfg in recipes.items():
        base = cfg.get('base') or {}
        want = (base.get('sha256') or '').lower()
        if base.get('path'):
            try:
                resolve_base(base, zpak)
            except BaseError as e:
                yield rel, ' '.join(str(e).split())
        elif base.get('source'):
            f = find_ci(CRAFT.parent, base['source'])
            if not f:
                yield rel, f"base file missing: {base['source']}"
            elif want and sha256_file(f) != want:
                yield rel, f'base file differs: expected {want}, actual {sha256_file(f)}'
        else:
            yield rel, 'base names no file (path or source)'
        result = _record_result(cfg)
        if not result:
            continue
        src = find_ci(zpak / 'mpq' / 'source-assets', rel)
        if not src:
            yield rel, 'file missing from source-assets'
        elif sha256_file(src) != result:
            yield rel, f'file in source-assets differs: expected {result}, actual {sha256_file(src)}'
        bad = _shipped(zpak, rel, result)
        if bad:
            yield rel, bad


def _record_result(cfg: dict) -> str:
    got = (cfg.get('result') or {}).get('sha256')
    if not got and not cfg.get('edits'):
        got = (cfg.get('base') or {}).get('sha256')
    return (got or '').lower()


def verify(zpaks_dir: Path, only: Iterable[str] = ()) -> Report:
    """Check the recipes of every zpak under zpaks_dir, or of the zpaks named in `only`."""
    rep, only = Report(), set(only)
    with ProcessPoolExecutor(WORKERS) as pool:
        for zpak in sorted(Path(zpaks_dir).iterdir()):
            if only and zpak.name not in only:
                continue
            files = [zpak / 'model_transforms.json'] + sorted(zpak.glob('asset_recipes*.json'))
            for path in files:
                if not path.is_file():
                    continue
                where = f'zpaks/{zpak.name}/{path.name}'
                text = path.read_text()
                try:
                    data = json.loads(text)
                except json.JSONDecodeError as e:
                    rep.problems.append(dict(where=f'{where}:{e.lineno}', recipe='(whole file)', problem=f'not valid JSON: {e}', origin=''))
                    continue
                recipes = {k: v for k, v in data.items() if isinstance(v, dict) and not k.startswith('_')}
                replayed = path.name == 'model_transforms.json'
                rep.checked += len(recipes)
                for rel, cfg in recipes.items():
                    name = f'{where}:{_line_of(text, rel)}  {rel}'
                    if not (cfg.get('base_sha256') or (cfg.get('base') or {}).get('sha256')):
                        rep.no_base_hash.append(name)
                    if not (cfg.get('result_sha256') if replayed else _record_result(cfg)):
                        rep.no_result_hash.append(name)
                with tempfile.TemporaryDirectory(prefix='asset-verify-') as tmp:
                    found = (_check_transforms(zpak, recipes, Path(tmp), pool) if replayed
                             else _check_records(zpak, recipes))
                    for rel, problem in found:
                        rep.problems.append(dict(where=f'{where}:{_line_of(text, rel)}', recipe=rel, problem=problem,
                                                 origin=_origin(recipes[rel])))
    return rep
