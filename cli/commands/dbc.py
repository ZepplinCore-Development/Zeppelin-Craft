"""
DBC database operations for Zeppelin-Craft CLI.

Commands for managing DBC (DataBase Client) files used by WoW 3.3.5a.
Integrates with the four-database architecture for safe, traceable editing.

Commands:
    zep dbc query "..."              Query DBC database
    zep dbc query -f file.sql        Query from file
    zep dbc modify <file.sql>           Apply zpak SQL file
    zep dbc clone <src> <dst> --task   Clone spell
    zep dbc status                   Check uncommitted changes
    zep dbc diff [--sql]             Show differences
    zep dbc sources [-v]             List zpak DBC sources
    zep dbc rebuild [--dry-run]      Rebuild from zpak sources
    zep dbc import-module            Import binary DBC
    zep dbc export                   Export to binary DBC
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple, Set

import click

# Add lib directory to path
CLI_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(CLI_DIR))

from lib.dbc_utils import (
    DBCConfig,
    DBCConnection,
    is_modification,
    detect_modified_tables,
    validate_task_id,
    compare_databases,
    get_table_diff,
    generate_diff_sql,
    generate_full_diff_sql,
    _format_pk_display,
    run_sql,
    append_to_zpak_dbc,
    get_tables,
    get_row_count,
    get_primary_key,
    # DBC tracking functions
    ensure_dbc_tracking_table,
    calculate_file_hash,
    get_stored_dbc_hash,
    get_all_stored_dbc_hashes,
    update_dbc_tracking,
    clear_dbc_tracking,
    parse_sql_affected_ids,
    parse_sql_modifications,
    compare_modifications,
    extract_table_from_filename,
    extract_tables_from_sql,
)
from lib.registry import Registry
from lib.manifest import load_manifest, is_feature_disabled, extract_feature_ids
from lib import task_ids
from lib.logging_config import get_logger, log_subprocess, log_sql, log_command

from lib.env import DBCTOOL_PATH

logger = get_logger('cli.dbc')


def regenerate_spell_editor_views():
    """Regenerate spell_editor updatable views after DBC table changes.

    Views alias snake_case columns to PascalCase for WoW Spell Editor compatibility.
    """
    from lib.spell_editor_views import BINDINGS_DIR, execute_views

    if not BINDINGS_DIR.exists():
        logger.debug("Original bindings not found, skipping spell_editor views")
        return

    click.echo("  Regenerating spell_editor views...", nl=False)
    try:
        success_count, errors = execute_views()
        if errors:
            click.echo(click.style(f" OK ({success_count} statements, {len(errors)} warnings)", fg='yellow'))
            for err in errors[:3]:
                logger.warning(f"  spell_editor view: {err}")
        else:
            click.echo(click.style(" OK", fg='green'))
    except Exception as e:
        click.echo(click.style(f" FAILED: {e}", fg='yellow'))


# Paths
CRAFT_ROOT = CLI_DIR.parent
ENV_PATH = CRAFT_ROOT / 'Scripts' / 'Patch Builder' / '.env'


def get_dbc_config(ctx) -> DBCConfig:
    """Get DBC configuration from context."""
    registry = ctx.obj.get('registry')
    if registry:
        return DBCConfig.from_registry(registry._data, ENV_PATH)
    return DBCConfig.from_env(ENV_PATH)


def _task_matches_file(task_id: str, filename: str) -> bool:
    """True if a DBC SQL filename belongs to a task.

    Matches an exact task tag ("[<task_id>]_...") and, when task_id is a base
    feature (no trailing letter), any of its lettered sub-features
    ("[<task_id><A-Z>]_..."), so --task ACF-164 rolls up to ACF-164C / F-164R / etc.
    A sub-feature task_id (e.g. ACF-164C) matches only its own files.
    Either spelling matches either spelling: --task F-164 finds [ACF-164C]_* and
    --task ACF-164 finds the legacy [F-164C]_* (lib/task_ids.py).
    """
    return task_ids.task_matches_file(task_id, filename)


def find_zpak_for_feature(craft_root: Path, feature_id: str, registry: Registry) -> Optional[Path]:
    """Find zpak path for a feature ID.

    Priority order:
    1. Zpak with matching feature_id in zpak.json manifest (authoritative)
    2. Registry cache (from previous lookups)
    3. Zpak with matching [ACF-XXX] / legacy [F-XXX] in DBC/SQL filenames (fallback)

    Args:
        craft_root: Path to Zeppelin-Craft
        feature_id: Feature ID (ACF-XXX, ACT-XXX or ACI-XXX; legacy F-XXX / I-XXX accepted)
        registry: Registry instance

    Returns:
        Path to zpak directory or None
    """
    bases = [craft_root / 'zpaks', craft_root / 'external']
    filename_match = None

    # Pass 1: scan all zpaks, prioritise manifest feature_id declaration
    for base in bases:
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

            # Manifest feature_id is authoritative — return immediately
            if task_ids.same(manifest.get('feature_id'), feature_id):
                registry.register_feature(feature_id, pkg_dir.name)
                registry.save()
                return pkg_dir

            # Track filename matches as fallback (first match wins)
            if filename_match is None:
                dbc_dir = pkg_dir / 'dbc'
                if dbc_dir.exists():
                    for f in dbc_dir.glob('*.sql'):
                        if task_ids.normalize(feature_id) in extract_feature_ids(f.name):
                            filename_match = pkg_dir
                            break

    # Pass 2: check registry cache (only if no manifest declared it)
    zpak_name = registry.get_zpak_for_feature(feature_id)
    if zpak_name:
        for base in bases:
            candidate = base / zpak_name
            if candidate.exists():
                return candidate

    # Pass 3: fall back to filename match
    if filename_match:
        registry.register_feature(feature_id, filename_match.name)
        registry.save()
        return filename_match

    return None


def git_commit_changes(craft_root: Path, files: List[Path], task_id: str,
                       description: str = None) -> bool:
    """Create a git commit with the specified files.

    Args:
        craft_root: Path to Zeppelin-Craft
        files: List of files to commit
        task_id: Task ID for commit message
        description: Optional description

    Returns:
        True if commit created
    """
    os.chdir(craft_root)

    # Check for changes
    result = subprocess.run(
        ['git', 'status', '--porcelain'] + [str(f) for f in files],
        capture_output=True, text=True
    )

    if not result.stdout.strip():
        return False

    # Stage files
    for f in files:
        subprocess.run(['git', 'add', str(f)], check=True)

    # Build commit message
    if description:
        commit_msg = f"WIP: {task_id} - {description}"
    else:
        commit_msg = f"WIP: {task_id} - DBC changes"

    commit_msg += "\n\n\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)\n\nCo-Authored-By: Claude <noreply@anthropic.com>"

    # Create commit
    result = subprocess.run(
        ['git', 'commit', '-m', commit_msg],
        capture_output=True, text=True
    )

    return result.returncode == 0


# =============================================================================
# Click Command Groups
# =============================================================================

@click.group()
@click.pass_context
def dbc(ctx):
    """DBC database commands.

    Subcommands organized by category:
      info  - Query and inspect DBC data
      edit  - Modify DBC database entries
      db    - Database-level operations
      bin   - Binary file import/export
    """
    pass


@dbc.group()
@click.pass_context
def info(ctx):
    """Query and inspect DBC data."""
    pass


@dbc.group()
@click.pass_context
def edit(ctx):
    """Modify DBC database entries."""
    pass


@dbc.group()
@click.pass_context
def db(ctx):
    """Database-level operations."""
    pass


@dbc.group('bin')
@click.pass_context
def dbc_bin(ctx):
    """Binary file import/export."""
    pass


# =============================================================================
# Query Command
# =============================================================================

@info.command('query')
@click.argument('sql', required=False)
@click.option('--file', '-f', 'sql_file', type=click.Path(exists=True),
              help='SQL file to execute')
@click.option('--database', '-d', 'database',
              type=click.Choice(['live', 'original', 'expected', 'scratch']),
              default='live', help='Target database (default: live)')
@click.pass_context
def dbc_query(ctx, sql: Optional[str], sql_file: Optional[str], database: str):
    """Query DBC database.

    Run read-only SQL queries against DBC databases.

    Examples:
        zep dbc query "SELECT ID, SpellName0 FROM spell LIMIT 5"
        zep dbc query -f query.sql
        zep dbc query "SELECT * FROM spell WHERE ID=25392" -d original
    """
    # Get SQL from argument, file, or stdin
    if sql_file:
        with open(sql_file) as f:
            sql = f.read()
    elif not sql:
        if not sys.stdin.isatty():
            sql = sys.stdin.read()
        else:
            raise click.ClickException("No SQL provided. Use: zep dbc query \"SELECT ...\" or -f file.sql")

    if not sql.strip():
        raise click.ClickException("Empty SQL provided")

    # Warn if modification detected
    if is_modification(sql):
        raise click.ClickException(
            "Modification detected (INSERT/UPDATE/DELETE).\n"
            "Write SQL to a zpak dbc/ file, then apply with:\n"
            "  zep dbc edit modify <file.sql>\n"
            "  zep dbc db apply --changed"
        )

    # Get config and run query
    config = get_dbc_config(ctx)

    # Map database choice to actual database name
    db_map = {
        'live': config.live,
        'original': config.original,
        'expected': config.expected,
        'scratch': config.scratch,
    }
    target_db = db_map[database]

    click.echo(f"Running query on {target_db}...")

    success, output = run_sql(sql, config, target_db)

    if not success:
        raise click.ClickException(f"Query failed: {output}")

    if output.strip():
        click.echo(output)
    else:
        click.echo("Query completed (no results)")


# =============================================================================
# Export Talents Command (F-185 Talent Tree Browser)
# =============================================================================

@info.command('export-talents')
@click.option('--output', '-o', 'output',
              default='talents.json', type=click.Path(),
              help='Output JSON file (default: talents.json)')
@click.option('--database', '-d', 'database',
              type=click.Choice(['live', 'original', 'expected', 'scratch']),
              default='live', help='Source database (default: live)')
@click.option('--pretty', is_flag=True, help='Pretty-print the JSON (indent=2)')
@click.option('--icons-dir', 'icons_dir', type=click.Path(), default=None,
              help='Also convert all referenced icons (BLP->PNG) into this dir')
@click.option('--overwrite-icons', is_flag=True,
              help='Re-convert icons even if a PNG already exists')
@click.pass_context
def dbc_export_talents(ctx, output: str, database: str, pretty: bool,
                       icons_dir: Optional[str], overwrite_icons: bool):
    """Export talent-tree data to JSON for the Talent Tree Browser.

    Pulls every player-class talent tree (talenttab), its talents (talent),
    and the per-rank spell text/icons into a single JSON document consumed
    by the static web talent calculator. With --icons-dir, also converts every
    referenced icon from BLP to PNG (custom zpak icons override stock).

    Examples:
        zep dbc export-talents -o web/talents.json --pretty
        zep dbc export-talents -o web/talents.json --icons-dir web/icons
        zep dbc export-talents -d scratch
    """
    from lib.talent_export import export_talents, export_icons

    config = get_dbc_config(ctx)
    out_path = Path(output)

    click.echo(f"Exporting talents from {getattr(config, database, config.live)}...")
    data = export_talents(config, out_path, database=database,
                          indent=2 if pretty else None)

    n_classes = len(data["classes"])
    n_trees = sum(len(c["trees"]) for c in data["classes"])
    n_talents = sum(len(t["talents"]) for c in data["classes"] for t in c["trees"])
    n_icons = len(data["icons"])
    tok = data.get("_tokens", {})

    click.echo(click.style(
        f"  OK  {n_classes} classes, {n_trees} trees, "
        f"{n_talents} talents, {n_icons} icons", fg='green'))
    with_tokens = tok.get("ranks_with_tokens", 0)
    unresolved = tok.get("ranks_unresolved", 0)
    if with_tokens:
        resolved = with_tokens - unresolved
        click.echo(f"  Tokens: resolved {resolved}/{with_tokens} ranks "
                   f"({unresolved} still have raw $tokens for follow-up)")
    click.echo(f"  Wrote {out_path}")

    if icons_dir:
        click.echo(f"\nConverting {n_icons} icons (BLP->PNG) into {icons_dir}...")
        result = export_icons(data["icons"], Path(icons_dir),
                              overwrite=overwrite_icons)
        click.echo(click.style(
            f"  OK  {len(result['converted'])} converted", fg='green'))
        if result["missing"]:
            click.echo(click.style(
                f"  Missing source BLP: {len(result['missing'])}", fg='yellow'))
            for name in result["missing"][:10]:
                click.echo(f"    - {name}")
        if result["failed"]:
            click.echo(click.style(
                f"  Failed to decode: {len(result['failed'])}", fg='yellow'))
            for name in result["failed"][:10]:
                click.echo(f"    - {name}")


# =============================================================================
# Modify Command
# =============================================================================

@edit.command('modify')
@click.argument('sql_file', type=click.Path(exists=True))
@click.option('--task', '-t', 'task_id',
              help='Task ID (ACF-XXX, ACT-XXX or ACI-XXX) — auto-detected from filename if not given')
@click.option('--no-cascade', is_flag=True,
              help='Skip the I-244 cascade (re-apply of later-sorting, previously-applied '
                   'zpak files) — later overrides on this file\'s rows may be reverted')
@click.pass_context
def dbc_modify(ctx, sql_file: str, task_id: Optional[str], no_cascade: bool):
    """Apply a DBC SQL file to live and expected databases.

    Takes a SQL file path (must already exist in a zpak dbc/ folder) and
    applies it to both the live and expected DBC databases.

    The task ID is auto-detected from the filename (e.g. [F-004]_spell.sql)
    but can be overridden with --task.

    Within a zpak, DBC files apply in sorted filename order and later files
    may override earlier ones' rows (e.g. [I-xxx] overrides on [AUTO,*]
    output). Applying one file alone would silently revert those overrides,
    so after the file applies, every previously-applied file in the same
    zpak that sorts after it re-applies too (the I-244 ordering cascade,
    same rule as 'db apply --changed'). Suppress with --no-cascade.

    Write your SQL changes to zpak files first, then apply with this command.
    For bulk application of new/modified files, use 'zep dbc db apply --changed'.

    Examples:
        zep dbc edit modify zpaks/zep-classes/dbc/[F-164]_spell.sql
        zep dbc edit modify path/to/file.sql --task F-004
    """
    sql_path = Path(sql_file).resolve()

    # Read SQL from file
    with open(sql_path) as f:
        sql = f.read()

    if not sql.strip():
        raise click.ClickException("SQL file is empty")

    if not is_modification(sql):
        raise click.ClickException(
            "No modification detected in SQL.\n"
            "Use 'zep dbc info query' for read-only queries."
        )

    # Auto-detect task ID from filename if not provided
    if not task_id:
        task_id = task_ids.filename_task(sql_path.name)
        if not task_id:
            raise click.ClickException(
                "Could not detect task ID from filename.\n"
                "Use --task/-t to specify, or name file like [F-XXX]_table.sql (bare tag in filenames)"
            )

    if not validate_task_id(task_id):
        raise click.ClickException(
            f"Invalid task ID: {task_id}\n"
            "Must be in format ACF-XXX, ACT-XXX or ACI-XXX (legacy F-XXX / I-XXX accepted)"
        )

    config = get_dbc_config(ctx)

    # Detect which tables are being modified
    tables = detect_modified_tables(sql)
    if not tables:
        raise click.ClickException("Could not detect target tables from SQL")

    click.echo(f"Task: {task_id}")
    click.echo(f"File: {sql_path.name}")
    click.echo(f"Tables: {', '.join(sorted(tables))}")

    # Execute on live database
    click.echo(f"\nApplying to {config.live}...")
    success, output = run_sql(sql, config, config.live, transactional=True)
    if not success:
        raise click.ClickException(f"Failed to apply to live database: {output}")
    click.echo(click.style("  OK", fg='green'))

    # Execute on expected database
    click.echo(f"Applying to {config.expected}...")
    success, output = run_sql(sql, config, config.expected, transactional=True)
    if not success:
        click.echo(click.style(f"  Warning: {output}", fg='yellow'))
    else:
        click.echo(click.style("  OK", fg='green'))

    _cascade_after_modify(config, sql_path, no_cascade)

    click.echo(click.style("\nModification complete", fg='green'))


def _cascade_after_modify(config, sql_path: Path, no_cascade: bool):
    """Re-apply later-sorting, previously-applied files from the same zpak.

    Ordering cascade (I-244), mirrored from 'db apply --changed': within a
    zpak, later-sorting files may override earlier ones' rows, so applying a
    file alone would silently revert those overrides. All later-sorting
    files re-apply, tracked or not — files applied via older versions of
    this command have no tracking row, and they are exactly the overrides
    most at risk.
    """
    import time

    if sql_path.parent.name != 'dbc':
        return
    manifest = load_manifest(sql_path.parent.parent / 'zpak.json')
    if not manifest:
        return
    zpak_name = manifest['name']

    ensure_dbc_tracking_table(config)
    update_dbc_tracking(config, sql_path.name, calculate_file_hash(sql_path), zpak_name)

    disabled = set(manifest.get('disabled_features', []))
    cascade_files = [
        f for f in sorted(sql_path.parent.glob('*.sql'))
        if f.name > sql_path.name and not is_feature_disabled(f.name, disabled)
    ]
    if not cascade_files:
        return

    if no_cascade:
        click.echo(click.style(
            f"\n--no-cascade: skipped re-applying {len(cascade_files)} later-sorting file(s) — "
            "overrides they carry on this file's rows may now be reverted", fg='yellow'))
        return

    click.echo(f"\nCascade (I-244): re-applying {len(cascade_files)} later-sorting file(s) "
               "so this file can't revert their overrides")
    errors = []
    for f in cascade_files:
        with open(f) as fh:
            cascade_sql = fh.read()
        if not cascade_sql.strip():
            continue

        start_time = time.time()
        live_ok, live_out = run_sql(cascade_sql, config, config.live, transactional=True)
        exp_ok, exp_out = run_sql(cascade_sql, config, config.expected, transactional=True)
        exec_ms = int((time.time() - start_time) * 1000)

        live_status = click.style("OK", fg='green') if live_ok else click.style("FAIL", fg='red')
        exp_status = click.style("OK", fg='green') if exp_ok else click.style("FAIL", fg='red')
        click.echo(f"  {f.name:<40} dbc: {live_status}  expected: {exp_status}  ({exec_ms}ms)")

        if live_ok:
            update_dbc_tracking(config, f.name, calculate_file_hash(f), zpak_name, exec_ms)
        else:
            errors.append((f.name, live_out))

    if errors:
        detail = '\n'.join(f"  {name}: {out[:100]}" for name, out in errors)
        raise click.ClickException(
            f"Cascade failed for {len(errors)} file(s) — their overrides may be reverted:\n{detail}"
        )


# =============================================================================
# Clone Command
# =============================================================================

@edit.command('light-port')
@click.argument('lights')
@click.option('--zpak', required=True, help='Zpak to write dbc/[TASK]_<table>.sql into')
@click.option('--task', 'task_id', required=True, help='Issue/feature ID (bare tag goes into the file names)')
@click.option('--from-map', type=int, required=True, help='Cata/retail map the lights are on (e.g. 654)')
@click.option('--to-map', type=int, required=True, help='Our map (e.g. 0)')
@click.option('--offset', default='0,0', help='World x,y added to each position (port offset), default 0,0')
@click.option('--ids', 'new_ids', default=None, help='Our IDs, same order (default: keep the retail IDs)')
@click.option('--fog-end-ref', type=int, default=None,
              help='Our (OA-imported) LightParams whose Cata Classic values the new params copy: sets the fog-end '
                   'scale and float bands 2/4/5. Required when a new LightParams must be ported.')
@click.option('--drop-fog-keys', default='', help='P:T[,P:T] - leave time key T out of params P\'s fog end/start bands '
              '(a degenerate key, e.g. 869:1440 = FogEnd 0 at noon)')
@click.option('--linear-fog', default='', help='Our map is below 530 (linear fog mode): convert the fog end/start of the '
              'ported params AND of these stock LightParams (comma list; UPDATEs) to the linear equivalent of Cata\'s '
              'exponential fog. "ported" = only the ported params.')
@click.option('--fog-far', type=float, default=1277.0, show_default=True,
              help='Reference far clip (yd) for --linear-fog (the exponential mode scales with it)')
@click.option('--fog-source', default='zpaks/patch-open-azeroth/dbc/[BASE,F-036]_lightfloatband.sql', show_default=True,
              help='SQL file holding the source float bands of --linear-fog / --fog-end-ref params (read instead of '
                   'the DBC database, so a re-run converts the source and not its own output)')
@click.option('--zone-light', type=int, default=None, help='Cata Classic ZoneLight ID: cover its polygon with Light '
              'spheres carrying the zone light\'s params (3.3.5 has no data-driven zone lights)')
@click.option('--zone-ids', default=None, help='First Light ID for the --zone-light spheres (consecutive)')
@click.option('--zone-height', type=float, default=300.0, show_default=True,
              help='--zone-light coverage height above the ground / sea (yd)')
@click.option('--town-light', default=None, help='ID:P:X,Y,Z,FULL,FADE - one Light sphere giving a whole town the look of '
              'our light P: weight 1 within FULL yd of X,Y (ground height Z), 0 at FADE yd')
@click.option('--repoint', default='', help='A,B:P - UPDATE our existing lights A,B to the params of our light P')
@click.option('--replace', is_flag=True, help='Re-run: IDs and params already written by this task\'s files are '
              'regenerated instead of refused')
@click.option('--dry-run', is_flag=True)
@click.pass_context
def dbc_light_port(ctx, lights, zpak, task_id, from_map, to_map, offset, new_ids, fog_end_ref, drop_fog_keys,
                   linear_fog, fog_far, fog_source, zone_light, zone_ids, zone_height, town_light, repoint, replace,
                   dry_run):
    """Port Cataclysm Light rows (+ LightParams/IntBand/FloatBand they need) into zpak DBC SQL (ACI-553).

    \b
    LIGHTS = retail Light IDs, e.g. 1966,2788-2793. Positions come from retail Light.csv (12.1.5.70688, the file
    gen_retail_light.py matches against); missing LightParams come from Cata Classic LightParams/LightData.
    Writes [TASK]_light.sql (+ _lightparams/_lightintband/_lightfloatband.sql when params are new), DELETE+INSERT
    SET. Apply with `zep dbc edit modify <file>`, then PATCH-Z (--parse-build) and gen_retail_light.py (HD fog L rows).

    \b
    Rules and traps (full conversion notes in cli/lib/light_port.py):
      - Refuses IDs that already exist in the DBC database (light, lightparams, band id ranges).
      - Cata Classic re-authored FogEnd (OA 4.3.4 / classic = 1.1-3.5 per params): give --fog-end-ref = our params
        with the same classic values; its OA/classic ratio scales the fog end. Int bands are 1:1.
      - A FogEnd of 0 (e.g. 869 at noon) is clamped to 10 by the client (DayNight::CalcColors): a solid fog wall.
        Drop such a key with --drop-fog-keys P:T (and add P: (T,) to gen_retail_light.py FOG_KEY_DROP for the HD fog).
      - Lights on our map change stock zones inside their falloff: check the area at each position first.

      - Map 0/1 draw LINEAR distance fog (DayNight::Update: fogMode 0 below map 530); Cata drew these lights with
        its EXPONENTIAL mode, where a short fog end is a haze (CalcFogRate), not a wall: Gilneas City 867 ends at
        61 yd. --linear-fog rewrites fog end/start to the linear fog with the same half-fog distance (at --fog-far).
      - --zone-light: Cata's ZoneLight (polygon, every height) is the zone's base light; without it the countryside
        edges and everything 100+ yd up fall back to map 0's global light 1. The spheres are centred high above the
        ground so they blend first, under the zone's own lights; the run prints a simulated blend check.
      - --town-light / --repoint: Cata's town lights are small spheres with the base light between them, which reads
        as fog switching off and on while you walk. One sphere under the town fills the gaps.

    \b
    Example (ACI-553, Cata Gilneas 654 coast lights onto map 0, Gilneas zone light, linear fog):
      zep dbc edit light-port 1966,2788-2793 --zpak zep-gilneas-start --task ACI-553 --from-map 654 --to-map 0 \\
          --fog-end-ref 832 --drop-fog-keys 869:1440 --linear-fog 832,860,861,867 --zone-light 157 \\
          --zone-ids 3000 --town-light 3018:2695:-1615,1490,20,340,460 --repoint 2696,2697:2695 --replace
    """
    from lib import light_port as lpt
    drops = {}
    for pair in filter(None, drop_fog_keys.split(',')):
        p_, t_ = pair.split(':')
        drops.setdefault(int(p_), set()).add(int(t_))
    config = get_dbc_config(ctx)
    craft_root = ctx.obj['craft_root']
    ids = lpt.parse_ids(lights)
    ours = lpt.parse_ids(new_ids) if new_ids else ids
    if len(ours) != len(ids):
        raise click.ClickException('--ids must list as many IDs as LIGHTS')
    dx, dy = (float(v) for v in offset.split(','))

    def q(sql):
        ok, out = run_sql(sql, config, config.live)
        if not ok:
            raise click.ClickException(out)
        return [ln.split('\t') for ln in out.splitlines()[1:] if ln.strip()]

    tag = task_ids.file_tag(task_id)
    out_dir = Path(craft_root) / 'zpaks' / zpak / 'dbc'
    owned = {'light': set(), 'lightparams': set()}       # --replace: what this task's files already define
    if replace:
        for table in owned:
            f = out_dir / ('[%s]_%s.sql' % (tag, table))
            if f.exists():
                owned[table] = {int(m) for m in re.findall(r'DELETE FROM `%s` WHERE `id` = (\d+);' % table, f.read_text())}
    src_path = Path(fog_source) if Path(fog_source).is_absolute() else Path(craft_root) / fog_source
    stock_linear = [int(p) for p in linear_fog.split(',') if p.strip().isdigit()]
    do_linear = bool(linear_fog.strip())

    zone_rows, zone_params, zone_new = [], None, []
    if zone_light is not None:
        if not zone_ids:
            raise click.ClickException('--zone-light needs --zone-ids (first Light ID)')
        from lib.terrain_reader import MapHeightReader, INVALID_HEIGHT
        rd = MapHeightReader(Path(craft_root).parent / 'data' / 'maps', cache_size=512)

        def surface(x, y):
            h = rd.get_height(to_map, x, y)
            return 0.0 if h == INVALID_HEIGHT else max(h, 0.0)

        zl, zlight, poly = lpt.zone_polygon(zone_light)
        zx, zy = float(zlight['GameCoords_0']) + dx, float(zlight['GameCoords_1']) + dy
        mine = q('SELECT id, params_clear, params_clear_underwater, params_storm, params_storm_underwater, '
                 'params_death, pos_x, pos_z FROM light WHERE map_id = %d' % to_map)
        host = [r for r in mine if abs(17066.666 - float(r[7]) / 36 - zx) < 2 and abs(17066.666 - float(r[6]) / 36 - zy) < 2]
        if not host:
            raise click.ClickException('ZoneLight %d: its Light %s (%.1f, %.1f) is not in our Light.dbc on map %d'
                                       % (zone_light, zlight['ID'], zx, zy, to_map))
        zone_params = [int(v) for v in host[0][1:6]]
        pl = q('SELECT id, pos_x, pos_y, pos_z, falloff_start, falloff_end FROM light WHERE map_id = %d '
               'AND pos_x <> 0 AND falloff_end > 108' % to_map)
        point, regional = [], []
        for r in pl:
            px, py = 17066.666 - float(r[3]) / 36, 17066.666 - float(r[1]) / 36
            lid = int(r[0])
            if lid in owned['light'] and lid not in ids:
                continue                                  # our own zone spheres from a previous run
            depth, fe = lpt.poly_depth(poly, px, py), float(r[5]) / 36
            if depth > -fe:
                # another zone's base light reaching in from outside (Silverpine 28, 1800+ yd): the zone light
                # takes over inside the polygon; everything else must keep blending over it
                (regional if depth < 0 and fe >= lpt.ZONE_REGIONAL else point).append(
                    (lid, px, py, float(r[2]) / 36, float(r[4]) / 36, fe))
        spheres, H, samples, left = lpt.zone_cover(poly, surface, point, height=zone_height)
        zone_new = list(range(int(zone_ids), int(zone_ids) + len(spheres)))
        click.echo('ZoneLight %d "%s": light %s = our %s, params %s; %d polygon points; %d zone lights of this map '
                   'in reach; %d spheres (ids %d-%d) centred %.0f yd up; %d/%d samples uncovered'
                   % (zone_light, zl['Name'], zlight['ID'], host[0][0], zone_params, len(poly), len(point), len(spheres),
                      zone_new[0], zone_new[-1], H, len(left), len(samples)))
        zlights = [(i, x, y, z, fs, fe) for i, (x, y, z, fs, fe) in zip(zone_new, spheres)]
        by_v, reduced, most = lpt.zone_check(samples, surface, point + regional, zlights)
        click.echo('  regional lights reaching in (zone light wins inside the polygon): %s'
                   % (', '.join('%d (fe %.0f)' % (r[0], r[5]) for r in regional) or 'none'))
        reg_ids = {r[0] for r in regional}
        reg_red = [r for r in reduced if r[0] in reg_ids]
        reduced = [r for r in reduced if r[0] not in reg_ids]
        if reg_red:
            click.echo('  check: regional light weight taken over at %d samples (max %.2f -> %.2f)'
                       % (len(reg_red), *max(((r[4], r[5]) for r in reg_red), key=lambda t: t[0] - t[1])))
        for v in sorted(by_v):
            n, l1, cnt = by_v[v]
            if n > 50:
                click.echo('  check %3d yd up: %4d samples, light 1 (map default) weight mean %.3f, > 1%% at %d'
                           % (v, n, l1 / n, cnt))
        click.echo('  check: %d samples where a zone sphere reduces a point light by > 2%%%s; at most %d lights in '
                   'range at one point (HD fog reads 32)'
                   % (len(reduced), ' (%s)' % sorted({r[0] for r in reduced}) if reduced else '', most))
        if most >= 32:
            raise click.ClickException('more than 31 lights in range at one point: the HD fog would drop some')
        zone_rows = lpt.zone_light_sql(spheres, zone_new, to_map, zone_params)

    def params_of(lid):
        r = q('SELECT params_clear, params_clear_underwater, params_storm, params_storm_underwater, params_death '
              'FROM light WHERE id = %d AND map_id = %d' % (lid, to_map))
        if not r:
            raise click.ClickException('light %d is not on our map %d' % (lid, to_map))
        return [int(v) for v in r[0]]

    town_rows, town_new = [], []
    if town_light:
        tid, like, geo = town_light.split(':')
        tx, ty, tz, full, fade = (float(v) for v in geo.split(','))
        town_new, tp = [int(tid)], params_of(int(like))
        sphere = lpt.dome(tx, ty, tz, full, fade)
        town_rows += lpt.zone_light_sql([sphere], town_new, to_map, tp)
        click.echo('town light %s: params %s, centre (%.0f, %.0f, %.0f), falloff %.0f-%.0f yd'
                   % (tid, tp, *sphere))
    if repoint:
        who, like = repoint.split(':')
        tp = params_of(int(like))
        cols = ('params_clear', 'params_clear_underwater', 'params_storm', 'params_storm_underwater', 'params_death')
        for lid in lpt.parse_ids(who):
            params_of(lid)
            town_rows.append('UPDATE `light` SET %s WHERE `id` = %d;'
                             % (', '.join('`%s` = %d' % c for c in zip(cols, tp)), lid))

    check_ids = [i for i in ours + zone_new + town_new if i not in owned['light']]
    taken = q('SELECT id FROM light WHERE id IN (%s)' % ','.join(map(str, check_ids))) if check_ids else []
    if taken:
        raise click.ClickException('Light IDs already in the DBC database: %s' % ', '.join(r[0] for r in taken))
    rows = lpt.retail_lights(ids, from_map)
    params = sorted({int(r['LightParamsID_%d' % i]) for r in rows for i in range(5)} - {0})
    have = {int(r[0]) for r in q('SELECT id FROM lightparams WHERE id IN (%s)' % ','.join(map(str, params)))}
    new_params = [p for p in params if p not in have or p in owned['lightparams']]
    files = {'light': ['-- [%s] Light rows ported from retail map %d -> our map %d (zep dbc edit light-port)'
                       % (task_id, from_map, to_map)] + lpt.light_sql(rows, ours, to_map, dx, dy)}
    if zone_rows:
        files['light'] += ['-- [%s] Cata ZoneLight %d as Light spheres (zep dbc edit light-port --zone-light)'
                           % (task_id, zone_light)] + zone_rows
    if town_rows:
        files['light'] += ['-- [%s] one even light over the whole town (zep dbc edit light-port --town-light / --repoint)'
                           % task_id] + town_rows
    for p in new_params:
        if fog_end_ref is None:
            raise click.ClickException('LightParams %d is not in the DBC database: give --fog-end-ref' % p)
        b0, f0 = (p - 1) * 18 + 1, (p - 1) * 6 + 1
        if p not in owned['lightparams'] and q('SELECT id FROM lightintband WHERE id BETWEEN %d AND %d UNION ALL '
                                               'SELECT id FROM lightfloatband WHERE id BETWEEN %d AND %d'
                                               % (b0, b0 + 17, f0, f0 + 5)):
            raise click.ClickException('band rows for LightParams %d already exist' % p)
        rb = (fog_end_ref - 1) * 6 + 1
        ref = {k - rb: v for k, v in lpt.float_band_rows(src_path, range(rb, rb + 6)).items()}
        cref = lpt.cata_light_data(fog_end_ref)
        ratio = ref[0][0][1] / float(cref[0]['FogEnd'])
        click.echo('LightParams %d: %s; fog end x %.4f (ref %d: ours %.1f / classic %s)%s'
                   % (p, 'regenerated' if p in owned['lightparams'] else 'new', ratio, fog_end_ref, ref[0][0][1],
                      cref[0]['FogEnd'], '; linear fog at far clip %.0f' % fog_far if do_linear else ''))
        for table, lines in lpt.params_sql(p, ref, ratio, drops.get(p, ()),
                                           fog_far if do_linear else None).items():
            files.setdefault(table, ['-- [%s] LightParams ported from Cata Classic (zep dbc edit light-port)'
                                     % task_id]).extend(lines)
    if stock_linear:
        sql, rep = lpt.fog_mode_updates(stock_linear, src_path, fog_far)
        click.echo('linear fog for stock LightParams %s (source %s, far clip %.0f):\n%s'
                   % (','.join(map(str, stock_linear)), src_path.name, fog_far, '\n'.join(rep)))
        files.setdefault('lightfloatband', ['-- [%s] LightParams ported from Cata Classic (zep dbc edit light-port)'
                                            % task_id])
        files['lightfloatband'] += ['-- [%s] linear-mode fog for stock LightParams %s (zep dbc edit light-port '
                                    '--linear-fog, far clip %.0f)' % (task_id, ','.join(map(str, stock_linear)),
                                                                     fog_far)] + sql
    for table, lines in files.items():
        path = out_dir / ('[%s]_%s.sql' % (tag, table))
        click.echo('%s %s (%d statements)' % ('would write' if dry_run else 'wrote', path,
                                             sum(1 for ln in lines if ln.endswith(';'))))
        if not dry_run:
            path.write_text('\n'.join(lines) + '\n')


@edit.command('clone')
@click.argument('source_id', type=int)
@click.argument('new_id', type=int)
@click.option('--task', '-t', 'task_id', required=True,
              help='Task ID (ACF-XXX, ACT-XXX or ACI-XXX)')
@click.option('--name', '-n', 'new_name',
              help='Custom name for cloned spell')
@click.pass_context
def dbc_clone(ctx, source_id: int, new_id: int, task_id: str, new_name: Optional[str]):
    """Clone a spell to a new ID.

    Creates a copy of an existing spell with a new ID, optionally with
    a new name. Tracks the change in the appropriate zpak.

    Examples:
        zep dbc clone 25392 900000 --task F-004
        zep dbc clone 25392 900000 --task F-004 --name "Custom Prayer"
    """
    # Validate task ID
    if not validate_task_id(task_id):
        raise click.ClickException(f"Invalid task ID: {task_id}")

    config = get_dbc_config(ctx)

    click.echo(f"Cloning spell {source_id} -> {new_id}")
    if new_name:
        click.echo(f"New name: {new_name}")

    # Check if source exists
    success, output = run_sql(
        f"SELECT ID, spell_name_enus FROM spell WHERE ID = {source_id}",
        config, config.live
    )
    if not success or not output.strip() or str(source_id) not in output:
        raise click.ClickException(f"Source spell {source_id} not found")

    # Check if target exists
    success, output = run_sql(
        f"SELECT ID FROM spell WHERE ID = {new_id}",
        config, config.live
    )
    if success and output.strip() and str(new_id) in output:
        raise click.ClickException(f"Target spell {new_id} already exists")

    # Get column names and types
    success, output = run_sql(
        "SELECT COLUMN_NAME, DATA_TYPE FROM information_schema.columns "
        "WHERE table_schema = DATABASE() AND table_name = 'spell' "
        "ORDER BY ORDINAL_POSITION",
        config, config.live
    )
    if not success:
        raise click.ClickException("Could not get spell table columns")

    col_info = []
    for line in output.strip().split('\n')[1:]:
        parts = line.strip().split('\t')
        if len(parts) >= 2:
            col_info.append((parts[0], parts[1].lower()))

    # Query all values from source spell
    success, output = run_sql(
        f"SELECT * FROM spell WHERE ID = {source_id}",
        config, config.live
    )
    if not success or not output.strip():
        raise click.ClickException(f"Could not read source spell {source_id}")

    lines = output.strip().split('\n')
    if len(lines) < 2:
        raise click.ClickException(f"Source spell {source_id} returned no data")

    values = lines[1].split('\t')
    if len(values) != len(col_info):
        raise click.ClickException(
            f"Column count mismatch: {len(col_info)} columns, {len(values)} values")

    # Build INSERT INTO spell SET with only non-default values
    string_types = {'varchar', 'text', 'longtext', 'mediumtext', 'char', 'tinytext'}
    set_clauses = []

    for (col_name, col_type), value in zip(col_info, values):
        is_string = col_type in string_types

        # Always include id with new value
        if col_name.lower() == 'id':
            set_clauses.append(f"    `id` = {new_id}")
            continue

        # Use custom name if provided
        if col_name == 'spell_name_enus' and new_name:
            escaped = new_name.replace("'", "''")
            set_clauses.append(f"    `spell_name_enus` = '{escaped}'")
            continue

        # Skip default values (0 for numeric, empty for strings)
        if is_string:
            if not value or value == 'NULL':
                continue
            escaped = value.replace("'", "''")
            set_clauses.append(f"    `{col_name}` = '{escaped}'")
        else:
            if not value or value == 'NULL':
                continue
            try:
                num = float(value)
            except ValueError:
                set_clauses.append(f"    `{col_name}` = {value}")
                continue
            if num == 0.0:
                continue
            # Clean up float precision: 1.0000000000000000 -> 1.0
            if '.' in value:
                cleaned = f"{num:g}"
                # Ensure floats keep at least one decimal
                if '.' not in cleaned and col_type in ('float', 'double', 'decimal'):
                    cleaned += '.0'
                set_clauses.append(f"    `{col_name}` = {cleaned}")
            else:
                set_clauses.append(f"    `{col_name}` = {value}")

    clone_sql = (
        f"DELETE FROM `spell` WHERE `id` = {new_id};\n\n"
        f"INSERT INTO `spell` SET\n"
        + ",\n".join(set_clauses) + ";"
    )

    craft_root = ctx.obj['craft_root']
    registry = ctx.obj['registry']
    config = get_dbc_config(ctx)

    # Find zpak for this task
    zpak_path = find_zpak_for_feature(craft_root, task_id, registry)
    if not zpak_path:
        raise click.ClickException(
            f"No zpak found for {task_id}.\n"
            f"Register the task to a zpak first."
        )

    # Save SQL to zpak dbc/ folder
    sql_file_path = append_to_zpak_dbc(zpak_path, 'spell', clone_sql, feature_id=task_id)
    click.echo(f"Saved: {sql_file_path.relative_to(craft_root)}")

    # Apply to live database
    click.echo(f"\nApplying to {config.live}...")
    success, output = run_sql(clone_sql, config, config.live)
    if not success:
        raise click.ClickException(f"Failed to apply to live database: {output}")
    click.echo(click.style("  OK", fg='green'))

    # Apply to expected database
    click.echo(f"Applying to {config.expected}...")
    success, output = run_sql(clone_sql, config, config.expected)
    if not success:
        click.echo(click.style(f"  Warning: {output}", fg='yellow'))
    else:
        click.echo(click.style("  OK", fg='green'))

    click.echo(click.style("\nClone complete", fg='green'))


# =============================================================================
# Status Command
# =============================================================================

@info.command('status')
@click.pass_context
def dbc_status(ctx):
    """Check for uncommitted DBC changes.

    Compares live database against expected_dbc to detect modifications
    that haven't been tracked in a zpak.

    Example:
        zep dbc status
    """
    config = get_dbc_config(ctx)

    click.echo(f"Comparing {config.live} vs {config.expected}...\n")

    try:
        with DBCConnection(config) as db_conn:
            result = compare_databases(db_conn, config.live, config.expected)
    except Exception as e:
        raise click.ClickException(f"Database connection failed: {e}")

    if result["identical"]:
        click.echo(click.style("No uncommitted changes", fg='green'))
        return

    click.echo(click.style("Uncommitted changes detected:", fg='yellow'))
    click.echo()

    if result["tables_only_in_db1"]:
        click.echo(f"  Tables only in {config.live}:")
        for t in result["tables_only_in_db1"]:
            click.echo(f"    + {t}")
        click.echo()

    if result["tables_only_in_db2"]:
        click.echo(f"  Tables only in {config.expected}:")
        for t in result["tables_only_in_db2"]:
            click.echo(f"    - {t}")
        click.echo()

    if result["tables_with_differences"]:
        click.echo("  Tables with row differences:")
        for table, count1, count2, cs1, cs2 in result["tables_with_differences"]:
            diff = count1 - count2
            sign = "+" if diff > 0 else ""
            click.echo(f"    {table}: {count1} rows (live) vs {count2} rows (expected) [{sign}{diff}]")
        click.echo()

    click.echo("Run 'zep dbc diff' for detailed changes")
    click.echo("Run 'zep dbc rebuild' to reset from sources")


# =============================================================================
# Diff Command
# =============================================================================

def _talent_ids_from_diff(diff) -> List[int]:
    """Pull the changed talent ids (pk) out of a get_table_diff result."""
    pk_cols = diff.get("primary_key") or ["id"]
    try:
        id_idx = pk_cols.index("id")
    except ValueError:
        id_idx = 0
    ids: List[int] = []
    for pk in diff.get("only_in_db1", []):
        ids.append(pk[id_idx])
    for pk in diff.get("only_in_db2", []):
        ids.append(pk[id_idx])
    for pk, _changes in diff.get("modified", []):
        ids.append(pk[id_idx])
    return ids


def _print_talent_audit(config, talent_ids: List[int]) -> None:
    """Print a points-per-row + total report card for every spec a talent diff
    touched, comparing it to the stock 3.3.5a average. Best-effort: any failure
    (e.g. original_dbc missing) is reported but never aborts the diff/extract."""
    if not talent_ids:
        return
    try:
        from lib.talent_audit import specs_for_talent_ids, audit_specs
        specs = specs_for_talent_ids(config, talent_ids)
        report = audit_specs(config, specs)
        if report:
            click.echo(f"\n{'=' * 60}")
            click.echo(report)
    except Exception as e:
        click.echo(click.style(f"  (talent audit skipped: {e})", fg='yellow'))


@db.command('diff')
@click.option('--sql', 'output_sql', is_flag=True,
              help='Output SQL statements')
@click.option('--table', '-t', 'table_name',
              help='Show diff for specific table only')
@click.option('--save', 'save_to_zpak', is_flag=True,
              help='Save diff SQL to a zpak and sync expected_dbc')
@click.option('--task', 'task_id',
              help='Task ID for --save (ACF-XXX, ACT-XXX or ACI-XXX)')
@click.option('--zpak', '-z', 'zpak_name',
              help='Target zpak for --save')
@click.pass_context
def dbc_diff(ctx, output_sql: bool, table_name: Optional[str],
             save_to_zpak: bool, task_id: Optional[str], zpak_name: Optional[str]):
    """Show detailed differences between live and expected DBC.

    Examples:
        zep dbc diff
        zep dbc diff --sql
        zep dbc diff --table spell
        zep dbc diff --save --task F-164 --zpak zep-legacy --table talent
    """
    config = get_dbc_config(ctx)

    # --save mode: write diff SQL to zpak and sync expected_dbc
    if save_to_zpak:
        if not task_id:
            task_id = click.prompt("Task ID (ACF-XXX, ACT-XXX or ACI-XXX)")
        if not validate_task_id(task_id):
            raise click.ClickException(f"Invalid task ID: {task_id}")

        craft_root = ctx.obj['craft_root']
        registry = ctx.obj['registry']

        # Find zpak
        zpak_path = None
        if zpak_name:
            for base in [craft_root / 'zpaks', craft_root / 'external']:
                candidate = base / zpak_name
                if candidate.exists() and (candidate / 'zpak.json').exists():
                    zpak_path = candidate
                    break
            if not zpak_path:
                raise click.ClickException(f"Zpak '{zpak_name}' not found")
        else:
            zpak_path = find_zpak_for_feature(craft_root, task_id, registry)
        if not zpak_path:
            # List available zpaks and prompt for selection
            zpak_dirs = []
            for base in [craft_root / 'zpaks', craft_root / 'external']:
                if base.exists():
                    for d in sorted(base.iterdir()):
                        if d.is_dir() and (d / 'zpak.json').exists():
                            zpak_dirs.append(d)
            if not zpak_dirs:
                raise click.ClickException("No zpaks found")
            click.echo(f"\nNo zpak mapped to {task_id}. Select a zpak:")
            for i, zd in enumerate(zpak_dirs, 1):
                click.echo(f"  {i}. {zd.name}")
            choice = click.prompt("Zpak number", type=click.IntRange(1, len(zpak_dirs)))
            zpak_path = zpak_dirs[choice - 1]

        try:
            with DBCConnection(config) as db_conn:
                result = compare_databases(db_conn, config.live, config.expected)

                if result["identical"]:
                    click.echo(click.style("No differences - nothing to save", fg='green'))
                    return

                # Collect tables with changes
                tables_with_changes = []
                talent_ids_changed = []
                for table, count1, count2, cs1, cs2 in result["tables_with_differences"]:
                    diff = get_table_diff(db_conn, table, config.live, config.expected)
                    adds = len(diff["only_in_db1"])
                    mods = len(diff["modified"])
                    dels = len(diff["only_in_db2"])
                    if adds > 0 or mods > 0 or dels > 0:
                        tables_with_changes.append((table, adds, mods, dels))
                    if table.lower() == 'talent':
                        talent_ids_changed = _talent_ids_from_diff(diff)

                # Filter to specific table if requested
                if table_name:
                    tables_with_changes = [(t, a, m, d) for t, a, m, d in tables_with_changes
                                           if t.lower() == table_name.lower()]
                    if not tables_with_changes:
                        click.echo(f"No changes in table '{table_name}'")
                        return

                click.echo(f"Saving diff to zpak: {zpak_path.name}")
                click.echo(f"Task: {task_id}")

                saved_files = []
                for table, adds, mods, dels in tables_with_changes:
                    sql = generate_diff_sql(db_conn, table, config.live, config.expected)
                    if not sql.strip():
                        continue

                    sql_file_path = append_to_zpak_dbc(zpak_path, table, sql,
                                                       feature_id=task_id)
                    saved_files.append(sql_file_path)
                    click.echo(f"  {sql_file_path.name}: +{adds} ~{mods} -{dels}")

                    # Apply to expected_dbc to sync
                    success, output = run_sql(sql, config, config.expected)
                    if not success:
                        click.echo(click.style(
                            f"  Warning: failed to sync expected_dbc for {table}: {output}",
                            fg='yellow'))

                # Register feature
                registry.register_feature(task_id, zpak_path.name)
                registry.save()

                click.echo(click.style(
                    f"\nSaved {len(saved_files)} file(s) and synced expected_dbc",
                    fg='green'))

                _print_talent_audit(config, talent_ids_changed)

        except Exception as e:
            raise click.ClickException(f"Save failed: {e}")
        return

    try:
        with DBCConnection(config) as db_conn:
            if output_sql:
                if table_name:
                    # Single table SQL
                    sql = generate_diff_sql(db_conn, table_name, config.live, config.expected)
                else:
                    # Full diff SQL
                    sql = generate_full_diff_sql(db_conn, config.live, config.expected)
                click.echo(sql)
                return

            # Human-readable diff
            click.echo(f"Detailed diff: {config.live} vs {config.expected}\n")

            result = compare_databases(db_conn, config.live, config.expected)

            if result["identical"]:
                click.echo(click.style("Databases are identical", fg='green'))
                return

            # Filter to specific table if requested
            tables_to_show = result["tables_with_differences"]
            if table_name:
                tables_to_show = [t for t in tables_to_show if t[0] == table_name]
                if not tables_to_show:
                    click.echo(f"Table '{table_name}' has no differences")
                    return

            talent_ids_changed = []
            for table, count1, count2, cs1, cs2 in tables_to_show:
                click.echo(click.style(f"Table: {table}", bold=True))
                click.echo(f"  Rows: {count1} (live) vs {count2} (expected)")

                try:
                    diff = get_table_diff(db_conn, table, config.live, config.expected)
                    pk_cols = diff["primary_key"]
                    if table.lower() == 'talent':
                        talent_ids_changed = _talent_ids_from_diff(diff)

                    if diff["only_in_db1"]:
                        click.echo(click.style(f"  Added in live ({len(diff['only_in_db1'])}):", fg='green'))
                        for pk_vals in diff["only_in_db1"][:5]:
                            click.echo(f"    + {_format_pk_display(pk_cols, pk_vals)}")
                        if len(diff["only_in_db1"]) > 5:
                            click.echo(f"    ... and {len(diff['only_in_db1']) - 5} more")

                    if diff["only_in_db2"]:
                        click.echo(click.style(f"  Removed from live ({len(diff['only_in_db2'])}):", fg='red'))
                        for pk_vals in diff["only_in_db2"][:5]:
                            click.echo(f"    - {_format_pk_display(pk_cols, pk_vals)}")
                        if len(diff["only_in_db2"]) > 5:
                            click.echo(f"    ... and {len(diff['only_in_db2']) - 5} more")

                    if diff["modified"]:
                        click.echo(click.style(f"  Modified ({len(diff['modified'])}):", fg='yellow'))
                        for pk_vals, changes in diff["modified"][:3]:
                            click.echo(f"    ~ {_format_pk_display(pk_cols, pk_vals)}:")
                            for col, old_val, new_val in changes[:3]:
                                old_str = str(old_val)[:50] + "..." if len(str(old_val)) > 50 else str(old_val)
                                new_str = str(new_val)[:50] + "..." if len(str(new_val)) > 50 else str(new_val)
                                click.echo(f"        {col}: {old_str} -> {new_str}")
                            if len(changes) > 3:
                                click.echo(f"        ... and {len(changes) - 3} more columns")
                        if len(diff["modified"]) > 3:
                            click.echo(f"    ... and {len(diff['modified']) - 3} more rows")

                except Exception as e:
                    click.echo(click.style(f"  Error getting row diff: {e}", fg='red'))

                click.echo()

            _print_talent_audit(config, talent_ids_changed)

    except Exception as e:
        raise click.ClickException(f"Database error: {e}")


# =============================================================================
# Rebuild Command
# =============================================================================

def collect_dbc_sources(craft_root: Path) -> List[Tuple[int, str, Path, List[Path]]]:
    """Collect all DBC sources from zpaks, sorted by priority.

    DBC files use flat structure with optional feature prefix:
        zpaks/mod-worgoblin/dbc/spell.sql           (module - no prefix)
        zpaks/my-zpak/dbc/F-004_spell.sql       (feature - with prefix)
        zpaks/my-zpak/dbc/F-004_skillline.sql

    Args:
        craft_root: Path to Zeppelin-Craft

    Returns:
        List of (priority, name, dbc_dir, sql_files) tuples, sorted by priority
    """
    sources = []

    for base in [craft_root / 'zpaks', craft_root / 'external']:
        if not base.exists():
            continue

        for pkg_dir in base.iterdir():
            if not pkg_dir.is_dir():
                continue

            manifest_path = pkg_dir / 'zpak.json'
            if not manifest_path.exists():
                continue

            manifest = load_manifest(manifest_path)
            if not manifest:
                continue

            # Check if zpak is enabled
            if not manifest.get('enabled', True):
                continue

            # Check for dbc content
            dbc_dir = pkg_dir / 'dbc'
            if not dbc_dir.exists():
                continue

            # Collect SQL files (flat structure)
            sql_files = list(dbc_dir.glob('*.sql'))
            if not sql_files:
                continue

            # Filter out files with disabled feature IDs
            disabled = set(manifest.get('disabled_features', []))
            sql_files = [f for f in sql_files if not is_feature_disabled(f.name, disabled)]
            if not sql_files:
                continue

            priority = manifest.get('priority', 100)
            sources.append((priority, manifest['name'], dbc_dir, sorted(sql_files)))

    # Sort by priority (lower first)
    sources.sort(key=lambda x: x[0])
    return sources


@db.command('rebuild')
@click.option('--dry-run', is_flag=True,
              help='Preview without applying')
@click.option('--force', '-f', is_flag=True,
              help='Skip confirmation prompt')
@click.option('--table', '-t', default=None,
              help='Rebuild only a specific table (e.g. charstartoutfit)')
@click.pass_context
def dbc_rebuild(ctx, dry_run: bool, force: bool, table: str):
    """Rebuild DBC database from zpak sources.

    Resets live and expected databases from original_dbc, then applies
    all enabled zpak DBC sources in priority order. Also resets the
    file tracking table so --changed starts fresh.

    Use --table to rebuild a single table without touching anything else.

    Examples:
        zep dbc rebuild --dry-run   # Preview what would be applied
        zep dbc rebuild             # Rebuild databases
        zep dbc rebuild --force     # Skip confirmation
        zep dbc rebuild -t charstartoutfit  # Rebuild one table only
    """
    import time

    craft_root = ctx.obj['craft_root']
    config = get_dbc_config(ctx)

    # Helper: check if a SQL file targets a specific table
    def sql_file_matches_table(sql_path: Path, target_table: str) -> bool:
        """Check if a zpak SQL file targets the given table.

        Parses the actual SQL content for DELETE/INSERT/UPDATE statements
        to determine which tables are modified, rather than relying solely
        on filename convention. This handles descriptive filenames like
        [F-157]_lure_spells.sql (which modifies the 'spell' table) and
        multi-table files.
        """
        from lib.dbc_utils import extract_tables_from_sql
        try:
            sql_content = sql_path.read_text()
            tables = extract_tables_from_sql(sql_content)
            return target_table.lower() in tables
        except Exception:
            # Fallback to filename if file can't be read
            stem = sql_path.stem
            return stem == target_table or stem.endswith(f'_{target_table}')

    mode_label = f"Table: {table}" if table else "Full"
    click.echo(click.style(f"DBC Rebuild ({mode_label}){' (DRY RUN)' if dry_run else ''}", bold=True))
    click.echo()

    # Safety check
    click.echo("Step 0: Safety check...")
    try:
        with DBCConnection(config) as db_conn:
            result = compare_databases(db_conn, config.live, config.expected)

            if not result["identical"]:
                click.echo(click.style("  Uncommitted changes detected:", fg='yellow'))
                for tbl, count1, count2, _, _ in result["tables_with_differences"]:
                    if table and tbl != table:
                        continue  # Only show relevant table in single-table mode
                    diff = count1 - count2
                    sign = "+" if diff > 0 else ""
                    click.echo(f"    {tbl}: {sign}{diff} rows")

                if not dry_run and not force:
                    if not click.confirm("\nThese changes will be LOST. Continue?"):
                        click.echo("Rebuild cancelled.")
                        return
            else:
                click.echo(click.style("  No uncommitted changes", fg='green'))

    except Exception as e:
        raise click.ClickException(f"Safety check failed: {e}")

    # Collect sources, filtering by table if specified
    sources = collect_dbc_sources(craft_root)

    if table:
        # Filter each source's sql_files to only those matching the table
        filtered = []
        for priority, name, dbc_path, sql_files in sources:
            matching = [f for f in sql_files if sql_file_matches_table(f, table)]
            if matching:
                filtered.append((priority, name, dbc_path, matching))
        sources = filtered

    if not sources:
        msg = f"No enabled DBC sources found" + (f" for table '{table}'" if table else "")
        click.echo(click.style(f"\n{msg}", fg='yellow'))
        return

    click.echo(f"\nStep 1: Sources to apply ({len(sources)}):")
    total_files = 0
    for priority, name, dbc_path, sql_files in sources:
        click.echo(f"  [{priority:3}] {name} ({len(sql_files)} files)")
        for sf in sql_files:
            click.echo(f"          {sf.name}")
        total_files += len(sql_files)

    if dry_run:
        click.echo(click.style("\nDRY RUN - no changes made", fg='yellow'))
        return

    # Reset from original
    if table:
        click.echo(f"\nStep 2: Resetting {table} in {config.live} from {config.original}...")
        try:
            with DBCConnection(config) as db_conn:
                live_conn = db_conn.get_connection(config.live)
                live_cursor = live_conn.cursor()
                live_cursor.execute(f"DELETE FROM `{table}`")
                live_cursor.execute(f"INSERT INTO `{table}` SELECT * FROM `{config.original}`.`{table}`")
                live_conn.commit()
                live_cursor.close()
                click.echo(click.style(f"  {table}: reset OK", fg='green'))
        except Exception as e:
            raise click.ClickException(f"Reset failed: {e}")
    else:
        click.echo(f"\nStep 2: Resetting {config.live} from {config.original}...")
        try:
            with DBCConnection(config) as db_conn:
                orig_conn = db_conn.get_connection(config.original)
                live_conn = db_conn.get_connection(config.live)

                tables = get_tables(orig_conn)

                live_cursor = live_conn.cursor()
                live_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

                for tbl in tables:
                    if tbl.startswith("dbc_") or tbl == "zep_dbc_updates":
                        continue
                    click.echo(f"  Copying {tbl}...", nl=False)
                    live_cursor.execute(f"DROP TABLE IF EXISTS `{tbl}`")
                    live_cursor.execute(f"CREATE TABLE `{tbl}` LIKE `{config.original}`.`{tbl}`")
                    live_cursor.execute(f"INSERT INTO `{tbl}` SELECT * FROM `{config.original}`.`{tbl}`")
                    click.echo(" OK")

                live_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                live_conn.commit()
                live_cursor.close()

        except Exception as e:
            raise click.ClickException(f"Reset failed: {e}")

        click.echo(click.style("  Reset complete", fg='green'))

        # Only reset tracking for full rebuilds
        click.echo("  Resetting file tracking...")
        ensure_dbc_tracking_table(config)
        clear_dbc_tracking(config)

    # Apply sources with tracking
    click.echo(f"\nStep 3: Applying sources...")
    errors = []
    applied_count = 0

    for priority, name, dbc_path, sql_files in sources:
        click.echo(f"  Applying {name}...")

        for sql_file in sql_files:
            try:
                with open(sql_file) as f:
                    sql = f.read()

                if sql.strip():
                    start_time = time.time()
                    success, output = run_sql(sql, config, config.live)
                    exec_ms = int((time.time() - start_time) * 1000)

                    rel_path = sql_file.relative_to(dbc_path)
                    if not success:
                        errors.append((name, str(rel_path), output))
                        click.echo(click.style(f"    {rel_path}: FAILED", fg='red'))
                    else:
                        click.echo(f"    {rel_path}: OK ({exec_ms}ms)")
                        applied_count += 1

                        file_hash = calculate_file_hash(sql_file)
                        update_dbc_tracking(config, sql_file.name, file_hash, name, exec_ms)

            except Exception as e:
                rel_path = sql_file.relative_to(dbc_path)
                errors.append((name, str(rel_path), str(e)))
                click.echo(click.style(f"    {rel_path}: ERROR - {e}", fg='red'))

    # Update expected
    click.echo(f"\nStep 4: Updating {config.expected}...")

    try:
        with DBCConnection(config) as db_conn:
            live_conn = db_conn.get_connection(config.live)
            expected_conn = db_conn.get_connection(config.expected)

            if table:
                # Single table sync
                expected_cursor = expected_conn.cursor()
                expected_cursor.execute(f"DELETE FROM `{table}`")
                expected_cursor.execute(f"INSERT INTO `{table}` SELECT * FROM `{config.live}`.`{table}`")
                expected_conn.commit()
                expected_cursor.close()
            else:
                # Full sync
                tables = get_tables(live_conn)
                expected_cursor = expected_conn.cursor()
                expected_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

                for tbl in tables:
                    if tbl.startswith("dbc_") or tbl == "zep_dbc_updates":
                        continue
                    expected_cursor.execute(f"DROP TABLE IF EXISTS `{tbl}`")
                    expected_cursor.execute(f"CREATE TABLE `{tbl}` LIKE `{config.live}`.`{tbl}`")
                    expected_cursor.execute(f"INSERT INTO `{tbl}` SELECT * FROM `{config.live}`.`{tbl}`")

                expected_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                expected_conn.commit()
                expected_cursor.close()

    except Exception as e:
        raise click.ClickException(f"Update expected failed: {e}")

    click.echo(click.style("  Expected state updated", fg='green'))

    # Step 5: Regenerate spell_editor views (skip for single-table rebuilds)
    if not table:
        click.echo(f"\nStep 5: Spell Editor compatibility...")
        regenerate_spell_editor_views()

    # Summary
    click.echo()
    if errors:
        click.echo(click.style(f"Rebuild completed with errors: {applied_count}/{total_files} applied", fg='yellow'))
        for name, file, err in errors[:5]:
            click.echo(f"  {name}/{file}: {err[:80]}")
        if len(errors) > 5:
            click.echo(f"  ... and {len(errors) - 5} more errors")
    else:
        click.echo(click.style(f"Rebuild complete! {applied_count} files applied and tracked", fg='green'))


# =============================================================================
# Wipe Command
# =============================================================================

@db.command('wipe')
@click.argument('table', required=False)
@click.option('--force', '-f', is_flag=True,
              help='Skip confirmation prompt')
@click.pass_context
def dbc_wipe(ctx, table: Optional[str], force: bool):
    """Reset live DBC database to original (stock) state.

    Copies data from original_dbc to live dbc database. Useful for testing
    or reverting changes without a full rebuild.

    If TABLE is specified, only that table is reset. Otherwise all tables
    are reset (excluding tracking tables).

    Examples:
        zep dbc wipe                # Reset all tables to stock
        zep dbc wipe spell          # Reset only spell table
        zep dbc wipe -f             # Skip confirmation
    """
    config = get_dbc_config(ctx)

    if table:
        click.echo(f"Resetting {config.live}.{table} from {config.original}...")
    else:
        click.echo(f"Resetting ALL tables in {config.live} from {config.original}...")

    if not force:
        msg = f"Reset {table if table else 'ALL tables'}? This will lose uncommitted changes."
        if not click.confirm(msg):
            click.echo("Cancelled.")
            return

    try:
        with DBCConnection(config) as db_conn:
            orig_conn = db_conn.get_connection(config.original)
            live_conn = db_conn.get_connection(config.live)

            if table:
                # Reset single table
                tables_to_reset = [table]
            else:
                # Reset all tables except tracking
                tables_to_reset = [t for t in get_tables(orig_conn)
                                   if not t.startswith('dbc_') and t != 'zep_dbc_updates']

            live_cursor = live_conn.cursor()
            live_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

            for tbl in tables_to_reset:
                click.echo(f"  {tbl}...", nl=False)
                try:
                    live_cursor.execute(f"DROP TABLE IF EXISTS `{tbl}`")
                    live_cursor.execute(f"CREATE TABLE `{tbl}` LIKE `{config.original}`.`{tbl}`")
                    live_cursor.execute(f"INSERT INTO `{tbl}` SELECT * FROM `{config.original}`.`{tbl}`")
                    click.echo(" OK")
                except Exception as e:
                    click.echo(click.style(f" FAILED: {e}", fg='red'))

            live_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            live_conn.commit()
            live_cursor.close()

        click.echo(click.style(f"\nWipe complete! {len(tables_to_reset)} table(s) reset to stock", fg='green'))

        # Regenerate spell_editor views after full wipe
        if not table:
            regenerate_spell_editor_views()

    except Exception as e:
        raise click.ClickException(f"Wipe failed: {e}")


# =============================================================================
# Clean Command
# =============================================================================

@db.command('clean')
@click.option('--name', '-n',
              help='Zpak name (interactive selection if omitted)')
@click.option('--dry-run', is_flag=True,
              help='Preview without modifying files')
@click.pass_context
def dbc_clean(ctx, name: Optional[str], dry_run: bool):
    """Remove redundant DBC rows from a zpak.

    Scans all zpaks for conflicts, then removes rows from the target zpak
    that are exact duplicates of rows in other zpaks.

    Examples:
        zep dbc db clean --name zep-legacy --dry-run   # Preview cleanup
        zep dbc db clean --name zep-legacy              # Remove duplicates
    """
    from lib.dbc_utils import (
        detect_dbc_conflicts,
        remove_ids_from_dbc_file,
    )

    craft_root = ctx.obj['craft_root']

    # Interactive zpak selection if not specified
    if not name:
        try:
            from simple_term_menu import TerminalMenu
        except ImportError:
            raise click.ClickException(
                "Specify --name <zpak> or install simple-term-menu for interactive selection"
            )

        candidates = []
        for base in [craft_root / 'zpaks', craft_root / 'external']:
            if not base.exists():
                continue
            for pkg_dir in sorted(base.iterdir()):
                if not pkg_dir.is_dir():
                    continue
                if not (pkg_dir / 'dbc').exists():
                    continue
                manifest = load_manifest(pkg_dir / 'zpak.json')
                if manifest:
                    candidates.append((manifest.get('name', pkg_dir.name), pkg_dir))

        if not candidates:
            raise click.ClickException("No zpaks with DBC files found")

        options = [c[0] for c in candidates] + ["[Cancel]"]
        menu = TerminalMenu(options, title="\n  Select zpak to clean:\n")
        result = menu.show()
        if result is None or options[result] == "[Cancel]":
            return
        name = candidates[result][0]

    # Find target zpak
    zpak_path = None
    for base in [craft_root / 'zpaks', craft_root / 'external']:
        candidate = base / name
        if candidate.exists():
            zpak_path = candidate
            break

    if not zpak_path:
        raise click.ClickException(f"Zpak not found: {name}")

    dbc_dir = zpak_path / 'dbc'
    if not dbc_dir.exists():
        raise click.ClickException(f"No dbc directory in zpak: {name}")

    if dry_run:
        click.echo(click.style("=== DRY RUN MODE ===\n", fg='yellow'))

    # Run conflict detection
    sources = collect_dbc_sources(craft_root)
    if not sources:
        click.echo("No DBC sources found in zpaks")
        return

    click.echo(f"Scanning {len(sources)} zpak(s) for redundant rows...")
    _, all_redundants = detect_dbc_conflicts(sources)

    # Group redundant row keys by (table, filename) — the detector already
    # knows exactly which file in the target zpak carries each redundant row,
    # so target that file directly instead of globbing and guessing.
    # Convert string row_keys ("123" or "1|2|3") to int tuples for remove_ids_from_dbc_file
    files_to_clean: Dict[Tuple[str, str], set] = {}
    for table_name, row_key, mods_with_values in all_redundants:
        for zpak_name, _priority, filename, _parsed in mods_with_values:
            if zpak_name == name:
                key_tuple = tuple(int(v) for v in row_key.split("|"))
                files_to_clean.setdefault((table_name, filename), set()).add(key_tuple)

    total_redundant = sum(len(ids) for ids in files_to_clean.values())
    affected_tables = {t for t, _ in files_to_clean.keys()}
    click.echo(f"Found {total_redundant} redundant rows across {len(files_to_clean)} file(s) in {len(affected_tables)} table(s) for {name}\n")

    if not files_to_clean:
        click.echo(click.style("No redundant rows to clean.", fg='green'))
        return

    total_removed = 0
    files_modified = 0

    for (table_name, filename) in sorted(files_to_clean.keys()):
        ids = files_to_clean[(table_name, filename)]
        file_path = dbc_dir / filename

        if not file_path.exists():
            click.echo(f"  {table_name} [{filename}]: File missing, skipping")
            continue

        lines_before, lines_after, removed, content_empty = remove_ids_from_dbc_file(
            file_path, ids, dry_run
        )

        if removed > 0:
            files_modified += 1
            total_removed += removed
            if content_empty:
                action = "Would delete" if dry_run else "Deleted"
                click.echo(f"  {table_name} [{filename}]: {action} (all {removed} rows redundant)")
            else:
                action = "Would remove" if dry_run else "Removed"
                click.echo(f"  {table_name} [{filename}]: {action} {removed} rows ({lines_before} -> {lines_after} lines)")
        else:
            click.echo(f"  {table_name} [{filename}]: No matching rows found")

    click.echo("")
    action = "Would modify" if dry_run else "Modified"
    click.echo(f"{action} {files_modified} files")
    action = "Would remove" if dry_run else "Removed"
    click.echo(f"{action} {total_removed} redundant rows total")

    if dry_run:
        click.echo(click.style("\nRun without --dry-run to apply changes.", fg='cyan'))
    elif total_removed > 0:
        click.echo(click.style(f"\nCleanup complete!", fg='green'))

dbc_clean.zpak_filter = 'has_dbc'


# =============================================================================
# Strip Base Command
# =============================================================================

@db.command('strip-base')
@click.option('--zpak', '-z', 'zpak_name',
              help='Zpak name (interactive selection if omitted)')
@click.option('--table', '-t', 'table_name',
              help='Only strip conflicts in specific table')
@click.option('--dry-run', '-n', is_flag=True,
              help='Preview without modifying files')
@click.option('--output', '-o', 'output_file', type=click.Path(),
              help='Write detailed log to file')
@click.pass_context
def dbc_strip_base(ctx, zpak_name: Optional[str], table_name: Optional[str],
                   dry_run: bool, output_file: Optional[str]):
    """Strip conflicting rows from [BASE,*] files overridden by [F-*] files.

    Scans a zpak for [BASE,*] DBC SQL files whose rows are also modified by
    feature-specific [F-*] files in the same zpak.  Since [F-*] files sort
    after [BASE,*] alphabetically, the feature file always wins at rebuild
    time — but the BASE entry becomes a landmine that can clobber the feature
    override when applied alone via --changed.

    For each conflicting ID the command removes every DELETE, INSERT, and
    UPDATE referencing that ID from the BASE file.  The feature file is left
    untouched.

    Examples:
        zep dbc db strip-base                                # Interactive
        zep dbc db strip-base -z zep-legacy -n          # Dry-run preview
        zep dbc db strip-base -z zep-legacy -t spell    # Only spell table
        zep dbc db strip-base -z zep-legacy -o log.txt  # Save log
    """
    from lib.dbc_utils import (
        extract_table_from_filename,
        parse_sql_modifications,
        remove_ids_from_dbc_file,
    )

    craft_root = ctx.obj['craft_root']

    # ── Zpak selection ──────────────────────────────────────────────────
    if not zpak_name:
        try:
            from simple_term_menu import TerminalMenu
        except ImportError:
            raise click.ClickException(
                "Specify --zpak <name> or install simple-term-menu for "
                "interactive selection"
            )

        candidates = []
        for base in [craft_root / 'zpaks', craft_root / 'external']:
            if not base.exists():
                continue
            for pkg_dir in sorted(base.iterdir()):
                if not pkg_dir.is_dir():
                    continue
                if not (pkg_dir / 'dbc').exists():
                    continue
                manifest = load_manifest(pkg_dir / 'zpak.json')
                if manifest:
                    candidates.append(
                        (manifest.get('name', pkg_dir.name), pkg_dir))

        if not candidates:
            raise click.ClickException("No zpaks with DBC files found")

        options = [c[0] for c in candidates] + ["[Cancel]"]
        menu = TerminalMenu(options,
                            title="\n  Select zpak to strip BASE conflicts:\n")
        result = menu.show()
        if result is None or options[result] == "[Cancel]":
            return
        zpak_name = candidates[result][0]

    # ── Locate zpak ─────────────────────────────────────────────────────
    zpak_path = None
    for base in [craft_root / 'zpaks', craft_root / 'external']:
        candidate = base / zpak_name
        if candidate.exists():
            zpak_path = candidate
            break

    if not zpak_path:
        raise click.ClickException(f"Zpak not found: {zpak_name}")

    dbc_dir = zpak_path / 'dbc'
    if not dbc_dir.exists():
        raise click.ClickException(f"No dbc directory in zpak: {zpak_name}")

    # ── Set up logging ──────────────────────────────────────────────────
    log_dir = craft_root / 'cli' / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = (Path(output_file) if output_file
                else log_dir / 'dbc_strip_base.log')

    log_lines: List[str] = []

    def log(msg: str = '', console: bool = True):
        if console:
            click.echo(msg)
        clean = re.sub(r'\x1b\[[0-9;]*m', '', msg)
        log_lines.append(clean)

    import datetime
    log(f"Base Conflict Strip — {zpak_name}")
    log(f"Generated: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}", False)
    log(f"{'=' * 72}", False)
    log()

    if dry_run:
        log(click.style("=== DRY RUN MODE ===\n", fg='yellow'))

    # ── Classify files as BASE vs FEATURE ───────────────────────────────
    base_files: Dict[str, Path] = {}   # table -> Path
    feat_files: Dict[str, List[Path]] = {}  # table -> [Path, ...]

    for sql_file in sorted(dbc_dir.glob('*.sql')):
        tbl = extract_table_from_filename(sql_file.name)
        if not tbl:
            continue
        if table_name and tbl != table_name.lower():
            continue

        fname = sql_file.name
        if fname.startswith('[BASE,') or fname.startswith('[AUTO,'):
            base_files[tbl] = sql_file
        elif re.match(r'^\[(?:(?:AC)?[FI]|ACT)-', fname):
            feat_files.setdefault(tbl, []).append(sql_file)

    # ── Find overlapping tables ─────────────────────────────────────────
    tables_with_both = sorted(set(base_files) & set(feat_files))
    if not tables_with_both:
        log("No tables have both [BASE,*] and [ACF-*]/[F-*] files — nothing to strip.")
        _write_log(log_path, log_lines)
        return

    log(f"Scanning {len(tables_with_both)} table(s) with BASE + feature "
        f"files...\n")

    # ── For each table, find conflicting IDs ────────────────────────────
    total_stripped = 0
    files_modified = 0

    for tbl in tables_with_both:
        base_path = base_files[tbl]
        feat_paths = feat_files[tbl]

        # Parse IDs from feature files
        feat_ids: Dict[str, Set[str]] = {}  # row_key -> set of filenames
        for fp in feat_paths:
            try:
                content = fp.read_text()
                mods = parse_sql_modifications(content, tbl)
                for row_key in mods:
                    feat_ids.setdefault(row_key, set()).add(fp.name)
            except Exception:
                continue

        if not feat_ids:
            continue

        # Parse IDs from BASE file
        try:
            base_content = base_path.read_text()
            base_mods = parse_sql_modifications(base_content, tbl)
        except Exception:
            continue

        # Find overlap
        overlap = set(base_mods) & set(feat_ids)
        if not overlap:
            continue

        # Convert row_keys to tuples for remove_ids_from_dbc_file
        ids_to_strip = set()
        for rk in overlap:
            key_tuple = tuple(int(v) for v in rk.split("|"))
            ids_to_strip.add(key_tuple)

        # Group by feature file for logging
        by_feat: Dict[str, list] = {}
        for rk in sorted(overlap, key=lambda k: [int(v) for v in k.split("|")]):
            for fname in sorted(feat_ids[rk]):
                by_feat.setdefault(fname, []).append(rk)

        log(click.style(f"TABLE: {tbl}", bold=True))
        log(f"  BASE file: {base_path.name}")
        for fname, keys in sorted(by_feat.items()):
            # Summarise IDs — show first 5 and last 2 if many
            id_strs = keys
            if len(id_strs) <= 8:
                display = ', '.join(id_strs)
            else:
                display = (', '.join(id_strs[:5]) +
                           f' ... ({len(id_strs)} total) ... ' +
                           ', '.join(id_strs[-2:]))
            log(f"  Conflicts with {fname}: {display}")

        # Perform strip
        lines_before, lines_after, removed, empty = remove_ids_from_dbc_file(
            base_path, ids_to_strip, dry_run
        )

        if removed > 0:
            files_modified += 1
            total_stripped += removed

            if empty:
                action = "Would delete" if dry_run else "Deleted"
                log(f"  {action} {base_path.name} (all rows stripped)")
            else:
                action = "Would strip" if dry_run else "Stripped"
                log(f"  {action} {removed} rows "
                    f"({lines_before} → {lines_after} lines)")

            # Update header counts
            if not dry_run and not empty:
                _update_base_header(base_path, tbl)
        else:
            log(f"  No matching rows found in file (already clean?)")
        log()

    # ── Summary ─────────────────────────────────────────────────────────
    log(f"{'=' * 72}", False)
    action_word = "Would modify" if dry_run else "Modified"
    log(f"SUMMARY: {action_word} {files_modified} file(s), "
        f"{'would strip' if dry_run else 'stripped'} {total_stripped} row(s)")

    if dry_run and total_stripped > 0:
        log(click.style(
            "\nRun without --dry-run / -n to apply changes.", fg='cyan'))
    elif total_stripped > 0:
        log(click.style("\nStrip complete!", fg='green'))
    else:
        log(click.style("Already clean — no BASE conflicts found.", fg='green'))

    _write_log(log_path, log_lines)
    if total_stripped > 0:
        click.echo(f"\nLog: {log_path}")


def _write_log(log_path: Path, lines: List[str]):
    """Write log lines to file, stripping ANSI codes."""
    clean_lines = [re.sub(r'\x1b\[[0-9;]*m', '', l) for l in lines]
    with open(log_path, 'w') as f:
        f.write('\n'.join(clean_lines) + '\n')


def _update_base_header(file_path: Path, table_name: str):
    """Re-count statements in a BASE file and update its header comment."""
    content = file_path.read_text()
    lines = content.splitlines()

    inserts = sum(1 for l in lines
                  if re.match(r'^INSERT\b', l, re.IGNORECASE))
    updates = sum(1 for l in lines
                  if re.match(r'^UPDATE\b', l, re.IGNORECASE))
    deletes = sum(1 for l in lines
                  if re.match(r'^DELETE\b', l, re.IGNORECASE))

    new_header = f"-- {table_name}: {inserts} inserts, {updates} updates, {deletes} deletes"

    # Find and replace existing header line
    header_pat = re.compile(
        r'^-- ' + re.escape(table_name) + r': \d+ inserts?, \d+ updates?, \d+ deletes?$',
        re.IGNORECASE
    )

    replaced = False
    for i, line in enumerate(lines):
        if header_pat.match(line):
            lines[i] = new_header
            replaced = True
            break

    if replaced:
        file_path.write_text('\n'.join(lines) + '\n')


dbc_strip_base.zpak_filter = 'has_dbc'


# =============================================================================
# Sources Command
# =============================================================================

@info.command('sources')
@click.option('--verbose', '-v', is_flag=True,
              help='Show individual SQL files')
@click.option('--changed', '-c', is_flag=True,
              help='Show only new/modified files (hash-based)')
@click.pass_context
def dbc_sources(ctx, verbose: bool, changed: bool):
    """List all zpak DBC sources that would be applied during rebuild.

    Shows all enabled zpaks with DBC content, sorted by priority order.
    This is exactly what 'zep dbc rebuild' will execute.

    With --changed, shows only files that have been modified since last apply.

    Examples:
        zep dbc sources          # Summary view
        zep dbc sources -v       # Show all SQL files
        zep dbc sources -c       # Show only changed files
    """
    craft_root = ctx.obj['craft_root']
    config = get_dbc_config(ctx)

    sources = collect_dbc_sources(craft_root)

    if not sources:
        click.echo(click.style("No enabled DBC sources found", fg='yellow'))
        return

    # Get stored hashes if checking for changes
    stored_hashes = {}
    if changed:
        ensure_dbc_tracking_table(config)
        stored_hashes = get_all_stored_dbc_hashes(config)

    total_files = 0
    changed_files = 0
    new_files = 0

    if changed:
        click.echo(click.style("DBC Changed Files:", bold=True))
    else:
        click.echo(click.style("DBC Sources (rebuild order):", bold=True))
    click.echo()

    for priority, name, dbc_path, sql_files in sources:
        file_count = len(sql_files)
        total_files += file_count

        if changed:
            # Check each file for changes
            zpak_new = []
            zpak_modified = []

            for sql_file in sql_files:
                current_hash = calculate_file_hash(sql_file)
                stored = stored_hashes.get(sql_file.name)

                if stored is None:
                    zpak_new.append(sql_file.name)
                    new_files += 1
                elif stored[0] != current_hash:
                    zpak_modified.append(sql_file.name)
                    changed_files += 1

            if zpak_new or zpak_modified:
                click.echo(f"  [{priority:3}] {name}")

                if zpak_new:
                    click.echo(click.style(f"         New ({len(zpak_new)}):", fg='green'))
                    for f in zpak_new:
                        click.echo(f"           + {f}")

                if zpak_modified:
                    click.echo(click.style(f"         Modified ({len(zpak_modified)}):", fg='yellow'))
                    for f in zpak_modified:
                        click.echo(f"           ~ {f}")
        else:
            click.echo(f"  [{priority:3}] {name} ({file_count} files)")

            if verbose:
                for sql_file in sql_files:
                    rel_path = sql_file.name

                    # Show change status if we have stored hashes
                    if stored_hashes:
                        current_hash = calculate_file_hash(sql_file)
                        stored = stored_hashes.get(sql_file.name)

                        if stored is None:
                            status = click.style(" [NEW]", fg='green')
                        elif stored[0] != current_hash:
                            status = click.style(" [MODIFIED]", fg='yellow')
                        else:
                            status = ""
                    else:
                        status = ""

                    click.echo(f"         - {rel_path}{status}")

    click.echo()

    if changed:
        total_changed = new_files + changed_files
        if total_changed == 0:
            click.echo(click.style("No new or modified DBC files", fg='green'))
        else:
            click.echo(f"Summary: {new_files} new, {changed_files} modified ({total_changed} total)")
            click.echo()
            click.echo("Run 'zep dbc apply --changed' to apply these files")
    else:
        click.echo(f"Total: {len(sources)} zpak(s), {total_files} SQL file(s)")
        click.echo()
        click.echo("Run 'zep dbc rebuild' to apply these sources")
        click.echo("Run 'zep dbc sources --changed' to see pending changes")


# =============================================================================
# Conflicts Command
# =============================================================================

@info.command('conflicts')
@click.option('--table', '-t', 'filter_table',
              help='Check only specific table')
@click.option('--zpak', '-z', 'filter_zpak',
              help='Check only specific zpak (or comma-separated list)')
@click.option('--output', '-o', 'output_file', type=click.Path(),
              help='Write full results to log file (for CC to process)')
@click.pass_context
def dbc_conflicts(ctx, filter_table: Optional[str], filter_zpak: Optional[str], output_file: Optional[str]):
    """Scan zpaks for conflicting DBC edits.

    Detects when multiple zpaks modify the same row in a DBC table.
    Classifies conflicts as:
      - REDUNDANT: Same change in multiple files (can consolidate)
      - CONFLICT: Different changes to same row (order matters)

    Auto-logs to cli/logs/dbc_conflicts.log (overwritten each run).
    Use --output to write to a custom location instead.

    Examples:
        zep dbc info conflicts                    # Scan all zpaks
        zep dbc info conflicts -o conflicts.log  # Write to custom file
        zep dbc info conflicts -z mod-worgoblin      # Check specific zpak
        zep dbc info conflicts -t spell          # Check only spell table
    """
    from datetime import datetime
    from lib.dbc_utils import detect_dbc_conflicts

    craft_root = ctx.obj['craft_root']

    # Auto-log to default location unless custom output specified
    log_dir = craft_root / 'cli' / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    default_log = log_dir / 'dbc_conflicts.log'

    log_path = Path(output_file) if output_file else default_log
    log_file = open(log_path, 'w')

    def log(msg: str, console: bool = True):
        """Write to both console and log file."""
        if console:
            click.echo(msg)
        # Strip ANSI codes for log file
        import re
        clean_msg = re.sub(r'\x1b\[[0-9;]*m', '', msg)
        log_file.write(clean_msg + '\n')

    def log_only(msg: str):
        """Write to log file only."""
        log_file.write(msg + '\n')

    log(click.style("DBC Conflict Scanner", bold=True))
    log(f"Log: {log_path}")
    log("")

    log_only(f"# DBC Conflict Report")
    log_only(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log_only("")

    # Collect all DBC sources
    sources = collect_dbc_sources(craft_root)

    # Filter by zpak if specified
    if filter_zpak:
        zpak_filter = set(z.strip() for z in filter_zpak.split(','))
        sources = [s for s in sources if s[1] in zpak_filter]
        if not sources:
            log_file.close()
            raise click.ClickException(f"No zpaks found matching: {filter_zpak}")

    if not sources:
        log("No DBC sources found in zpaks")
        log_file.close()
        return

    log(f"[1/2] Scanning {len(sources)} zpak(s) for conflicts...")

    def progress(checked, total):
        click.echo(f"      Checked {checked}/{total}...", nl=False)
        click.echo('\r', nl=False)

    all_conflicts, all_redundants = detect_dbc_conflicts(
        sources, filter_table=filter_table, progress_callback=progress
    )

    if not all_conflicts and not all_redundants:
        log(click.style("\nNo conflicts detected", fg='green'))
        log_file.close()
        return

    # Report results
    log(f"\n[2/2] Results:")
    log("")

    # Group by table for display
    conflicts_by_table: Dict[str, List] = {}
    redundants_by_table: Dict[str, List] = {}

    for table, row_id, mods in all_conflicts:
        if table not in conflicts_by_table:
            conflicts_by_table[table] = []
        conflicts_by_table[table].append((row_id, mods))

    for table, row_id, mods in all_redundants:
        if table not in redundants_by_table:
            redundants_by_table[table] = []
        redundants_by_table[table].append((row_id, mods))

    all_tables = sorted(set(conflicts_by_table.keys()) | set(redundants_by_table.keys()))

    for table_name in all_tables:
        table_conflicts = conflicts_by_table.get(table_name, [])
        table_redundants = redundants_by_table.get(table_name, [])

        conflict_str = f"{len(table_conflicts)} conflict" if table_conflicts else ""
        if table_conflicts and len(table_conflicts) != 1:
            conflict_str += "s"
        redundant_str = f"{len(table_redundants)} redundant" if table_redundants else ""
        parts = [p for p in [conflict_str, redundant_str] if p]

        header = f"{table_name} ({', '.join(parts)})"
        log(click.style(header, fg='yellow' if table_conflicts else 'cyan', bold=True))
        log_only("")

        # Show conflicts (limited on console, full in log)
        if table_conflicts:
            table_conflicts.sort(key=lambda x: x[0])

            for i, (row_id, mods_with_values) in enumerate(table_conflicts):
                mods_with_values.sort(key=lambda x: x[1])
                if i < 5:  # Show first 5 on console
                    log(click.style(f"  ID {row_id}:", fg='yellow') + " (CONFLICT)")
                    for zpak_name, priority, filename, sql_mods in mods_with_values:
                        log(f"    [{priority:3}] {zpak_name} ({filename})")
                        # Show the SQL statement diff
                        for sql_mod in sql_mods:
                            stmt_preview = sql_mod.statement[:100] + '...' if len(sql_mod.statement) > 100 else sql_mod.statement
                            log(f"           {sql_mod.mod_type}: {stmt_preview}")
                else:
                    # Log file only (show full statements)
                    log_only(f"  ID {row_id}: (CONFLICT)")
                    for zpak_name, priority, filename, sql_mods in mods_with_values:
                        log_only(f"    [{priority:3}] {zpak_name} ({filename})")
                        for sql_mod in sql_mods:
                            log_only(f"           {sql_mod.mod_type}: {sql_mod.statement}")

            if len(table_conflicts) > 5:
                log(f"  ... and {len(table_conflicts) - 5} more conflicts (see log file)")

        # Show redundants (limited on console, full in log)
        if table_redundants:
            table_redundants.sort(key=lambda x: x[0])

            for i, (row_id, mods_with_values) in enumerate(table_redundants):
                mods_with_values.sort(key=lambda x: x[1])
                if i < 3:  # Show first 3 on console
                    log(click.style(f"  ID {row_id}:", fg='cyan') + " (REDUNDANT)")
                    for zpak_name, priority, filename, sql_mods in mods_with_values:
                        log(f"    [{priority:3}] {zpak_name} ({filename})")
                else:
                    # Log file only
                    log_only(f"  ID {row_id}: (REDUNDANT)")
                    for zpak_name, priority, filename, sql_mods in mods_with_values:
                        log_only(f"    [{priority:3}] {zpak_name} ({filename})")

            if len(table_redundants) > 3:
                log(f"  ... and {len(table_redundants) - 3} more redundants (see log file)")

        log("")
        log_only("")

    # ── Per-zpak breakdown table ──
    from collections import Counter
    zpak_stats: Dict[str, Dict] = {}

    def _tally(entries, kind):
        zpak_names = [zpak_name for zpak_name, _, _, _ in entries]
        for zpak_name, priority, _, _ in entries:
            if zpak_name not in zpak_stats:
                zpak_stats[zpak_name] = {
                    'priority': priority,
                    'conflicts': 0,
                    'redundants': 0,
                    'rivals': Counter(),
                }
            zpak_stats[zpak_name][kind] += 1
            for other in zpak_names:
                if other != zpak_name:
                    zpak_stats[zpak_name]['rivals'][other] += 1

    for _, _, mods in all_conflicts:
        _tally(mods, 'conflicts')
    for _, _, mods in all_redundants:
        _tally(mods, 'redundants')

    log(click.style("  Conflict Breakdown", bold=True))
    log("")
    log(f"  {'Zpak':<24} {'Pri':>3} {'Conflicts':>9} {'Redundant':>9} {'Total':>7}  Most Conflicted With")
    log(f"  {'─' * 24} {'─' * 3} {'─' * 9} {'─' * 9} {'─' * 7}  {'─' * 28}")

    for name in sorted(zpak_stats, key=lambda n: zpak_stats[n]['conflicts'], reverse=True):
        stats = zpak_stats[name]
        pri = stats['priority']
        conf = stats['conflicts']
        redn = stats['redundants']
        total = conf + redn
        top_rival, top_count = stats['rivals'].most_common(1)[0] if stats['rivals'] else ('—', 0)
        rival_str = f"{top_rival} ({top_count})"

        conf_str = f"{conf:>9}"
        if conf:
            conf_str = click.style(conf_str, fg='yellow')
        redn_str = f"{redn:>9}"
        if redn:
            redn_str = click.style(redn_str, fg='cyan')

        log(f"  {name:<24} {pri:>3} {conf_str} {redn_str} {total:>7}  {rival_str}")

    log("")
    log(f"  Tables with issues: {len(all_tables)}")
    if all_conflicts:
        log(click.style(f"  Real conflicts: {len(all_conflicts)}", fg='yellow') +
            " (different values, order matters)")
    if all_redundants:
        log(click.style(f"  Redundant: {len(all_redundants)}", fg='cyan') +
            " (identical changes, can consolidate)")
    log("")
    log("  Note: Higher priority zpaks overwrite lower priority changes.")
    log("        Lower priority number = applied first, higher = wins.")

    log_file.close()
    click.echo()
    click.echo(f"Found issues in {len(all_tables)} table(s) across {len(sources)} zpak(s)")


# =============================================================================
# Apply Command
# =============================================================================

def _check_apply_conflicts(changed_files: List[Tuple[Path, str, str]],
                           applied_hashes: Dict[str, Tuple[str, str]],
                           craft_root: Path) -> Tuple[List[Dict], List[Dict]]:
    """Check for row conflicts between changed files and already-applied files.

    Two-pass approach:
    1. First pass: Find row IDs that appear in multiple files
    2. Second pass: For conflicting IDs, compare values to classify as
       redundant (same change) vs legitimate conflict (different change)

    Args:
        changed_files: List of (filepath, zpak_name, hash) for files to be applied
        applied_hashes: Dict of filename -> (hash, zpak) for already-applied files
        craft_root: Path to Zeppelin-Craft

    Returns:
        Tuple of (conflicts, redundants) where each is a list of dicts with
        table, id, changed_file, applied_file info
    """
    conflicts = []
    redundants = []

    # Build map of table -> {id -> [(zpak, filename, priority, filepath)]} for changed files
    changed_modifications: Dict[str, Dict[int, List[Tuple[str, str, int, Path]]]] = {}

    # Get all sources to find priorities
    sources = collect_dbc_sources(craft_root)
    zpak_priorities = {name: priority for priority, name, _, _ in sources}

    for filepath, zpak_name, _ in changed_files:
        try:
            sql_content = filepath.read_text()
        except Exception:
            continue

        # Parse actual tables from SQL content
        tables = extract_tables_from_sql(sql_content)
        if not tables:
            fn_table = extract_table_from_filename(filepath.name)
            tables = [fn_table] if fn_table else []

        priority = zpak_priorities.get(zpak_name, 100)
        for table_name in tables:
            try:
                affected_ids = parse_sql_affected_ids(sql_content, table_name)

                if affected_ids:
                    if table_name not in changed_modifications:
                        changed_modifications[table_name] = {}

                    for row_id in affected_ids:
                        if row_id not in changed_modifications[table_name]:
                            changed_modifications[table_name][row_id] = []
                        changed_modifications[table_name][row_id].append(
                            (zpak_name, filepath.name, priority, filepath)
                        )
            except Exception:
                continue

    # Now check applied files for overlapping IDs
    for applied_filename, (applied_hash, applied_zpak) in applied_hashes.items():
        # Skip if this file is in the changed set (will be re-applied)
        if any(f.name == applied_filename for f, _, _ in changed_files):
            continue

        # Find the actual file path
        applied_path = None
        for priority, name, dbc_path, sql_files in sources:
            if name == applied_zpak:
                for sf in sql_files:
                    if sf.name == applied_filename:
                        applied_path = sf
                        break
                break

        if not applied_path or not applied_path.exists():
            continue

        try:
            sql_content = applied_path.read_text()
        except Exception:
            continue

        # Parse actual tables from SQL content
        applied_tables = extract_tables_from_sql(sql_content)
        if not applied_tables:
            fn_table = extract_table_from_filename(applied_filename)
            applied_tables = [fn_table] if fn_table else []

        applied_priority = zpak_priorities.get(applied_zpak, 100)

        for table_name in applied_tables:
            if table_name not in changed_modifications:
                continue

            try:
                affected_ids = parse_sql_affected_ids(sql_content, table_name)

                # Parse full modifications for redundancy check
                applied_mods = parse_sql_modifications(sql_content, table_name)

                for row_id in affected_ids:
                    if row_id in changed_modifications[table_name]:
                        # Conflict found - check priority
                        for changed_zpak, changed_filename, changed_priority, changed_path in changed_modifications[table_name][row_id]:
                            # Only warn if applied file has HIGHER priority (applied later in rebuild)
                            # because applying changed file would overwrite higher-priority changes
                            if applied_priority > changed_priority:
                                # Second pass: check if redundant (same values) or real conflict
                                is_redundant = False
                                try:
                                    changed_sql = changed_path.read_text()
                                    changed_mods = parse_sql_modifications(changed_sql, table_name)

                                    if row_id in changed_mods and row_id in applied_mods:
                                        is_redundant = compare_modifications(
                                            changed_mods[row_id],
                                            applied_mods[row_id]
                                        )
                                except Exception:
                                    pass

                                conflict_info = {
                                    'table': table_name,
                                    'id': row_id,
                                    'changed_file': changed_filename,
                                    'changed_zpak': changed_zpak,
                                    'changed_priority': changed_priority,
                                    'applied_file': applied_filename,
                                    'applied_zpak': applied_zpak,
                                    'applied_priority': applied_priority,
                                }

                                if is_redundant:
                                    redundants.append(conflict_info)
                                else:
                                    conflicts.append(conflict_info)
            except Exception:
                continue

    return conflicts, redundants


@db.command('apply')
@click.argument('target', required=False)
@click.option('--task', '-t', 'task_id',
              help='Apply only files for specific task (ACF-XXX, ACT-XXX or ACI-XXX)')
@click.option('--zpak', '-z', 'zpak_name',
              help='Apply from specific zpak only')
@click.option('--changed', '-c', is_flag=True,
              help='Only apply new/modified files (hash-based)')
@click.option('--all', '-a', 'run_all', is_flag=True,
              help='Apply all files regardless of state')
@click.option('--dry-run', '-n', is_flag=True,
              help='Preview without applying')
@click.option('--force', '-f', is_flag=True,
              help='Apply despite conflicts (no confirmation)')
@click.pass_context
def dbc_apply(ctx, target: Optional[str], task_id: Optional[str], zpak_name: Optional[str],
              changed: bool, run_all: bool, dry_run: bool, force: bool):
    """Apply existing zpak DBC files to databases.

    Use this to apply DBC SQL files from zpaks to the databases.

    With --changed, only applies files that have been modified since last apply.
    Before applying, checks for row conflicts with higher-priority already-applied
    files and warns if applying would overwrite those changes.

    Examples:
        zep dbc apply                           # Interactive or apply all
        zep dbc apply --changed                 # Only new/modified files
        zep dbc apply --task F-212              # Only [F-212]_*.sql files
        zep dbc apply --zpak mage-tanking       # From specific zpak
        zep dbc apply zpaks/my-zpak/dbc/[F-212]_spell.sql  # Specific file
    """
    import time

    craft_root = ctx.obj['craft_root']
    config = get_dbc_config(ctx)

    # Ensure tracking table exists
    if not dry_run:
        ensure_dbc_tracking_table(config)

    # Build list of (priority, zpak_name, sql_files) tuples
    zpak_groups = []

    if target:
        # Apply specific file
        target_path = Path(target)
        if not target_path.is_absolute():
            target_path = craft_root / target
        if not target_path.exists():
            raise click.ClickException(f"File not found: {target_path}")
        # Single file goes into a "manual" group
        zpak_groups.append((0, "(file)", [target_path]))
    else:
        # Collect files from zpaks, preserving grouping
        sources = collect_dbc_sources(craft_root)

        for priority, name, dbc_path, sql_files in sources:
            # Filter by zpak name
            if zpak_name and name != zpak_name:
                continue

            # Filter by task ID if specified (uses [ACF-XXX]_ / legacy [F-XXX]_ format).
            # A base feature rolls up to its lettered sub-features, so
            # --task ACF-164 also matches [ACF-164C]_*, [F-164R]_*, etc.
            if task_id:
                sql_files = [f for f in sql_files if _task_matches_file(task_id, f.name)]

            if sql_files:
                zpak_groups.append((priority, name, sql_files))

    # Count total files before filtering
    total_files = sum(len(files) for _, _, files in zpak_groups)

    if total_files == 0:
        click.echo("No files to apply")
        return

    # Filter by hash if --changed
    files_to_apply: List[Tuple[Path, str, int, str]] = []  # (path, zpak, priority, hash)

    if changed and not run_all:
        click.echo("Checking for changed files...")
        stored_hashes = get_all_stored_dbc_hashes(config)

        # Universal downstream cascade (F-205), mirroring `world sql changed`.
        #
        # DBC files apply in zpak priority order, then sorted filename order, and a
        # later file may override rows written by an earlier one in ANY zpak (e.g.
        # [I-xxx] overrides on [AUTO,*] output). Once one file is due, every file
        # after it in global apply order re-applies, so an incremental apply lands
        # the same rows a full rebuild would. `cascading` deliberately does NOT
        # reset per zpak — that reset was the bug.
        cascading = False
        for priority, zpak, sql_files in zpak_groups:
            for sql_file in sql_files:
                current_hash = calculate_file_hash(sql_file)
                stored = stored_hashes.get(sql_file.name)
                stored_hash = stored[0] if stored else None

                if cascading or stored_hash != current_hash:
                    cascading = True
                    files_to_apply.append((sql_file, zpak, priority, current_hash))

        if not files_to_apply:
            click.echo(click.style("No new or modified DBC files to apply", fg='green'))
            return

        # Check for conflicts before applying
        changed_for_conflict = [(f, z, h) for f, z, p, h in files_to_apply]
        conflicts, redundants = _check_apply_conflicts(changed_for_conflict, stored_hashes, craft_root)

        # Show redundants first (informational)
        if redundants:
            click.echo(click.style(f"\nRedundant changes: {len(redundants)} row(s)", fg='cyan'))
            click.echo("These files make identical changes to already-applied files (can be consolidated):\n")

            by_table: Dict[str, List] = {}
            for r in redundants:
                if r['table'] not in by_table:
                    by_table[r['table']] = []
                by_table[r['table']].append(r)

            for table, table_redundants in by_table.items():
                click.echo(f"  {table}:")
                for r in table_redundants[:3]:
                    click.echo(f"    ID {r['id']}: {r['changed_zpak']}/{r['changed_file']} = {r['applied_zpak']}/{r['applied_file']}")
                if len(table_redundants) > 3:
                    click.echo(f"    ... and {len(table_redundants) - 3} more")

        # Show real conflicts (warnings)
        if conflicts:
            click.echo(click.style(f"\nConflict warning: {len(conflicts)} row(s) affected", fg='yellow'))
            click.echo("These changed files modify rows that were also modified by higher-priority")
            click.echo("already-applied files. Applying will overwrite those changes.\n")

            # Group by table
            by_table: Dict[str, List] = {}
            for c in conflicts:
                if c['table'] not in by_table:
                    by_table[c['table']] = []
                by_table[c['table']].append(c)

            for table, table_conflicts in by_table.items():
                click.echo(f"  {table}:")
                shown = 0
                for c in table_conflicts[:5]:
                    click.echo(f"    ID {c['id']}: [{c['changed_priority']}] {c['changed_zpak']} vs [{c['applied_priority']}] {c['applied_zpak']}")
                    shown += 1
                if len(table_conflicts) > 5:
                    click.echo(f"    ... and {len(table_conflicts) - 5} more")

            click.echo()
            if not dry_run and not force:
                if not click.confirm("Apply anyway?"):
                    click.echo("Cancelled.")
                    return

        click.echo(f"\nApplying {len(files_to_apply)} changed file(s)...")
    else:
        # Apply all - build flat list with hashes
        for priority, zpak, sql_files in zpak_groups:
            for sql_file in sql_files:
                file_hash = calculate_file_hash(sql_file)
                files_to_apply.append((sql_file, zpak, priority, file_hash))

        click.echo(f"Applying {len(files_to_apply)} DBC file(s) from {len(zpak_groups)} zpak(s)")

    if dry_run:
        # Show preview grouped by zpak
        current_zpak = None
        for sql_file, zpak, priority, _ in files_to_apply:
            if zpak != current_zpak:
                current_zpak = zpak
                click.echo(f"\n[{priority}] {zpak}")
            click.echo(f"  {sql_file.name}")
        click.echo(click.style("\nDRY RUN - no changes made", fg='yellow'))
        return

    # Apply files in priority order (already sorted by collect_dbc_sources)
    errors = []
    success_count = 0
    current_zpak = None

    for sql_file, zpak, priority, file_hash in files_to_apply:
        if zpak != current_zpak:
            current_zpak = zpak
            click.echo(f"\n[{priority}] {click.style(zpak, bold=True)}")

        with open(sql_file) as f:
            sql = f.read()

        if not sql.strip():
            click.echo(f"  {sql_file.name:<40} (empty, skipped)")
            continue

        # Apply to both databases
        start_time = time.time()
        live_ok, live_out = run_sql(sql, config, config.live, transactional=True)
        exp_ok, exp_out = run_sql(sql, config, config.expected, transactional=True)
        exec_ms = int((time.time() - start_time) * 1000)

        # Build status string
        live_status = click.style("OK", fg='green') if live_ok else click.style("FAIL", fg='red')
        exp_status = click.style("OK", fg='green') if exp_ok else click.style("FAIL", fg='red')

        click.echo(f"  {sql_file.name:<40} dbc: {live_status}  expected: {exp_status}  ({exec_ms}ms)")

        if live_ok:
            # Update tracking
            update_dbc_tracking(config, sql_file.name, file_hash, zpak, exec_ms)
            success_count += 1
        else:
            errors.append((zpak, sql_file.name, f"dbc: {live_out}"))

        if not exp_ok:
            errors.append((zpak, sql_file.name, f"expected: {exp_out}"))

    click.echo()
    if errors:
        click.echo(click.style(f"Completed: {success_count} succeeded, {len(errors)} errors", fg='yellow'))
        for zpak, file, err in errors[:5]:
            click.echo(f"  [{zpak}] {file}: {err[:50]}")
        if len(errors) > 5:
            click.echo(f"  ... and {len(errors) - 5} more errors")
    else:
        click.echo(click.style(f"Apply complete! {success_count} file(s) applied", fg='green'))


# =============================================================================
# Extract Command
# =============================================================================

@db.command('extract')
@click.option('--name', '-n', required=True,
              help='Name for the extracted source (zpak name)')
@click.option('--task', '-t', 'task_id', required=True,
              help='Task ID (ACF-XXX, ACT-XXX or ACI-XXX) - REQUIRED for file naming')
@click.option('--priority', '-p', type=int, default=100,
              help='Priority (default: 100)')
@click.option('--zpak', '-z', 'zpak_name',
              help='Add to existing zpak instead of creating new one')
@click.option('--table', 'tables', multiple=True,
              help='Extract only specific table(s). Can be repeated.')
@click.option('--where', 'row_filter', default=None,
              help='Raw SQL WHERE clause (without WHERE) to scope the diff to a '
                   'subset of rows, e.g. --where "spec_id IN (261,262,263,900)". '
                   'Applied to every extracted table, so pair it with --table. '
                   'Use this to keep one talent tree/class in its own feature file.')
@click.option('--spec', 'specs', multiple=True, type=int,
              help='Convenience filter for the talent/talenttab tables: limit to '
                   'these spec/tab id(s). Repeatable. Builds a spec_id IN (...) '
                   'filter; combines with --where if both are given.')
@click.pass_context
def dbc_extract(ctx, name: str, task_id: str, priority: int,
                zpak_name: Optional[str], tables: tuple,
                row_filter: Optional[str], specs: tuple):
    """Extract current uncommitted DBC changes as SQL files.

    Compares live database against original_dbc and generates SQL files
    for any differences found. Requires --task for file naming.

    By default the diff is whole-table (every changed row of a table goes into
    one [task]_table.sql). For tables shared across features (e.g. `talent`,
    `talenttab`), scope a single feature's slice with --where / --spec so each
    feature owns only its own rows:

    Examples:
        zep dbc extract --name mage-tanking --task F-014
        zep dbc extract -n zep-classes -t F-164 -z zep-classes --table talent --spec 261 --spec 262 --spec 263 --spec 900
        zep dbc extract -n zep-classes -t F-200 -z zep-classes --table talent --where "spec_id IN (81,41,61)"
    """
    craft_root = ctx.obj['craft_root']
    config = get_dbc_config(ctx)
    registry = ctx.obj['registry']

    # Build a combined row filter from --spec (sugar) and --where (raw).
    _filter_parts = []
    if specs:
        _filter_parts.append("spec_id IN (" + ",".join(str(s) for s in specs) + ")")
    if row_filter:
        _filter_parts.append(f"({row_filter})")
    combined_filter = " AND ".join(_filter_parts) if _filter_parts else None

    if combined_filter and not tables:
        raise click.ClickException(
            "--where/--spec scopes rows within a table, so it must be paired with "
            "--table (e.g. --table talent). Refusing to apply a row filter to every "
            "changed table.")

    click.echo(click.style(f"Extracting DBC customizations: {name}", bold=True))
    click.echo(f"  Comparing: {config.live} vs {config.original}")
    if combined_filter:
        click.echo(f"  Row filter: {combined_filter}")
    click.echo()

    # Compare databases
    click.echo("Analyzing differences...")
    try:
        with DBCConnection(config) as db_conn:
            result = compare_databases(db_conn, config.live, config.original)

            if result["identical"]:
                click.echo(click.style("No differences found - nothing to extract", fg='green'))
                return

            # Show summary
            total_tables = len(result["tables_with_differences"])
            click.echo(f"  Found changes in {total_tables} table(s):")

            # Only apply the row filter to tables the user explicitly selected
            # (the filter columns may not exist on other changed tables).
            requested_tables = set(t.lower() for t in tables) if tables else None
            def _filter_for(tbl):
                if combined_filter and (requested_tables is None or tbl.lower() in requested_tables):
                    return combined_filter
                return None

            tables_with_changes = []
            for table, count1, count2, cs1, cs2 in result["tables_with_differences"]:
                diff = get_table_diff(db_conn, table, config.live, config.original,
                                      row_filter=_filter_for(table))
                adds = len(diff["only_in_db1"])
                mods = len(diff["modified"])
                dels = len(diff["only_in_db2"])
                if adds > 0 or mods > 0 or dels > 0:
                    tables_with_changes.append(table)
                    click.echo(f"    {table}: +{adds} ~{mods} -{dels}")

            if not tables_with_changes:
                click.echo(click.style("No significant differences after filtering", fg='yellow'))
                return

            # Filter to specific tables if requested
            if tables:
                requested = set(t.lower() for t in tables)
                available = set(t.lower() for t in tables_with_changes)
                missing = requested - available
                if missing:
                    click.echo(click.style(f"  Warning: no changes found in: {', '.join(sorted(missing))}", fg='yellow'))
                tables_with_changes = [t for t in tables_with_changes if t.lower() in requested]
                if not tables_with_changes:
                    click.echo(click.style("No matching tables to extract", fg='yellow'))
                    return
                click.echo(f"\n  Extracting {len(tables_with_changes)} of {total_tables} table(s)")

            # Determine output zpak
            if zpak_name:
                # Add to existing zpak
                zpak_path = None
                for base in [craft_root / 'zpaks', craft_root / 'external']:
                    candidate = base / zpak_name
                    if candidate.exists():
                        zpak_path = candidate
                        break
                if not zpak_path:
                    raise click.ClickException(f"Zpak '{zpak_name}' not found")
            else:
                # Create new zpak
                zpak_path = craft_root / 'zpaks' / name
                if zpak_path.exists():
                    raise click.ClickException(f"Zpak '{name}' already exists")

                zpak_path.mkdir(parents=True)
                manifest = {
                    "$schema": "../../schemas/zpak.schema.json",
                    "name": name,
                    "version": "0.1.0",
                    "description": f"Extracted DBC customizations",
                    "author": "Zeppelin Team",
                    "type": "native",
                    "contents": {"dbc": ["dbc/*.sql"]},
                    "enabled": True,
                    "priority": priority
                }
                if task_id:
                    manifest["feature_id"] = task_id

                with open(zpak_path / 'zpak.json', 'w') as f:
                    json.dump(manifest, f, indent=2)
                    f.write('\n')

                click.echo(f"\nCreated zpak: {zpak_path.relative_to(craft_root)}")

            # Generate per-table SQL files
            click.echo("\nGenerating SQL files...")
            dbc_dir = zpak_path / 'dbc'
            dbc_dir.mkdir(parents=True, exist_ok=True)

            total_lines = 0
            for table in tables_with_changes:
                table_filter = _filter_for(table)
                sql = generate_diff_sql(db_conn, table, config.live, config.original,
                                        row_filter=table_filter)

                # All DBC files require feature ID prefix
                sql_file = dbc_dir / f"[{task_ids.file_tag(task_id)}]_{table}.sql"  # bare tag in filenames

                with open(sql_file, 'w') as f:
                    f.write(f"-- [{task_id}] {name}: {table}\n")
                    f.write(f"-- Extracted by zep dbc extract\n")
                    if table_filter:
                        f.write(f"-- Row filter: {table_filter}\n")
                    f.write("\n")
                    f.write(sql)

                line_count = sql.count('\n') + 1
                total_lines += line_count
                click.echo(f"  {sql_file.name}: {line_count} lines")

            click.echo(f"\nTotal: {total_lines} lines in {len(tables_with_changes)} files")

            # Register feature
            registry.register_feature(task_id, zpak_path.name)
            registry.save()

            click.echo(click.style(f"\nExtraction complete!", fg='green'))
            click.echo(f"  Zpak: {zpak_path.relative_to(craft_root)}")
            click.echo(f"  Tables: {', '.join(tables_with_changes)}")

    except Exception as e:
        raise click.ClickException(f"Extract failed: {e}")


# =============================================================================
# Import Module Command
# =============================================================================

def _discover_zpaks_with_info(craft_root: Path) -> List[Dict[str, Any]]:
    """Discover available zpaks with additional info.

    Returns:
        List of dicts with 'name', 'description', 'path', 'has_dbc_source', 'dbc_source_path'
    """
    zpaks = []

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

            # Determine DBC source path
            # Priority: 1) dbc_source from manifest, 2) mpq/source-assets/DBFilesClient
            dbc_source = manifest.get('dbc_source')
            if dbc_source:
                # Resolve relative paths from zpak directory
                dbc_source_path = Path(dbc_source)
                if not dbc_source_path.is_absolute():
                    dbc_source_path = (pkg_dir / dbc_source_path).resolve()
                has_dbc_source = dbc_source_path.exists()
            else:
                # Fallback to mpq/source-assets/DBFilesClient
                dbc_source_path = pkg_dir / 'mpq' / 'source-assets' / 'DBFilesClient'
                has_dbc_source = dbc_source_path.exists()

            zpaks.append({
                'name': manifest.get('name', pkg_dir.name),
                'description': manifest.get('description', '')[:40],
                'path': pkg_dir,
                'has_dbc_source': has_dbc_source,
                'dbc_source_path': dbc_source_path,
                'dbc_source_defined': dbc_source is not None,
                'feature_id': manifest.get('feature_id')
            })

    return zpaks


def _normalize_feature_id(value: str) -> str:
    """Normalize feature ID input to the canonical ACF-XXX form (lib/task_ids.py).

    Accepts: '004', '4', 'F-004', 'f-004', 'F004', 'ACF-004', 'I-12'
    Returns: 'ACF-004' (or 'ACI-012')
    """
    return task_ids.normalize(value)


def _get_existing_dbc_files(zpak_path: Path, feature_id: Optional[str] = None) -> List[Path]:
    """Get existing imported DBC SQL files for a zpak.

    Args:
        zpak_path: Path to zpak directory
        feature_id: Feature ID to look for (e.g., 'F-049')

    Returns:
        List of existing [BASE,F-XXX]_*.sql file paths for the feature (either spelling)
    """
    dbc_dir = zpak_path / 'dbc'
    if not dbc_dir.exists():
        return []

    # Note: glob treats [...] as a character class, so we must filter manually
    prefixes = task_ids.tag_variants(feature_id, "[BASE,{}]_") if feature_id else ("[BASE,",)
    return [f for f in dbc_dir.iterdir() if f.name.startswith(prefixes) and f.suffix == '.sql']


def _list_dbc_files(source_path: Path) -> list:
    """Every *.dbc in source_path whatever the extension's casing (.dbc, .DBC, .Dbc), sorted.

    Two globs ('*.dbc' + '*.DBC') miss mixed casings and list a file twice on a
    case-insensitive filesystem; a single lowercase glob drops .DBC files (ACI-189).
    """
    return sorted(p for p in source_path.iterdir() if p.is_file() and p.suffix.lower() == '.dbc')


def _import_single_module(ctx, zpak_path: Path, craft_root: Path) -> bool:
    """Import binary DBC files for a single zpak.

    Args:
        ctx: Click context
        zpak_path: Path to the zpak directory
        craft_root: Path to Zeppelin-Craft

    Returns:
        True if import succeeded, False if skipped or failed
    """
    name = zpak_path.name

    # Load zpak.json and validate required fields
    manifest = load_manifest(zpak_path / 'zpak.json')
    if not manifest:
        click.echo(click.style(f"  {name}: Failed to load zpak.json, skipping", fg='yellow'))
        return False

    # Feature ID is REQUIRED
    task_id = manifest.get('feature_id')
    if not task_id:
        click.echo(click.style(f"  {name}: Missing 'feature_id' in zpak.json, skipping", fg='yellow'))
        return False

    # DBC source path (optional in zpak.json, default to standard location)
    dbc_source = manifest.get('dbc_source')
    if dbc_source:
        source_path = Path(dbc_source)
        if not source_path.is_absolute():
            source_path = (zpak_path / source_path).resolve()
    else:
        source_path = zpak_path / 'mpq' / 'source-assets' / 'DBFilesClient'

    # Validate source path exists and has DBC files
    if not source_path.exists():
        click.echo(click.style(f"  {name}: DBC source path not found, skipping", fg='yellow'))
        return False

    dbc_files = _list_dbc_files(source_path)
    if not dbc_files:
        click.echo(click.style(f"  {name}: No DBC files found, skipping", fg='yellow'))
        return False

    # Refuse two casings of one DBC before anything is touched (scratch reset, the
    # scratch_config.json with DB credentials, renames): ACI-189.
    by_stem = {}
    for dbc_file in dbc_files:
        by_stem.setdefault(dbc_file.stem.lower(), []).append(dbc_file.name)
    clashes = [names for names in by_stem.values() if len(names) > 1]
    if clashes:
        for names in clashes:
            click.echo(click.style(
                f"  {name}: {' and '.join(names)} both exist in {source_path}; "
                "keep one casing, then import again", fg='red'))
        return False

    # Standardise DBC filenames to match DBCTool's expected casing from meta files.
    # Files extracted from MPQs can have arbitrary casing (e.g. Creaturedisplayinfo.dbc)
    # but DBCTool expects exact filenames from its meta files (e.g. CreatureDisplayInfo.dbc).
    meta_dir = DBCTOOL_PATH.parent / "meta"
    for dbc_file in dbc_files:
        meta_path = meta_dir / f"{dbc_file.stem.lower()}.meta.json"
        if meta_path.exists():
            with open(meta_path) as mf:
                expected_name = json.load(mf).get("file", dbc_file.name)
            if dbc_file.name != expected_name:
                target = dbc_file.parent / expected_name
                # Never let a rename overwrite a second casing of the same DBC (ACI-189).
                if target.exists() and not target.samefile(dbc_file):
                    click.echo(click.style(
                        f"  {name}: {dbc_file.name} and {expected_name} both exist in {source_path}; "
                        "keep one casing, then import again", fg='red'))
                    return False
                dbc_file.rename(target)
    # Re-scan after rename: any extension casing (ACI-189). A .DBC with no DBCTool meta
    # keeps its name and must still reach the import loop, where it is reported, not dropped.
    dbc_files = _list_dbc_files(source_path)

    existing_files = _get_existing_dbc_files(zpak_path, task_id)

    # Get config and registry
    config = get_dbc_config(ctx)
    registry = ctx.obj['registry']

    click.echo()
    click.echo(click.style(f"DBC Import: {name}", bold=True))
    click.echo(f"  Zpak: {zpak_path.relative_to(craft_root)}")
    click.echo(f"  Source: {source_path}")
    click.echo(f"  Feature: {task_id}")
    click.echo(f"  DBC files: {len(dbc_files)}")
    click.echo()

    if not DBCTOOL_PATH.exists():
        raise click.ClickException(f"DBCTool not found at {DBCTOOL_PATH}")

    # Reset only the specific tables being imported (not all 193 tables)
    # Get table names from DBC files (lowercase)
    tables_to_reset = [dbc_file.stem.lower() for dbc_file in dbc_files]
    click.echo(f"Step 1: Resetting {len(tables_to_reset)} table(s) in {config.scratch}...")

    try:
        with DBCConnection(config) as db_conn:
            orig_conn = db_conn.get_connection(config.original)
            orig_tables = get_tables(orig_conn)
            orig_tables_lower = {t.lower(): t for t in orig_tables}

            scratch_conn = db_conn.get_connection(config.scratch)
            scratch_cursor = scratch_conn.cursor()

            scratch_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

            reset_count = 0
            for table_name in tables_to_reset:
                # Find the actual table name (case-insensitive match)
                if table_name in orig_tables_lower:
                    actual_table = orig_tables_lower[table_name]
                    scratch_cursor.execute(f"DROP TABLE IF EXISTS `{actual_table}`")
                    scratch_cursor.execute(f"CREATE TABLE `{actual_table}` LIKE `{config.original}`.`{actual_table}`")
                    scratch_cursor.execute(f"INSERT INTO `{actual_table}` SELECT * FROM `{config.original}`.`{actual_table}`")
                    reset_count += 1
                else:
                    click.echo(click.style(f"  Warning: Table '{table_name}' not found in {config.original}", fg='yellow'))

            scratch_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            scratch_conn.commit()
            scratch_cursor.close()

        click.echo(click.style(f"  Reset {reset_count} table(s)", fg='green'))

    except Exception as e:
        click.echo(click.style(f"  Failed to reset scratch database: {e}", fg='red'))
        return False

    # Import DBC files via DBCTool
    click.echo(f"\nStep 2: Importing DBC files via DBCTool...")

    meta_dir = DBCTOOL_PATH.parent / "meta"

    # Create config for DBCTool pointing directly at source path
    scratch_config = {
        "dbc": {
            "user": config.user,
            "password": config.password,
            "host": config.host,
            "port": str(config.port),
            "name": config.scratch
        },
        "paths": {
            "base": str(source_path),
            "export": str(source_path.parent),
            "meta": str(meta_dir)
        },
        "options": {"use_versioning": False}
    }

    # Holds DB credentials: written inside the try so the finally always removes it.
    scratch_config_path = craft_root / 'scratch_config.json'
    imported_tables = []
    try:
        with open(scratch_config_path, 'w') as f:
            json.dump(scratch_config, f, indent=2)

        # Import each DBC file
        for dbc_file in dbc_files:
            dbc_name = dbc_file.stem.lower()
            click.echo(f"  Importing {dbc_file.stem}...", nl=False)

            cmd = [str(DBCTOOL_PATH), "import", "-f", "-n", dbc_name, "--config", str(scratch_config_path)]
            result = subprocess.run(
                cmd,
                cwd=DBCTOOL_PATH.parent,
                capture_output=True,
                text=True
            )

            # Log full output for debugging
            log_subprocess(cmd, result.returncode, result.stdout, result.stderr)

            if result.returncode == 0:
                imported_tables.append(dbc_name)
                click.echo(click.style(" OK", fg='green'))
            else:
                logger.error(f"DBCTool import failed for {dbc_name}: {result.stderr}")
                click.echo(click.style(f" FAILED: {result.stderr.strip()[:50]}", fg='yellow'))

    finally:
        scratch_config_path.unlink(missing_ok=True)

    if not imported_tables:
        click.echo(click.style(f"  No tables were imported successfully for {name}", fg='red'))
        return False

    click.echo(f"  Imported {len(imported_tables)} table(s)")

    # Diff scratch vs original
    click.echo(f"\nStep 3: Analyzing differences...")

    try:
        with DBCConnection(config) as db_conn:
            result = compare_databases(db_conn, config.scratch, config.original)

            if result["identical"]:
                click.echo(click.style("  No differences found", fg='yellow'))
                # Clean up only the tables we imported
                scratch_conn = db_conn.get_connection(config.scratch)
                scratch_cursor = scratch_conn.cursor()
                scratch_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                for table_name in imported_tables:
                    scratch_cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")
                scratch_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                scratch_conn.commit()
                return True

            # Honour the module manifest opt-in to drop bundled English text edits
            # (name/desc/tooltip) — these clobber feature-owned descriptions on
            # re-import (e.g. mod-worgoblin's 2000-row tooltip overlay vs F-005's GW).
            _zmani = load_manifest(zpak_path / 'zpak.json') or {}
            skip_text = bool(_zmani.get('dbc_import_skip_text', False))
            if skip_text:
                click.echo("  dbc_import_skip_text: dropping English text-only diffs\n")

            # Honour the module manifest opt-in to skip regenerating specific
            # tables entirely — used when a base dump collides with another zpak
            # on a keyless table and the curated rows live in a hand-authored,
            # non-[BASE,*] file (e.g. mod-worgoblin emotestextsound vs hd, I-220).
            skip_tables = {t.lower() for t in _zmani.get('dbc_import_skip_tables', [])}
            if skip_tables:
                click.echo(f"  dbc_import_skip_tables: skipping {', '.join(sorted(skip_tables))}\n")

            tables_with_changes = []
            for table, count1, count2, cs1, cs2 in result["tables_with_differences"]:
                if table.lower() in skip_tables:
                    click.echo(f"    {table}: skipped (dbc_import_skip_tables)")
                    continue
                diff = get_table_diff(db_conn, table, config.scratch, config.original,
                                      skip_text=skip_text)
                adds = len(diff["only_in_db1"])
                mods = len(diff["modified"])
                dels = len(diff["only_in_db2"])
                if adds > 0 or mods > 0 or dels > 0:
                    tables_with_changes.append(table)
                    click.echo(f"    {table}: +{adds} ~{mods} -{dels}")

            # Write SQL files to zpak
            click.echo(f"\nStep 4: Writing SQL files to zpak...")

            dbc_dir = zpak_path / 'dbc'

            # Handle existing files - only remove the specific files we'll overwrite
            if existing_files:
                for f in existing_files:
                    f.unlink()
                click.echo(f"  Removed {len(existing_files)} existing file(s)")

            # Ensure dbc directory exists
            dbc_dir.mkdir(parents=True, exist_ok=True)

            # Generate per-table SQL files with [BASE,F-XXX]_ prefix
            # BASE first ensures imports sort before custom edits
            total_lines = 0
            for table in tables_with_changes:
                sql = generate_diff_sql(db_conn, table, config.scratch, config.original,
                                        skip_text=skip_text)

                # Bare tag in filenames (lib/task_ids.py): [BASE,ACF- would sort after [ACF- overrides
                sql_filename = f"[BASE,{task_ids.file_tag(task_id)}]_{table}.sql"
                sql_file = dbc_dir / sql_filename
                with open(sql_file, 'w') as f:
                    f.write(f"-- [BASE,{task_id}] {name}: {table}\n")
                    f.write(f"-- Imported by zep dbc import-module - DO NOT EDIT\n")
                    f.write(f"-- To customize, create [{task_ids.file_tag(task_id)}]_{table}.sql with overrides\n\n")
                    f.write(sql)

                line_count = sql.count('\n') + 1
                total_lines += line_count
                click.echo(f"  {sql_filename}: {line_count} lines")

            click.echo(f"\n  Total: {total_lines} lines")

            # Clean up only the tables we imported
            click.echo(f"\nStep 5: Cleaning up...")
            scratch_conn = db_conn.get_connection(config.scratch)
            scratch_cursor = scratch_conn.cursor()
            scratch_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            for table_name in imported_tables:
                scratch_cursor.execute(f"DROP TABLE IF EXISTS `{table_name}`")
            scratch_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            scratch_conn.commit()
            click.echo(click.style(f"  Cleaned up {len(imported_tables)} table(s)", fg='green'))

    except Exception as e:
        click.echo(click.style(f"  Import failed: {e}", fg='red'))
        return False

    # Register feature in registry if task_id provided
    if task_id:
        registry.register_feature(task_id, name)
        registry.save()

    click.echo(click.style(f"\nImport complete!", fg='green'))
    click.echo(f"  Zpak: {zpak_path.relative_to(craft_root)}")
    if task_id:
        click.echo(f"  Feature: {task_id}")
    click.echo(f"  Tables: {', '.join(tables_with_changes)}")
    return True


@dbc_bin.command('import')
@click.option('--name', '-n',
              help='Zpak name (interactive selection if omitted)')
@click.option('--all', '-a', 'import_all', is_flag=True,
              help='Import all zpaks with DBC source files')
@click.option('--priority', '-p', type=int, default=50,
              help='Priority (default: 50, lower = applied first)')
@click.pass_context
def dbc_import_module(ctx, name: Optional[str], import_all: bool, priority: int):
    """Import binary DBC files into an existing zpak.

    Reads configuration from zpak.json:
      - feature_id: Required. Used for output file naming.
      - dbc_source: Optional. Path to DBC files (default: mpq/source-assets/DBFilesClient)

    Examples:
        zep dbc bin import                    # Interactive zpak selection
        zep dbc bin import --name mod-worgoblin   # Import specific zpak
        zep dbc bin import --all              # Re-import all zpaks
    """
    craft_root = ctx.obj['craft_root']

    if import_all:
        # Import all zpaks with DBC source files
        all_zpaks = _discover_zpaks_with_info(craft_root)
        zpaks_with_dbc = [z for z in all_zpaks if z['has_dbc_source'] and z.get('feature_id')]
        if not zpaks_with_dbc:
            raise click.ClickException(
                "No zpaks with DBC source files and feature_id found.\n"
                "DBC files should be in: zpak/mpq/source-assets/DBFilesClient/"
            )

        click.echo(click.style(f"Importing all {len(zpaks_with_dbc)} zpak(s) with DBC sources", bold=True))
        click.echo()

        succeeded = 0
        failed = 0
        skipped = 0
        for zpak_info in zpaks_with_dbc:
            try:
                if _import_single_module(ctx, zpak_info['path'], craft_root):
                    succeeded += 1
                else:
                    skipped += 1
            except Exception as e:
                click.echo(click.style(f"  {zpak_info['name']}: Error - {e}", fg='red'))
                failed += 1
            click.echo()

        click.echo(click.style("=" * 50, bold=True))
        click.echo(f"Results: {succeeded} imported, {skipped} skipped, {failed} failed")
        return

    # Single zpak mode
    if not name:
        try:
            from simple_term_menu import TerminalMenu
        except ImportError:
            raise click.ClickException(
                "Interactive mode requires simple-term-menu.\n"
                "Install with: pip install simple-term-menu\n"
                "Or specify --name directly."
            )

        all_zpaks = _discover_zpaks_with_info(craft_root)
        if not all_zpaks:
            raise click.ClickException("No zpaks found in zpaks/ or external/")

        # Filter to only show zpaks with DBC source files
        zpaks = [z for z in all_zpaks if z['has_dbc_source']]
        if not zpaks:
            raise click.ClickException(
                "No zpaks with DBC files found.\n"
                "DBC files should be in: zpak/mpq/source-assets/DBFilesClient/"
            )

        # Build menu options
        options = []
        for zpak in zpaks:
            options.append(f"  {zpak['name']:<25} {zpak['description']}")

        menu = TerminalMenu(
            options,
            title=f"\n  Select zpak to import DBC files from ({len(zpaks)} with DBC):\n",
            menu_cursor="> ",
            menu_cursor_style=("fg_cyan", "bold"),
            menu_highlight_style=("fg_cyan", "bold"),
            cycle_cursor=True,
            clear_screen=True,
            status_bar="  Navigate | Enter: Select | q: Cancel",
            status_bar_style=("fg_gray",),
        )

        result = menu.show()

        if result is None:
            click.echo("Cancelled.")
            return

        selected_zpak = zpaks[result]
        name = selected_zpak['name']
        zpak_path = selected_zpak['path']

        click.echo(f"\nSelected: {name}")
    else:
        # Find zpak by name
        zpak_path = None
        for base in [craft_root / 'zpaks', craft_root / 'external']:
            candidate = base / name
            if candidate.exists() and (candidate / 'zpak.json').exists():
                zpak_path = candidate
                break

        if not zpak_path:
            raise click.ClickException(f"Zpak '{name}' not found")

    _import_single_module(ctx, zpak_path, craft_root)

dbc_import_module.zpak_filter = 'has_dbc_source'


# =============================================================================
# Export Command
# =============================================================================

@dbc_bin.command('export')
@click.option('--table', '-t', 'table_name',
              help='Export specific table only')
@click.pass_context
def dbc_export(ctx, table_name: Optional[str]):
    """Export DBC database to binary files.

    Uses DBCTool to export the live DBC database to binary .dbc files.

    Examples:
        zep dbc export
        zep dbc export --table spell
    """
    if not DBCTOOL_PATH.exists():
        raise click.ClickException(f"DBCTool not found at {DBCTOOL_PATH}")

    click.echo("Exporting DBC database to binary files...")

    cmd = [str(DBCTOOL_PATH), "export"]
    if table_name:
        cmd.extend(["--name", table_name])

    logger.info(f"Running DBCTool export: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=DBCTOOL_PATH.parent, capture_output=True, text=True)
    log_subprocess(cmd, result.returncode, result.stdout, result.stderr)

    if result.returncode != 0:
        logger.error(f"Export failed: {result.stderr}")
        raise click.ClickException(f"Export failed with code {result.returncode}")

    click.echo(click.style("Export complete", fg='green'))


# =============================================================================
# Init Original Command
# =============================================================================

@dbc_bin.command('init-original')
@click.option('--source', '-s', type=click.Path(exists=True),
              help='Path to vanilla DBC files (default: from config)')
@click.option('--force', '-f', is_flag=True,
              help='Skip confirmation prompt')
@click.pass_context
def dbc_init_original(ctx, source: Optional[str], force: bool):
    """Initialize original_dbc from vanilla DBC files.

    Imports all vanilla DBC files into original_dbc using meta/
    schema (snake_case columns with Loc type expansion).

    This should be run once to set up the baseline database, or when
    switching meta schemas.

    Examples:
        zep dbc init-original
        zep dbc init-original --source /path/to/dbc/files
        zep dbc init-original --force
    """
    import shutil
    import tempfile

    config = get_dbc_config(ctx)

    # Get source path
    if source:
        source_path = Path(source)
    else:
        # Default from DBCTool config
        dbctool_config = DBCTOOL_PATH.parent / "config.json"
        if dbctool_config.exists():
            with open(dbctool_config) as f:
                cfg = json.load(f)
                source_path = Path(cfg.get("paths", {}).get("base", ""))
        else:
            raise click.ClickException("No source specified and no DBCTool config found")

    if not source_path.exists():
        raise click.ClickException(f"Source path not found: {source_path}")

    dbc_files = _list_dbc_files(source_path)
    if not dbc_files:
        raise click.ClickException(f"No .dbc files found in {source_path}")

    click.echo(click.style("Initialize original_dbc", bold=True))
    click.echo(f"  Source: {source_path}")
    click.echo(f"  Target: {config.original}")
    click.echo(f"  DBC files: {len(dbc_files)}")
    click.echo(f"  Meta: meta/ (snake_case)")
    click.echo()

    if not force:
        click.echo(click.style("WARNING: This will DROP and recreate ALL tables in original_dbc!", fg='yellow'))
        if not click.confirm("Continue?"):
            click.echo("Cancelled.")
            return

    if not DBCTOOL_PATH.exists():
        raise click.ClickException(f"DBCTool not found at {DBCTOOL_PATH}")

    # Use meta/ for snake_case columns with Loc type
    meta_dir = DBCTOOL_PATH.parent / "meta"

    # Create config for DBCTool pointing directly at source path
    temp_config = {
        "dbc": {
            "user": config.user,
            "password": config.password,
            "host": config.host,
            "port": str(config.port),
            "name": config.original
        },
        "paths": {
            "base": str(source_path),
            "export": str(source_path.parent),
            "meta": str(meta_dir)
        },
        "options": {"use_versioning": False}
    }

    temp_config_path = CRAFT_ROOT / 'temp_init_config.json'
    with open(temp_config_path, 'w') as f:
        json.dump(temp_config, f, indent=2)

    try:

        # Import each DBC file
        click.echo("Importing DBC files...")
        imported = 0
        failed = 0

        for dbc_file in sorted(dbc_files):
            dbc_name = dbc_file.stem.lower()
            click.echo(f"  {dbc_file.stem}...", nl=False)

            cmd = [str(DBCTOOL_PATH), "import", "-f", "-n", dbc_name, "--config", str(temp_config_path)]
            result = subprocess.run(
                cmd,
                cwd=DBCTOOL_PATH.parent,
                capture_output=True,
                text=True
            )

            # Log full output for debugging
            log_subprocess(cmd, result.returncode, result.stdout, result.stderr)

            if result.returncode == 0:
                imported += 1
                click.echo(click.style(" OK", fg='green'))
            else:
                failed += 1
                logger.error(f"DBCTool import failed for {dbc_name}: {result.stderr}")
                click.echo(click.style(" FAILED", fg='yellow'))

    finally:
        temp_config_path.unlink(missing_ok=True)

    click.echo()
    click.echo(click.style(f"Init complete: {imported} imported, {failed} failed", fg='green' if failed == 0 else 'yellow'))
    click.echo()
    click.echo("Next steps:")
    click.echo("  1. Run 'zep dbc rebuild' to copy original_dbc to dbc/expected_dbc")
    click.echo("  2. zpak SQL files will be applied during rebuild")


# =============================================================================
# TRS Commands (F-201) - md5translate.trs managed as a pseudo-DBC table
# =============================================================================

@dbc.group('trs')
@click.pass_context
def trs(ctx):
    """md5translate.trs (minimap texture table) as a DBC-style table.

    The client's textures/minimap/md5translate.trs is managed like a DBC:
    original_dbc.md5translate holds the stock layer, zpak dbc/ SQL files
    layer modifications, and the PATCH-Z build serializes the live table
    into a complete .trs via the 'trs-generate' preprocessor.
    """
    pass


def _trs_db_name(config, database: str) -> str:
    return {
        'live': config.live,
        'original': config.original,
        'expected': config.expected,
    }[database]


@trs.command('init')
@click.pass_context
def trs_init(ctx):
    """Create the md5translate table in original/live/expected databases."""
    from lib.trs_utils import CREATE_TABLE_SQL, TABLE

    config = get_dbc_config(ctx)
    with DBCConnection(config) as db_conn:
        for database in (config.original, config.live, config.expected):
            conn = db_conn.get_connection(database)
            cur = conn.cursor()
            cur.execute(CREATE_TABLE_SQL)
            conn.commit()
            cur.close()
            click.echo(f"  {database}.{TABLE}: OK")
    click.echo(click.style("TRS table initialized", fg='green'))


@trs.command('import-original')
@click.argument('trs_file', type=click.Path(exists=True))
@click.option('--force', '-f', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
def trs_import_original(ctx, trs_file: str, force: bool):
    """Import a .trs file as the stock layer (original_dbc.md5translate).

    Wipes and reloads the stock layer. Use when a pristine stock client
    trs becomes available, then regenerate whole-file zpak layers with
    'zep dbc trs diff'. Duplicate src lines collapse last-wins (client
    semantics).
    """
    from pathlib import Path as _Path
    from lib.trs_utils import TABLE, parse_trs_file

    config = get_dbc_config(ctx)
    entries = parse_trs_file(_Path(trs_file))
    click.echo(f"Parsed {len(entries)} entries from {trs_file}")

    if not force and not click.confirm(
            f"Replace ALL rows in {config.original}.{TABLE}?"):
        click.echo("Cancelled.")
        return

    with DBCConnection(config) as db_conn:
        conn = db_conn.get_connection(config.original)
        cur = conn.cursor()
        cur.execute(f"DELETE FROM `{TABLE}`")
        cur.executemany(
            f"INSERT INTO `{TABLE}` (`src`, `dst`, `dir`) VALUES (%s, %s, %s)",
            list(entries.values()))
        conn.commit()
        cur.close()
    click.echo(click.style(
        f"Imported {len(entries)} rows into {config.original}.{TABLE}", fg='green'))


@trs.command('diff')
@click.argument('trs_file', type=click.Path(exists=True))
@click.option('--output', '-o', 'output', type=click.Path(), required=True,
              help='Output SQL file (zpak dbc/ path)')
@click.option('--task', '-t', 'task_id', default='ACF-201',
              help='Tracking ID for the header (default: ACF-201)')
@click.pass_context
def trs_diff(ctx, trs_file: str, output: str, task_id: str):
    """Diff a whole .trs file against the stock layer, emit zpak SQL.

    For zpaks that ship a complete md5translate.trs (e.g. Open Azeroth):
    computes file-minus-stock and writes an idempotent DELETE+INSERT SQL
    layer. Entries removed relative to stock are emitted as DELETEs.
    """
    from pathlib import Path as _Path
    from lib.trs_utils import TABLE, parse_trs_file, diff_rows, emit_sql, sql_str

    config = get_dbc_config(ctx)
    file_entries = parse_trs_file(_Path(trs_file))

    base_entries = {}
    with DBCConnection(config) as db_conn:
        conn = db_conn.get_connection(config.original)
        cur = conn.cursor()
        cur.execute(f"SELECT `src`, `dst`, `dir` FROM `{TABLE}`")
        for src, dst, d in cur.fetchall():
            base_entries[src.lower()] = (src, dst, d)
        cur.close()

    changed, removed = diff_rows(file_entries, base_entries)
    header = [
        f"-- [{task_id}] md5translate layer generated by 'zep dbc trs diff' - DO NOT EDIT",
        f"-- Source: {_Path(trs_file).name}",
        f"-- {len(changed)} changed/new entries, {len(removed)} removed vs stock layer",
        f"-- Regenerate after upstream updates: zep dbc trs diff <new.trs> -o <this file>",
        "",
    ]
    sql = emit_sql(changed, header)
    if removed:
        keys = ', '.join(sql_str(s) for s in sorted(removed, key=str.lower))
        sql += f"\n-- Entries removed relative to the stock layer\n"
        sql += f"DELETE FROM `{TABLE}` WHERE `src` IN ({keys});\n"
    _Path(output).write_text(sql)
    click.echo(click.style(
        f"Wrote {output}: {len(changed)} changed/new, {len(removed)} removed",
        fg='green'))


@trs.command('export')
@click.option('--output', '-o', 'output', type=click.Path(), required=True,
              help='Output .trs file path')
@click.option('--database', '-d', 'database',
              type=click.Choice(['live', 'original', 'expected']),
              default='live', help='Source database (default: live)')
@click.pass_context
def trs_export(ctx, output: str, database: str):
    """Serialize the md5translate table into a complete .trs file."""
    from pathlib import Path as _Path
    from lib.trs_utils import export_trs_from_db

    config = get_dbc_config(ctx)
    count = export_trs_from_db(config, _trs_db_name(config, database),
                               _Path(output))
    click.echo(click.style(f"Wrote {output}: {count} entries", fg='green'))
