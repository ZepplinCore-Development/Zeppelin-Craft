"""
Client patch build orchestration for Zeppelin-Craft CLI.

Handles discovering zpaks by client_patch assignment, building MPQ archives,
and deploying them to the NGINX distribution path.

All patches use the same build pipeline:
1. Preprocessors populate parsed-assets (resource parser + named preprocessors)
2. Build packs parsed-assets into MPQ

Named preprocessors are defined per-zpak in zpak.json build.preprocessors.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from lib.env import (
    DBCTOOL_PATH,
    DBC_EXPORT_PATH,
    MPQCLI_PATH,
    SERVER_DBC_PATH,
)
from lib.dbc_utils import DBCConfig, run_sql
from lib.logging_config import get_logger
from lib.manifest import load_manifest
from lib.patch_register import (
    bump_build_number,
    bump_dbc_version,
    get_patch_output_path,
    letter_description,
    update_patch_entry,
    zpak_group,
)

logger = get_logger('lib.patch_builder')

# Aliases for internal use
DBC_EXPORT_DIR = DBC_EXPORT_PATH
SERVER_DBC_DIR = SERVER_DBC_PATH

# Backup directory
BACKUP_DIR_NAME = 'backup'


# =============================================================================
# Patch Discovery
# =============================================================================

def discover_patches(craft_root: Path) -> Dict[str, List[Dict[str, Any]]]:
    """Scan all zpaks and group by client_patch assignment.

    Args:
        craft_root: Path to Zeppelin-Craft root.

    Returns:
        Dict mapping patch letters to lists of zpak info dicts.
        Example: {"Z": [{"name": "zep-legacy", "path": ..., "manifest": ...}]}
    """
    patches = {}

    for base in [craft_root / 'zpaks', craft_root / 'external']:
        if not base.exists():
            continue
        for pkg_dir in sorted(base.iterdir()):
            if not pkg_dir.is_dir():
                continue
            manifest_path = pkg_dir / 'zpak.json'
            if not manifest_path.exists():
                continue

            manifest = load_manifest(manifest_path)
            if not manifest:
                continue
            if not manifest.get('enabled', True):
                continue

            client_patch = manifest.get('client_patch')
            if not client_patch:
                continue

            # Extract letter from "PATCH-X" format
            letter = client_patch.replace('PATCH-', '')

            zpak_info = {
                'name': manifest.get('name', pkg_dir.name),
                'path': pkg_dir,
                'manifest': manifest,
                'client_patch': client_patch,
            }

            patches.setdefault(letter, []).append(zpak_info)

    # Sort each letter's zpaks by priority (highest first = packed first = wins conflicts)
    for letter in patches:
        patches[letter].sort(
            key=lambda z: z['manifest'].get('priority', 100),
            reverse=True,
        )

    logger.info(f"Discovered {sum(len(v) for v in patches.values())} zpaks "
                f"across {len(patches)} patch letters")
    return patches


def get_zpak_parsed_assets(zpak_path: Path) -> Optional[Path]:
    """Get the parsed-assets directory for a zpak if it has actual files.

    Args:
        zpak_path: Path to the zpak directory.

    Returns:
        Path to parsed-assets dir if it contains real files, None otherwise.
    """
    parsed = zpak_path / 'mpq' / 'parsed-assets'
    if not parsed.exists():
        return None

    # Check for actual files (not just .gitkeep/.gitignore)
    has_files = any(
        f.is_file() and f.name not in ('.gitkeep', '.gitignore')
        for f in parsed.rglob('*')
    )
    return parsed if has_files else None


def get_zpak_build_info(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Extract build configuration from a zpak manifest.

    Args:
        manifest: Zpak manifest dict.

    Returns:
        Dict with preprocessor, generator, and other build config.
    """
    return manifest.get('build', {})


# =============================================================================
# Pre-build Backup
# =============================================================================

def _backup_existing_mpq(output_path: Path, nginx_path: Path) -> bool:
    """Backup an existing MPQ file before overwriting.

    Copies to nginx_path/backup/ if the file exists.

    Args:
        output_path: Path to the MPQ file that will be overwritten.
        nginx_path: NGINX root directory (backup goes under here).

    Returns:
        True if backup succeeded or no backup needed.
    """
    if not output_path.exists():
        return True

    backup_dir = nginx_path / BACKUP_DIR_NAME
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / output_path.name

    try:
        shutil.copyfile(output_path, backup_path)
        size_mb = output_path.stat().st_size / (1024 * 1024)
        print(f"Backed up {output_path.name} ({size_mb:.0f} MB)")
        logger.info(f"Backed up {output_path} -> {backup_path}")
        return True
    except (OSError, shutil.Error) as e:
        print(f"  Warning: Failed to backup {output_path.name}: {e}")
        logger.error(f"Backup failed for {output_path}: {e}")
        return False


# =============================================================================
# Preprocessing Pipeline
# =============================================================================

def get_zpak_preprocessors(zpak: Dict[str, Any]) -> List[str]:
    """Get the list of named preprocessors for a zpak.

    Reads from build.preprocessors in zpak.json. Also supports legacy
    build.generator field for backward compatibility.

    Args:
        zpak: Zpak info dict with 'manifest'.

    Returns:
        List of preprocessor names.
    """
    build_config = zpak.get('manifest', {}).get('build', {})
    preprocessors = list(build_config.get('preprocessors', []))

    # Backward compat: build.generator → preprocessor entry
    generator = build_config.get('generator')
    if generator and generator not in preprocessors:
        preprocessors.append(generator)

    # A model_transforms.json in the zpak root IS the declaration — the recipe
    # is worthless if a zpak can carry one and silently not replay it (F-203).
    if 'model-transforms' not in preprocessors:
        if (Path(zpak['path']) / 'model_transforms.json').exists():
            preprocessors.append('model-transforms')

    return preprocessors


def _flow_wxl_assets(zpak_path: Path) -> int:
    """Copy mpq/wxl-assets/** into mpq/parsed-assets/** with UPPERCASE paths (matching the
    resource-parser convention + case-insensitive MPQ lookup), so WarcraftXL modern assets
    pack into the patch MPQ alongside native ones while staying segregated in the zpak (F-197)."""
    src = zpak_path / 'mpq' / 'wxl-assets'
    dst_root = zpak_path / 'mpq' / 'parsed-assets'
    n = 0
    for root, _dirs, files in os.walk(src):
        for fn in files:
            s = Path(root) / fn
            rel = s.relative_to(src).as_posix().upper()
            d = dst_root / rel
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d)
            n += 1
    return n


def _run_preprocessors(zpaks: List[Dict[str, Any]],
                       dry_run: bool = False) -> bool:
    """Run the preprocessing pipeline on a list of zpaks.

    For each zpak:
    1. Copy source-assets to parsed-assets (base step for all zpaks)
    2. Run resource parser (resolves model dependencies from Asset Library)
    3. Run named preprocessors from build.preprocessors in zpak.json

    Args:
        zpaks: List of zpak info dicts.
        dry_run: Preview only, don't run.

    Returns:
        True if all preprocessing succeeded.
    """
    start = time.time()
    steps_run = []

    for zpak in zpaks:
        zpak_path = Path(zpak['path'])
        source_dir = zpak_path / 'mpq' / 'source-assets'
        has_source = source_dir.exists()
        has_wxl = (zpak_path / 'mpq' / 'wxl-assets').exists()
        named = get_zpak_preprocessors(zpak)

        if not has_source and not named and not has_wxl:
            continue

        # Step 1+2: Run resource parser (handles copy + uppercase normalization)
        if has_source:
            if dry_run:
                _print_step_header('RESOURCE PARSER', zpak['name'])
                print(f"[DRY RUN] Would run resource-parser")
                steps_run.append('resource-parser')
            else:
                if not _run_resource_parser(zpak):
                    print(f"Resource parser failed for {zpak['name']}")
                    return False
                steps_run.append('resource-parser')

        # Step 3: Named preprocessors from zpak.json
        for name in named:
            _print_step_header(name.upper(), zpak['name'])
            if dry_run:
                print(f"[DRY RUN] Would run {name}")
                steps_run.append(name)
            elif not _run_named_preprocessor(name, zpak):
                print(f"{name} failed for {zpak['name']}")
                return False
            else:
                steps_run.append(name)

        # Step 4: Flow WarcraftXL modern assets (F-197) into parsed-assets so they pack
        # into the MPQ. Kept segregated in the zpak (mpq/wxl-assets/), merged here. The M2s
        # stay modern MD21 — WXL downports them at load; we only place them at native paths.
        if has_wxl:
            _print_step_header('WXL-ASSETS', zpak['name'])
            if dry_run:
                print(f"[DRY RUN] Would flow wxl-assets -> parsed-assets")
                steps_run.append('wxl-assets')
            else:
                n = _flow_wxl_assets(zpak_path)
                print(f"  Merged {n} WarcraftXL asset(s) into parsed-assets (uppercased)")
                steps_run.append('wxl-assets')

    # Summary
    elapsed = time.time() - start
    pipeline = ' > '.join(steps_run)
    print('\n' + '=' * 80)
    print(f"PREPROCESSING COMPLETE")
    print('=' * 80)
    print(f"\nPipeline: {pipeline}")
    print(f"Duration: {elapsed:.1f}s")

    return True


def _print_step_header(step_name: str, zpak_name: str):
    """Print a section header matching the resource parser style."""
    print('\n' + '=' * 80)
    print(f"{step_name} — {zpak_name}")
    print('=' * 80)


def _preprocess_model_transforms(zpak: Dict[str, Any]) -> bool:
    """Apply edit recipes to M2 models in parsed-assets.

    Reads model_transforms.json from the zpak root.  Each key is a path
    relative to parsed-assets (UPPERCASE); the value may specify:

      dx / dy / dz / scale   vertex transform (m2_vertex_shifter)
      ops                    list of named edit ops (m2_ops), e.g.
                             {"op": "m2.camera.fov", "index": 0, "value": 0.75}
      copy_from              publish this path as a copy of another source
                             asset, then apply the recipe to the copy — lets one
                             scene ship twice under different paths with
                             different edits, without an untracked duplicate
                             binary in source-assets (F-151)
      base                   start from a file outside source-assets: kind
                             (library, zpak, client, pack, self), path and
                             sha256, see lib/asset_base.py. The build stops if
                             the file is missing or its hash differs
      base_sha256            sha256 the source-assets file must have — build
                             fails loudly if an upstream pack changed underneath
      result_sha256          sha256 the edited file must end up with — catches
                             drift and unrecorded hand edits

    Source-assets are never modified.  To avoid cumulative drift, each target
    is always re-copied from its base before the recipe is replayed, so
    the committed recipe — not an untracked binary — is what ships (F-203).
    """
    import hashlib
    import json as _json
    import shutil
    from lib.m2_vertex_shifter import transform_vertices
    from lib.m2_ops import apply_ops
    from lib.asset_base import BaseError, resolve_base

    def _sha256(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, 'rb') as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b''):
                h.update(chunk)
        return h.hexdigest()

    zpak_path = Path(zpak['path'])
    transforms_file = zpak_path / 'model_transforms.json'

    if not transforms_file.exists():
        return True  # nothing to do

    source_dir = zpak_path / 'mpq' / 'source-assets'
    parsed_dir = zpak_path / 'mpq' / 'parsed-assets'
    if not parsed_dir.exists():
        print("  No parsed-assets directory — skipping model transforms")
        return True

    with open(transforms_file) as f:
        transforms = _json.load(f)

    if not transforms:
        return True

    ok = 0
    # models before skins: a skin op reads the model as its own recipe left it (skin.import needs
    # the vertices m2.import_vertices wrote)
    for rel_path, cfg in sorted(transforms.items(), key=lambda kv: kv[0].upper().endswith('.SKIN')):
        m2_parsed = parsed_dir / rel_path.upper()

        # `copy_from` publishes this path as a copy of a different source
        # asset.  Without it the donor is the path itself.
        donor_rel = cfg.get('copy_from', rel_path)

        # Always re-copy from the base to ensure a clean baseline
        # (staging may have skipped the file if it already existed)
        base = cfg.get('base')
        if base is not None:
            try:
                if 'copy_from' in cfg:
                    raise BaseError('base and copy_from exclude each other')
                m2_source = resolve_base(base, zpak_path)
            except BaseError as e:
                print(f"  \033[31mERR\033[0m   {rel_path}  ({e})")
                return False
        else:
            m2_source = _find_source_file(source_dir, donor_rel)
            if (not m2_source or not m2_source.exists()) and (zpak_path / donor_rel).is_file():
                m2_source = zpak_path / donor_rel    # a donor kept in the zpak (donors/), not shipped
        if m2_source and m2_source.exists():
            m2_parsed.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(m2_source, m2_parsed)
        elif not m2_parsed.exists():
            where = f" (copy_from {donor_rel})" if donor_rel != rel_path else ""
            print(f"  \033[33mSKIP\033[0m  {rel_path}  (not found in source or parsed){where}")
            continue

        # The base hash pins the donor bytes.  If an upstream pack is re-imported
        # and the model changes, the recipe may no longer mean what it meant —
        # stop rather than ship a silently wrong edit.
        base_sha = cfg.get('base_sha256')
        if base_sha:
            actual = _sha256(m2_parsed)
            if actual != base_sha:
                print(f"  \033[31mERR\033[0m   {rel_path}  (base_sha256 mismatch)")
                print(f"          expected {base_sha}")
                print(f"          actual   {actual}")
                return False

        dx = cfg.get('dx', 0.0)
        dy = cfg.get('dy', 0.0)
        dz = cfg.get('dz', 0.0)
        scale = cfg.get('scale', 1.0)
        ops = cfg.get('ops', [])
        # ops that read another model / skin: `donor_model` / `donor_skin` are zpak-relative paths
        # (donors/, not shipped) or source-assets paths; their bytes go in as _donor_model / _donor_skin
        for op in ops:
            for k in ('donor_model', 'donor_skin'):
                if k in op:
                    f = zpak_path / op[k]
                    if not f.is_file():
                        f = _find_source_file(source_dir, op[k])
                    if not f or not f.is_file():
                        print(f"  \033[31mERR\033[0m   {rel_path}  ({k} {op[k]} not found)")
                        return False
                    op['_' + k] = f.read_bytes()

        try:
            changes = []
            if donor_rel != rel_path:
                changes.append(f"copied from {donor_rel}")
            if base is not None:
                changes.append(f"base {base['kind']} {base['path']}")
            if dx or dy or dz or scale != 1.0:
                n = transform_vertices(m2_parsed, dx, dy, dz, scale=scale, backup=False)
                changes.append(f"{n} verts, scale={scale}, dz={dz:+.3f}, dx={dx:+.3f}")
            if ops and rel_path.upper().endswith('.SKIN'):
                # skin ops need the model the skin belongs to (`model`, default: the skin's
                # stem minus the two-digit view number)
                from lib.skin_ops import apply_ops_bytes as apply_skin_ops
                model_rel = cfg.get('model') or rel_path[:-7] + '.M2'
                model_file = parsed_dir / model_rel.upper()
                if not model_file.exists():
                    model_file = _find_source_file(source_dir, model_rel)
                if not model_file or not model_file.exists():
                    print(f"  \033[31mERR\033[0m   {rel_path}  (model {model_rel} not found)")
                    return False
                out, log = apply_skin_ops(m2_parsed.read_bytes(), model_file.read_bytes(), ops)
                m2_parsed.write_bytes(out)
                changes.extend(log)
            elif ops:
                changes.extend(apply_ops(m2_parsed, ops))

            if not changes:
                print(f"  \033[33mSKIP\033[0m  {rel_path}  (recipe specifies no edits)")
                continue

            result_sha = cfg.get('result_sha256')
            if result_sha:
                actual = _sha256(m2_parsed)
                if actual != result_sha:
                    print(f"  \033[31mERR\033[0m   {rel_path}  (result_sha256 mismatch)")
                    print(f"          expected {result_sha}")
                    print(f"          actual   {actual}")
                    return False

            print(f"  \033[32mOK\033[0m    {rel_path}  ({'; '.join(changes)})")
            ok += 1
        except Exception as e:
            print(f"  \033[31mERR\033[0m   {rel_path}  ({e})")
            return False

    print(f"\n  Transformed {ok}/{len(transforms)} model(s)")
    return True


def _find_source_file(source_dir: Path, rel_path: str) -> Path | None:
    """Find a file in source-assets by case-insensitive match.

    source-assets may use mixed case while rel_path is UPPERCASE.
    """
    # Try exact match first
    exact = source_dir / rel_path
    if exact.exists():
        return exact

    # Case-insensitive search through parent directory
    target_upper = rel_path.upper()
    parent = source_dir / Path(rel_path).parent
    if not parent.exists():
        # Try uppercase parent path
        parent = source_dir / Path(rel_path).parent
        # Walk source_dir for case-insensitive parent match
        for candidate in source_dir.rglob('*'):
            if candidate.is_file():
                candidate_rel = str(candidate.relative_to(source_dir)).upper()
                if candidate_rel == target_upper:
                    return candidate
    else:
        name_upper = Path(rel_path).name.upper()
        for f in parent.iterdir():
            if f.name.upper() == name_upper:
                return f

    return None


def _run_named_preprocessor(name: str, zpak: Dict[str, Any]) -> bool:
    """Dispatch a named preprocessor.

    Preprocessors operate on a zpak's parsed-assets directory and are
    defined in zpak.json build.preprocessors.

    Args:
        name: Preprocessor name (e.g. 'dbc-export', 'atlasloot-generator').
        zpak: Zpak info dict.

    Returns:
        True if preprocessor succeeded.
    """
    dispatch = {
        'item-dbc-sync': _preprocess_item_dbc_sync,
        'loremaster-sync': _preprocess_loremaster_sync,
        'rare-achievement-sync': _preprocess_rare_achievement_sync,
        'dbc-export': _preprocess_dbc_export,
        'dbc-reorder': _preprocess_dbc_reorder,
        'trs-generate': _preprocess_trs_generate,
        'atlasloot-generator': _preprocess_atlasloot,
        'journal-data': _preprocess_journal_data,
        'model-transforms': _preprocess_model_transforms,
        'block-data': _preprocess_block_data,
        'tooltip-data': _preprocess_tooltip_data,
    }

    func = dispatch.get(name)
    if not func:
        print(f"Unknown preprocessor: {name}")
        return False
    return func(zpak)


def _preprocess_dbc_export(zpak: Dict[str, Any]) -> bool:
    """Export DBC database to binary files.

    Runs DBCTool export, copies .dbc files into the zpak's
    parsed-assets/DBFilesClient/, and updates the server data directory.
    """
    if not _run_dbc_export():
        return False

    # Copy exported DBC files into zpak's parsed-assets
    zpak_path = Path(zpak['path'])
    dbc_dest = zpak_path / 'mpq' / 'parsed-assets' / 'DBFILESCLIENT'
    dbc_dest.mkdir(parents=True, exist_ok=True)

    count = 0
    for dbc_file in DBC_EXPORT_DIR.glob('*.dbc'):
        shutil.copyfile(dbc_file, dbc_dest / dbc_file.name)
        count += 1

    # Also copy to server data/dbc/ so worldserver picks them up
    _copy_dbc_to_server(DBC_EXPORT_DIR, SERVER_DBC_DIR)
    print(f"Exported {count} DBC files, copied to server")
    return True


def _preprocess_dbc_reorder(zpak: Dict[str, Any]) -> bool:
    """Reorder CharSections.dbc in parsed-assets by race/gender grouping."""
    zpak_path = Path(zpak['path'])
    charsections = zpak_path / 'mpq' / 'parsed-assets' / 'DBFILESCLIENT' / 'CharSections.dbc'

    if not charsections.exists():
        logger.warning("CharSections.dbc not found in parsed-assets, skipping reorder")
        return True

    if not _run_charsections_reorder(charsections):
        print(f"Warning: CharSections reorder failed, continuing anyway")
    else:
        print(f"Reordered CharSections.dbc")
    return True


def _preprocess_trs_generate(zpak: Dict[str, Any]) -> bool:
    """Serialize dbc.md5translate into the zpak's parsed-assets (F-201).

    The minimap texture table is managed as a pseudo-DBC table (stock layer
    in original_dbc + zpak SQL layers); this emits the complete
    textures/minimap/md5translate.trs the client actually loads. PATCH-Z
    loads after PATCH-O, so this whole-file override wins over OA's copy.
    """
    from lib.trs_utils import export_trs_from_db

    zpak_path = Path(zpak['path'])
    craft_root = zpak_path.parent.parent
    env_path = craft_root / 'cli' / '.env'
    dbc_config = DBCConfig.from_env(env_path)

    out = zpak_path / 'mpq' / 'parsed-assets' / 'TEXTURES' / 'MINIMAP' / 'MD5TRANSLATE.TRS'
    try:
        count = export_trs_from_db(dbc_config, dbc_config.live, out)
    except Exception as e:
        print(f"TRS generation failed: {e}")
        return False
    print(f"Generated md5translate.trs ({count} entries)")
    return True


def _preprocess_item_dbc_sync(zpak: Dict[str, Any]) -> bool:
    """Sync custom items from acore_world.item_template into dbc.item.

    Generates [AUTO,F-044]_item.sql with DELETE+INSERT statements for all
    custom items (entry >= 56899), then executes it against the DBC database.
    This ensures item.dbc has correct display_id values for the client's
    crafting menu icons.
    """
    CUSTOM_ITEM_THRESHOLD = 56899
    zpak_path = Path(zpak['path'])
    output_file = zpak_path / 'dbc' / '[AUTO,F-044]_item.sql'

    # Query acore_world for custom items
    db_host = os.getenv('DB_HOST', '192.168.0.55')
    db_port = os.getenv('DB_PORT', '3306')
    db_user = os.getenv('DB_USER', 'acore')
    db_pass = os.getenv('DB_PASS', 'acore')

    fd, cnf_path = tempfile.mkstemp(suffix='.cnf')
    with os.fdopen(fd, 'w') as f:
        f.write("[client]\n")
        f.write(f"user={db_user}\n")
        f.write(f"password={db_pass}\n")
        f.write(f"host={db_host}\n")
        f.write(f"port={db_port}\n")

    try:
        query = (
            "SELECT entry, class, subclass, SoundOverrideSubclass, Material, "
            "displayid, InventoryType, sheath "
            f"FROM item_template WHERE entry >= {CUSTOM_ITEM_THRESHOLD} "
            "ORDER BY entry"
        )
        result = subprocess.run(
            ['mysql', f'--defaults-extra-file={cnf_path}', 'acore_world',
             '-N', '-B', '-e', query],
            capture_output=True, text=True,
        )
    finally:
        os.unlink(cnf_path)

    if result.returncode != 0:
        print(f"Failed to query item_template: {result.stderr.strip()}")
        return False

    # Parse results
    rows = []
    for line in result.stdout.strip().split('\n'):
        if not line:
            continue
        parts = line.split('\t')
        if len(parts) == 8:
            rows.append(tuple(parts))

    if not rows:
        print("No custom items found in item_template")
        return True

    # Generate SQL file
    lines = [
        "-- [AUTO,F-044] item.dbc sync from acore_world.item_template",
        "-- Auto-generated by item-dbc-sync preprocessor. DO NOT EDIT MANUALLY.",
        f"-- {len(rows)} custom items (entry >= {CUSTOM_ITEM_THRESHOLD})",
        "",
        f"DELETE FROM `item` WHERE `id` >= {CUSTOM_ITEM_THRESHOLD};",
        "",
    ]
    for entry, cls, subcls, sound_sub, material, display_id, inv_type, sheath_val in rows:
        lines.append(
            f"INSERT INTO `item` (`id`, `class`, `subclass`, `sound_override_subclass`, "
            f"`material`, `display_id`, `inventory_type`, `sheath`) "
            f"VALUES ({entry}, {cls}, {subcls}, {sound_sub}, {material}, "
            f"{display_id}, {inv_type}, {sheath_val});"
        )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text('\n'.join(lines) + '\n')

    # Execute against DBC database
    sql_content = output_file.read_text()
    craft_root = zpak_path.parent.parent
    env_path = craft_root / 'cli' / '.env'
    dbc_config = DBCConfig.from_env(env_path)
    success, output = run_sql(sql_content, dbc_config)
    if not success:
        print(f"Failed to apply item sync: {output.strip()}")
        return False

    print(f"Synced {len(rows)} custom items to item.dbc")
    return _sync_start_outfit_items(zpak_path, dbc_config)


def _preprocess_loremaster_sync(zpak: Dict[str, Any]) -> bool:
    """ACF-245: regenerate the per-zone Loremaster achievements from acore_world and apply them to
    the DBC database, so a PATCH-Z build never ships stale quest counts. Must run before dbc-export.
    Same as `zep world quest loremaster` + applying both [AUTO,F-245] files (lib/loremaster.py)."""
    from commands.sql import run_mysql_query
    from lib import loremaster

    dbc_config = DBCConfig.from_env(Path(zpak['path']).parent.parent / 'cli' / '.env')
    try:
        ok, message = loremaster.sync(run_mysql_query,
                                      lambda sql: run_sql(sql, dbc_config, dbc_config.live),
                                      lambda sql: run_sql(sql, dbc_config))
    except RuntimeError as e:
        ok, message = False, f"loremaster-sync: {e}"
    print(message)
    return ok


def _preprocess_rare_achievement_sync(zpak: Dict[str, Any]) -> bool:
    """ACF-244: regenerate the per-zone Rare Hunt achievements from the live zone pools and apply them to the DBC
    database and the world DB. Must run before dbc-export. Same as `zep world rare achievements --apply`."""
    from commands.sql import run_mysql_query
    from lib import rare_achievements

    dbc_config = DBCConfig.from_env(Path(zpak['path']).parent.parent / 'cli' / '.env')
    try:
        ok, message = rare_achievements.sync(run_mysql_query,
                                             lambda sql: run_sql(sql, dbc_config, dbc_config.live),
                                             lambda sql: run_sql(sql, dbc_config))
    except RuntimeError as e:
        ok, message = False, f"rare-achievement-sync: {e}"
    print(message)
    return ok


def _sync_start_outfit_items(zpak_path: Path, dbc_config: DBCConfig) -> bool:
    """F-151: client Item.dbc rows for starting-outfit items stock Item.dbc lacks.

    The character creator's Appearance step dresses the model in each CharStartOutfit item's own Item.dbc display
    (the outfit's display column is the tier look, `zep dbc outfit tier`). Items below the custom range that the
    stock client never had (Cataclysm worgen and goblin starter gear, 49399+) have no row, so the creator fell back
    to the tier look. Writes [AUTO,F-151]_item_startoutfit.sql (DELETE + INSERT, rows we own) from item_template.
    """
    output_file = zpak_path / 'dbc' / '[AUTO,F-151]_item_startoutfit.sql'
    columns = ', '.join(f'item_{n}' for n in range(1, 25))
    ok, out = run_sql(f"SELECT {columns} FROM charstartoutfit", dbc_config)
    if not ok:
        print(f"Failed to read charstartoutfit: {out.strip()}")
        return False
    wanted = {int(v) for line in out.strip().split('\n')[1:] for v in line.split('\t')
              if v.strip().lstrip('-').isdigit() and 0 < int(v) < 56899}
    if not wanted:
        return True
    ids = ','.join(map(str, sorted(wanted)))
    ok, out = run_sql(f"SELECT id FROM item WHERE id IN ({ids})", dbc_config, database=dbc_config.original)
    if not ok:
        print(f"Failed to read stock item.dbc: {out.strip()}")
        return False
    missing = sorted(wanted - {int(v) for v in out.strip().split('\n')[1:] if v.strip().isdigit()})

    rows = []
    if missing:
        world = DBCConfig(host=os.getenv('DB_HOST', '192.168.0.55'), port=int(os.getenv('DB_PORT', '3306')),
                          user=os.getenv('DB_USER', 'acore'), password=os.getenv('DB_PASS', 'acore'))
        ok, out = run_sql("SELECT entry, class, subclass, SoundOverrideSubclass, Material, displayid, InventoryType, "
                          f"sheath FROM item_template WHERE entry IN ({','.join(map(str, missing))}) ORDER BY entry",
                          world, database='acore_world')
        if not ok:
            print(f"Failed to query item_template: {out.strip()}")
            return False
        rows = [line.split('\t') for line in out.strip().split('\n')[1:] if len(line.split('\t')) == 8]

    lines = [
        "-- [AUTO,F-151] client item.dbc rows for starting-outfit items the stock client lacks",
        "-- Auto-generated by the item-dbc-sync preprocessor from acore_world.item_template. DO NOT EDIT MANUALLY.",
        f"-- {len(rows)} items (CharStartOutfit item ids below 56899 with no stock Item.dbc row)",
        "",
    ]
    if rows:
        lines.append(f"DELETE FROM `item` WHERE `id` IN ({','.join(r[0] for r in rows)});")
        lines.append("")
    for entry, cls, subcls, sound_sub, material, display_id, inv_type, sheath_val in rows:
        lines.append(
            f"INSERT INTO `item` (`id`, `class`, `subclass`, `sound_override_subclass`, "
            f"`material`, `display_id`, `inventory_type`, `sheath`) "
            f"VALUES ({entry}, {cls}, {subcls}, {sound_sub}, {material}, "
            f"{display_id}, {inv_type}, {sheath_val});"
        )
    output_file.write_text('\n'.join(lines) + '\n')
    if rows:
        ok, out = run_sql(output_file.read_text(), dbc_config, transactional=True)
        if not ok:
            print(f"Failed to apply start-outfit items: {out.strip()}")
            return False
    print(f"Synced {len(rows)} starting-outfit items to item.dbc")
    return True


def _preprocess_block_data(zpak: Dict[str, Any]) -> bool:
    """Generate ZepBlockData.lua from worldserver.conf + acore_world.zep_block_value_per_pct.

    F-192 percentage block: the client character sheet (ElvUI_Enhanced) shows the block
    damage-reduction % derived from block value. Rather than hardcode the scalars/curve in
    the addon (which would drift), generate them here at build time so the display always
    matches the live server. Written into the zpak's parsed-assets so it ships in the MPQ.
    When Block.PercentMode is off, percentMode=0 is emitted and the addon shows the stock
    flat-block tooltip.
    """
    zpak_path = Path(zpak['path'])
    craft_root = zpak_path.parent.parent

    # Scalars from worldserver.conf
    conf_path = craft_root / 'Configs' / 'worldserver.conf'
    scalars = {'PercentMode': 0.0, 'BaseDR': 25.0, 'CapDR': 50.0, 'CritMult': 1.5}
    if conf_path.exists():
        for line in conf_path.read_text(errors='ignore').splitlines():
            line = line.strip()
            if line.startswith('Block.') and '=' in line:
                key, _, val = line.partition('=')
                key = key.strip().split('.', 1)[1]
                if key in scalars:
                    try:
                        scalars[key] = float(val.strip())
                    except ValueError:
                        pass
    else:
        print(f"    worldserver.conf not found ({conf_path}); defaulting percentMode=0")
    percent_mode = int(scalars['PercentMode'])

    # Level curve from acore_world.zep_block_value_per_pct
    per_pct = {}
    db_host = os.getenv('DB_HOST', '192.168.0.55')
    db_port = os.getenv('DB_PORT', '3306')
    db_user = os.getenv('DB_USER', 'acore')
    db_pass = os.getenv('DB_PASS', 'acore')
    fd, cnf_path = tempfile.mkstemp(suffix='.cnf')
    with os.fdopen(fd, 'w') as f:
        f.write("[client]\n")
        f.write(f"user={db_user}\npassword={db_pass}\nhost={db_host}\nport={db_port}\n")
    try:
        result = subprocess.run(
            ['mysql', f'--defaults-extra-file={cnf_path}', 'acore_world', '-N', '-B',
             '-e', 'SELECT level, value_per_pct FROM zep_block_value_per_pct ORDER BY level'],
            capture_output=True, text=True,
        )
    finally:
        os.unlink(cnf_path)
    if result.returncode == 0:
        for line in result.stdout.strip().split('\n'):
            parts = line.split('\t')
            if len(parts) == 2:
                try:
                    per_pct[int(parts[0])] = float(parts[1])
                except ValueError:
                    pass
    else:
        print(f"    zep_block_value_per_pct query failed (table missing?); shipping empty curve")

    lines = [
        "-- Auto-generated by the block-data preprocessor (F-192). DO NOT EDIT MANUALLY.",
        "-- Source: worldserver.conf Block.* + acore_world.zep_block_value_per_pct.",
        "ZepBlockData = {",
        f"\tpercentMode = {percent_mode},",
        f"\tbaseDR = {scalars['BaseDR']:g},",
        f"\tcapDR = {scalars['CapDR']:g},",
        f"\tcritMult = {scalars['CritMult']:g},",
        "\tperPct = {",
    ]
    for lvl in sorted(per_pct):
        lines.append(f"\t\t[{lvl}] = {per_pct[lvl]:g},")
    lines += ["\t},", "}"]
    content = '\n'.join(lines) + '\n'

    # Overwrite the parsed-assets copy that the resource parser already placed, found by
    # name (case-insensitive) — the addon-dir casing varies by zpak (add-elvui keeps mixed
    # case), so hardcoding a path can write to a dead location that never gets packed.
    parsed_root = zpak_path / 'mpq' / 'parsed-assets'
    targets = [p for p in parsed_root.rglob('*') if p.is_file() and p.name.lower() == 'zepblockdata.lua']
    if not targets:
        fallback = parsed_root / 'INTERFACE' / 'ADDONS' / 'ElvUI_Enhanced' / 'ZepBlockData.lua'
        fallback.parent.mkdir(parents=True, exist_ok=True)
        targets = [fallback]
    for target in targets:
        target.write_text(content)
    print(f"    ZepBlockData.lua generated (percentMode={percent_mode}, {len(per_pct)} levels) -> {len(targets)} file(s)")
    return True


def _preprocess_journal_data(zpak: Dict[str, Any]) -> bool:
    """Write Interface/FrameXML/ZepJournalData.lua (ACF-248 Encounter Journal) from the live world + DBC DBs."""
    try:
        from lib import journal
        stats = journal.write(Path(zpak['path']))
        print(f"    ZepJournalData.lua: {stats['instances']} instances, {stats['encounters']} encounters, "
              f"{stats['items']} items")
        return True
    except Exception as e:
        print(f"    journal-data error: {e}")
        return False


def _preprocess_atlasloot(zpak: Dict[str, Any]) -> bool:
    """Run AtlasLoot generator against source-assets, then sync to parsed-assets."""
    zpak_path = Path(zpak['path'])
    source_addon_dir = zpak_path / 'mpq' / 'source-assets' / 'Interface' / 'AddOns'
    if not source_addon_dir.exists():
        print(f"    AddOns directory not found in source-assets")
        return False

    print(f"    Running AtlasLoot generator...")
    try:
        from lib.atlasloot.core import run
        success_count, fail_count = run(addon_base_dir=source_addon_dir)

        if success_count > 0:
            print(f"    AtlasLoot tables updated ({success_count} sections)")
            # Re-copy source-assets to parsed-assets so updated Lua files
            # end up in the MPQ (resource parser already ran, so this just
            # overwrites with the generator's updated versions)
            parsed_addon_dir = zpak_path / 'mpq' / 'parsed-assets' / 'INTERFACE' / 'ADDONS'
            if not parsed_addon_dir.exists():
                parsed_addon_dir = zpak_path / 'mpq' / 'parsed-assets' / 'Interface' / 'AddOns'
            if parsed_addon_dir.exists():
                shutil.rmtree(parsed_addon_dir)
            shutil.copytree(source_addon_dir, parsed_addon_dir)
            print(f"    Synced updated AddOns to parsed-assets")
            return True
        else:
            print(f"    AtlasLoot generator failed (0 sections succeeded)")
            return False
    except Exception as e:
        print(f"    AtlasLoot generator error: {e}")
        logger.error(f"AtlasLoot generator failed: {e}")
        return False


def _preprocess_tooltip_data(zpak: Dict[str, Any]) -> bool:
    """Write DBFilesClient/ZepSpellBonusData.dbc from acore_world spell_bonus_data (F-227).

    The x64 client folds spell power / attack power into its own tooltip values with these
    coefficients (the DBC EffectBonusMultiplier covers spells without a row). Written to both
    source- and parsed-assets on every --parse-build of the zpak's patch, so the shipped table
    follows the world DB. (The F-190 ZepTooltips addon this step used to generate was retired:
    the x64 client renders everything it did natively.)
    """
    zpak_path = Path(zpak['path'])
    try:
        from lib import tooltip_gen as tg

        spell_bonus, _base_mana = tg._load_world_scaling()
        n_bonus = 0
        for dbc_path in (zpak_path / 'mpq' / 'source-assets' / 'DBFilesClient' / 'ZepSpellBonusData.dbc',
                         zpak_path / 'mpq' / 'parsed-assets' / 'DBFILESCLIENT' / 'ZEPSPELLBONUSDATA.DBC'):
            n_bonus = tg.write_bonus_dbc(dbc_path, spell_bonus)
        print(f"    Wrote ZepSpellBonusData.dbc ({n_bonus} spell_bonus_data rows)")
        return True
    except Exception as e:
        print(f"    ZepSpellBonusData generator error: {e}")
        logger.error(f"ZepSpellBonusData generator failed: {e}")
        return False


# =============================================================================
# Patch Build (unified for all patches)
# =============================================================================

def _patch_q_files() -> set:
    """Archive paths (upper case, '/') PATCH-Q ships: zep-hd-curated curate_manifest.json, when that
    zpak is enabled. Empty otherwise."""
    cdir = Path(__file__).resolve().parents[2] / 'zpaks' / 'zep-hd-curated'
    try:
        man = load_manifest(cdir / 'zpak.json') or {}
        if not man.get('enabled', True):
            return set()
        return set(json.loads((cdir / 'curate_manifest.json').read_text())['files'])
    except (OSError, ValueError, KeyError):
        return set()


def _q_shadow_check(letter: str, buildable: List[Tuple[Dict[str, Any], Path]]) -> Optional[Dict[str, set]]:
    """ACI-490: files of a patch lettered after Q that would hide a DIFFERENT PATCH-Q file.

    The client reads the later letter, so PATCH-Z's stock copy of OGRE02SKINYELLOW512.BLP put the stock-layout
    skin on PATCH-Q's HD ogre mesh. Curate decides each such path (zep-hd-curated/zpak_yield.json lists the zpak
    copies PATCH-Q's file wins over, by sha1; our own art wins unless a model-viewer texture pick says
    otherwise, and then curate leaves the path out of PATCH-Q). Returns {zpak: {archive paths to leave out}},
    or None when an undecided shadow remains: the build stops and names it. ZEP_Q_SHADOW=warn packs anyway.
    """
    if letter <= 'Q':
        return {}
    cdir = Path(__file__).resolve().parents[2] / 'zpaks' / 'zep-hd-curated'
    try:
        man = load_manifest(cdir / 'zpak.json') or {}
        if not man.get('enabled', True):
            return {}
        q = json.loads((cdir / 'curate_manifest.json').read_text())['files']
    except (OSError, ValueError, KeyError):
        return {}
    try:
        yld = json.loads((cdir / 'zpak_yield.json').read_text())
    except (OSError, ValueError):
        yld = {}
    import hashlib
    skip: Dict[str, set] = {}
    shadows = []
    for zpak, parsed in buildable:
        mine = yld.get(zpak['name']) or {}
        for f in parsed.rglob('*'):
            if not f.is_file():
                continue
            rel = str(f.relative_to(parsed)).replace('\\', '/').upper()
            e = q.get(rel)
            if e is None:
                continue
            sha = hashlib.sha1(f.read_bytes()).hexdigest()
            if sha == e[1]:
                continue                                    # the same bytes PATCH-Q ships
            if mine.get(rel) == sha:
                skip.setdefault(zpak['name'], set()).add(str(f.relative_to(parsed)))
            else:
                shadows.append((zpak['name'], rel, e[0]))
    if skip:
        print(f"  PATCH-Q wins (zpak_yield.json): leaving out {sum(map(len, skip.values()))} file(s): "
              + ', '.join(f'{z} {len(v)}' for z, v in sorted(skip.items())))
    if shadows:
        print(f"\n  {len(shadows)} file(s) would hide a different PATCH-Q file (no curate decision):")
        for z, rel, src in shadows[:40]:
            print(f"    {rel}  ({z} over PATCH-Q's {src})")
        if len(shadows) > 40:
            print(f"    ... {len(shadows) - 40} more")
        print("  Decide each on its model-viewer texture card, then `zep model curate --apply` and "
              "`zep build patch-mpq -p Q --build` (it writes zep-hd-curated/zpak_yield.json).")
        if os.environ.get('ZEP_Q_SHADOW') != 'warn':
            print(f"  A build of PATCH-{letter} stops here. ZEP_Q_SHADOW=warn packs anyway.")
            return None
    return skip


def build_patch(letter: str, zpaks: List[Dict[str, Any]],
                nginx_path: Path, register: Dict[str, Any],
                parse: bool = False,
                parse_only: bool = False,
                dry_run: bool = False) -> bool:
    """Build a client patch MPQ from zpak parsed-assets.

    Unified build function for all patches. The preprocessing pipeline
    (resource parser + named preprocessors) populates parsed-assets;
    this function packs them into an MPQ.

    Args:
        letter: Patch letter (e.g. "Z", "O", "H").
        zpaks: List of zpak info dicts for this patch.
        nginx_path: Path to NGINX root directory.
        register: Patch register dict (modified in place).
        parse: Run preprocessors before packing.
        parse_only: Run preprocessors only, skip packing.
        dry_run: Preview only, don't build.

    Returns:
        True if build succeeded.
    """
    patch_name = f'PATCH-{letter}.MPQ'
    output_path = get_patch_output_path(nginx_path, patch_name, register)

    # Auto-enable preprocessing if any zpak has force_parse
    if not parse and not parse_only:
        for zpak in zpaks:
            if zpak.get('manifest', {}).get('build', {}).get('force_parse'):
                parse = True
                print(f"  [{zpak['name']}] force_parse enabled — "
                      f"running preprocessors automatically")
                break

    # Step 1: Run preprocessors
    if parse or parse_only:
        if not _run_preprocessors(zpaks, dry_run=dry_run):
            return False

    if parse_only:
        if not dry_run:
            print(f"Parse complete for PATCH-{letter}")
        return True

    # Step 1a (F-151): the playable skins as this build ships them. A build stops on the errors it ships itself
    # (a file of one of its zpaks; for PATCH-Z a CharSections row naming a missing file), not on another patch's.
    # ZEP_SKIN_CHECK=off skips it, =warn reports without stopping.
    mode = os.environ.get('ZEP_SKIN_CHECK', 'on')
    if not dry_run and letter in ('L', 'Q', 'Z') and mode != 'off':
        _print_step_header('SKIN-CHECK', 'F-151')
        from lib import skin_check
        # the baked-marking detector only warns and costs ~45 min uncached: builds skip it unless ZEP_BAKED_CHECK=on
        errors, text, png = skin_check.run(Path(__file__).resolve().parents[2], letter=letter,
                                           baked=os.environ.get('ZEP_BAKED_CHECK') == 'on')
        print(text)
        if png:
            print(f"flagged faces: {png}")
        if errors and mode != 'warn':
            print(f"PATCH-{letter} not built: {errors} skin errors (logs/skin_check/report.txt). "
                  f"Fix them, or ZEP_SKIN_CHECK=warn to ship anyway.")
            return False

    # Step 1b: the FileDataID table for the source-built client (F-223) is generated from what every
    # enabled zpak ships, so it is refreshed whenever the patch that carries it is packed.
    if not dry_run and any(z['name'] == 'zep-models' for z in zpaks):
        _print_step_header('FDID-TABLE', 'zep-models')
        rc = subprocess.call(['python3', '-m', 'cli.zep', 'wxl', 'fdid-table'], cwd=str(Path(__file__).resolve().parents[2]))
        if rc != 0:
            print("fdid-table failed")
            return False
        # I-471: the retail alpha-key model list, from the same shipped set
        _print_step_header('ALPHA-KEY-TABLE', 'zep-models')
        rc = subprocess.call(['python3', '-m', 'cli.zep', 'wxl', 'alpha-key-table'], cwd=str(Path(__file__).resolve().parents[2]))
        if rc != 0:
            print("alpha-key-table failed")
            return False

    # Step 2: Collect zpaks with parsed-assets
    buildable = []
    for zpak in zpaks:
        parsed = get_zpak_parsed_assets(zpak['path'])
        if parsed:
            buildable.append((zpak, parsed))
        else:
            source_dir = Path(zpak['path']) / 'mpq' / 'source-assets'
            if source_dir.exists() and not parse:
                print(f"{zpak['name']}: parsed-assets empty "
                      f"(use --parse to run preprocessors first)")
            else:
                print(f"{zpak['name']}: no parsed-assets found, skipping")

    # A zpak with build.split ships this letter as ~1 GB pieces under one bundle line (lib/patch_split.py)
    split_rules = next((z['manifest'].get('build', {}).get('split') for z, _ in buildable
                        if z['manifest'].get('build', {}).get('split')), None)
    if split_rules:
        from lib import patch_split
        from lib.patch_register import next_version, _calculate_checksum, _utc_timestamp
        _print_step_header('PACK (split)', f'PATCH-{letter}')
        display = next((z['manifest'].get('patch_display_name') for z, _ in buildable
                        if z['manifest'].get('patch_display_name')), None) or ', '.join(z['name'] for z, _ in buildable)
        desc = letter_description(letter, zpaks)
        ok = patch_split.build_split(letter, buildable, split_rules, nginx_path, register, _pack_mpq,
                                     _backup_existing_mpq, _calculate_checksum, _utc_timestamp, next_version,
                                     display, desc, dry_run=dry_run)
        if ok and not dry_run:
            bump_build_number(register)
        return ok

    _print_step_header('Q-SHADOW', f'PATCH-{letter}')
    skip = _q_shadow_check(letter, buildable)
    if skip is None and not dry_run:
        return False
    skip = skip or {}

    if dry_run:
        _print_step_header('PACK', patch_name)
        print(f"[DRY RUN] Would build {patch_name}")
        for zpak, parsed in buildable:
            priority = zpak['manifest'].get('priority', 100)
            file_count = sum(1 for _ in parsed.rglob('*') if _.is_file()
                            and _.name not in ('.gitkeep', '.gitignore'))
            print(f"  [{priority:3}] {zpak['name']}: {file_count} files")
        if not buildable:
            print(f"  No zpaks have packable assets")
        print(f"Output: {output_path}")
        return True

    if not buildable:
        print(f"{patch_name}: no zpaks have packable assets, skipping")
        return False

    start = time.time()

    # Backup existing MPQ before overwriting
    _backup_existing_mpq(output_path, nginx_path)

    # Step 3: Pack parsed-assets into MPQ
    zpak_names_list = [z['name'] for z, _ in buildable]
    _print_step_header('PACK', patch_name)

    if len(buildable) == 1 and not skip:
        zpak, parsed = buildable[0]
        priority = zpak['manifest'].get('priority', 100)
        print(f"Packing {zpak['name']} [{priority}] into {patch_name}...")
        if not _pack_mpq(parsed, output_path):
            return False
    else:
        # Merge all zpak parsed-assets into a single temp directory.
        # Copy lowest priority first so higher priority overwrites on conflict.
        # buildable is already sorted highest-priority-first, so reverse it.
        merged_dir = Path(tempfile.mkdtemp(prefix='zpak-merge-'))
        conflicts = []
        try:
            for zpak, parsed in reversed(buildable):
                priority = zpak['manifest'].get('priority', 100)
                print(f"Merging {zpak['name']} [{priority}]...")
                for src_file in parsed.rglob('*'):
                    if not src_file.is_file():
                        continue
                    if src_file.name in ('.gitkeep', '.gitignore'):
                        continue
                    rel = src_file.relative_to(parsed)
                    if str(rel) in skip.get(zpak['name'], ()):
                        continue                    # PATCH-Q's file wins (zpak_yield.json, ACI-490)
                    dest = merged_dir / rel
                    if dest.exists():
                        # Higher priority overwrites lower — record the conflict
                        conflicts.append((str(rel), zpak['name']))
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dest)

            if conflicts:
                print(f"\n  File conflicts ({len(conflicts)} overrides):")
                for filepath, winner in conflicts:
                    print(f"    {filepath} (kept from {winner})")
                print()

            print(f"Packing merged directory into {patch_name}...")
            if not _pack_mpq(merged_dir, output_path):
                return False
        finally:
            shutil.rmtree(merged_dir, ignore_errors=True)

    # Step 4: Update register
    # Resolve display name: check for patch_display_name in zpaks (highest priority first)
    display_name = None
    for zpak, _ in buildable:
        display_name = zpak['manifest'].get('patch_display_name')
        if display_name:
            break
    # Fallback: single zpak uses its name, multi-zpak joins names
    if not display_name:
        if len(buildable) == 1:
            display_name = buildable[0][0]['name']
        else:
            display_name = ', '.join(zpak_names_list)

    description = letter_description(letter, zpaks)

    bump_build_number(register)

    # Bump DBC version if any zpak has dbc-export preprocessor
    if any('dbc-export' in get_zpak_preprocessors(z) for z in zpaks):
        bump_dbc_version(register)

    update_patch_entry(register, patch_name, output_path,
                       zpak_name=display_name, description=description,
                       group=zpak_group(zpaks))

    elapsed = time.time() - start
    size_mb = output_path.stat().st_size / (1024 * 1024) if output_path.exists() else 0
    print(f"\n{patch_name}: {size_mb:.1f} MB ({elapsed:.1f}s)")

    return True


# =============================================================================
# Tool Wrappers
# =============================================================================






def _run_resource_parser(zpak: Dict[str, Any]) -> bool:
    """Run resource parser on a zpak's source-assets directory.

    Copies source-assets to parsed-assets and resolves missing
    dependencies (textures, skins, animations) from the Asset Library.

    Mode is determined by zpak manifest build.preprocessor_mode
    (default: model-scan). Full mode runs the ADT workflow.

    Args:
        zpak: Zpak info dict with 'name', 'path', 'manifest'.

    Returns:
        True if parsing succeeded.
    """
    from lib.resource_parser import ResourceParser
    from lib.env import asset_search_roots

    manifest = zpak.get('manifest', {})
    build_config = manifest.get('build', {})
    mode = build_config.get('preprocessor_mode', 'model-scan')

    zpak_path = Path(zpak['path'])
    source_dir = zpak_path / 'mpq' / 'source-assets'
    output_dir = zpak_path / 'mpq' / 'parsed-assets'

    rp = ResourceParser(mode=mode, assets_source=asset_search_roots())
    # A patch lettered after Q must not auto-extract a library copy of a file PATCH-Q ships:
    # it would hide PATCH-Q's (HD) file and stop the build at the Q-SHADOW gate (ACI-499:
    # Flower_Petal.blp, the particle texture of a retroported Cata staff).
    letter = str(manifest.get('client_patch', '')).upper().replace('PATCH-', '')
    if letter > 'Q':
        rp.client_present |= _patch_q_files()

    logger.info(f"Running resource parser for {zpak['name']} (mode={mode})")

    try:
        if mode == 'model-scan':
            rp.run_model_scan(source_dir, output_dir)
        else:
            source_path = build_config.get('source_path')
            if source_path:
                source_path = zpak_path / source_path
            else:
                source_path = source_dir
            rp.run(source_path, output_dir)
        return True
    except Exception as e:
        print(f"Resource parser failed: {e}")
        logger.error(f"Resource parser failed for {zpak['name']}: {e}")
        return False


def _get_dbc_tables() -> set:
    """Query the DBC database for existing table names.

    Reads connection info from DBCTool's config.json and uses
    the mysql CLI to run SHOW TABLES.

    Returns:
        Set of lowercase table names, or empty set on failure.
    """
    config_path = DBCTOOL_PATH.parent / 'config.json'
    if not config_path.exists():
        logger.warning(f"DBCTool config.json not found at {config_path}")
        return set()

    with open(config_path) as f:
        config = json.load(f)

    db = config.get('dbc', {})
    result = subprocess.run(
        [
            'mysql', '-h', db.get('host', '127.0.0.1'),
            '-P', str(db.get('port', '3306')),
            '-u', db.get('user', 'root'),
            f"-p{db.get('password', '')}",
            db.get('name', 'dbc'),
            '-N', '-e', 'SHOW TABLES',
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        logger.warning(f"Failed to query DBC tables: {result.stderr.strip()}")
        return set()

    return {line.strip().lower() for line in result.stdout.splitlines() if line.strip()}


def _run_dbc_export() -> bool:
    """Run DBCTool export to generate binary DBC files.

    Queries the DBC database for existing tables and temporarily hides
    meta files for tables that don't exist, so DBCTool only exports
    tables that were actually imported.

    Returns:
        True if export succeeded.
    """
    if not DBCTOOL_PATH.exists():
        print(f"    DBCTool not found at {DBCTOOL_PATH}")
        return False

    # Read DBCTool config to find meta directory
    config_path = DBCTOOL_PATH.parent / 'config.json'
    with open(config_path) as f:
        config = json.load(f)
    meta_dir = Path(config.get('paths', {}).get('meta', ''))
    if not meta_dir.exists():
        meta_dir = DBCTOOL_PATH.parent / 'meta'

    # Query which tables actually exist in the database
    existing_tables = _get_dbc_tables()
    if not existing_tables:
        logger.warning("Could not query DBC tables, running export without filtering")
    else:
        # Filter out internal tracking tables
        existing_tables.discard('dbc_checksum')

    # Temporarily hide meta files for tables that don't exist
    hidden = []
    if existing_tables:
        for meta_file in meta_dir.glob('*.meta.json'):
            try:
                with open(meta_file) as f:
                    meta = json.load(f)
                table_name = meta.get('tableName', '').lower()
                if table_name and table_name not in existing_tables:
                    hidden_path = meta_file.with_suffix('.meta.json.skip')
                    meta_file.rename(hidden_path)
                    hidden.append((hidden_path, meta_file))
            except (json.JSONDecodeError, OSError) as e:
                logger.warning(f"Could not read meta file {meta_file}: {e}")

        if hidden:
            logger.info(f"Hidden {len(hidden)} meta files for non-existent tables")

    try:
        cmd = [str(DBCTOOL_PATH), 'export']
        logger.info(f"Running DBCTool export: {' '.join(cmd)}")

        result = subprocess.run(
            cmd,
            cwd=DBCTOOL_PATH.parent,
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            print(f"    DBCTool export failed (code {result.returncode})")
            if result.stderr:
                for line in result.stderr.strip().split('\n')[:5]:
                    print(f"      {line}")
            logger.error(f"DBCTool export failed: {result.stderr}")
            return False

        return True
    finally:
        # Always restore hidden meta files
        for hidden_path, original_path in hidden:
            try:
                hidden_path.rename(original_path)
            except OSError as e:
                logger.error(f"Failed to restore meta file {original_path}: {e}")


def _run_charsections_reorder(dbc_path: Path) -> bool:
    """Reorder CharSections.dbc by race/gender grouping.

    Imports the existing dbc_reorder module from Scripts/Patch Builder/.

    Args:
        dbc_path: Path to CharSections.dbc file.

    Returns:
        True if reorder succeeded.
    """
    try:
        from lib.dbc_reorder import reorder_charsections
        return reorder_charsections(str(dbc_path), quiet=True)
    except ImportError as e:
        logger.error(f"Could not import dbc_reorder: {e}")
        print(f"    Could not import dbc_reorder from lib.dbc_reorder")
        return False
    except Exception as e:
        logger.error(f"CharSections reorder failed: {e}")
        return False


def _copy_dbc_to_server(export_dir: Path, server_dir: Path) -> int:
    """Copy exported DBC files to the server data directory.

    Args:
        export_dir: Source directory with .dbc files.
        server_dir: Destination server data/dbc/ directory.

    Returns:
        Number of files copied.
    """
    server_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for dbc_file in export_dir.glob('*.dbc'):
        shutil.copyfile(dbc_file, server_dir / dbc_file.name)
        count += 1
    logger.info(f"Copied {count} DBC files to {server_dir}")
    return count


def _pack_mpq(source_dir: Path, output_path: Path) -> bool:
    """Pack a directory into an MPQ archive using mpqcli.

    Packs to a temporary file first, then replaces the target
    (mpqcli won't overwrite existing files).

    Args:
        source_dir: Directory to pack (becomes MPQ root).
        output_path: Path for the output MPQ file.

    Returns:
        True if packing succeeded.
    """
    if not MPQCLI_PATH.exists():
        print(f"    mpqcli not found at {MPQCLI_PATH}")
        return False

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Pack to temp file (mpqcli refuses to overwrite)
    tmp_fd, tmp_path = tempfile.mkstemp(suffix='.MPQ', dir=output_path.parent)
    os.close(tmp_fd)
    os.unlink(tmp_path)  # Remove so mpqcli can create it fresh

    cmd = [
        str(MPQCLI_PATH), 'create',
        str(source_dir),
        '-o', tmp_path,
        '-v', '2',
    ]

    logger.info(f"Packing MPQ: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"    mpqcli create failed (code {result.returncode})")
        if result.stderr:
            for line in result.stderr.strip().split('\n')[:5]:
                print(f"      {line}")
        logger.error(f"mpqcli failed: {result.stderr}")
        # Clean up temp file
        if Path(tmp_path).exists():
            os.unlink(tmp_path)
        return False

    # Replace target with temp file
    shutil.move(tmp_path, output_path)
    return True


def _add_to_mpq(source_dir: Path, mpq_path: Path) -> Tuple[bool, List[str]]:
    """Add files from a directory to an existing MPQ archive.

    Walks the source directory and adds each file with its relative path.
    Files that already exist in the MPQ are skipped by mpqcli (higher-priority
    zpak was packed first and wins).

    Args:
        source_dir: Directory with files to add.
        mpq_path: Path to the existing MPQ file.

    Returns:
        Tuple of (success, skipped_files) where skipped_files is a list of
        internal paths that were skipped because they already existed.
    """
    if not MPQCLI_PATH.exists():
        print(f"    mpqcli not found at {MPQCLI_PATH}")
        return False, []

    skipped = []
    for file_path in source_dir.rglob('*'):
        if not file_path.is_file():
            continue
        if file_path.name in ('.gitkeep', '.gitignore'):
            continue

        # Internal MPQ path is relative to source_dir
        internal_path = file_path.relative_to(source_dir)
        # mpqcli -p takes the parent directory, not the full path
        internal_dir = str(internal_path.parent)

        cmd = [
            str(MPQCLI_PATH), 'add',
            str(file_path),
            str(mpq_path),
        ]
        if internal_dir != '.':
            cmd += ['-p', internal_dir]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            logger.error(f"mpqcli add failed for {internal_path}: {result.stderr}")
            return False, skipped

        if 'already exists' in result.stderr:
            skipped.append(str(internal_path))

    return True, skipped
