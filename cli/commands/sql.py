"""
SQL operations for Zeppelin-Craft CLI.

Main Commands:
    zep sql reset      Reset to stock AzerothCore
    zep sql rebuild    Full rebuild (reset + apply all zpak SQL)
    zep sql changed    Apply new/modified SQL files
    zep sql query      Run read-only SQL queries
    zep sql modify     Execute SQL modifications

Tool Commands:
    zep sql tool list           List SQL files
    zep sql tool history        Show execution history
    zep sql tool format         Format SQL files
    zep sql tool validate       Validate SQL syntax
    zep sql tool refresh-schema Refresh schema cache for formatter
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import click
from dotenv import load_dotenv

from lib.manifest import is_feature_disabled
from lib.sql_lint import unscoped_shared_deletes

# Load .env from cli directory
_cli_dir = Path(__file__).parent.parent
_env_file = _cli_dir / '.env'
if _env_file.exists():
    load_dotenv(_env_file)

# Database connection settings (from .env or defaults)
DB_HOST = os.getenv('DB_HOST', '192.168.0.55')
DB_PORT = os.getenv('DB_PORT', '3306')
DB_USER = os.getenv('DB_USER', 'acore')
DB_PASS = os.getenv('DB_PASS', 'acore')
DB_NAME = "acore_world"  # Always acore_world for this module

# Characters database connection (separate credentials)
CHARS_DB_HOST = os.getenv('CHARS_DB_HOST', '192.168.0.55')
CHARS_DB_PORT = os.getenv('CHARS_DB_PORT', '3306')
CHARS_DB_USER = os.getenv('CHARS_DB_USER', 'chars')
CHARS_DB_PASS = os.getenv('CHARS_DB_PASS', '')
CHARS_DB_NAME = os.getenv('CHARS_DB_NAME', 'acore_characters')

# Auth database connection (defaults to world DB credentials)
AUTH_DB_HOST = os.getenv('AUTH_DB_HOST', DB_HOST)
AUTH_DB_PORT = os.getenv('AUTH_DB_PORT', DB_PORT)
AUTH_DB_USER = os.getenv('AUTH_DB_USER', DB_USER)
AUTH_DB_PASS = os.getenv('AUTH_DB_PASS', DB_PASS)
AUTH_DB_NAME = os.getenv('AUTH_DB_NAME', 'acore_auth')

# Root credentials for privileged operations (DROP/CREATE DATABASE)
DB_ROOT_USER = os.getenv('DB_ROOT_USER', 'root')
DB_ROOT_PASS = os.getenv('DB_ROOT_PASS', '')


# =============================================================================
# Database Helpers
# =============================================================================

def _create_mysql_config(database: str = 'world') -> str:
    """Create a temporary MySQL config file with credentials.

    Args:
        database: 'world', 'characters', or 'auth'
    """
    fd, path = tempfile.mkstemp(suffix='.cnf')
    with os.fdopen(fd, 'w') as f:
        f.write("[client]\n")
        if database == 'characters':
            f.write(f"user={CHARS_DB_USER}\n")
            f.write(f"password=\"{CHARS_DB_PASS}\"\n")
            f.write(f"host={CHARS_DB_HOST}\n")
            f.write(f"port={CHARS_DB_PORT}\n")
        elif database == 'auth':
            f.write(f"user={AUTH_DB_USER}\n")
            f.write(f"password={AUTH_DB_PASS}\n")
            f.write(f"host={AUTH_DB_HOST}\n")
            f.write(f"port={AUTH_DB_PORT}\n")
        else:
            f.write(f"user={DB_USER}\n")
            f.write(f"password={DB_PASS}\n")
            f.write(f"host={DB_HOST}\n")
            f.write(f"port={DB_PORT}\n")
    return path


def get_mysql_command(database: str = DB_NAME, cnf_path: str = None) -> List[str]:
    """Get base MySQL command with connection settings."""
    if cnf_path:
        cmd = ["mysql", f"--defaults-extra-file={cnf_path}"]
        if database:
            cmd.append(database)
        return cmd
    else:
        cmd = ["mysql", "-h", DB_HOST, "-P", DB_PORT, "-u", DB_USER, f"-p{DB_PASS}"]
        if database:
            cmd.append(database)
        return cmd


def run_mysql_query(query: str, database: str = DB_NAME) -> Tuple[bool, str]:
    """Run a MySQL query and return result.

    Automatically routes credentials based on target database.
    """
    if database == CHARS_DB_NAME:
        db_type = 'characters'
    elif database == AUTH_DB_NAME:
        db_type = 'auth'
    else:
        db_type = 'world'
    cnf_path = _create_mysql_config(db_type)
    try:
        cmd = get_mysql_command(database, cnf_path)
        result = subprocess.run(cmd + ["-e", query], capture_output=True, text=True)
        if result.returncode != 0:
            return False, result.stderr.strip()
        return True, result.stdout.strip()
    except Exception as e:
        return False, str(e)
    finally:
        os.unlink(cnf_path)


def run_mysql_query_as_root(query: str, database: str = None) -> Tuple[bool, str]:
    """Run a MySQL query as root user for privileged operations."""
    fd, cnf_path = tempfile.mkstemp(suffix='.cnf')
    try:
        with os.fdopen(fd, 'w') as f:
            f.write("[client]\n")
            f.write(f"user={DB_ROOT_USER}\n")
            f.write(f"password={DB_ROOT_PASS}\n")
            f.write(f"host={DB_HOST}\n")
            f.write(f"port={DB_PORT}\n")

        cmd = ["mysql", f"--defaults-extra-file={cnf_path}"]
        if database:
            cmd.append(database)
        cmd.extend(["-e", query])

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return False, result.stderr.strip()
        return True, result.stdout.strip()
    except Exception as e:
        return False, str(e)
    finally:
        os.unlink(cnf_path)


# =============================================================================
# Tracking Helpers (using AC's updates table)
# =============================================================================

def ensure_tracking_table() -> bool:
    """Check that AC's updates table exists."""
    query = "SELECT 1 FROM `updates` LIMIT 1"
    success, _ = run_mysql_query(query)
    return success


def calculate_file_hash(filepath: Path) -> str:
    """Calculate SHA1 hash of file contents (uppercase, matching AC format)."""
    sha1 = hashlib.sha1()
    with open(filepath, 'rb') as f:
        sha1.update(f.read())
    return sha1.hexdigest().upper()


def _tracking_key(filename: str, database: str = 'world') -> str:
    """Namespace tracking keys to avoid collisions between databases."""
    if database == 'characters':
        return f"chars__{filename}"
    if database == 'auth':
        return f"auth__{filename}"
    return filename


class TrackingUnavailable(RuntimeError):
    """A tracker lookup could not be answered (DB error, not 'no such row').

    Kept distinct from a None result because the two mean opposite things: None
    is "this file was never applied", while this is "we do not know". Treating
    the second as the first is what makes an unreadable tracker look like a
    whole repo of brand-new SQL — see _query_stored_hash.
    """


def _query_stored_hash(name: str, database: str, state_filter: str = "") -> Optional[str]:
    """Return the tracked hash for `name`, or None if there is no such row.

    Raises TrackingUnavailable if the query itself failed. This distinction
    matters: run_mysql_query reports every failure the same way (connection
    refused, lock wait timeout, too many connections, server restarting), and
    folding those into None told is_file_applied "never applied". For zpak SQL
    that is merely a wasted re-run — it is idempotent by convention. For AC's
    data/sql/updates/db_world/ chain it is destructive: those migrations are
    one-shot and order-dependent, so replaying historical ones re-applies
    months-old data changes over current data. Fail closed instead.
    """
    query = f"SELECT hash FROM `updates` WHERE name = '{name}'{state_filter}"
    success, result = run_mysql_query(query, database=database)
    if not success:
        raise TrackingUnavailable(
            f"could not read the `updates` tracker in {database}: {result}")
    if result:
        lines = result.strip().split('\n')
        if len(lines) > 1:
            return lines[1].strip().upper()
    return None


def is_file_applied(filename: str, current_hash: str,
                    database: str = 'world', native_name: Optional[str] = None,
                    custom_only: bool = False) -> bool:
    """Return True if this file has been applied with the current hash.

    Checks two tracker locations and treats the file as applied if EITHER
    contains a row whose hash equals ``current_hash``:

      1. ``acore_world.updates`` under the CLI's prefix-keyed name
         (``filename``), filtered to state=CUSTOM for auth/characters. This
         is where CLI-era applies record themselves.
      2. For auth/characters: the target DB's own native ``updates`` table
         under ``native_name``. This is where AC or prior deploys record
         historical applies.

    Returning on any-match is important because a file can have a stale
    entry in one tracker (e.g. an older hash from a prior version) while the
    other tracker has the current hash — treating the stale entry as
    authoritative would cause spurious re-apply on every run.

    Args:
        filename: The CLI's prefixed tracking key (e.g. ``chars__foo.sql``).
        current_hash: Uppercase SHA1 of the file's current contents.
        database: 'world' | 'auth' | 'characters'.
        native_name: Unprefixed filename for the native tracker lookup.
        custom_only: If True, restrict world DB lookup to state='CUSTOM'.
    """
    # World DB prefix-keyed lookup (CLI convention).
    state_filter = " AND state = 'CUSTOM'" if custom_only else ""
    world_hash = _query_stored_hash(filename, database=DB_NAME, state_filter=state_filter)
    if world_hash == current_hash:
        return True

    # Target DB native lookup (auth/characters only).
    if native_name:
        if database == 'characters':
            native_hash = _query_stored_hash(native_name, database=CHARS_DB_NAME)
            if native_hash == current_hash:
                return True
        elif database == 'auth':
            native_hash = _query_stored_hash(native_name, database=AUTH_DB_NAME)
            if native_hash == current_hash:
                return True

    return False


def get_stored_hash(filename: str, custom_only: bool = False,
                    database: str = 'world', native_name: Optional[str] = None) -> Optional[str]:
    """Legacy helper — returns a stored hash for informational output.

    Prefer :func:`is_file_applied` for apply-decision logic. This function
    is kept for callers that display the stored hash (e.g. list/status views)
    — it returns the first hash found, preferring the CLI's world DB entry
    over the native one.
    """
    # Display-only, so a tracker outage degrades to "unknown" rather than
    # aborting a status view. Apply decisions must NOT swallow it.
    state_filter = " AND state = 'CUSTOM'" if custom_only else ""
    try:
        h = _query_stored_hash(filename, database=DB_NAME, state_filter=state_filter)
        if h:
            return h
        if native_name:
            if database == 'characters':
                return _query_stored_hash(native_name, database=CHARS_DB_NAME)
            if database == 'auth':
                return _query_stored_hash(native_name, database=AUTH_DB_NAME)
    except TrackingUnavailable:
        return None
    return None


def update_tracking(filename: str, file_hash: str, zpak: str, execution_ms: int):
    """Record applied SQL in AC's updates table."""
    state = 'CUSTOM'
    query = f"""
    REPLACE INTO `updates` (name, hash, state, timestamp, speed)
    VALUES ('{filename}', '{file_hash}', '{state}', NOW(), {execution_ms})
    """
    run_mysql_query(query)


def _native_state(sql_file: Path) -> str:
    """AC `updates.state` for a file: RELEASED for AC's own migrations, MODULE for
    module SQL, CUSTOM for zpaks."""
    path = str(sql_file).replace('\\', '/')
    if '/data/sql/updates/' in path and '/modules/' not in path:
        return 'RELEASED'
    if '/modules/' in path:
        return 'MODULE'
    return 'CUSTOM'


def record_native_tracking(sql_file: Path, file_hash: str, database: str, execution_ms: int) -> None:
    """Also record an auth/characters apply in that database's own `updates` table.

    The CLI's prefixed rows (chars__/auth__) live in acore_world.updates, which
    `zep world sql rebuild` drops. Without a copy in the target database every
    auth/characters/module file looked never-applied after a rebuild, and
    one-shot migrations were queued again (an rbac DROP, IPP's progression
    cleanup, an already-applied ALTER - I-376, 2026-10-02). is_file_applied()
    already accepts a native row with the current hash.
    """
    if database not in ('characters', 'auth'):
        return
    target = CHARS_DB_NAME if database == 'characters' else AUTH_DB_NAME
    run_mysql_query(
        "REPLACE INTO `updates` (name, hash, state, timestamp, speed) VALUES "
        f"('{sql_file.name}', '{file_hash}', '{_native_state(sql_file)}', NOW(), {execution_ms})",
        database=target)


def mirror_tracking_to_native() -> int:
    """Copy every chars__/auth__ row from acore_world.updates into the target
    database's own `updates` table (never overwriting a row already there).

    Called before a rebuild drops acore_world and at the start of `sql changed`,
    so tracking recorded before record_native_tracking existed survives too.
    Returns the number of rows copied.
    """
    copied = 0
    for prefix, target in (('chars__', CHARS_DB_NAME), ('auth__', AUTH_DB_NAME)):
        like = prefix.replace('_', '\\_') + '%'
        ok, out = run_mysql_query(
            f"SELECT name, hash, state, speed FROM `updates` WHERE name LIKE '{like}'")
        if not ok:
            continue
        rows = [line.split('\t') for line in out.splitlines()[1:] if line.strip()]
        if not rows:
            continue
        values = ", ".join(
            f"('{name[len(prefix):]}', '{h}', '{state}', NOW(), {speed or 0})"
            for name, h, state, speed in rows)
        before_ok, before = run_mysql_query("SELECT COUNT(*) FROM `updates`", database=target)
        run_mysql_query(
            f"INSERT IGNORE INTO `updates` (name, hash, state, timestamp, speed) VALUES {values}",
            database=target)
        after_ok, after = run_mysql_query("SELECT COUNT(*) FROM `updates`", database=target)
        if before_ok and after_ok:
            copied += int(after.splitlines()[-1]) - int(before.splitlines()[-1])
    return copied


def clear_tracking(filename: str):
    """Forget a file's applied-hash so the next run treats it as due.

    Used when a file FAILS. Without this a failed cascade is silently
    unresumable: the trigger file already succeeded and was re-tracked, the
    failed file's stored hash still matches its content, so the next
    `sql changed` finds nothing due and every file after the failure point is
    never applied — while the tool reports a clean tree.
    """
    run_mysql_query(f"DELETE FROM `updates` WHERE name = '{filename}'")


def _resolve_db_name(database: str) -> str:
    """Map database type to actual database name."""
    if database == 'characters':
        return CHARS_DB_NAME
    elif database == 'auth':
        return AUTH_DB_NAME
    return DB_NAME


def _db_tag(database: str) -> str:
    """Coloured tag for non-world databases in CLI output."""
    if database == 'characters':
        return f" {click.style('[characters]', fg='cyan')}"
    if database == 'auth':
        return f" {click.style('[auth]', fg='magenta')}"
    return ""


def execute_sql_file(sql_file: Path, dry_run: bool = False,
                     database: str = 'world') -> Tuple[bool, str, int]:
    """Execute a SQL file against the database.

    Args:
        database: 'world', 'characters', or 'auth'
    """
    if not sql_file.exists():
        return False, f"File not found: {sql_file}", 0

    if dry_run:
        return True, "Would execute", 0

    db_name = _resolve_db_name(database)
    cnf_path = _create_mysql_config(database)
    try:
        start_time = time.time()
        cmd = get_mysql_command(db_name, cnf_path)

        # Run the whole file as ONE transaction rather than letting autocommit
        # commit every statement separately. Our SQL is deliberately written one
        # statement per row in INSERT SET / UPDATE SET form for readability, so a
        # generated file can be tens of thousands of statements — and under
        # autocommit that is tens of thousands of fsyncs.
        # zz_[AUTO,F-001D]_skinning_knife_loot.sql (28,808 statements): 49.3s -> 2.8s.
        # This buys the speed of batching with no change to how the SQL is written.
        #
        # Read as BYTES and hand the payload to the client, so nothing is decoded
        # and re-encoded on the way through — a text round-trip risks corrupting
        # any file that is not clean UTF-8.
        #
        # DDL implicitly commits, so AzerothCore's migrations behave exactly as
        # before; the wrapper is simply a no-op around them. If a statement fails,
        # the trailing COMMIT is never reached and the file rolls back whole,
        # which is stricter than the previous partial-apply behaviour.
        # The lone ';' before COMMIT matters: not every file terminates its last
        # statement (zz_[F-052]_princess_huhuran.sql ends mid-UPDATE), and mysql
        # only forgives that at EOF. Appending COMMIT directly would glue it onto
        # the unterminated statement and raise a syntax error. A standalone ';' is
        # accepted whether or not the file already ended in one, and after a
        # trailing comment line.
        payload = b"SET autocommit=0;\n" + sql_file.read_bytes() + b"\n;\nCOMMIT;\n"
        result = subprocess.run(cmd, input=payload, capture_output=True)
        execution_ms = int((time.time() - start_time) * 1000)

        if result.returncode != 0:
            stderr = result.stderr.decode('utf-8', errors='replace').strip()
            return False, f"Error: {stderr or 'Unknown error'}", execution_ms

        return True, "OK", execution_ms
    except FileNotFoundError:
        return False, "MySQL client not found", 0
    except Exception as e:
        return False, f"Error: {str(e)}", 0
    finally:
        os.unlink(cnf_path)


# =============================================================================
# Zpak/SQL File Collection
# =============================================================================

def load_zpak_manifest(zpak_dir: Path) -> Optional[Dict]:
    """Load zpak.json manifest."""
    manifest_path = zpak_dir / 'zpak.json'
    if manifest_path.exists():
        with open(manifest_path) as f:
            return json.load(f)
    return None


def _resolve_content_globs(zpak_dir: Path, globs, folder_type: str) -> List[Tuple[Path, str]]:
    """Resolve contents.sql or contents.sql_characters glob patterns to paths."""
    paths = []
    if isinstance(globs, str):
        globs = [globs]
    for glob_pattern in globs:
        if glob_pattern.startswith('../'):
            resolved = (zpak_dir / glob_pattern).resolve()
            if resolved.is_dir():
                paths.append((resolved, folder_type))
            elif '*' in glob_pattern:
                parent = (zpak_dir / Path(glob_pattern).parent).resolve()
                if parent.exists():
                    paths.append((parent, folder_type))
        else:
            resolved = zpak_dir / glob_pattern.replace('/*.sql', '').replace('/**/*.sql', '')
            if resolved.exists() and resolved.is_dir():
                paths.append((resolved, folder_type))
    return paths


def get_zpak_sql_paths(craft_root: Path, zpak_name: str, manifest: Dict) -> List[Tuple[Path, str]]:
    """Get SQL paths for a zpak based on type and manifest.

    For acore-extension type zpaks, checks in order:
    1. Module's data/sql/db-world/ and db-characters/ (base/ and updates/ subfolders)
    2. SQL path specified in contents.sql / contents.sql_characters from zpak.json
    3. zpak/sql/ and zpak/sql_characters/ folders

    Folder types prefixed with 'chars_' target acore_characters instead of acore_world.
    """
    sql_paths = []
    zpak_dir = craft_root / 'zpaks' / zpak_name
    zpak_type = manifest.get('type', 'native')

    # 1. For acore-extension, check module's standard SQL locations
    if zpak_type == 'acore-extension' and 'acore' in manifest:
        module_name = manifest['acore'].get('module', '')
        if module_name and module_name != 'azerothcore':
            module_sql_base = craft_root / '..' / 'Zeppelin-Core' / 'modules' / module_name / 'data' / 'sql'

            # 1a. db-world (existing)
            module_sql = module_sql_base / 'db-world'
            if module_sql.exists():
                base_path = module_sql / 'base'
                updates_path = module_sql / 'updates'
                if base_path.exists():
                    sql_paths.append((base_path, 'base'))
                if updates_path.exists():
                    sql_paths.append((updates_path, 'updates'))
                if not base_path.exists() and not updates_path.exists():
                    sql_paths.append((module_sql, 'root'))

            # 1b. db-characters
            module_chars_sql = module_sql_base / 'db-characters'
            if module_chars_sql.exists():
                base_path = module_chars_sql / 'base'
                updates_path = module_chars_sql / 'updates'
                if base_path.exists():
                    sql_paths.append((base_path, 'chars_base'))
                if updates_path.exists():
                    sql_paths.append((updates_path, 'chars_updates'))
                if not base_path.exists() and not updates_path.exists():
                    sql_paths.append((module_chars_sql, 'chars_root'))

    # 1c. Check explicit sql_path / sql_updates_path from manifest (used by core-azerothcore zpak)
    if 'sql_path' in manifest:
        base_dir = (craft_root / manifest['sql_path']).resolve()
        if base_dir.exists():
            sql_paths.append((base_dir, 'base'))
    if 'sql_updates_path' in manifest:
        updates_dir = (craft_root / manifest['sql_updates_path']).resolve()
        if updates_dir.exists():
            sql_paths.append((updates_dir, 'updates'))
    if 'sql_chars_path' in manifest:
        chars_base = (craft_root / manifest['sql_chars_path']).resolve()
        if chars_base.exists():
            sql_paths.append((chars_base, 'chars_base'))
    if 'sql_chars_updates_path' in manifest:
        chars_dir = (craft_root / manifest['sql_chars_updates_path']).resolve()
        if chars_dir.exists():
            sql_paths.append((chars_dir, 'chars_updates'))
    if 'sql_auth_updates_path' in manifest:
        auth_dir = (craft_root / manifest['sql_auth_updates_path']).resolve()
        if auth_dir.exists():
            sql_paths.append((auth_dir, 'auth_updates'))

    # 2. Check contents.sql and contents.sql_characters paths from zpak.json
    contents = manifest.get('contents', {})
    if 'sql' in contents:
        sql_paths.extend(_resolve_content_globs(zpak_dir, contents['sql'], 'contents'))
    if 'sql_characters' in contents:
        sql_paths.extend(_resolve_content_globs(zpak_dir, contents['sql_characters'], 'chars_contents'))

    # 3. Check zpak's own sql/, sql_characters/, and sql_auth/ folders
    zpak_sql = zpak_dir / 'sql'
    if zpak_sql.exists():
        sql_paths.append((zpak_sql, 'zpak'))

    zpak_chars_sql = zpak_dir / 'sql_characters'
    if zpak_chars_sql.exists():
        sql_paths.append((zpak_chars_sql, 'chars_zpak'))

    zpak_auth_sql = zpak_dir / 'sql_auth'
    if zpak_auth_sql.exists():
        sql_paths.append((zpak_auth_sql, 'auth_zpak'))

    return sql_paths


FOLDER_TYPE_ORDER = [
    'base', 'updates', 'root', 'contents', 'zpak',
    'chars_base', 'chars_updates', 'chars_root', 'chars_contents', 'chars_zpak',
    'auth_updates', 'auth_zpak',
]

CHARS_FOLDER_TYPES = {'chars_base', 'chars_updates', 'chars_root', 'chars_contents', 'chars_zpak'}
AUTH_FOLDER_TYPES = {'auth_updates', 'auth_zpak'}


def folder_type_to_database(folder_type: str) -> str:
    """Map folder type to target database."""
    if folder_type in CHARS_FOLDER_TYPES:
        return 'characters'
    if folder_type in AUTH_FOLDER_TYPES:
        return 'auth'
    return 'world'


def collect_sql_files_from_paths(paths: List[Tuple[Path, str]]) -> List[Tuple[Path, str]]:
    """Collect SQL files from paths, respecting folder type order.

    World DB types process first, then characters DB types.
    """
    files = []
    seen = set()

    for folder_type in FOLDER_TYPE_ORDER:
        for path, ptype in paths:
            if ptype != folder_type or not path.exists():
                continue
            for sql_file in sorted(path.glob('**/*.sql')):
                if sql_file not in seen:
                    seen.add(sql_file)
                    files.append((sql_file, folder_type))

    return files


def drop_skipped_updates(files: List[Tuple[Path, str]], manifest: Dict) -> List[Tuple[Path, str]]:
    """Leave out the upstream updates named in the manifest's sql_updates_skip ({file name: reason})."""
    skip = manifest.get('sql_updates_skip', {})
    return [(f, s) for f, s in files if s not in CORE_UPDATE_SOURCES or f.name not in skip]


def get_enabled_zpaks_by_priority(craft_root: Path) -> List[Tuple[str, Dict]]:
    """Get all enabled zpaks sorted by priority (lowest first).

    Every zpak must carry a unique priority — apply order is the correctness
    contract for the downstream cascade, so it can never be left to chance.
    The secondary sort on name is a safety net only: it keeps the order
    reproducible if a duplicate ever slips in, instead of falling back to
    filesystem iteration order, which varies by machine. `zep zpak validate`
    rejects duplicates outright.
    """
    zpaks = []
    zpaks_dir = craft_root / 'zpaks'

    if not zpaks_dir.exists():
        return []

    for zpak_dir in zpaks_dir.iterdir():
        if not zpak_dir.is_dir():
            continue
        manifest = load_zpak_manifest(zpak_dir)
        if manifest and manifest.get('enabled', True):
            priority = manifest.get('priority', 100)
            zpaks.append((zpak_dir.name, manifest, priority))

    zpaks.sort(key=lambda x: (x[2], x[0]))
    return [(name, manifest) for name, manifest, _ in zpaks]


def find_duplicate_priorities(craft_root: Path) -> Dict[int, List[str]]:
    """Map each duplicated priority to the zpaks claiming it (enabled or not)."""
    by_priority: Dict[int, List[str]] = {}
    zpaks_dir = craft_root / 'zpaks'

    if zpaks_dir.exists():
        for zpak_dir in sorted(zpaks_dir.iterdir()):
            if not zpak_dir.is_dir():
                continue
            manifest = load_zpak_manifest(zpak_dir)
            if manifest:
                by_priority.setdefault(manifest.get('priority', 100), []).append(zpak_dir.name)

    return {p: names for p, names in by_priority.items() if len(names) > 1}


def collect_all_sql_files(craft_root: Path, zpak_name: Optional[str] = None,
                          source_filter: Optional[List[str]] = None) -> List[Tuple[Path, str, str, str]]:
    """Collect all SQL files across zpaks in priority order.

    Returns list of (file_path, zpak_name, source_type, database) tuples.
    database is 'world' or 'characters'.
    """
    all_files = []

    if zpak_name:
        zpak_dir = craft_root / 'zpaks' / zpak_name
        manifest = load_zpak_manifest(zpak_dir)
        if manifest:
            disabled = set(manifest.get('disabled_features', []))
            paths = get_zpak_sql_paths(craft_root, zpak_name, manifest)
            files = drop_skipped_updates(collect_sql_files_from_paths(paths), manifest)
            for f, src in files:
                if source_filter is None or src in source_filter:
                    if not is_feature_disabled(f.name, disabled):
                        all_files.append((f, zpak_name, src, folder_type_to_database(src)))
    else:
        for name, manifest in get_enabled_zpaks_by_priority(craft_root):
            disabled = set(manifest.get('disabled_features', []))
            paths = get_zpak_sql_paths(craft_root, name, manifest)
            files = drop_skipped_updates(collect_sql_files_from_paths(paths), manifest)
            for f, src in files:
                if source_filter is None or src in source_filter:
                    if not is_feature_disabled(f.name, disabled):
                        all_files.append((f, name, src, folder_type_to_database(src)))

    return all_files


def _drop_world_database() -> Tuple[bool, str]:
    """Drop the entire acore_world database."""
    success, result = run_mysql_query_as_root(f"DROP DATABASE IF EXISTS `{DB_NAME}`")
    if not success:
        return False, f"Failed to drop database: {result}"
    return True, "Database dropped"


def _create_world_database() -> Tuple[bool, str]:
    """Create empty acore_world database."""
    success, result = run_mysql_query_as_root(
        f"CREATE DATABASE `{DB_NAME}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    if not success:
        return False, f"Failed to create database: {result}"
    return True, "Database created"


# =============================================================================
# Core Execution Logic
# =============================================================================

# upstream's own one-shot updates (core-azerothcore zpak); `zep world core-update` applies them (ACF-221)
CORE_UPDATE_SOURCES = {'updates', 'chars_updates', 'auth_updates'}
CASCADE_SOURCES = {'contents', 'zpak', 'chars_contents', 'chars_zpak', 'auth_zpak'}


def _execute_changed_files(craft_root: Path, dry_run: bool = False,
                           continue_on_error: bool = False, core_updates: bool = False) -> Tuple[int, int]:
    """Execute new/modified SQL files. Returns (success_count, error_count).

    core_updates: called by `zep world core-update` after it put upstream's updates in: leaves
    upstream's files alone and runs every zpak file again on top of them.
    """
    # Collect files (exclude AC base, include AC updates + all zpak SQL)
    AC_ALLOWED_SOURCES = {'updates', 'zpak', 'chars_updates', 'auth_updates', 'auth_zpak'}
    sql_files = collect_all_sql_files(craft_root)
    sql_files = [
        (f, z, s, db) for f, z, s, db in sql_files
        if z != 'core-azerothcore' or s in AC_ALLOWED_SOURCES
    ]

    if not sql_files:
        click.echo("No SQL files found")
        return 0, 0

    # Filter by hash - only include new/modified files
    # For auth/characters, use custom_only=True because AC's world base SQL
    # pre-loads RELEASED tracking entries that don't mean the file was actually
    # applied to the target database.
    pending = []
    core_waiting = []        # upstream updates of a newer core than the one running
    for sql_file, zpak, source, database in sql_files:
        current_hash = calculate_file_hash(sql_file)
        tracking_name = _tracking_key(sql_file.name, database)
        custom_only = database in ('auth', 'characters')
        try:
            applied = is_file_applied(
                tracking_name, current_hash,
                database=database, native_name=sql_file.name,
                custom_only=custom_only,
            )
        except TrackingUnavailable as e:
            # Abort rather than guess. An unreadable tracker makes every file
            # look new, which for AC's one-shot updates/ chain means replaying
            # historical migrations over current data.
            click.echo(click.style(
                f"\n✗ Tracking lookup failed on {sql_file.name}: {e}", fg='red'))
            click.echo("  Refusing to continue — a tracker outage would make already-applied")
            click.echo("  files look new and replay AC's historical migrations. Nothing was")
            click.echo("  executed. Re-run once the database is reachable.")
            return 0, 1
        if zpak == 'core-azerothcore' and source in CORE_UPDATE_SOURCES:
            if core_updates:
                continue
            if not applied:
                core_waiting.append(sql_file.name)
                continue
        pending.append((sql_file, zpak, source, current_hash, database, not applied))

    if core_waiting:
        click.echo(click.style(
            f"\n{len(core_waiting)} upstream database update(s) wait for the move to the newer core "
            f"({core_waiting[0]} ...).", fg='yellow'))
        click.echo("  The running worldserver cannot use them, and our SQL may already need them: apply single "
                   "files with 'zep world sql modify -f' until 'zep world core-update --apply' has run.")
        if not dry_run:
            return 0, 1

    # Universal downstream cascade (F-205).
    #
    # Apply order across ALL zpaks is the layering contract: a file may override
    # rows written by any earlier file, in its own zpak or another one. Re-applying
    # an earlier file without re-running everything after it silently reverts those
    # overrides — which is how the F-032 gathering columns and the entire goblin
    # zone's F-001 skinning-knife loot went missing without a single error.
    #
    # So: once ANY file is due, every cascadeable file after it in global apply
    # order re-applies. That makes an incremental apply produce the same result as
    # a full rebuild, with no dependency tracking to declare or keep current.
    #
    # Cost is bounded — the worst case (a change in the lowest-priority zpak) is
    # the entire cascadeable set, measured at well under five minutes.
    #
    # A due file TRIGGERS the cascade regardless of source, so a new AzerothCore
    # migration re-asserts the zpak layers stacked on top of it. Only zpak-owned
    # sources are TARGETS: AC's sequential base/updates migrations must never be
    # replayed, and are therefore never re-run by the cascade itself.
    #
    # This requires every cascadeable file to be idempotent. The one file that was
    # not — F-067's by-value stack tiers, where 100 was both an input and an
    # output — is now generated by-entry (`zep world item stack-sizes`).
    cascade_from = -1 if core_updates else next((i for i, p in enumerate(pending) if p[5]), None)

    files_to_execute = []
    skipped = 0
    for idx, (sql_file, zpak, source, current_hash, database, due) in enumerate(pending):
        cascaded = False
        if (not due and cascade_from is not None and idx > cascade_from
                and source in CASCADE_SOURCES):
            due, cascaded = True, True
        if due:
            files_to_execute.append(
                (sql_file, zpak, source, current_hash, database, cascaded))
        else:
            skipped += 1

    if not files_to_execute:
        click.echo(f"No new or modified SQL files to execute ({skipped} unchanged)")
        return 0, 0

    offenders = []
    for sql_file, _zpak, _source, _hash, _db, _cascaded in files_to_execute:
        try:
            text = sql_file.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        offenders += [(sql_file, stmt) for stmt in unscoped_shared_deletes(text)]
    if offenders:
        click.echo(click.style(
            f"\nRefusing to run: {len(offenders)} unscoped DELETE(s) on shared tables. Each would "
            "remove every row of that kind server-wide (stock AC, modules, other zpaks) on every "
            "cascade. Scope them to the rows the file owns (e.g. AND SourceEntry = ...).", fg='red'))
        for sql_file, stmt in offenders:
            click.echo(f"  {sql_file.name}: {stmt[:160]}")
        return 0, len(offenders)

    click.echo(f"\n{'[DRY RUN] ' if dry_run else ''}Executing {len(files_to_execute)} file(s) ({skipped} unchanged)...")

    success_count = 0
    error_count = 0
    current_folder = None

    unfinished = []          # (file, source, database) queued but not successfully applied

    for position, (sql_file, zpak, source, file_hash, database, cascaded) in enumerate(files_to_execute):
        # Get folder path relative to craft_root or its parent
        try:
            rel_folder = sql_file.parent.relative_to(craft_root)
        except ValueError:
            try:
                rel_folder = sql_file.parent.relative_to(craft_root.parent)
            except ValueError:
                rel_folder = sql_file.parent

        # Print folder header when it changes
        if str(rel_folder) != current_folder:
            current_folder = str(rel_folder)
            db_tag = _db_tag(database)
            click.echo(f"\n  {rel_folder}/{db_tag}")

        success, message, exec_ms = execute_sql_file(sql_file, dry_run, database)

        if success:
            icon = click.style("✓", fg='green')
            time_str = f" ({exec_ms}ms)" if exec_ms > 0 else ""
            cascade_tag = click.style(" (cascade)", fg='bright_black') if cascaded else ""
            click.echo(f"    {icon} {sql_file.name}{time_str}{cascade_tag}")
            success_count += 1
            if not dry_run:
                tracking_name = _tracking_key(sql_file.name, database)
                update_tracking(tracking_name, file_hash, zpak, exec_ms)
                record_native_tracking(sql_file, file_hash, database, exec_ms)
        else:
            icon = click.style("✗", fg='red')
            click.echo(f"    {icon} {sql_file.name}: {message}")
            error_count += 1
            unfinished.append((sql_file, source, database))
            if not continue_on_error:
                # Everything queued after this point never ran.
                unfinished.extend((f, s, db) for f, _z, s, _h, db, _c in files_to_execute[position + 1:])
                break

    if unfinished and not dry_run:
        _record_outstanding(unfinished)

    return success_count, error_count


def _record_outstanding(unfinished: List[Tuple[Path, str, str]]) -> None:
    """Untrack files a failed run left unapplied, so they show as outstanding.

    A failed cascade must not be recoverable only by inference. Re-deriving it
    from "the first due file re-cascades everything" breaks the moment anything
    perturbs that derivation — the failing file gets force-applied, or deleted,
    or someone runs a narrower command — and the tail is silently skipped again
    while the tool reports a clean tree. Recording the outstanding set as fact in
    the tracking table means `zep world sql changed` lists exactly what is
    unapplied, whatever happens next.

    Only zpak-owned files are untracked. AzerothCore's base/updates migrations
    are one-shot and order-dependent: untracking one would replay months-old data
    changes over current data. Those stay tracked — and they do not need this,
    because a file that never ran still has its old hash recorded and so remains
    due on its own.
    """
    cleared = 0
    for sql_file, source, database in unfinished:
        if source in CASCADE_SOURCES:
            clear_tracking(_tracking_key(sql_file.name, database))
            cleared += 1

    skipped = len(unfinished) - cleared
    click.echo()
    click.echo(click.style(
        f"⚠ {len(unfinished)} file(s) left unapplied by this run.", fg='yellow'))
    click.echo(f"  {cleared} marked outstanding — they now show in 'zep world sql changed -n'.")
    if skipped:
        click.echo(f"  {skipped} AzerothCore migration(s) left tracked (one-shot; they remain "
                   f"due on their own hash if they never ran).")
    click.echo("  Fix the failure, then re-run 'zep world sql changed' to finish the cascade.")


def _execute_reset(craft_root: Path) -> bool:
    """Reset to stock AzerothCore. Returns True on success."""
    # Step 1: Drop database
    click.echo("\n[1/3] Dropping acore_world database...")
    success, message = _drop_world_database()
    if not success:
        raise click.ClickException(message)
    click.echo(f"  {message}")

    # Step 2: Create empty database
    click.echo("  Recreating empty database...")
    success, message = _create_world_database()
    if not success:
        raise click.ClickException(message)
    click.echo(f"  {message}")

    # Step 3: Execute BASE files
    click.echo("\n[2/3] Executing base SQL files...")
    base_files = collect_all_sql_files(craft_root, 'core-azerothcore', source_filter=['base'])

    if not base_files:
        raise click.ClickException(
            "No base SQL files found in core-azerothcore zpak!\n"
            "Check that zpaks/core-azerothcore/zpak.json has correct sql_path settings."
        )

    click.echo(f"  Found {len(base_files)} base SQL files\n")

    base_success = 0
    base_errors = 0
    current_folder = None

    for sql_file, zpak, source, _db in base_files:
        file_hash = calculate_file_hash(sql_file)
        folder = sql_file.parent.name
        if folder != current_folder:
            current_folder = folder
            click.echo(f"  {folder}/")

        success, message, exec_ms = execute_sql_file(sql_file)

        if success:
            base_success += 1
            update_tracking(sql_file.name, file_hash, zpak, exec_ms)
            if exec_ms > 1000:
                click.echo(f"    {sql_file.name} ({exec_ms}ms)")
        else:
            icon = click.style("✗", fg='red')
            click.echo(f"    {icon} {sql_file.name}: {message}")
            base_errors += 1

    if base_errors > 0:
        click.echo(click.style(f"\nReset failed: {base_success} succeeded, {base_errors} failed", fg='red'))
        return False

    # Step 4: Execute UPDATE files (skip those already in updates table from base)
    click.echo("\n[3/3] Executing update SQL files...")
    update_files = collect_all_sql_files(craft_root, 'core-azerothcore', source_filter=['updates'])
    click.echo(f"  Found {len(update_files)} update SQL files")

    updates_to_apply = []
    updates_skipped = 0

    for sql_file, zpak, source, database in update_files:
        current_hash = calculate_file_hash(sql_file)
        tracking_name = _tracking_key(sql_file.name, database)
        custom_only = database in ('auth', 'characters')
        try:
            applied = is_file_applied(
                tracking_name, current_hash,
                database=database, native_name=sql_file.name,
                custom_only=custom_only,
            )
        except TrackingUnavailable as e:
            click.echo(click.style(
                f"    ✗ Tracking lookup failed on {sql_file.name}: {e}", fg='red'))
            click.echo("      Aborting the rebuild's update phase — cannot tell applied "
                       "from unapplied.")
            return False
        if not applied:
            updates_to_apply.append((sql_file, zpak, source, current_hash))
        else:
            updates_skipped += 1

    click.echo(f"  Skipping {updates_skipped} (already in base), applying {len(updates_to_apply)}\n")

    update_success = 0
    update_errors = 0
    current_folder = None

    for sql_file, zpak, source, file_hash in updates_to_apply:
        folder = sql_file.parent.name
        if folder != current_folder:
            current_folder = folder
            click.echo(f"  {folder}/")

        success, message, exec_ms = execute_sql_file(sql_file)

        if success:
            update_success += 1
            update_tracking(sql_file.name, file_hash, zpak, exec_ms)
        else:
            icon = click.style("✗", fg='red')
            click.echo(f"    {icon} {sql_file.name}: {message}")
            update_errors += 1

    # Summary
    click.echo()
    if update_errors == 0:
        msg = f"✓ Reset complete! {base_success} base + {update_success} updates"
        if updates_skipped > 0:
            msg += f", {updates_skipped} skipped"
        click.echo(click.style(msg, fg='green'))
        return True
    else:
        click.echo(click.style(
            f"Reset completed with errors: {base_success} base, {update_success} updates OK, "
            f"{updates_skipped} skipped, {update_errors} failed",
            fg='yellow'
        ))
        return False


# =============================================================================
# CLI Commands
# =============================================================================

def check_pending_journal_edits() -> int:
    """Count in-game editor edits that have not yet been written to a zpak SQL file.

    F-208: `zep_edit_journal` is a normal world-database table, so a reset or
    rebuild drops it and `zz_[F-208]_edit_journal.sql` recreates it empty. Any
    edit made in game but not yet emitted is gone, and it is gone silently —
    the rebuild reports nothing but success. Check before dropping.

    Returns 0 when the table does not exist (a fresh or stock database).
    """
    ok, out = run_mysql_query(
        "SELECT COUNT(*) FROM information_schema.tables "
        f"WHERE table_schema = '{DB_NAME}' AND table_name = 'zep_edit_journal'")
    if not ok or not out.strip().splitlines()[-1].strip().isdigit():
        return 0
    if int(out.strip().splitlines()[-1].strip()) == 0:
        return 0

    ok, out = run_mysql_query(
        "SELECT COUNT(*) FROM `zep_edit_journal` WHERE `emitted_at` IS NULL")
    if not ok:
        return 0
    tail = out.strip().splitlines()[-1].strip()
    return int(tail) if tail.isdigit() else 0


def guard_journal_before_drop(force: bool, discard_journal: bool) -> bool:
    """Refuse to drop the world database while unemitted editor edits exist.

    Returns True when it is safe to continue.
    """
    pending = check_pending_journal_edits()
    if not pending:
        return True

    click.echo(click.style(
        f"\n  STOP: {pending} in-game editor edit(s) have not been written to a SQL file.",
        fg='red', bold=True))
    click.echo("  Dropping the database destroys them — `zep_edit_journal` is a world table")
    click.echo("  and the rebuild recreates it empty, with no error.\n")

    ok, out = run_mysql_query(
        "SELECT `task_id`, COUNT(*) FROM `zep_edit_journal` "
        "WHERE `emitted_at` IS NULL GROUP BY `task_id` ORDER BY `task_id`")
    if ok:
        for line in out.strip().splitlines()[1:]:
            parts = line.split('\t')
            if len(parts) >= 2:
                task = parts[0] or '(no task)'
                click.echo(f"    {task:<10} {parts[1]} edit(s)")

    click.echo("\n  Emit them first:")
    click.echo("    zep world edits list --pending")
    click.echo("    zep world edits emit --task <F/I-xxx> --zpak <zpak>")
    click.echo("\n  Or discard them deliberately:")
    click.echo("    zep world edits drain --purge")
    click.echo("    ...or re-run this command with --discard-journal\n")

    if not discard_journal:
        return False

    click.echo(click.style("  --discard-journal given.", fg='yellow'))
    if not force and not click.confirm(
            f"  Permanently discard {pending} unemitted edit(s)?", default=False):
        return False
    return True


@click.group()
def sql():
    """SQL operations"""
    pass


# -----------------------------------------------------------------------------
# Main Commands
# -----------------------------------------------------------------------------

@sql.command('query')
@click.argument('sql_query', required=False, metavar='SQL')
@click.option('--file', '-f', 'sql_file', type=click.Path(exists=True), help='SQL file to execute')
@click.option('--database', '-d', 'database',
              type=click.Choice(['world', 'characters', 'auth']),
              default='world', help='Target database (default: world)')
@click.pass_context
def sql_query(ctx, sql_query: Optional[str], sql_file: Optional[str], database: str):
    """Query AzerothCore database (read-only).

    Examples:
        zep sql query "SELECT entry, name FROM creature_template LIMIT 5"
        zep sql query -f query.sql
        zep sql query "SELECT * FROM characters" -d characters
    """
    if sql_file:
        with open(sql_file) as f:
            sql_query = f.read()
    elif not sql_query:
        if not sys.stdin.isatty():
            sql_query = sys.stdin.read()
        else:
            raise click.ClickException("No SQL provided. Use: zep sql query \"SELECT ...\" or -f file.sql")

    if not sql_query.strip():
        raise click.ClickException("Empty SQL provided")

    # Block modifications - use 'zep sql modify' instead.
    # Word-boundary match so column names like ItemDrop1 / UpdateTime don't trigger false positives.
    sql_upper = sql_query.upper()
    for keyword in ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER', 'TRUNCATE', 'REPLACE']:
        if re.search(rf'\b{keyword}\b', sql_upper):
            raise click.ClickException(f"Modification detected ({keyword}). Use 'zep sql modify' for write operations.")

    db_map = {'world': 'acore_world', 'characters': 'acore_characters', 'auth': 'acore_auth'}
    success, output = run_mysql_query(sql_query, db_map[database])

    if not success:
        raise click.ClickException(f"Query failed: {output}")

    click.echo(output if output.strip() else "Query completed (no results)")


@sql.command('modify')
@click.argument('sql_query', required=False, metavar='SQL')
@click.option('--file', '-f', 'sql_file', type=click.Path(exists=True), help='SQL file to execute')
@click.option('--database', '-d', 'database',
              type=click.Choice(['world', 'characters', 'auth']),
              default='world', help='Target database (default: world)')
@click.pass_context
def sql_modify(ctx, sql_query: Optional[str], sql_file: Optional[str], database: str):
    """Execute SQL modifications (INSERT, UPDATE, DELETE, etc).

    Examples:
        zep sql modify "UPDATE creature_template SET name='Test' WHERE entry=1234"
        zep sql modify -f changes.sql
        zep sql modify "DELETE FROM character_spell WHERE guid=123" -d characters
    """
    if sql_file:
        with open(sql_file) as f:
            sql_query = f.read()
    elif not sql_query:
        if not sys.stdin.isatty():
            sql_query = sys.stdin.read()
        else:
            raise click.ClickException("No SQL provided. Use: zep sql modify \"UPDATE ...\" or -f file.sql")

    if not sql_query.strip():
        raise click.ClickException("Empty SQL provided")

    db_map = {'world': 'acore_world', 'characters': 'acore_characters', 'auth': 'acore_auth'}
    success, output = run_mysql_query(sql_query, db_map[database])

    if not success:
        raise click.ClickException(f"Query failed: {output}")

    click.echo(output if output.strip() else "Query completed successfully")


@sql.command('reset')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
@click.option('--discard-journal', is_flag=True,
              help='Proceed even though unemitted in-game editor edits exist (F-208)')
@click.pass_context
def sql_reset(ctx, force: bool, discard_journal: bool):
    """Reset acore_world to stock AzerothCore.

    Drops the database and reloads AC base + updates.
    Use 'zep sql rebuild' to also apply zpak customizations.

    Examples:
        zep sql reset      # Reset with confirmation
        zep sql reset -f   # Reset without confirmation
    """
    craft_root = ctx.obj['craft_root']

    click.echo(click.style("\n⚠️  WARNING: This will reset acore_world to stock AzerothCore!", fg='red', bold=True))
    click.echo("All custom SQL changes will be lost.")
    click.echo("Characters and auth databases are NOT affected.\n")

    if not guard_journal_before_drop(force, discard_journal):
        click.echo("Cancelled.")
        return

    if not force and not click.confirm("Are you sure you want to continue?"):
        click.echo("Cancelled.")
        return

    _execute_reset(craft_root)


@sql.command('rebuild')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
@click.option('--discard-journal', is_flag=True,
              help='Proceed even though unemitted in-game editor edits exist (F-208)')
@click.pass_context
def sql_rebuild(ctx, force: bool, discard_journal: bool):
    """Full rebuild: reset to stock AC + apply all zpak SQL.

    Drops and recreates acore_world, loads AC base + updates,
    then applies all zpak customizations.

    Examples:
        zep sql rebuild      # Full rebuild with confirmation
        zep sql rebuild -f   # Full rebuild without confirmation
    """
    craft_root = ctx.obj['craft_root']

    click.echo(click.style("\nWARNING: This will rebuild the entire acore_world database!", fg='red', bold=True))
    click.echo("All data will be reset and zpak customizations re-applied.")
    click.echo("Characters and auth databases are NOT affected.\n")

    if not guard_journal_before_drop(force, discard_journal):
        click.echo("Cancelled.")
        return

    if not force and not click.confirm("Are you sure you want to continue?"):
        click.echo("Cancelled.")
        return

    # Keep auth/characters/module tracking out of the database about to be dropped.
    copied = mirror_tracking_to_native()
    if copied:
        click.echo(f"Copied {copied} auth/characters tracking row(s) into their own databases")

    # Step 1: Reset to stock AC
    if not _execute_reset(craft_root):
        return

    # Step 2: Apply zpak changes
    click.echo("\n" + "="*60)
    click.echo("Applying zpak customizations...")
    click.echo("="*60)

    success_count, error_count = _execute_changed_files(craft_root)

    click.echo()
    if error_count == 0:
        click.echo(click.style(f"Rebuild complete! {success_count} zpak file(s) applied", fg='green'))
    else:
        click.echo(click.style(f"Rebuild completed with errors: {success_count} succeeded, {error_count} failed", fg='yellow'))
        sys.exit(1)


@sql.command('changed')
@click.option('--dry-run', '-n', is_flag=True, help='Show what would be executed without running')
@click.option('--continue-on-error', '-k', is_flag=True, help='Continue executing even if a file fails')
@click.pass_context
def sql_changed(ctx, dry_run: bool, continue_on_error: bool):
    """Apply new/modified SQL files.

    Checks each file against AC's updates table and only executes
    files that are new or have a different hash.

    Once any file is due, every zpak-owned file after it in global apply
    order re-applies too, tagged '(cascade)'. That keeps an incremental
    apply identical to a full rebuild, because a later file may override
    rows written by an earlier one in any zpak. AzerothCore's sequential
    migrations trigger the cascade but are never replayed by it.

    Examples:
        zep sql changed      # Apply changed files
        zep sql changed -n   # Dry run (show what would execute)
        zep sql changed -k   # Continue on errors
    """
    craft_root = ctx.obj['craft_root']

    if not dry_run and not ensure_tracking_table():
        click.echo("Error: updates table not found. Run 'zep sql reset' first.", err=True)
        sys.exit(1)

    if not dry_run:
        mirror_tracking_to_native()

    success_count, error_count = _execute_changed_files(craft_root, dry_run, continue_on_error)

    if not dry_run:
        click.echo()
        if error_count == 0:
            if success_count > 0:
                click.echo(click.style(f"✓ All {success_count} file(s) executed successfully", fg='green'))
            # ACF-243: render new/changed custom quests (offline quest log panels; never fails the apply)
            from lib.quest_render import on_sql_applied
            on_sql_applied(click.echo)
        else:
            click.echo(click.style(f"Completed: {success_count} succeeded, {error_count} failed", fg='yellow'))
            sys.exit(1)


# -----------------------------------------------------------------------------
# Tool Subgroup
# -----------------------------------------------------------------------------

@sql.group('tool')
def sql_tool():
    """SQL utility commands"""
    pass


@sql_tool.command('list')
@click.option('--zpak', '-z', 'zpak_name', help='List SQL for specific zpak')
@click.option('--changed', '-c', is_flag=True, help='Show only changed files')
@click.pass_context
def tool_list(ctx, zpak_name, changed):
    """List SQL files.

    Examples:
        zep sql tool list              # All files
        zep sql tool list --changed    # Changed only
        zep sql tool list --zpak name  # Specific zpak
    """
    craft_root = ctx.obj['craft_root']

    if changed:
        if not ensure_tracking_table():
            click.echo("Error: updates table not found. Run 'zep sql reset' first.", err=True)
            return

        sql_files = collect_all_sql_files(craft_root, zpak_name)
        if zpak_name != 'core-azerothcore':
            sql_files = [(f, z, s, db) for f, z, s, db in sql_files if z != 'core-azerothcore' or s in ('updates', 'zpak')]

        if not sql_files:
            click.echo("No SQL files found")
            return

        click.echo("\nChecking for changed SQL files...\n")

        new_files = []
        modified_files = []
        unchanged_count = 0

        for sql_file, zpak, source, database in sql_files:
            current_hash = calculate_file_hash(sql_file)
            tracking_name = _tracking_key(sql_file.name, database)
            custom_only = database in ('auth', 'characters')
            stored_hash = get_stored_hash(
                tracking_name, custom_only=custom_only,
                database=database, native_name=sql_file.name,
            )

            db_tag = _db_tag(database)
            if stored_hash is None:
                new_files.append((sql_file, zpak, db_tag))
            elif stored_hash != current_hash:
                modified_files.append((sql_file, zpak, db_tag))
            else:
                unchanged_count += 1

        if new_files:
            click.echo(click.style("New files:", fg='green'))
            for sql_file, zpak, db_tag in new_files:
                click.echo(f"  + [{zpak}] {sql_file.name}{db_tag}")

        if modified_files:
            click.echo(click.style("\nModified files:", fg='yellow'))
            for sql_file, zpak, db_tag in modified_files:
                click.echo(f"  ~ [{zpak}] {sql_file.name}{db_tag}")

        if not new_files and not modified_files:
            click.echo("No changes detected")

        click.echo(f"\nSummary: {len(new_files)} new, {len(modified_files)} modified, {unchanged_count} unchanged")
        return

    # Show all files (including disabled, with markers)
    # Collect without feature filtering so we can show disabled markers
    all_files_raw = []
    disabled_map = {}  # zpak_name -> set of disabled feature IDs

    if zpak_name:
        zpak_dir = craft_root / 'zpaks' / zpak_name
        manifest = load_zpak_manifest(zpak_dir)
        if manifest:
            disabled_map[zpak_name] = set(manifest.get('disabled_features', []))
            paths = get_zpak_sql_paths(craft_root, zpak_name, manifest)
            files = collect_sql_files_from_paths(paths)
            for f, src in files:
                all_files_raw.append((f, zpak_name, src, folder_type_to_database(src)))
    else:
        for name, manifest in get_enabled_zpaks_by_priority(craft_root):
            disabled_map[name] = set(manifest.get('disabled_features', []))
            paths = get_zpak_sql_paths(craft_root, name, manifest)
            files = collect_sql_files_from_paths(paths)
            for f, src in files:
                all_files_raw.append((f, name, src, folder_type_to_database(src)))

    if not all_files_raw:
        click.echo("No SQL files found")
        return

    disabled_count = sum(
        1 for f, z, s, db in all_files_raw
        if is_feature_disabled(f.name, disabled_map.get(z, set()))
    )
    active_count = len(all_files_raw) - disabled_count
    click.echo(f"\nSQL files ({active_count} active, {disabled_count} disabled, {len(all_files_raw)} total):\n")

    current_zpak = None
    current_folder = None

    for sql_file, zpak, source, database in all_files_raw:
        if zpak != current_zpak:
            current_zpak = zpak
            current_folder = None
            manifest = load_zpak_manifest(craft_root / 'zpaks' / zpak)
            priority = manifest.get('priority', 100) if manifest else 100
            click.echo(f"\n[{zpak}] (priority: {priority})")

        folder = sql_file.parent
        try:
            rel_folder = folder.relative_to(craft_root)
        except ValueError:
            try:
                rel_folder = folder.relative_to(craft_root.parent)
            except ValueError:
                rel_folder = folder

        if str(rel_folder) != current_folder:
            current_folder = str(rel_folder)
            source_tag = f" ({source})" if source in ['base', 'updates', 'chars_base', 'chars_updates'] else ""
            db_tag = _db_tag(database)
            click.echo(f"  {rel_folder}/{source_tag}{db_tag}")

        if is_feature_disabled(sql_file.name, disabled_map.get(zpak, set())):
            click.echo(f"    {sql_file.name}  {click.style('[DISABLED]', fg='yellow')}")
        else:
            click.echo(f"    {sql_file.name}")


@sql_tool.command('history')
@click.option('--state', '-s', 'state_filter',
              type=click.Choice(['all', 'custom', 'module', 'released']),
              default='all', help='Filter by state')
@click.option('--limit', '-l', default=50, help='Number of records to show')
@click.pass_context
def tool_history(ctx, state_filter, limit):
    """Show SQL execution history.

    Examples:
        zep sql tool history
        zep sql tool history --state custom
        zep sql tool history --limit 20
    """
    if not ensure_tracking_table():
        click.echo("Error: updates table not found. Run 'zep sql reset' first.", err=True)
        sys.exit(1)

    where_clause = "" if state_filter == 'all' else f"WHERE state = '{state_filter.upper()}'"

    query = f"""
    SELECT name, state, timestamp, speed as ms
    FROM `updates`
    {where_clause}
    ORDER BY timestamp DESC
    LIMIT {limit}
    """

    success, result = run_mysql_query(query)

    if not success:
        click.echo(f"Error querying history: {result}", err=True)
        sys.exit(1)

    if not result or result.count('\n') < 1:
        click.echo("No execution history found")
        return

    click.echo(f"\nSQL Execution History (last {limit}):\n")
    click.echo(result)


@sql_tool.command('format')
@click.argument('target')
@click.option('--output', '-o', type=click.Path(), help='Output file')
@click.option('--dry-run', '-n', is_flag=True, help='Show formatted output without saving')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def tool_format(ctx, target, output, dry_run, verbose):
    """Format SQL files using SQL Reformatter.

    Examples:
        zep sql tool format path/to/file.sql
        zep sql tool format path/to/file.sql --dry-run
    """
    from lib.sql_reformatter import load_schema, format_query

    craft_root = ctx.obj['craft_root']

    target_path = Path(target)
    if not target_path.is_absolute():
        target_path = craft_root / target

    sql_files = []
    if target_path.is_file():
        sql_files = [target_path]
    elif target_path.is_dir():
        sql_files = sorted(target_path.glob('**/*.sql'))
    else:
        zpak_dir = craft_root / 'zpaks' / target / 'sql'
        if zpak_dir.exists():
            sql_files = sorted(zpak_dir.glob('*.sql'))
        else:
            click.echo(f"Error: '{target}' is not a file, directory, or zpak name", err=True)
            sys.exit(1)

    if not sql_files:
        click.echo("No SQL files found to format")
        return

    try:
        load_schema()
    except SystemExit:
        click.echo("Error: Schema cache not found. Run 'zep sql tool refresh-schema' first.", err=True)
        sys.exit(1)

    click.echo(f"\nFormatting {len(sql_files)} SQL file(s)...\n")

    for sql_file in sql_files:
        try:
            rel_path = sql_file.relative_to(craft_root)
        except ValueError:
            rel_path = sql_file

        try:
            with open(sql_file, 'r') as f:
                input_query = f.read()

            import io
            from contextlib import redirect_stdout

            output_buffer = io.StringIO()
            with redirect_stdout(output_buffer):
                format_query(input_query, verbose=verbose)

            formatted = output_buffer.getvalue()

            if dry_run:
                click.echo(f"--- {rel_path} ---")
                click.echo(formatted)
                click.echo()
            else:
                output_path = Path(output) if output else sql_file
                with open(output_path, 'w') as f:
                    f.write(formatted)
                click.echo(f"  {click.style('✓', fg='green')} {rel_path}")

        except Exception as e:
            click.echo(f"  {click.style('✗', fg='red')} {rel_path}: {e}")
            if verbose:
                import traceback
                traceback.print_exc()


@sql_tool.command('align-recipe-quality')
@click.option('--output', '-o', type=click.Path(),
              default='zpaks/zep-professions/sql/zz_[F-175]_recipe_quality_alignment.sql',
              show_default=True, help='Output SQL file path (relative to craft root)')
@click.option('--dry-run', '-n', is_flag=True, help='Print summary without writing file')
@click.pass_context
def tool_align_recipe_quality(ctx, output, dry_run):
    """Regenerate the recipe-quality alignment SQL (F-175).

    Scans every item that teaches a spell (any spelltrigger_N = 6 — the
    LEARN_SPELL trigger). For each, follows the taught spell's effect chain
    to the crafted item and writes UPDATE statements aligning the teaching
    item's Quality to the crafted item's Quality.

    Merges with existing UPDATEs in the output file (keyed on entry) so the
    file stays populated after apply and remains rebuild-safe.

    Apply afterwards with: zep world sql changed
    """
    import re
    import mysql.connector
    from collections import defaultdict
    from lib.dbc_utils import DBCConfig

    craft_root = ctx.obj['craft_root']
    env_path = craft_root / 'cli' / '.env'
    output_path = Path(output)
    if not output_path.is_absolute():
        output_path = craft_root / output_path

    world_conn = mysql.connector.connect(
        host=DB_HOST, port=int(DB_PORT), user=DB_USER, password=DB_PASS,
        database=DB_NAME,
    )
    dbc_config = DBCConfig.from_env(env_path)
    dbc_conn = mysql.connector.connect(
        host=dbc_config.host, port=dbc_config.port,
        user=dbc_config.user, password=dbc_config.password,
        database=dbc_config.live,
    )

    LEARN_SPELL_TRIGGER = 6
    SPELL_EFFECT_LEARN_SPELL = 36
    SPELL_EFFECT_CREATE_ITEM = 24
    QUALITY_NAME = {0:'Poor',1:'Common',2:'Uncommon',3:'Rare',4:'Epic',
                    5:'Legendary',6:'Artifact',7:'Heirloom'}

    # Parse existing file for prior (entry -> target_q) — used to preserve
    # rebuild-safety after DB state is aligned.
    prior_updates = {}
    if output_path.exists():
        text = output_path.read_text()
        for match in re.finditer(
            r"UPDATE\s+item_template\s+SET\s+Quality\s*=\s*(\d+)\s+WHERE\s+entry\s+IN\s*\(([^)]+)\)",
            text, re.IGNORECASE,
        ):
            target_q = int(match.group(1))
            for eid in match.group(2).split(','):
                eid = eid.strip()
                if eid.isdigit():
                    prior_updates[int(eid)] = target_q

    click.echo("Scanning teaching items (spelltrigger_N = 6)...")
    with world_conn.cursor(dictionary=True) as cur:
        cur.execute(f"""
            SELECT entry, name, Quality,
                   spellid_1, spellid_2, spellid_3, spellid_4, spellid_5,
                   spelltrigger_1, spelltrigger_2, spelltrigger_3, spelltrigger_4, spelltrigger_5
            FROM item_template
            WHERE spelltrigger_1 = {LEARN_SPELL_TRIGGER}
               OR spelltrigger_2 = {LEARN_SPELL_TRIGGER}
               OR spelltrigger_3 = {LEARN_SPELL_TRIGGER}
               OR spelltrigger_4 = {LEARN_SPELL_TRIGGER}
               OR spelltrigger_5 = {LEARN_SPELL_TRIGGER}
        """)
        teachers = cur.fetchall()
        cur.execute("SELECT entry, Quality FROM item_template")
        item_q = {r['entry']: r['Quality'] for r in cur.fetchall()}

    spell_cache = {}
    def fetch_spells(ids):
        ids = [i for i in ids if i and i not in spell_cache]
        if not ids:
            return
        with dbc_conn.cursor(dictionary=True) as c:
            placeholders = ','.join(['%s']*len(ids))
            c.execute(f"""
                SELECT id, effect_1, effect_2, effect_3,
                       effect_trigger_spell_1, effect_trigger_spell_2, effect_trigger_spell_3,
                       effect_item_type_1, effect_item_type_2, effect_item_type_3
                FROM spell WHERE id IN ({placeholders})
            """, tuple(ids))
            for row in c.fetchall():
                spell_cache[row['id']] = row

    # Prefetch all spells pointed at by LEARN_SPELL slots (slot_N where spelltrigger_N = 6)
    teach_spell_ids = set()
    for t in teachers:
        for i in (1, 2, 3, 4, 5):
            if t[f'spelltrigger_{i}'] == LEARN_SPELL_TRIGGER and t[f'spellid_{i}']:
                teach_spell_ids.add(t[f'spellid_{i}'])
    fetch_spells(list(teach_spell_ids))

    # Follow any LEARN_SPELL → effect_trigger_spell chain one level deep
    trigger_targets = set()
    for s in list(spell_cache.values()):
        for i in (1, 2, 3):
            if s[f'effect_{i}'] == SPELL_EFFECT_LEARN_SPELL and s[f'effect_trigger_spell_{i}']:
                trigger_targets.add(s[f'effect_trigger_spell_{i}'])
    fetch_spells(list(trigger_targets))

    def find_crafted(sid, depth=0, seen=None):
        if seen is None:
            seen = set()
        if not sid or sid in seen or depth > 4:
            return None
        seen.add(sid)
        s = spell_cache.get(sid)
        if not s:
            return None
        for i in (1, 2, 3):
            if s[f'effect_{i}'] == SPELL_EFFECT_CREATE_ITEM:
                return s[f'effect_item_type_{i}']
        for i in (1, 2, 3):
            if s[f'effect_{i}'] == SPELL_EFFECT_LEARN_SPELL:
                trig = s[f'effect_trigger_spell_{i}']
                if trig:
                    r = find_crafted(trig, depth + 1, seen)
                    if r:
                        return r
        return None

    # Dict keyed on entry — no duplicates possible; drift auto-corrects; stale entries auto-prune.
    current_updates = {}
    live_mismatches = 0
    matches = 0
    unresolved = 0
    for t in teachers:
        crafted_id = None
        for i in (1, 2, 3, 4, 5):
            if t[f'spelltrigger_{i}'] == LEARN_SPELL_TRIGGER and t[f'spellid_{i}']:
                crafted_id = find_crafted(t[f'spellid_{i}'])
                if crafted_id:
                    break
        if not crafted_id or crafted_id not in item_q:
            unresolved += 1
            continue
        target_q = item_q[crafted_id]
        if t['Quality'] != target_q:
            current_updates[t['entry']] = target_q
            live_mismatches += 1
        elif t['entry'] in prior_updates:
            # Aligned now, but previously fixed — preserve for rebuild safety.
            # Use current target_q so any drift in crafted item's quality is reflected.
            current_updates[t['entry']] = target_q
            matches += 1
        else:
            matches += 1

    world_conn.close()
    dbc_conn.close()

    preserved = len(current_updates) - live_mismatches
    pruned = len(set(prior_updates) - set(current_updates))

    click.echo(f"Scanned {len(teachers)} teaching items.")
    click.echo(f"  Aligned (no action): {matches - preserved}")
    click.echo(f"  Live mismatches:     {live_mismatches}")
    click.echo(f"  Preserved from prior file (rebuild safety): {preserved}")
    click.echo(f"  Pruned from prior file (entry no longer teaches): {pruned}")
    click.echo(f"  No crafting chain (skipped): {unresolved}")
    click.echo(f"  Total UPDATEs in output file: {len(current_updates)}")

    if dry_run:
        click.echo("\n(dry run — no file written)")
        return

    by_target = defaultdict(list)
    for entry, target_q in current_updates.items():
        by_target[target_q].append(entry)

    lines = []
    lines.append("-- F-175: Recipe quality aligned to crafted item quality")
    lines.append("-- Regenerated by: zep world sql tool align-recipe-quality")
    lines.append(f"-- Total updates: {len(current_updates)}")
    lines.append("--")
    lines.append("-- Idempotent — safe to re-apply. Rebuild-safe — UPDATEs persist across")
    lines.append("-- regenerations so a fresh acore_world rebuild re-applies them.")
    lines.append("")
    for target_q in sorted(by_target.keys()):
        entries = sorted(by_target[target_q])
        lines.append(f"-- Align {len(entries)} recipes to {QUALITY_NAME.get(target_q, target_q)} (Quality={target_q})")
        CHUNK = 50
        for i in range(0, len(entries), CHUNK):
            chunk = entries[i:i+CHUNK]
            ids = ', '.join(str(e) for e in chunk)
            lines.append(f"UPDATE item_template SET Quality = {target_q} WHERE entry IN ({ids});")
        lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text('\n'.join(lines))

    try:
        rel = output_path.relative_to(craft_root)
    except ValueError:
        rel = output_path
    click.echo(f"\n{click.style('✓', fg='green')} Wrote {rel}")
    click.echo(f"Apply with: zep world sql changed")


@sql_tool.command('refresh-schema')
@click.pass_context
def tool_refresh_schema(ctx):
    """Refresh table structures cache for SQL formatter."""
    from lib.sql_reformatter import refresh_schema

    try:
        click.echo("Refreshing schema cache from database...")
        refresh_schema()
        click.echo(click.style("Schema cache updated successfully", fg='green'))

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@sql_tool.command('validate')
@click.argument('target')
@click.pass_context
def tool_validate(ctx, target):
    """Validate SQL syntax.

    TARGET can be a file path or zpak name.
    """
    click.echo("TODO: Implement SQL validation")
