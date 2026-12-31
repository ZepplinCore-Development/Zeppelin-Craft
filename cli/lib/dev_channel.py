"""F-241 launcher DEV channel: test builds for test hosts, never for players.

nginx/wow/DEV/ mirrors the release layout (DEV/MPQ/, DEV/EXE64/, DEV/LAUNCHER/) and has its own
DEV/patch_register.json in the release register's shape. A launcher run with `--channel dev` (launcher
3.4.0+) lays that register over the release one: a DEV entry replaces the release entry of the same name
whole, and every file it lists comes from DEV/<folder>/. Release launchers never read DEV/.

Rules the launcher imposes (see Launcher/channel.go):
- A DEV bundle lists EVERY member. A member it leaves out is no longer downloaded at all.
- A DEV entry's version must never equal a release version of the same letter, past or future, or a host
  records the file it has as current and never fetches the other one. DEV versions sit DEV_BAND (0x80000)
  above release (dev_version / dev_floor), out of reach of release builds.
- Launcher groups (GROUP-<name>) are refused: a DEV letter would have to replace the whole group line.
"""
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib.env import NGINX_PATH
from lib.patch_register import load_register, next_version, save_register

DEV_DIR = NGINX_PATH / 'DEV'
TOOLS_DIR = DEV_DIR / 'TOOLS'


def md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def size_mb(path: Path, digits: int = 2) -> float:
    return round(path.stat().st_size / (1024 * 1024), digits)


def now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def load_dev() -> dict:
    DEV_DIR.mkdir(parents=True, exist_ok=True)
    return load_register(DEV_DIR)


def save_dev(reg: dict) -> None:
    if not save_register(reg, DEV_DIR):
        raise RuntimeError(f'could not write {DEV_DIR / "patch_register.json"}')


def release_entry(name: str) -> Optional[dict]:
    return load_register(NGINX_PATH).get('patches', {}).get(name)


# DEV versions live DEV_BAND above release. The launcher calls a file current when the version it recorded equals
# the served one (string compare), so a DEV vCF followed by a release vCF of the same letter left the test host
# on the DEV file (2026-12-06, PATCH-A). Release would need 0x80000 builds of one letter to reach the band.
DEV_BAND = 0x80000


def dev_floor(name: str) -> int:
    """The lowest DEV version `name` may take: its release version + DEV_BAND."""
    return int((release_entry(name) or {}).get('version', 0) or 0) + DEV_BAND


def dev_version(name: str, dev: dict) -> int:
    """A version in the DEV band, above both the release entry and the previous DEV entry of `name`."""
    prev = int(dev.get('patches', {}).get(name, {}).get('version', 0) or 0)
    return next_version(max(dev_floor(name), prev))


def refuse_grouped(name: str) -> None:
    rel = load_register(NGINX_PATH).get('patches', {}).get(name, {})
    if rel.get('group'):
        raise ValueError(f"{name} is in launcher group {rel['group']!r}: DEV cannot override one letter of a group")


def publish_entry(name: str, serve_dir: str, files: List[Tuple[Path, str]], meta: dict) -> dict:
    """Copy `files` ((source, served name)) to DEV/<serve_dir>/ and register `name` in the DEV register.

    One file whose served name equals `name` = a single-file entry; anything else = a bundle with `files`.
    Returns the written entry.
    """
    refuse_grouped(name)
    dest = DEV_DIR / serve_dir
    members = []
    for src, served in files:
        target = dest / served
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + '.part')
        shutil.copy2(src, tmp)
        tmp.replace(target)          # a host syncing right now never reads a half-copied file
        members.append({'name': served, 'checksum': md5(target), 'size_mb': size_mb(target)})
    dev = load_dev()
    entry = dict(meta)
    entry.setdefault('requires', [])
    entry.setdefault('required_for', [])
    entry['build_source'] = entry.get('build_source', 'dev')
    entry['version'] = dev_version(name, dev)
    entry['last_modified'] = now()
    if len(members) == 1 and members[0]['name'] == name:
        entry['checksum'] = members[0]['checksum']
        entry['size_mb'] = members[0]['size_mb']
        entry.pop('files', None)
    else:
        entry['files'] = members
        entry['size_mb'] = round(sum(m['size_mb'] for m in members), 2)
        entry['checksum'] = hashlib.md5(''.join(m['checksum'] for m in members).encode()).hexdigest()
    dev.setdefault('patches', {})[name] = entry
    save_dev(dev)
    return entry


def publish_launcher(binaries: Dict[str, Path], version: str) -> dict:
    """DEV/LAUNCHER/<file> + a DEV `launcher` block: test hosts self-update to this build."""
    dest = DEV_DIR / 'LAUNCHER'
    dest.mkdir(parents=True, exist_ok=True)
    block = {'version': version}
    for osname, src in binaries.items():
        target = dest / src.name
        tmp = target.with_name(target.name + '.part')
        shutil.copy2(src, tmp)
        tmp.replace(target)
        block[osname] = {'file': src.name, 'checksum': md5(target), 'size_mb': size_mb(target)}
    dev = load_dev()
    dev['launcher'] = block
    save_dev(dev)
    return block


def clear(names: List[str], launcher: bool = False) -> List[str]:
    """Drop DEV entries (and their DEV files); test hosts go back to the release entry on their next sync."""
    dev = load_dev()
    gone = []
    for name in names:
        entry = dev.get('patches', {}).pop(name, None)
        if entry is None:
            continue
        gone.append(name)
        for served in [f['name'] for f in entry.get('files', [])] or [name]:
            for p in DEV_DIR.glob(f'*/{served}'):
                p.unlink(missing_ok=True)
    if launcher and dev.pop('launcher', None) is not None:
        gone.append('launcher')
    save_dev(dev)
    if launcher:
        for p in (DEV_DIR / 'LAUNCHER').glob('*'):
            p.unlink(missing_ok=True)
    return gone


def status() -> List[dict]:
    dev = load_dev()
    rel = load_register(NGINX_PATH).get('patches', {})
    rows = []
    for name, e in sorted(dev.get('patches', {}).items()):
        r = rel.get(name) or {}
        rows.append({'name': name, 'dev_version': e.get('version'), 'release_version': r.get('version'),
                     'dev_md5': e.get('checksum'), 'release_md5': r.get('checksum'),
                     'source': e.get('source', ''), 'last_modified': e.get('last_modified')})
    if dev.get('launcher'):
        rows.append({'name': 'launcher', 'dev_version': dev['launcher'].get('version'),
                     'release_version': (load_register(NGINX_PATH).get('launcher') or {}).get('version')})
    return rows


def publish_tools(files: Dict[str, Path]) -> dict:
    """DEV/TOOLS/<name> + DEV/TOOLS/manifest.json (name -> md5, size): what the test-host agent pulls to
    update itself (agent code, Wine, Xvfb). Not a launcher entry: the launcher only installs client files."""
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    mf_path = TOOLS_DIR / 'manifest.json'
    manifest = json.loads(mf_path.read_text()) if mf_path.exists() else {}
    for name, src in files.items():
        target = TOOLS_DIR / name
        tmp = target.with_name(target.name + '.part')
        shutil.copy2(src, tmp)
        tmp.replace(target)
        manifest[name] = {'md5': md5(target), 'size': target.stat().st_size, 'published': now()}
    tmp = mf_path.with_name('manifest.json.part')
    tmp.write_text(json.dumps(manifest, indent=2) + '\n')
    tmp.replace(mf_path)
    return manifest


def publish_stock(files: Dict[str, Path]) -> int:
    """Hard-link the stock 3.3.5a MPQs into DEV/TOOLS/stock/ (same filesystem: no extra space) and list them in
    the TOOLS manifest by size only (17 GB is not re-hashed). A test host's bootstrap seeds its Data/ from them."""
    mf_path = TOOLS_DIR / 'manifest.json'
    manifest = json.loads(mf_path.read_text()) if mf_path.exists() else {}
    for name, src in files.items():
        target = TOOLS_DIR / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not (target.exists() and target.stat().st_ino == src.stat().st_ino):
            target.unlink(missing_ok=True)
            try:
                os.link(src, target)
            except OSError:
                shutil.copy2(src, target)
        manifest[name] = {'size': target.stat().st_size, 'kind': 'stock', 'published': now()}
    tmp = mf_path.with_name('manifest.json.part')
    tmp.write_text(json.dumps(manifest, indent=2) + '\n')
    tmp.replace(mf_path)
    return sum(m['size'] for k, m in manifest.items() if k.startswith('stock/'))
