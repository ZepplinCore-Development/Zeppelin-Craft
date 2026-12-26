"""
Patch register management for Zeppelin-Craft CLI.

Handles reading, writing, and updating the patch_register.json file
that tracks MPQ patch metadata for the launcher.

The register lives at the NGINX distribution path and is the source
of truth for the launcher's update detection.
"""

import copy
import fcntl
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from lib.env import NGINX_PATH as DEFAULT_NGINX_PATH
from lib.logging_config import get_logger

logger = get_logger('lib.patch_register')

REGISTER_FILENAME = 'patch_register.json'


def load_register(nginx_path: Path = None) -> Dict[str, Any]:
    """Load the patch register from NGINX path.

    Args:
        nginx_path: Path to NGINX root directory. Defaults to DEFAULT_NGINX_PATH.

    Returns:
        Parsed register dict, or empty skeleton if file not found.
    """
    nginx_path = nginx_path or DEFAULT_NGINX_PATH
    register_path = nginx_path / REGISTER_FILENAME

    if not register_path.exists():
        logger.warning(f"Patch register not found at {register_path}, using skeleton")
        return _create_skeleton()

    try:
        with open(register_path, 'r') as f:
            data = unfold_groups(json.load(f))
        logger.info(f"Loaded patch register: build #{data.get('server_metadata', {}).get('build_number', '?')}")
        data[_SNAPSHOT_KEY] = copy.deepcopy(data)  # what this writer saw; save_register merges against it
        return data
    except (json.JSONDecodeError, PermissionError) as e:
        logger.error(f"Failed to load patch register: {e}")
        return _create_skeleton()


def save_register(register: Dict[str, Any], nginx_path: Path = None) -> bool:
    """Save the patch register to NGINX path, merging with anything written since it was loaded.

    Several sessions write this file (patch-mpq builds, exe and launcher ships), and a build holds its
    copy for minutes. A plain overwrite reverted entries registered in between (2026-10-18: a PATCH-Z
    build put WowClient64 back from v2 to v1). So under an exclusive lock the current file is re-read
    and only what THIS writer changed relative to its load snapshot is applied: per entry for
    `patches`, per key at the top level. If both changed the same entry, this writer wins. The write
    is atomic (temp file + rename), and `register` is updated in place to the merged result, so a
    caller that keeps editing and saves again does not revert the other writer either.

    Args:
        register: Register data to save (from load_register, or built from scratch).
        nginx_path: Path to NGINX root directory.

    Returns:
        True if saved successfully.
    """
    nginx_path = nginx_path or DEFAULT_NGINX_PATH
    register_path = nginx_path / REGISTER_FILENAME
    snapshot = register.pop(_SNAPSHOT_KEY, None)

    try:
        with open(register_path.with_name(REGISTER_FILENAME + '.lock'), 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            current = None
            current_raw = None
            if snapshot is not None and register_path.exists():
                try:
                    with open(register_path, 'r') as f:
                        current_raw = json.load(f)
                    current = unfold_groups(copy.deepcopy(current_raw))
                except (json.JSONDecodeError, OSError):
                    current = None
            previous_raw = current_raw if current is not None else None
            if previous_raw is None and register_path.exists():
                try:
                    with open(register_path, 'r') as f:
                        previous_raw = json.load(f)
                except (json.JSONDecodeError, OSError):
                    previous_raw = None

            merged = _merge_register(snapshot, register, current) if current is not None else register
            merged['last_updated'] = _utc_timestamp()

            tmp = register_path.with_name(f'.{REGISTER_FILENAME}.{os.getpid()}.tmp')
            with open(tmp, 'w') as f:
                json.dump(fold_groups(merged, previous_raw), f, indent=2)
                f.write('\n')
            os.replace(tmp, register_path)

        if merged is not register:
            register.clear()
            register.update(merged)
        register[_SNAPSHOT_KEY] = copy.deepcopy(merged)
        logger.info(f"Saved patch register to {register_path}")
        return True
    except (PermissionError, OSError) as e:
        if snapshot is not None:
            register[_SNAPSHOT_KEY] = snapshot
        logger.error(f"Failed to save patch register: {e}")
        return False


_SNAPSHOT_KEY = '__loaded_snapshot__'  # in-memory only: popped before every write

# --- Launcher groups (F-167, launcher 3.3.2) ---------------------------------------------------------------
# Small patch letters can share ONE launcher line: every zpak of a letter whose zpak.json sets
# `launcher.group` ("Extras") lists that letter in the group. Each letter stays its own MPQ (load order is
# untouched); on the wire the group is one bundle entry 'GROUP-<name>' whose `files` are the letters'
# archives, each with its own md5 and version, so a player downloads only the letters that changed.
# In memory (everything load_register hands out) the letters are ordinary 'PATCH-<L>.MPQ' entries
# carrying `group`, so builders, regenerate and orphan cleanup work unchanged; save_register folds them.
GROUP_PREFIX = 'GROUP-'


def unfold_groups(data: Dict[str, Any]) -> Dict[str, Any]:
    """Replace each group bundle in data['patches'] with its member letters' own entries (in place)."""
    patches = data.get('patches') or {}
    for key in [k for k, e in patches.items() if isinstance(e, dict) and e.get('build_source') == 'group']:
        group = patches.pop(key)
        for member in group.get('files', []):
            entry = dict(member.get('entry') or {})
            entry.update({'version': member.get('version', entry.get('version', 0)),
                          'size_mb': member.get('size_mb', entry.get('size_mb', 0)),
                          'checksum': member.get('checksum', entry.get('checksum', '')),
                          'group': group.get('name', key[len(GROUP_PREFIX):])})
            patches[member['name']] = entry
    return data


def fold_groups(data: Dict[str, Any], previous_raw: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The on-disk form of an in-memory register: letters with a `group` collapse into one bundle entry.

    The bundle's version moves on (from the previous file's) whenever any member's md5 or the member set
    changes, which is what the launcher's line compares.
    """
    out = copy.deepcopy(data)
    patches = out.get('patches') or {}
    old = (previous_raw or {}).get('patches') or {}
    groups: Dict[str, List[str]] = {}
    for key, entry in patches.items():
        if isinstance(entry, dict) and entry.get('group') and key.upper().endswith('.MPQ'):
            groups.setdefault(entry['group'], []).append(key)
    for name, keys in groups.items():
        members = []
        for key in sorted(keys):
            entry = patches.pop(key)
            inner = {k: v for k, v in entry.items() if k != 'group'}
            members.append({'name': key, 'checksum': entry.get('checksum', ''),
                            'size_mb': entry.get('size_mb', 0), 'version': entry.get('version', 0),
                            'entry': inner})
        gkey = GROUP_PREFIX + name
        prev = old.get(gkey) or {}
        sig = [(m['name'], m['checksum']) for m in members]
        prev_sig = [(m.get('name'), m.get('checksum')) for m in prev.get('files', [])]
        version = prev.get('version', 0)
        if sig != prev_sig or not version:
            version = next_version(version)
        patches[gkey] = {
            'name': name,
            'description': '\n'.join(f"{m['name'][:-4]} - {m['entry'].get('description', '')}" for m in members),
            'requires': [],
            'required_for': [],
            'build_source': 'group',
            'version': version,
            'size_mb': round(sum(m['size_mb'] for m in members), 1),
            'checksum': hashlib.md5(''.join(c for _, c in sig).encode()).hexdigest(),
            'last_modified': max((m['entry'].get('last_modified', '') for m in members), default='')
            if sig == prev_sig and prev else _utc_timestamp(),
            'files': members,
        }
    return out


def zpak_group(zpaks: List[Dict[str, Any]]) -> Optional[str]:
    """The launcher group of a letter: the first `launcher.group` among its zpaks, or None."""
    for z in zpaks:
        g = (z.get('manifest') or {}).get('launcher', {}).get('group')
        if g:
            return g
    return None


# The launcher shows one line per letter (ACF-167). Longer text ran out of its window.
DESCRIPTION_MAX = 80


def one_line(text: str, limit: int = DESCRIPTION_MAX) -> str:
    """`text` on one line, cut at a word to at most `limit` characters."""
    line = ' '.join((text or '').split())
    if len(line) <= limit:
        return line
    return line[:limit - 3].rsplit(' ', 1)[0].rstrip(' ,;:-') + '...'


def letter_description(letter: str, zpaks: List[Dict[str, Any]]) -> str:
    """The one line players read for a patch letter: `launcher.description` of ONE of its zpaks.

    The zpak's own `description` is for developers and never reaches the register, except (shortened, with
    a warning) for a letter where no zpak has a launcher.description yet.
    """
    lines = [(z['name'], z['manifest']['launcher']['description']) for z in zpaks
             if (z.get('manifest') or {}).get('launcher', {}).get('description')]
    if not lines:
        logger.warning(f"PATCH-{letter}: no zpak has launcher.description - add one line "
                       f"(max {DESCRIPTION_MAX} characters) to one of its zpak.json files")
        return one_line(zpaks[0]['manifest'].get('description', '')) if zpaks else ''
    if len(lines) > 1:
        logger.warning(f"PATCH-{letter}: launcher.description in {', '.join(n for n, _ in lines)} - "
                       f"keep it in one zpak; using {lines[0][0]}")
    text = one_line(lines[0][1])
    if text != lines[0][1]:
        logger.warning(f"PATCH-{letter}: launcher.description of {lines[0][0]} is over {DESCRIPTION_MAX} "
                       f"characters or not one line - shortened to {text!r}")
    return text


_MISSING = object()


def _merge_register(snapshot: Dict[str, Any], ours: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """Apply what `ours` changed relative to `snapshot` onto `current` (the file as it is now)."""
    merged = copy.deepcopy(current)

    def apply(target: Dict[str, Any], base: Dict[str, Any], mine: Dict[str, Any], label: str):
        for key in set(base) | set(mine):
            was, now = base.get(key, _MISSING), mine.get(key, _MISSING)
            if was == now:
                continue  # untouched by this writer: keep whatever the file has now
            theirs = target.get(key, _MISSING)
            if theirs != was and theirs != now:
                logger.warning(f"Patch register: {label}{key} was also changed by another writer - keeping this writer's value")
            if now is _MISSING:
                target.pop(key, None)
            else:
                target[key] = copy.deepcopy(now)

    top_base = {k: v for k, v in snapshot.items() if k not in ('patches', 'last_updated')}
    top_mine = {k: v for k, v in ours.items() if k not in ('patches', 'last_updated')}
    apply(merged, top_base, top_mine, '')
    merged.setdefault('patches', {})
    apply(merged['patches'], snapshot.get('patches', {}), ours.get('patches', {}), 'patches.')
    return merged


# Patch versions are stored as plain ints (every deployed launcher unmarshals `version` as an int and
# compares it as a decimal string), but are DISPLAYED in hex and capped at 5 hex digits, so they fit
# the launcher's Version column. A counter past 0xFFFFF wraps to 1; it only has to differ from the
# version a player holds.
VERSION_MAX = 0xFFFFF


def next_version(version: int) -> int:
    """The version after `version`, wrapping inside 1..VERSION_MAX."""
    return version % VERSION_MAX + 1


def format_version(version) -> str:
    """Display form of a patch version: uppercase hex, e.g. 838 -> '346'."""
    return f"{version:X}" if isinstance(version, int) else str(version)


def update_patch_entry(register: Dict[str, Any], patch_name: str,
                       mpq_path: Path,
                       zpak_name: Optional[str] = None,
                       description: Optional[str] = None,
                       group: Optional[str] = None) -> Dict[str, Any]:
    """Update metadata for a single patch after building.

    Increments version, recalculates checksum and size, updates timestamp.

    Args:
        register: The full register dict (modified in place).
        patch_name: Patch key (e.g. "PATCH-Z.MPQ").
        mpq_path: Path to the built MPQ file.
        zpak_name: Display name for the patch (keeps existing if not provided).
        description: Patch description (keeps existing if not provided).

    Returns:
        The updated patch entry dict.
    """
    patches = register.setdefault('patches', {})
    entry = patches.get(patch_name, {})

    if zpak_name:
        entry['name'] = zpak_name
    if description:
        entry['description'] = description

    # Increment version
    entry['version'] = next_version(entry.get('version', 0))

    # Update file metadata
    if mpq_path.exists():
        entry['size_mb'] = round(mpq_path.stat().st_size / (1024 * 1024), 1)
        entry['checksum'] = _calculate_checksum(mpq_path)
    else:
        logger.warning(f"MPQ file not found for metadata update: {mpq_path}")

    entry['last_modified'] = _utc_timestamp()
    if group:
        entry['group'] = group  # one launcher line with the letter's other group members (fold_groups)
    else:
        entry.pop('group', None)

    patches[patch_name] = entry
    return entry


def bump_build_number(register: Dict[str, Any]) -> int:
    """Increment the server build number.

    Args:
        register: The full register dict (modified in place).

    Returns:
        The new build number.
    """
    metadata = register.setdefault('server_metadata', {})
    metadata['build_number'] = metadata.get('build_number', 0) + 1
    metadata['last_build_timestamp'] = _utc_timestamp()
    return metadata['build_number']


def bump_dbc_version(register: Dict[str, Any]) -> int:
    """Increment the DBC version (only for PATCH-Z builds).

    Args:
        register: The full register dict (modified in place).

    Returns:
        The new DBC version.
    """
    metadata = register.setdefault('server_metadata', {})
    metadata['dbc_version'] = metadata.get('dbc_version', 0) + 1
    return metadata['dbc_version']


def get_patch_output_path(nginx_path: Path, patch_name: str,
                          register: Dict[str, Any]) -> Path:
    """Resolve the output path for a patch MPQ file.

    All MPQ patches live under the MPQ/ subdirectory.
    Wow.exe lives under the EXE/ subdirectory.

    Args:
        nginx_path: Path to NGINX root directory.
        patch_name: Patch key (e.g. "PATCH-Z.MPQ", "Wow.exe").
        register: The full register dict.

    Returns:
        Absolute path where the file should be placed.
    """
    if patch_name.lower().endswith('.exe'):
        return nginx_path / 'EXE' / patch_name
    return nginx_path / 'MPQ' / patch_name


def _bundle_serve_dir(patch_key: str) -> str:
    """The served folder of a multi-file entry: client binaries are not under MPQ/ (Launcher/client.go)."""
    return {'WowClient64': 'EXE64', 'WarcraftXL': 'WXL'}.get(patch_key, 'MPQ')


def _patch_is_served(nginx_path: Path, patch_key: str, register: Dict[str, Any]) -> bool:
    """True when the entry's file is on disk; for a bundle, when every member is (no file has the key's name)."""
    members = register.get('patches', {}).get(patch_key, {}).get('files', [])
    if members:
        base = nginx_path / _bundle_serve_dir(patch_key)
        return all((base / m['name']).is_file() for m in members)
    return get_patch_output_path(nginx_path, patch_key, register).exists()


def format_register_summary(register: Dict[str, Any], nginx_path: Path = None) -> str:
    """Format the register for display.

    Args:
        register: The full register dict.
        nginx_path: NGINX path for resolving file existence.

    Returns:
        Formatted string for terminal display.
    """
    nginx_path = nginx_path or DEFAULT_NGINX_PATH
    metadata = register.get('server_metadata', {})
    patches = register.get('patches', {})

    lines = []
    lines.append(f"  Build #{metadata.get('build_number', '?')}  "
                 f"DBC v{metadata.get('dbc_version', '?')}  "
                 f"Updated: {register.get('last_updated', 'never')[:19]}")
    lines.append("")

    # Header
    lines.append(f"  {'Patch':<10} {'Name':<24} {'Version':<8} {'Size':<10} {'Source':<16} {'Status'}")
    lines.append(f"  {'─' * 10} {'─' * 24} {'─' * 8} {'─' * 10} {'─' * 16} {'─' * 12}")

    # Sort: numeric first, then alpha
    sorted_names = sorted(patches.keys(),
                          key=lambda n: (not n.replace('PATCH-', '').replace('.MPQ', '').isdigit(),
                                         n.replace('PATCH-', '').replace('.MPQ', '')))

    for patch_key in sorted_names:
        entry = patches[patch_key]
        letter = patch_key.replace('PATCH-', '').replace('.MPQ', '')
        exists = _patch_is_served(nginx_path, patch_key, register)

        name = entry.get('name', '—')
        source = entry.get('build_source', '—')

        size = entry.get('size_mb', 0)
        size_str = f"{size:.0f} MB" if size else "—"

        if exists:
            status = "ready"
        else:
            status = "missing"

        version_str = 'v' + format_version(entry.get('version', 0))
        lines.append(f"  {'PATCH-' + letter:<10} {name:<24} {version_str:<8} {size_str:<10} {source:<16} {status}")

    # Summary
    lines.append("")
    lines.append(f"  {len(patches)} patches")

    return '\n'.join(lines)


def regenerate_register(craft_root: Path, nginx_path: Path = None,
                        dry_run: bool = False) -> Dict[str, Any]:
    """Regenerate the patch register from zpak manifests.

    Scans all zpaks with client_patch assignments and rebuilds the register
    entries from their manifests + launcher metadata. Preserves version counters
    and file metadata from existing entries. Removes orphan entries and deletes
    orphan MPQ files.

    Args:
        craft_root: Path to Zeppelin-Craft root.
        nginx_path: Path to NGINX root directory.
        dry_run: If True, report changes without modifying files.

    Returns:
        Dict with keys: register, synced, orphans, deleted_files.
    """
    from lib.patch_builder import discover_patches

    nginx_path = nginx_path or DEFAULT_NGINX_PATH
    register = load_register(nginx_path)
    old_patches = register.get('patches', {})

    # Discover all zpaks with client_patch assignments
    patch_groups = discover_patches(craft_root)

    # Build new patches dict from zpak manifests
    new_patches = {}
    synced = []

    for letter, zpaks in sorted(patch_groups.items()):
        patch_key = f"PATCH-{letter}.MPQ"

        # Combine the names of all zpaks sharing this patch letter
        if len(zpaks) == 1:
            combined_name = (zpaks[0]['manifest'].get('patch_display_name')
                             or zpaks[0]['manifest'].get('name', zpaks[0]['name']))
        else:
            # Multiple zpaks: use patch_display_name (highest priority first),
            # then launcher.patch_name, then fall back to patch key.
            combined_name = None
            for z in zpaks:
                combined_name = z['manifest'].get('patch_display_name')
                if combined_name:
                    break
            if not combined_name:
                for z in zpaks:
                    pn = z['manifest'].get('launcher', {}).get('patch_name')
                    if pn:
                        combined_name = pn
                        break
            if not combined_name:
                combined_name = patch_key.replace('.MPQ', '')
        combined_desc = letter_description(letter, zpaks)

        # A split letter (build.split, lib/patch_split.py) is ONE bundle entry 'PATCH-<L>' whose files are the
        # pieces: keep it as the build wrote it (only name/description follow the manifest). Rebuilding a
        # 'PATCH-<L>.MPQ' key here re-listed a file that no longer exists and dropped the bundle as an orphan.
        if any(z['manifest'].get('build', {}).get('split') for z in zpaks):
            bkey = f"PATCH-{letter}"
            if bkey in old_patches:
                new_patches[bkey] = {**old_patches[bkey], 'name': combined_name, 'description': combined_desc}
                synced.append(bkey)
            continue

        # Use first zpak with a launcher block for launcher metadata
        launcher = {}
        for z in zpaks:
            launcher = z['manifest'].get('launcher', {})
            if launcher:
                break

        # Determine build_source from first zpak's build config
        build = zpaks[0]['manifest'].get('build', {})
        if build.get('preprocessor'):
            build_source = 'resource_parser'
        elif letter == 'Z':
            build_source = 'generated'
        else:
            build_source = 'static'

        # Preserve existing version and file metadata
        old_entry = old_patches.get(patch_key, {})

        entry = {
            'name': combined_name,
            'description': combined_desc,
            'requires': launcher.get('requires', []),
            'required_for': [],  # computed below
            'build_source': build_source,
            'version': old_entry.get('version', 0),
            'size_mb': old_entry.get('size_mb', 0),
            'checksum': old_entry.get('checksum', ''),
            'last_modified': old_entry.get('last_modified', ''),
        }

        # Update file metadata from MPQ on disk if it exists
        mpq_path = _resolve_mpq_path(nginx_path, patch_key)
        if mpq_path.exists():
            current_size = round(mpq_path.stat().st_size / (1024 * 1024), 1)
            entry['size_mb'] = current_size
            entry['last_modified'] = datetime.fromtimestamp(
                mpq_path.stat().st_mtime, tz=timezone.utc
            ).strftime('%Y-%m-%dT%H:%M:%S.%fZ')

            # Only recompute checksum if size changed or missing
            old_size = old_entry.get('size_mb', 0)
            if not old_entry.get('checksum') or current_size != old_size:
                entry['checksum'] = _calculate_checksum(mpq_path)

        group = zpak_group(zpaks)
        if group:
            entry['group'] = group
        new_patches[patch_key] = entry
        synced.append(patch_key)

    # Compute required_for (inverse of requires)
    for patch_key, entry in new_patches.items():
        for req in entry.get('requires', []):
            if req in new_patches:
                new_patches[req].setdefault('required_for', [])
                if patch_key not in new_patches[req]['required_for']:
                    new_patches[req]['required_for'].append(patch_key)

    # Preserve non-zpak entries. Only PATCH-*.MPQ keys are rebuilt from zpak manifests; every other key
    # is a special/manual entry not owned by a zpak (Wow.exe from the exe patcher, the WarcraftXL
    # framework bundle + its wxl-assets marker, etc.). Keep them all so a regenerate never drops them.
    for key, entry in old_patches.items():
        if not key.upper().startswith('PATCH-') and key not in new_patches:
            new_patches[key] = entry
            synced.append(key)

    # Identify orphans: old entries with no matching zpak (only PATCH-*.MPQ keys)
    orphan_keys = [k for k in old_patches if k not in new_patches
                   and k.upper().startswith('PATCH-')]
    deleted_files = []

    for orphan_key in orphan_keys:
        mpq_path = _resolve_mpq_path(nginx_path, orphan_key)

        if mpq_path.exists():
            if dry_run:
                deleted_files.append(str(mpq_path))
            else:
                try:
                    mpq_path.unlink()
                    deleted_files.append(str(mpq_path))
                    logger.info(f"Deleted orphan MPQ: {mpq_path}")
                except OSError as e:
                    logger.error(f"Failed to delete orphan MPQ {mpq_path}: {e}")

    # Update register
    if not dry_run:
        register['patches'] = new_patches
        save_register(register, nginx_path)

    return {
        'register': {**register, 'patches': new_patches},
        'synced': synced,
        'orphans': orphan_keys,
        'deleted_files': deleted_files,
    }


def update_exe_entry(register: Dict[str, Any], exe_path: Path) -> Dict[str, Any]:
    """Update the Wow.exe entry in the patch register.

    Exe entries use the key 'Wow.exe'. They are managed by the exe
    patcher, not zpak manifests, so regenerate_register() preserves
    them automatically.

    Args:
        register: The full register dict (modified in place).
        exe_path: Path to the deployed Wow.exe file.

    Returns:
        The updated entry dict.
    """
    patches = register.setdefault('patches', {})
    entry = patches.get('Wow.exe', {})

    entry['name'] = 'Patched WoW Client'
    entry['description'] = 'Zeppelin-patched WoW.exe with custom binary modifications'
    entry['requires'] = []
    entry['required_for'] = []
    entry['build_source'] = 'exe_patcher'
    entry['version'] = next_version(entry.get('version', 0))

    if exe_path.exists():
        entry['size_mb'] = round(exe_path.stat().st_size / (1024 * 1024), 1)
        entry['checksum'] = _calculate_checksum(exe_path)

    entry['last_modified'] = _utc_timestamp()

    patches['Wow.exe'] = entry
    logger.info(f"Updated Wow.exe register entry: v{format_version(entry['version'])}, "
                f"{entry['size_mb']} MB, checksum={entry['checksum'][:12]}...")
    return entry


def _resolve_mpq_path(nginx_path: Path, patch_key: str) -> Path:
    """Resolve the expected path for a patch MPQ file."""
    return nginx_path / 'MPQ' / patch_key


# --- Private helpers ---

def _utc_timestamp() -> str:
    """Return current UTC time as ISO 8601 string with Z suffix."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


def _calculate_checksum(file_path: Path) -> str:
    """Calculate MD5 checksum of a file.

    Args:
        file_path: Path to the file.

    Returns:
        MD5 hex digest string.
    """
    md5 = hashlib.md5()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            md5.update(chunk)
    return md5.hexdigest()


def _create_skeleton() -> Dict[str, Any]:
    """Create an empty patch register skeleton."""
    return {
        'format_version': '2.0',
        'last_updated': _utc_timestamp(),
        'server_metadata': {
            'build_number': 0,
            'last_build_timestamp': _utc_timestamp(),
            'dbc_version': 0,
            'patch_builder_version': '2.0.0'
        },
        'patches': {}
    }
