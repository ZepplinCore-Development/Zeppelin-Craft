"""Ship the higher-res item textures `hd_item_sources` found for a port zpak (ACI-598).

`zep goblin hd-ship --port <key>`: the plan lives in the zpak as
`hd_item_textures.json` (tracked; the BLPs are not):

    {"applied": false, "files": {"item/...blp": {"src", "file", "size", "sha256"}}}

`file` is relative to /workspace/project/Zeppelin-Tools. While `applied` is false
nothing changes and the generator keeps cutting TextureComponents to 1x (ACI-486).
Once it is true, `apply()` runs at the end of every item_icons gen pass, so a
regenerated or freshly checked out zpak gets the same files back.
"""
import hashlib
import json
import os
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

from . import hd_item_sources as H

TOOLS = Path('/workspace/project/Zeppelin-Tools')
MANIFEST = 'hd_item_textures.json'


def _sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(zpak_dir) -> dict:
    p = Path(zpak_dir) / MANIFEST
    return json.loads(p.read_text()) if p.exists() else {'applied': False, 'files': {}}


def save(zpak_dir, m: dict) -> None:
    (Path(zpak_dir) / MANIFEST).write_text(json.dumps(m, indent=1, sort_keys=True) + '\n')


def applied(zpak_dir) -> bool:
    return bool(load(zpak_dir)['applied'])


def plan(zpak_dir, rows: List[dict]) -> dict:
    """Manifest from an hd_item_sources.report: every row PATCH-Q does not already
    cover that has a better source. Keeps the current `applied` flag."""
    files = {}
    for r in rows:
        b = r['best']
        if r['client'] == 'patch-q' or not b:
            continue
        files[r['path']] = {'src': b['src'], 'size': list(b['size']), 'sha256': _sha(b['file']),
                            'file': os.path.relpath(b['file'], TOOLS)}
    return {'applied': load(zpak_dir)['applied'], 'files': files}


def verified_files(m: dict) -> Dict[str, Path]:
    """client path -> source file; raises when a source is gone or has changed."""
    out = {}
    for rel, e in m['files'].items():
        p = TOOLS / e['file']
        if not p.is_file():
            raise FileNotFoundError(f'{rel}: source missing: {p}')
        if _sha(p) != e['sha256']:
            raise ValueError(f'{rel}: source changed since the plan: {p}')
        out[rel] = p
    return out


def apply(zpak_dir) -> Tuple[int, int]:
    """Put every planned file into mpq/source-assets (over the file already at that
    path, whatever its case) and into parsed-assets, which is never left without a
    copy: another session may pack at any moment (ACI-548). Returns (written, unchanged)."""
    files = verified_files(load(zpak_dir))
    have = dict(H.shipped_item_blps(str(zpak_dir)))
    parsed = Path(zpak_dir) / 'mpq' / 'parsed-assets'
    written = same = 0
    for rel, src in files.items():
        dest = Path(have.get(rel) or Path(zpak_dir) / 'mpq' / 'source-assets' / rel)
        stale = [d for d in (dest, parsed / rel.upper())
                 if not d.is_file() or _sha(d) != _sha(src)]
        if not stale:
            same += 1
            continue
        for d in stale:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, d)
        written += 1
    return written, same


def stage_overlay(zpak_dirs, out_dir) -> int:
    """Copy the planned files of several zpaks to their archive paths under out_dir
    (for a test-client PATCH-ZZ overlay). Real copies: mpqcli stores a symlink under
    its target's path. Returns the number of files."""
    n = set()
    for z in zpak_dirs:
        for rel, src in verified_files(load(z)).items():
            dest = Path(out_dir) / rel.upper()
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            n.add(rel)
    return len(n)
