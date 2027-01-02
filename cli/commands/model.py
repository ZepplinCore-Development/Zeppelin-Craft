"""
M2 model tools for Zeppelin-Craft CLI.

Commands:
    zep model shift <path> --dz -0.5                       Single file
    zep model shift <dir> --race DR --dz -0.5              Bulk by race
    zep model shift <dir> --race DR --scale 0.9 --dz -0.1  Scale + shift
"""

from typing import Dict, List, Tuple
import math
import re
from pathlib import Path

import click

from lib.m2_vertex_shifter import transform_vertices


@click.group()
def model():
    """M2 model tools."""
    pass


@model.command('shift')
@click.argument('path', type=click.Path(exists=True))
@click.option('--dx', '-x', type=float, default=0.0, help='X offset')
@click.option('--dy', '-y', type=float, default=0.0, help='Y offset')
@click.option('--dz', '-z', type=float, default=0.0, help='Z offset')
@click.option('--scale', '-s', type=float, default=1.0, help='Uniform scale factor (e.g. 0.9 = 90%%)')
@click.option('--race', '-r', default=None, help='Race suffix filter (e.g. DR, Hu, Ta)')
@click.option('--gender', '-g', default=None, type=click.Choice(['M', 'F', 'm', 'f'], case_sensitive=False),
              help='Gender filter (M or F)')
@click.option('--no-backup', is_flag=True, help='Skip creating .bak backups')
def model_shift(path, dx, dy, dz, scale, race, gender, no_backup):
    """Shift and scale vertex positions in M2 model files.

    Scale is applied first (around the model centroid), then shift.
    PATH can be a single .m2 file or a directory to process in bulk.
    When targeting a directory, use --race and --gender to filter files.

    \b
    Examples:
        zep model shift helm.m2 --dz -0.5
        zep model shift helm.m2 --scale 0.9
        zep model shift helm.m2 --scale 0.9 --dz -0.1
        zep model shift ./HEAD/ --race DR --scale 0.85 --dz -0.15
    """
    if dx == 0.0 and dy == 0.0 and dz == 0.0 and scale == 1.0:
        raise click.ClickException("Nothing to do — provide at least one of --dx, --dy, --dz, --scale")

    target = Path(path)

    if target.is_file():
        _process_file(target, dx, dy, dz, scale, not no_backup)
    elif target.is_dir():
        _process_directory(target, dx, dy, dz, scale, race, gender, not no_backup)
    else:
        raise click.ClickException(f"Path is neither a file nor directory: {target}")


@model.command('helm-fit')
@click.argument('helms', nargs=-1, required=True)
@click.option('--zpak', 'zpak_name', default='zep-legacy', show_default=True,
              help='Zpak whose source-assets hold the target-race copies and model_transforms.json')
@click.option('--donor', default='TR', show_default=True, help='Race the HD model was made for')
@click.option('--target', default='DR', show_default=True, help='Race the copy is fitted to')
@click.option('--rebase', is_flag=True,
              help='First replace the zpak copy (M2 + 00.SKIN, source and parsed) with the shipped donor model')
@click.option('--min-scale', default=0.95, show_default=True, type=float)
@click.option('--max-scale', default=1.10, show_default=True, type=float)
@click.option('--write', is_flag=True, help='Write the recipes into model_transforms.json (else dry run)')
def model_helm_fit(helms, zpak_name, donor, target, rebase, min_scale, max_scale, write):
    """ACI-136: fit HD helms copied from one race onto another race's head.

    For each HELM stem (e.g. HELM_PLATE_D_04) and gender, the shift and scale come from
    the STOCK client: how far its stock target-race model (…_DRM.M2) sits from its stock
    donor-race model (…_TRM.M2). That move is replayed on the HD copy through a
    model_transforms.json recipe (dx/dz/scale + base_sha256/result_sha256), so the
    committed recipe ships, never a hand-edited binary.

    \b
    Traps:
      - The zpak copy must BE the HD donor model: --rebase copies the shipped donor
        (M2 + 00.SKIN) over it first. The skin must travel with the M2.
      - Scale is the median per-axis ratio, clamped: stock Draenei helms are re-authored
        and single axes swing 0.5-2.2x.
      - Ship with a PATCH-Z build (model-transforms preprocessor), and read the result
        back from the built MPQ.

    \b
    Example:
      zep model helm-fit HELM_PLATE_D_04 HELM_ROBE_RAIDMAGE_B_01 --rebase --write
    """
    import json as _json
    import shutil
    from lib.helm_race_fit import HEAD, StockReader, fit, result_hash, sha256

    root = Path(__file__).resolve().parents[2] / 'zpaks' / zpak_name
    src_dir = root / 'mpq' / 'source-assets' / 'ITEM' / 'OBJECTCOMPONENTS' / 'HEAD'
    parsed_dir = root / 'mpq' / 'parsed-assets' / 'ITEM' / 'OBJECTCOMPONENTS' / 'HEAD'
    tf = root / 'model_transforms.json'
    recipes = _json.loads(tf.read_text()) if tf.exists() else {}
    stock = StockReader()

    for helm in helms:
        helm = helm.upper()
        for g in 'MF':
            name = f'{helm}_{target}{g}'
            m2 = src_dir / f'{name}.M2'
            if rebase:
                for ext in ('.M2', '00.SKIN'):
                    data = stock.read(f'{HEAD}{helm}_{donor}{g}{ext}', stock=False)
                    if data is None:
                        raise click.ClickException(f'shipped {helm}_{donor}{g}{ext} not found')
                    for d in (src_dir, parsed_dir):
                        p = d / f'{name}{ext}'
                        if write and (not p.exists() or p.read_bytes() != data):
                            d.mkdir(parents=True, exist_ok=True)
                            p.write_bytes(data)
                            click.echo(f'  rebased {p.relative_to(root)}')
            if not m2.exists():
                raise click.ClickException(f'missing {m2}')
            rec = fit(stock, helm, g, m2.read_bytes(), donor, target, min_scale, max_scale)
            click.echo(f'{name:36s} dx={rec["dx"]:+.4f} dz={rec["dz"]:+.4f} scale={rec["scale"]:.4f}  '
                       f'stock delta={rec["stock_delta"]} ratios={rec["ratios"]}')
            if write:
                recipes[f'ITEM/OBJECTCOMPONENTS/HEAD/{name}.M2'] = {
                    'note': f'ACI-136 fit from stock {helm}_{donor}{g} -> {target}{g} (zep model helm-fit)',
                    'dx': rec['dx'], 'dy': 0.0, 'dz': rec['dz'], 'scale': rec['scale'],
                    'base_sha256': sha256(m2), 'result_sha256': result_hash(m2, rec),
                }
    if write:
        tf.write_text(_json.dumps(dict(sorted(recipes.items())), indent=2) + '\n')
        click.echo(f'wrote {tf.relative_to(root.parents[1])}')


def _match_race_gender(filename: str, race: str | None, gender: str | None) -> bool:
    """Check if an M2 filename matches the race/gender filter.

    Handles patterns like:
        Helm_Plate_D_04_DrM.M2   (race+gender joined)
        Helm_Plate_D_04_Dr_M.M2  (race_gender separated)
    """
    stem = Path(filename).stem  # e.g. "Helm_Plate_D_04_DrM"

    if race is None:
        return True

    suffix = race.upper()
    if gender:
        suffix += gender.upper()

    # Pattern 1: *_{race}{gender}  (e.g. _DRM)
    # Pattern 2: *_{race}_{gender} (e.g. _DR_M)
    pat_joined = re.compile(r'_' + re.escape(suffix) + r'$', re.IGNORECASE)
    if pat_joined.search(stem):
        return True

    if gender:
        pat_sep = re.compile(
            r'_' + re.escape(race) + r'_' + re.escape(gender) + r'$',
            re.IGNORECASE,
        )
        if pat_sep.search(stem):
            return True

    # If only race specified (no gender), match both genders
    if not gender:
        pat_any = re.compile(r'_' + re.escape(race) + r'[MF]$', re.IGNORECASE)
        if pat_any.search(stem):
            return True
        pat_any_sep = re.compile(r'_' + re.escape(race) + r'_[MF]$', re.IGNORECASE)
        if pat_any_sep.search(stem):
            return True

    return False


def _invalidate_parsed(m2_path: Path):
    """Remove the corresponding file from parsed-assets so the next build picks up the change.

    source-assets/X/Y/file.M2  ->  parsed-assets/X/Y/FILE.M2  (uppercased by staging)
    """
    parts = m2_path.parts
    try:
        idx = parts.index('source-assets')
    except ValueError:
        return  # not inside a zpak source-assets tree

    parsed_dir = Path(*parts[:idx]) / 'parsed-assets'
    # parsed-assets normalises to uppercase path components
    rel = Path(*parts[idx + 1:])
    parsed_file = parsed_dir / Path(str(rel).upper())

    if parsed_file.exists():
        parsed_file.unlink()
        click.echo(f"       Cleared parsed cache: {parsed_file.name}")


def _format_transform(dx, dy, dz, scale):
    """Build a human-readable description of the transform."""
    parts = []
    if scale != 1.0:
        parts.append(f"scale={scale:.4f}")
    if dx != 0.0:
        parts.append(f"DX={dx:+.4f}")
    if dy != 0.0:
        parts.append(f"DY={dy:+.4f}")
    if dz != 0.0:
        parts.append(f"DZ={dz:+.4f}")
    return ', '.join(parts)


def _process_file(m2_path: Path, dx: float, dy: float, dz: float,
                  scale: float, backup: bool):
    """Transform a single M2 file and print result."""
    try:
        n = transform_vertices(m2_path, dx, dy, dz, scale=scale, backup=backup)
        click.echo(f"  {click.style('OK', fg='green')}  {m2_path.name}  ({n} vertices)")
        _invalidate_parsed(m2_path)
    except Exception as e:
        click.echo(f"  {click.style('ERR', fg='red')}  {m2_path.name}  ({e})")


def _process_directory(target: Path, dx: float, dy: float, dz: float,
                       scale: float, race: str | None, gender: str | None, backup: bool):
    """Transform all matching M2 files in a directory."""
    m2_files = sorted(target.rglob('*.[mM]2'))

    if race or gender:
        m2_files = [f for f in m2_files if _match_race_gender(f.name, race, gender)]

    if not m2_files:
        filter_desc = ""
        if race:
            filter_desc += f" race={race}"
        if gender:
            filter_desc += f" gender={gender}"
        raise click.ClickException(f"No M2 files found in {target}{filter_desc}")

    desc = _format_transform(dx, dy, dz, scale)
    click.echo(f"Transforming {len(m2_files)} file(s)  {desc}")
    click.echo()

    ok = 0
    for m2 in m2_files:
        try:
            n = transform_vertices(m2, dx, dy, dz, scale=scale, backup=backup)
            click.echo(f"  {click.style('OK', fg='green')}  {m2.name}  ({n} verts)")
            _invalidate_parsed(m2)
            ok += 1
        except Exception as e:
            click.echo(f"  {click.style('ERR', fg='red')}  {m2.name}  ({e})")

    click.echo()
    click.echo(f"Done — {ok}/{len(m2_files)} files transformed")


@model.command('sources')
@click.option('--display', '-d', 'display_ids', type=int, multiple=True,
              help='Show the per-source breakdown for these display ids')
@click.option('--flag', '-f', 'flag_filter', default=None,
              help='List displays carrying this flag (e.g. orphan-texture, fewer-emitters)')
@click.option('--enabled-only', is_flag=True, help='Ignore disabled zpaks')
@click.option('--limit', '-n', type=int, default=25, help='Rows to list for --flag')
@click.option('--deploy-viewer', is_flag=True,
              help='Stage the picker page + files into nginx/wow/modelviewer/')
@click.option('--scope', type=click.Choice(['flagged', 'spawned', 'all']), default='spawned',
              help='Displays to stage: every spawned decision (default), only flagged ones, or all decisions; '
                   'playable-race displays are always included')
@click.pass_context
def model_sources(ctx, display_ids, flag_filter, enabled_only, limit, deploy_viewer, scope):
    """F-216 prototype: compare each creature display across model sources.

    Resolves every CreatureDisplayInfo row per source (stock, each zpak on its
    own over stock, and the effective build) and decodes the M2 each would
    ship. Conflicts are keyed on the display, so a pack that repoints a display
    to a new path is caught as well as one that overwrites a file in place.

    Full report: logs/model_sources_scan.json

    Examples:
        zep model sources
        zep model sources -d 2346 -d 14554
        zep model sources -f orphan-texture -n 50
    """
    import json
    from collections import Counter
    from lib.model_sources import run_scan, report_json

    if deploy_viewer:
        raise click.ClickException('the display-based picker is retired - use `zep model viewer` '
                                   '(the layered picker, served at /modelviewer/)')
    craft_root = ctx.obj['craft_root']
    logs = craft_root.parent / 'logs'
    click.echo('  Scanning model sources...')
    result = run_scan(craft_root, logs / 'model_sources_cache.pkl', include_disabled=not enabled_only)
    displays = result['displays']
    out = logs / 'model_sources_scan.json'
    out.write_text(json.dumps(report_json(result), indent=1))

    for name, stmts in result.get('unparsed', {}).items():
        click.echo(click.style(f"  WARNING {name}: {len(stmts)} DBC statement(s) not applied, e.g. {stmts[0]}",
                               fg='yellow'))

    if display_ids:
        for did in display_ids:
            _print_display(did, displays.get(did))
        return

    if flag_filter:
        rows = []
        for did, d in displays.items():
            hit = [n for n, r in [('effective', d['effective']), *d['sources'].items()]
                   if r and flag_filter in r.flags]
            if hit:
                rows.append((did, d, hit))
        click.echo(f"\n  {len(rows)} displays with '{flag_filter}'\n")
        for did, d, hit in rows[:limit]:
            path = d['effective'].model_path if d['effective'] else '?'
            click.echo(f"  {did:>7}  {path:<60} {', '.join(hit)}")
        click.echo(f"\n  Report: {out}\n")
        return

    hits, misses = result['cache']
    conflicts = [d for d in displays.values() if d['conflict']]
    click.echo()
    click.echo(click.style('  Model Source Scan (F-216 prototype)', bold=True))
    click.echo(f"  {len(displays):,} displays touched by a zpak; "
               f"{len(conflicts):,} where zpaks disagree; M2 decodes {misses:,} new / {hits:,} cached")
    click.echo()
    click.echo(f"  {'source':<28}{'on':<4}{'pri':>5} {'patch':<9}{'displays':>9}{'conflict':>9}  author")
    for s in result['sources']:
        n = sum(1 for d in displays.values() if s.name in d['sources'])
        c = sum(1 for d in conflicts if s.name in d['sources'])
        if not n:
            continue
        click.echo(f"  {s.name:<28}{'y' if s.enabled else '-':<4}{s.priority:>5} {s.client_patch:<9}"
                   f"{n:>9}{c:>9}  {s.author}")

    eff_flags = Counter(f for d in displays.values() if d['effective'] for f in d['effective'].flags)
    click.echo('\n  Flags on what the build ships now (effective):')
    for f, n in eff_flags.most_common():
        click.echo(f"    {f:<20}{n:>6}")
    better = sum(1 for d in displays.values()
                 if d['effective'] and 'fewer-emitters' in d['effective'].flags)
    click.echo(f"\n  {better} shipped displays have a version with more emitters in another source "
               f"(zep model sources -f fewer-emitters)")
    click.echo(f"  Report: {out}\n")


def _print_display(did, d):
    if d is None:
        click.echo(f"\n  {did}: no zpak touches this display\n")
        return
    click.echo(click.style(f"\n  Display {did}", bold=True)
               + ('  [CONFLICT]' if d['conflict'] else '')
               + (f"  retail FDID {d['retail_fdid']}" if d['retail_fdid'] else ''))
    rows = [('stock', d['stock']), *d['sources'].items(), ('effective', d['effective'])]
    for name, r in rows:
        if r is None:
            continue
        m = r.m2
        stats = (f"v{m.version} {m.size/1048576:5.2f}MB bones={m.bones} views={m.views} "
                 f"part={m.particles} rib={m.ribbons} sha={m.sha256[:8]}") if m else 'no file'
        click.echo(f"    {name:<26} {r.model_path}")
        click.echo(f"    {'':<26} model {r.model_id}, from {r.origin or '-'}; skins {[s for s in r.skins if s]}")
        click.echo(f"    {'':<26} {stats}")
        if m and m.orphan_textures():
            click.echo(f"    {'':<26} orphan: {', '.join(m.orphan_textures())}")
        if r.flags:
            click.echo(click.style(f"    {'':<26} flags: {', '.join(r.flags)}", fg='yellow'))
    click.echo()


def _write_new_display_model_info(craft_root: Path, layer_choices: dict) -> None:
    """Write and report the created displays' creature_model_info SQL (hd_curate, ACI-407)."""
    from commands.sql import run_mysql_query
    from lib import hd_curate as hc
    r = hc.write_new_display_model_info(craft_root / 'zpaks' / hc.CURATED_ZPAK, layer_choices.get('custom') or {},
                                        run_mysql_query)
    click.echo(f"    created displays: {len(r['rows'])} creature_model_info row(s) -> sql/{r['path'].name}")
    if r['unshipped']:
        click.echo(f"      not in dbc/ yet, no row written: {', '.join(map(str, r['unshipped']))}")
    if r['no_source']:
        click.echo(f"      no source row to copy, human-sized defaults used - check bounding radius / combat reach: "
                   f"{', '.join(map(str, r['no_source']))}")


@model.command('curate')
@click.option('--apply', 'do_apply', is_flag=True,
              help='Write zpaks/zep-hd-curated (parsed-assets, dbc/, sql/, curate_manifest.json)')
@click.option('--choices', 'choices_path', type=click.Path(exists=True, dir_okay=False), default=None,
              help='A v1 model_choices.json to resolve the old way (default: the picker\'s choices/layers.json)')
@click.option('--model-info', 'model_info', is_flag=True,
              help='Only write the creature_model_info SQL of the displays created in the picker (after a delta ship)')
@click.pass_context
def model_curate(ctx, do_apply, choices_path, model_info):
    """F-216: resolve the curated HD collection from the model-viewer choices.

    Every path a pure HD pack ships today keeps today's winner unless a choice
    says otherwise; each choice ships exactly what its pack serves for that
    display (stock for what the pack lacks). OA and mod-worgoblin keep shipping
    as their own zpaks. Without --apply this is a dry run: counts, collisions,
    and the picker's conflict list (data/curate_conflicts.json) are refreshed.

    The starting point is what PATCH-Q ships today (curate_manifest.json, parsed-assets, dbc/[F-216]_*.sql), so
    manifest deltas and hand fixes survive (ACI-395). Only an explicit pick, a display edit, a recorded fix, or
    a file those need changes anything; nothing is taken from a pack because it is new or larger. Taking a pick
    away therefore keeps the file it shipped: pick stock (or another option) to undo it. Hand-written
    [I-nnn] SQL in the zpak is never touched. READ THE DIFF of a dry run (logs/hd_curate_diff.json) before --apply.

    A display created in the picker also needs a server creature_model_info row, or a creature that
    uses it does not load (.morph does not need it, so a morph test hides the gap). --apply writes it to
    zep-hd-curated/sql; when the new rows were spliced into dbc/ as a delta instead, run --model-info
    after the splice. Then rebuild / export the DBC, `zep world sql changed`, and restart.

    \b
    Examples:
        zep model curate              # dry run + refresh picker conflicts
        zep model curate --apply      # write zep-hd-curated
        zep model curate --model-info # only the created displays' creature_model_info SQL (seconds)
    """
    import json
    import time
    from lib import hd_curate as hc, hd_curate_dbc as hd
    from lib.model_sources import run_scan, scan_gobjects, scan_items

    t0 = time.time()
    craft_root = ctx.obj['craft_root']
    logs = craft_root.parent / 'logs'
    viewer = craft_root.parent / 'nginx' / 'wow' / 'modelviewer'
    # the picker's choices are choices/layers.json (v2). The v1 model_choices.json is read only when
    # passed with --choices (I-478: a leftover v1 file was read for a diagnosis and showed no picks)
    layers_path = viewer / 'choices' / 'layers.json'
    if model_info:
        if do_apply or choices_path:
            raise click.ClickException('--model-info runs on its own')
        _write_new_display_model_info(craft_root, json.loads(layers_path.read_text()))
        return
    choices = {}
    if choices_path:
        choices = json.loads(Path(choices_path).read_text())['choices']
        click.echo(f'  {len(choices):,} v1 choices from {choices_path}')
    elif not layers_path.exists():
        raise click.ClickException(f'no picker choices at {layers_path} - run `zep model viewer` first')

    click.echo('  Scanning sources (all packs, incl. disabled) ...')
    cache = logs / 'model_sources_cache.pkl'
    result = run_scan(craft_root, cache, include_disabled=True)
    result['displays'] = {**result['displays'], **scan_gobjects(result, cache), **scan_items(result, cache)}

    zpaks = hc.apply_supersession(hc.discover(craft_root))
    if layers_path.exists() and not choices_path:
        # F-216 layered choices: mesh -> texture -> bake (lib/hd_curate_v2.py)
        import pickle
        from lib import hd_curate_v2 as hc2
        ixp = logs / 'asset_index.pkl'
        if not ixp.exists():
            raise click.ClickException('no asset index - run `zep model viewer` first')
        ix = pickle.loads(ixp.read_bytes())
        ix.hash.__init__()
        layers = hd.Layers(craft_root)
        lc = json.loads(layers_path.read_text())
        click.echo(f"  layered choices: {len(lc.get('mesh') or {}):,} mesh, {len(lc.get('texture') or {}):,} texture, "
                   f"{len(lc.get('custom') or {}):,} custom")
        # Retail picks: convert those models now (download + WXL conversion), only these
        retail_picks = [p for p, c in (lc.get('mesh') or {}).items()
                        if c.get('option') == 'retail' or 'retail' in (c.get('sources') or [])]
        if retail_picks:
            if not hasattr(ix, 'retail'):
                ix.retail = {}
            from lib import retail as rt
            rmap = rt.remasters(*result['effective_dbc'], retail_picks)
            for p in sorted(set(retail_picks) - set(rmap)):
                click.echo(f'  retail: {p} has no single remaster any more - pick dropped, put back up for review')
            n = ix.add_retail(retail_picks, log=click.echo, fdids=rmap)
            click.echo(f'  retail: {n}/{len(retail_picks)} picked models converted the WXL way')
        ix.pack_refs(result)
        # what ships today is the starting point: only picks, edits, recipes and what they need change it (ACI-395)
        zdir = craft_root / 'zpaks' / hc.CURATED_ZPAK
        live = hc.live_manifest(zdir)
        res = hc2.resolve(result, ix, lc, zpaks, layers, log=click.echo, live=live)
        manifest, rep = res['manifest'], res['report']
        sql = hd.curated_sql(layers, res['wanted_rows'], zdir / 'dbc', keep_live=bool(live))
        click.echo(f"  files: {rep['files']:,} ({rep['meshes']:,} mesh assets, {rep['retail_meshes']:,} retail; "
                   f"{rep['textures']:,} textures; {rep['bakes']:,} NPC bakes, {rep['bakes_changed']:,} changed); "
                   f"{rep['dropped']:,} dropped to OA/worgoblin/ours, {rep['stock_copies']:,} stock copies")
        click.echo(f"  unresolved: {len(rep['textures_unresolved']):,} textures with no compatible option, "
                   f"{len(rep['bake_no_compatible']):,} displays with no compatible bake (kept as today)")
        click.echo(f"  dbc: {rep['rows']:,} rows -> {sum(map(len, sql.values())):,} stock-diff statements")
        za, zy = rep.get('zone_art') or [], rep.get('zpak_yield') or {}
        nq = sum(1 for z in za if z['ships'].startswith('PATCH-Q'))
        click.echo(f"  zpak overrides: {len(za):,} paths where our zpak's own art meets a PATCH-Q file ({len(za) - nq:,} ours, "
                   f"{nq:,} PATCH-Q by pick; decide on the picker's texture cards); "
                   f"{sum(map(len, zy.values())):,} zpak copies yield to PATCH-Q"
                   + (f" ({', '.join(f'{z} {len(v)}' for z, v in sorted(zy.items()))})" if zy else ''))
        (logs / 'hd_curate_report.json').write_text(json.dumps(rep, indent=1, default=str))
        df = {**hc.diff_live(manifest, live, sql, zdir / 'dbc'), 'why': res['why']}
        (logs / 'hd_curate_diff.json').write_text(json.dumps(df, indent=1))
        click.echo(f"  against what ships today: {len(df['new']):,} new files, {len(df['changed']):,} changed, {len(df['gone']):,} gone; "
                   + (', '.join(f"{t} -{len(v['removed'])} +{len(v['added'])}" for t, v in df['sql'].items()) or 'no DBC row changes')
                   + f"  (list: {logs / 'hd_curate_diff.json'})")
        if not do_apply:
            if rep.get('new_displays'):
                click.echo(f"  created displays: {', '.join(map(str, rep['new_displays']))} (shipping them as a dbc/ delta? "
                           'then also run `zep model curate --model-info`)')
            click.echo(f'  dry run ({time.time() - t0:.0f}s). Re-run with --apply to write {hc.CURATED_ZPAK}.')
            return
        zdir = craft_root / 'zpaks' / hc.CURATED_ZPAK
        st = hc.sync_parsed(manifest, zdir, log=click.echo)
        click.echo(f"    parsed-assets: {st['copied']:,} copied, {st['kept']:,} unchanged, {st['removed']:,} removed")
        ds = hc.write_dbc_sql(craft_root, zdir, sql)
        click.echo(f"    dbc: {ds['override_statements']:,} stock-diff statements + {ds['dbc_files_copied']} [I-xxx] fix files; "
                   f"sql: {ds['sql_files_copied']} files")
        _write_new_display_model_info(craft_root, lc)
        mf = hc.write_manifest(manifest, zdir, {'layers': True, 'files': len(manifest),
                                                 'generated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        click.echo(f'    manifest: {mf}')
        yf = hc.write_yield(zy, zdir)
        click.echo(f'    zpak yield: {yf} (zep build patch-mpq leaves these copies out of their patch)')
        if rep.get('outfits') or any(f.name.startswith('custom_') for f in (craft_root / 'zpaks' / 'zep-npc-wardrobe' / 'outfits').glob('*.json')):
            from lib.hd_curate_outfits import write_manifests
            from commands.sql import run_mysql_query
            ok, rows = run_mysql_query('SELECT CreatureID, CreatureDisplayID FROM creature_template_model ORDER BY CreatureID, Idx')
            cm: Dict = {}
            for line in (rows.splitlines()[1:] if ok else []):
                e, d = line.split('\t')
                cm.setdefault(int(e), []).append(int(d))
            wr, notes = write_manifests(rep.get('outfits') or {}, lc.get('custom') or {}, result, cm,
                                        craft_root / 'zpaks' / 'zep-npc-wardrobe' / 'outfits')
            click.echo(f"    outfits: {len(rep.get('outfits') or {})} customised display(s); manifests written: {', '.join(wr) or 'none'}")
            for n in notes:
                click.echo(f'      {n}')
            if wr:
                click.echo('    next: `zep wardrobe build` (imports items, composites the bakes, emits the display rows)')
        click.echo(f'  done ({time.time() - t0:.0f}s). The zpak stays DISABLED until the switch-over.')
        return
    win = hc.winners(zpaks)
    base = hc.base_manifest(win)
    rest = hc.winners_excluding(zpaks, hc.COMMUNITY)
    ov = hc.overlay(result, choices, base, rest)
    manifest = ov['manifest']
    click.echo(f"  files: base {len(base):,} (today's PATCH-Q winners) -> curated {len(manifest):,}; "
               f"{ov['from_choice']:,} from choices, {ov['dropped']:,} dropped to OA/worgoblin/ours, "
               f"{ov['stock_copies']:,} stock copies; {len(ov['collisions']):,} file collisions")

    layers = hd.Layers(craft_root)
    needs = hd.row_needs(result, choices, layers)
    wanted, dbc_coll = hd.resolve_rows(needs, layers)
    sql = hd.curated_sql(layers, wanted, craft_root / 'zpaks' / hc.CURATED_ZPAK / 'dbc')
    click.echo(f"  dbc: {len(needs):,} rows the picks depend on; stock -> curated = "
               f"{sum(map(len, sql.values())):,} statements over {sum(1 for v in sql.values() if v)} tables; "
               f"{len(dbc_coll):,} row collisions")

    # collisions -> report + the picker's conflict chip
    report = {'files': ov['collisions'], 'dbc': dbc_coll, 'unresolved': ov['unresolved']}
    (logs / 'hd_curate_report.json').write_text(json.dumps(report, indent=1))
    pc = hc.conflicts_by_display(ov['collisions'])
    for c in dbc_coll:
        for src, dids in c['displays'].items():
            others = ', '.join(f'{s2} ({len(d2)} displays)' for s2, d2 in c['displays'].items() if s2 != src)
            for did in dids:
                lst = pc.setdefault(did, [])
                msg = f"{c['table']} row {c['key']}: your pick ({src}) shares this row with {others}"
                if msg not in lst and len(lst) < 12:
                    lst.append(msg)
    (viewer / 'data').mkdir(parents=True, exist_ok=True)
    (viewer / 'data' / 'curate_conflicts.json').write_text(json.dumps(pc, separators=(',', ':')))
    click.echo(f'  report: {logs / "hd_curate_report.json"}; picker conflicts for {len(pc):,} displays')

    if not do_apply:
        click.echo(f'  dry run ({time.time() - t0:.0f}s). Re-run with --apply to write {hc.CURATED_ZPAK}.')
        return
    zdir = craft_root / 'zpaks' / hc.CURATED_ZPAK
    if not (zdir / 'zpak.json').is_file():
        raise click.ClickException(f'{zdir} missing - create it with `zep zpak create {hc.CURATED_ZPAK} -t mpq`')
    click.echo(f'  Writing {zdir} ...')
    st = hc.sync_parsed(manifest, zdir, log=click.echo)
    click.echo(f"    parsed-assets: {st['copied']:,} copied, {st['kept']:,} unchanged, {st['removed']:,} removed")
    ds = hc.write_dbc_sql(craft_root, zdir, sql)
    click.echo(f"    dbc: {ds['override_statements']:,} stock-diff statements + {ds['dbc_files_copied']} [I-xxx] fix files; "
               f"sql: {ds['sql_files_copied']} files")
    mf = hc.write_manifest(manifest, zdir, {'choices': len(choices), 'files': len(manifest),
                                             'generated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
    click.echo(f'    manifest: {mf}')
    click.echo(f'  done ({time.time() - t0:.0f}s). The zpak stays DISABLED until the switch-over.')


# a creature_template_model row the game can actually show: Probability is a weight among the creature's
# rows, so a 0 next to a weighted sibling never appears (Underbog Lord 17734: 17758 at 1, 12293 at 0 - he
# is not a Landslide-display creature). A single row, or a creature with no weights at all, still counts.
_SHOWN_CTM = ("(ctm.Probability > 0 OR NOT EXISTS (SELECT 1 FROM creature_template_model x "
              "WHERE x.CreatureID = ctm.CreatureID AND x.Idx <> ctm.Idx AND x.Probability > 0))")


def _mount_riders() -> Dict[int, List[Tuple[str, int]]]:
    """F-220: {mount display: [(creature name, rider display)]} - creature X shows display R and rides
    mount M (creature_template_addon.mount, or a spawn's creature_addon.mount), so the picker's Rider
    toggle on M can seat R itself instead of a generic race body."""
    from commands.sql import run_mysql_query
    ok, rows = run_mysql_query(
        "SELECT a.mount, ct.name, ctm.CreatureDisplayID FROM creature_template_addon a "
        "JOIN creature_template ct ON ct.entry = a.entry JOIN creature_template_model ctm ON ctm.CreatureID = a.entry "
        "WHERE a.mount > 0 AND " + _SHOWN_CTM + " UNION "
        "SELECT a.mount, ct.name, ctm.CreatureDisplayID FROM creature_addon a JOIN creature c ON c.guid = a.guid "
        "JOIN creature_template ct ON ct.entry = c.id JOIN creature_template_model ctm ON ctm.CreatureID = c.id "
        "WHERE a.mount > 0 AND " + _SHOWN_CTM)
    out: Dict[int, List[Tuple[str, int]]] = {}
    for line in (rows.splitlines()[1:] if ok else []):
        mount, name, rider = line.split('\t')
        if (name, int(rider)) not in out.setdefault(int(mount), []):
            out[int(mount)].append((name, int(rider)))
    return out


def _world_context():
    """Creature names per display and the weapons the most-spawned creature carries."""
    from commands.sql import run_mysql_query
    ok, rows = run_mysql_query(
        "SELECT ctm.CreatureDisplayID, ct.name FROM creature_template_model ctm "
        "JOIN creature_template ct ON ct.entry = ctm.CreatureID WHERE " + _SHOWN_CTM)
    if not ok:
        raise click.ClickException(f'creature lookup failed: {rows}')
    names: Dict = {}
    for line in rows.splitlines()[1:]:
        did, name = line.split('\t')
        names.setdefault(int(did), []).append(name)
    # displays NPCs ride (addon mount, F-220): named after the rider, so a search for the creature finds its mount
    ok, m_rows = run_mysql_query(
        "SELECT a.mount, ct.name FROM creature_template_addon a JOIN creature_template ct ON ct.entry = a.entry "
        "WHERE a.mount > 0 UNION SELECT a.mount, ct.name FROM creature_addon a JOIN creature c ON c.guid = a.guid "
        "JOIN creature_template ct ON ct.entry = c.id WHERE a.mount > 0")
    for line in (m_rows.splitlines()[1:] if ok else []):
        did, name = line.split('\t')
        if f'{name} (mount)' not in names.setdefault(int(did), []):
            names[int(did)].append(f'{name} (mount)')
    ok, eq_rows = run_mysql_query(
        "SELECT ctm.CreatureDisplayID, ct.name, (SELECT COUNT(*) FROM creature c WHERE c.id = ct.entry) AS n, "
        "COALESCE(i1.displayid, 0), COALESCE(i1.class, 0), COALESCE(i1.subclass, 0), "
        "COALESCE(i2.displayid, 0), COALESCE(i2.class, 0), COALESCE(i2.subclass, 0) "
        "FROM creature_template_model ctm JOIN creature_template ct ON ct.entry = ctm.CreatureID "
        "JOIN creature_equip_template e ON e.CreatureID = ct.entry AND e.ID = 1 "
        "LEFT JOIN item_template i1 ON i1.entry = e.ItemID1 LEFT JOIN item_template i2 ON i2.entry = e.ItemID2 "
        "WHERE (e.ItemID1 <> 0 OR e.ItemID2 <> 0) AND " + _SHOWN_CTM)
    equipment, best = {}, {}
    if ok:
        for line in eq_rows.splitlines()[1:]:
            did, name, n, d1, c1, s1, d2, c2, s2 = line.split('\t')
            did, n = int(did), int(n)
            if did in best and best[did] >= n:
                continue
            best[did] = n
            items = []
            if int(d1):
                items.append({'hand': 'main', 'display': int(d1), 'class': int(c1), 'subclass': int(s1)})
            if int(d2):
                items.append({'hand': 'off', 'display': int(d2), 'class': int(c2), 'subclass': int(s2)})
            equipment[did] = {'creature': name, 'items': items}
    ok, it_rows = run_mysql_query('SELECT displayid, name FROM item_template WHERE displayid <> 0')
    idi_names: Dict = {}
    if ok:
        for line in it_rows.splitlines()[1:]:
            idid, _, iname = line.partition('\t')
            if idid.isdigit():
                idi_names.setdefault(int(idid), []).append(iname)
    return names, equipment, idi_names


def migrate_v1_choices(result: dict, ix, v1: Dict[str, dict]) -> Dict[str, dict]:
    """v1 display choices -> layer-1 mesh picks: each display's chosen source -> the
    mesh option that source serves for the display's model (majority per mesh)."""
    import collections
    import time
    votes = collections.defaultdict(collections.Counter)
    for did_s, c in v1.items():
        src = c.get('source')
        d = result['displays'].get(int(did_s) if did_s.isdigit() else did_s)
        if not d:
            continue
        r = d['stock'] if src == 'stock' else d['sources'].get(src)
        if not r or not r.model_path:
            continue
        for p in d.get('members') or [r.model_path]:
            a = ix.meshes.get(p)
            if a and len(a.options) > 1:
                o = a.option_of(src) or a.option_of('stock')
                if o:
                    votes[p][o.key] += 1
    out = {}
    at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    for p, cnt in votes.items():
        key = cnt.most_common(1)[0][0]
        opts = {o.key: o.sources for o in ix.meshes[p].options}
        out[p] = {'option': key, 'sources': opts[key], 'options': opts, 'at': at, 'migrated': 'v1 display choices'}
    return out


@model.command('strip-rider')
@click.argument('model_path')
@click.argument('out_path')
@click.option('--rider-texture', '-t', multiple=True, required=True,
              help="The rider's skin texture stem (e.g. terongorefiend1): finds the rider's skeleton branch")
@click.option('--zpak', default='zep-mounted-npcs', show_default=True)
def model_strip_rider(model_path, out_path, rider_texture, zpak):
    """F-220: cut the riderless mount out of a fused rider model.

    MODEL_PATH is the stock client path (creature/terongorefiend_mounted/terongorefiend_mounted.m2),
    OUT_PATH the new model's client path (Creature/TeronGorefiend_Mounted/TeronGorefiend_Horse.m2),
    written to <zpak>/mpq/source-assets with its NN.skin files. Ship it with a creaturemodeldata row.
    """
    import pickle
    from pathlib import Path
    from lib.strip_rider import strip_files
    from lib.asset_index import AssetIndex  # noqa: F401  (unpickling)
    craft = Path(__file__).resolve().parent.parent.parent
    ix = pickle.loads((craft.parent / 'logs' / 'asset_index.pkl').read_bytes())
    src = ix.stock.get(model_path.lower())
    if src is None:
        raise click.ClickException(f'{model_path}: not a stock client file')
    out = craft / 'zpaks' / zpak / 'mpq' / 'source-assets' / out_path
    rep = strip_files(Path(src), out, {t.lower() for t in rider_texture})
    click.echo(f'  {out_path}: rider branch {rep["rider_branch"]}, batches removed per LOD {rep["removed"]}, '
               f'seat on bone {rep["seat_bone"]} at {tuple(round(v, 3) for v in rep["seat"])}')


@model.command('posture')
@click.option('--check', is_flag=True, help='Compare with the zpak files, write nothing')
def model_posture(check):
    """ACI-458: build the second body of a race (orc male Hunched) into zep-skin-expansion (PATCH-L).

    \b
    Source: the HD pack's orc male (retail rig, hunched) + its own facial-hair graft recipe from
    zep-hd-curated/curate_transforms.json, written as Character/Orc/Male/OrcMaleHunched.m2 with its
    LOD skins and .anim files (source-assets and parsed-assets; the files are not in git).
    The client loads it for a player whose posture slot names it: `model` record of
    CharCustomizations.txt (Scripts/Character Skins/facial_split.py), client patch 0206+.

    \b
    Traps:
      - A new facial-hair graft on the upright body needs a recipe for the pack file too
        (facial_graft.py keeps one per pack), then this command again: facial_split.py checks both bodies.
      - NPCs always use the race's normal model.
    """
    from lib import posture_models
    bad = 0
    for name in posture_models.MODELS:
        files = posture_models.build(name)
        n = posture_models.write(files, check)
        bad += n
        click.echo(f'  {name}: {len(files)} files, {sum(map(len, files.values())) / 1e6:.1f} MB, '
                   f'{n} {"differ" if check else "written"}')
    if check and bad:
        raise SystemExit(1)


@model.command('retail-casc')
@click.option('--workers', default=16, show_default=True, help='Parallel CDN requests')
@click.option('--fdid', 'fdids', multiple=True, type=int, help='Only these FileDataIDs (a test)')
def model_retail_casc(workers, fdids):
    """F-216: sync the local retail store from Blizzard's CDN (full quality, current retail build).

    \b
    Stores every listfile file under creature/ item/ character/ spells/ textures/ (plus the
    outfitter wardrobe's region textures) in logs/retail_cache/casc, content-addressed: a new
    build downloads only content not stored yet. lib.retail.fetch / texture_file read it first
    and stream from wago.tools only for files outside it.
    """
    from lib import casc_store, retail_wardrobe
    extra = set() if fdids else retail_wardrobe.region_fdids('both')
    st = casc_store.sync(fdids=set(fdids) or None, extra=extra, workers=workers, log=click.echo)
    if st.get('encrypted_keys'):
        click.echo('  unknown TACT keys: ' + ', '.join(f'{k} ({n})' for k, n in st['encrypted_keys']))


@model.command('casc-survey')
@click.option('--product', default='wow_classic_beta', show_default=True, help='Product on Blizzard\'s patch server')
@click.option('--map', 'maps', multiple=True, type=int, help='Survey this map: tiles, placed models, their files')
@click.option('--area', 'areas', multiple=True, type=int, help='The same for one zone (AreaTable id with a world map)')
@click.option('--race', 'races', multiple=True, type=int, help='The models of a playable race (ChrRaces id)')
@click.option('--fdid', 'fdids', multiple=True, type=int, help='Download, decode and describe these files')
@click.option('--out', type=click.Path(file_okay=False), help='Also save the --fdid files here')
def model_casc_survey(product, maps, areas, races, fdids, out):
    """ACF-210: which files of a client build are readable and which are sealed (encrypted).

    \b
    With no option: totals and one line per map that is not in retail or Classic Era.
    States: open (no encryption), keyed (encrypted, key is public), part (some blocks under a key
    that is not public), sealed (all of the file under such a key),
    absent (id not in the build). They come from the build's own tables, so nothing is downloaded
    for the totals; --map / --area / --race also decode every placed model and WMO root.
    New = the FileDataID is in neither the retail nor the Classic Era build.
    Reads the live build only: Blizzard's patch server lists no older ones.
    Needs about 1.5 GB of memory and 10-60 s.

    \b
    Examples:
        zep model casc-survey
        zep model casc-survey --area 16591              # Riverglades
        zep model casc-survey --map 2991 --race 95      # Zephras Isle, Skyborne
        zep model casc-survey --fdid 7198644 --out /tmp/x
    """
    from lib import casc_store, casc_survey as cv
    s = cv.Survey(product)
    click.echo(f'{product} {s.version}: {len(s.root):,} files, {dict(s.count(s.root))}')
    if fdids:
        got = s.fetch(fdids)
        for f in fdids:
            d = got.get(f)
            st, miss = s.state(f)
            ok = isinstance(d, bytes)
            click.echo(f'  {f} {st} {" ".join(miss)} ' + (f'{len(d):,} bytes, {cv.describe(d)}' if ok else f'{d!r}'))
            if ok and out:
                Path(out).mkdir(parents=True, exist_ok=True)
                (Path(out) / str(f)).write_bytes(d)
    if fdids and not (maps or areas or races):
        return
    known = set()
    for p in ('wow', 'wow_classic_era'):
        known |= casc_store.root(casc_store.CDN(product=p)).keys()

    def line(label, ids):
        ids = set(ids)
        new = {i for i in ids if i not in known}
        bad = sorted(i for i in ids if s.state(i)[0] in ('sealed', 'part', 'absent'))
        click.echo(f'    {label:<22} {len(ids):>6,} {dict(s.count(ids))}; new {len(new):,} {dict(s.count(new))}'
                   + (f'; e.g. not readable {bad[:4]}' if bad else '') + (f'; e.g. new {sorted(new)[:4]}' if new else ''))

    def models(m2s):
        data = s.fetch(m2s)
        files = {}
        for d in data.values():
            if isinstance(d, bytes) and d[:4] == b'MD21':
                for k, v in cv.m2_files(d).items():
                    files.setdefault(k, set()).update(v)
        click.echo(f'    decoded {sum(isinstance(d, bytes) for d in data.values()):,} of {len(set(m2s)):,} M2s')
        for k, v in files.items():
            line('M2 ' + k, v)

    names = {int(r['ID']): r for r in cv.table('Map', s.version)}
    jobs = [(m, None, None) for m in maps]
    for a in areas:
        m, t = cv.zone_tiles(a, s.version)
        jobs.append((m, t, a))
    if not (jobs or races):
        fresh = {m: int(r['WdtFileDataID']) for m, r in names.items()
                 if int(r['WdtFileDataID']) and int(r['WdtFileDataID']) not in known}
        wdts = s.fetch(fresh.values())
        for m, w in sorted(fresh.items()):
            d = wdts.get(w)
            n = names[m]['MapName_lang']
            if not isinstance(d, bytes):
                click.echo(f'  map {m} {n}: WDT {w} {s.state(w)[0]}')
                continue
            t = s.tiles(d)
            click.echo(f'  map {m} {n}: WDT {w}, {len(t)} tiles, {dict(s.count(f for i in t.values() for f in i if f))}')
        return
    for m, only, area in jobs:
        w = int(names[m]['WdtFileDataID'])
        d = s.fetch([w]).get(w)
        if not isinstance(d, bytes):
            raise click.ClickException(f'map {m}: WDT {w} is {s.state(w)[0]}: {d!r}')
        t = {k: v for k, v in s.tiles(d).items() if only is None or k in only}
        if area:                                     # keep the tiles whose chunks belong to the zone
            zone = {int(r['ID']) for r in cv.table('AreaTable', s.version)
                    if area in (int(r['ID']), int(r['ParentAreaID']))}
            roots = s.fetch(v[0] for v in t.values() if v[0])
            t = {k: v for k, v in t.items() if not isinstance(roots.get(v[0]), bytes)
                 or zone & cv.area_ids(roots[v[0]]).keys()}
        click.echo(f'  map {m} {names[m]["MapName_lang"]}' + (f', area {area}' if area else '')
                   + f': WDT {w}, {len(t)} tiles')
        for i, k in enumerate(cv.TILE_FILES):
            line('tile ' + k, (v[i] for v in t.values() if v[i]))
        m2s, wmos = set(), set()
        objs = s.fetch(v[1] for v in t.values() if v[1])
        for d in objs.values():
            if isinstance(d, bytes):
                a, b = cv.placements(d)
                m2s |= a
                wmos |= b
        g = cv.wdt_wmo(s.fetch([w])[w])
        wmos |= {g} if g else set()
        line('placed WMO', wmos)
        parts = {}
        for d in s.fetch(wmos).values():
            if isinstance(d, bytes):
                for k, v in cv.wmo_files(d).items():
                    parts.setdefault(k, set()).update(v)
        for k, v in parts.items():
            line('WMO ' + k, v)
        line('placed M2', m2s)
        models(m2s | parts.get('doodad', set()))
    for r in races:
        rows = cv.race_models(r, s.version)
        click.echo(f'  race {r}: (sex, model, skeleton) {rows}')
        for f, d in sorted(s.fetch(x for q in rows for x in q[1:] if x).items()):
            click.echo(f'    {f} {s.state(f)[0]} ' + (f'{len(d):,} bytes, {cv.describe(d)}'
                                                      if isinstance(d, bytes) else repr(d)))
        models({q[1] for q in rows})
        line('customisation texture', cv.race_textures(r, s.version))


@model.command('retail-store')
@click.option('--gender', type=click.Choice(['male', 'female', 'both']), default='male', show_default=True,
              help='Which wardrobe region textures to store')
@click.option('--workers', default=6, show_default=True, help='Parallel downloads from wago.tools')
@click.option('--fdid', 'fdids', multiple=True, type=int, help='Store these FileDataIDs instead of the wardrobe')
@click.option('--no-wowhead', is_flag=True, help='Do not fall back to Wowhead for textures wago.tools cannot serve')
def model_retail_store(gender, workers, fdids, no_wowhead):
    """F-216: download retail files from wago.tools into the local store (logs/retail_cache/raw).

    \b
    Default: every armour region texture of the published wardrobe (data/v2/wardrobe/*.json).
    Resumable - stored files are skipped. Afterwards lib.retail.texture_file(fdid, offline=True)
    returns a local path with no network call.
    """
    from lib import retail, retail_wardrobe
    want = set(fdids) or retail_wardrobe.region_fdids(gender)
    had, got, bad = retail.prefetch(want, workers=workers, log=click.echo, wowhead=not no_wowhead and not fdids)
    click.echo(f'retail store: {had + got:,}/{len(want):,} stored ({got:,} new, {bad:,} failed - re-run to retry)')


@model.command('library-dbc')
@click.argument('pack')
@click.option('--task', required=True, help='Issue/feature ID for the file names, e.g. I-430')
def model_library_dbc(pack, task):
    """F-216: turn an Asset Library pack's binary DBCs into its dbc/[BASE,<task>]_<table>.sql.

    \b
    The model viewer and curate read a pack's display data only from dbc/*.sql; a pack that ships
    DBFilesClient/*.dbc inside its MPQs is otherwise drawn with stock's display textures. Reads
    DBFilesClient/ under each source.json files[] entry (load order) and writes the stock diff of
    CreatureDisplayInfo(Extra), CreatureModelData, CharSections, CharHairGeosets and
    CharacterFacialHairStyles. Re-run after updating the pack, then `zep model viewer`.
    """
    import json
    from lib import hd_curate_dbc as hdb, model_sources as ms
    from lib.task_ids import file_tag
    d = ms.library_dirs().get(pack)
    if d is None:
        raise click.ClickException(f'no Asset Library pack named {pack}')
    subs = json.loads((d / 'source.json').read_text()).get('files', [])
    out = hdb.pack_dbc_sql(d / s / 'DBFilesClient' for s in subs)
    if not out:
        click.echo('  no display DBCs in this pack')
        return
    (d / 'dbc').mkdir(exist_ok=True)
    for table, stmts in out.items():
        f = d / 'dbc' / f'[BASE,{file_tag(task)}]_{table}.sql'  # bare tag in filenames
        f.write_text(f'-- {pack}: its {table} WDBC as a stock diff (zep model library-dbc)\n' + '\n'.join(stmts) + '\n')
        click.echo(f'  {f.name}: {len(stmts):,} statements')


@model.command('viewer')
@click.option('--rebuild-index', is_flag=True, help='Re-hash everything (otherwise hashes are cached)')
@click.option('--reuse-index', is_flag=True, help='Load logs/asset_index.pkl instead of re-indexing')
@click.option('--spells', 'spells_only', is_flag=True,
              help='Refresh only the Spells tab data and the page (about 40 s, little memory)')
@click.pass_context
def model_viewer(ctx, rebuild_index, reuse_index, spells_only):
    """F-216 layered picker: 3D assets, textures, displays, customise (nginx /modelviewer/).

    \b
    Layers: 1. 3D asset (mesh)  2. 2D asset (texture)  3. customise (per display).
    Packs shipping byte-identical files are one option; texture defaults are the
    largest option compatible with the picked mesh. Incremental: unchanged panes
    are reused. Safe to run any time: a run started while another is going is
    queued, and the running deploy does one more pass when it finishes.

    \b
    --spells: after a change to spells or spell visuals (DBC database), rebuild data/v2/spells.json + spell_files.json
    (lib/spell_viewer.py, ACT-216A) and republish the page; every other tab keeps its data.
    """
    import fcntl
    logs = ctx.obj['craft_root'].parent / 'logs'
    lock_f = open(logs / 'viewer.lock', 'w')
    pending = logs / 'viewer.pending'
    try:
        fcntl.flock(lock_f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        pending.touch()
        click.echo('  a viewer deploy is already running - queued; it will do another pass when it finishes')
        return
    if spells_only:
        try:
            _model_viewer_spells(ctx)
        finally:
            fcntl.flock(lock_f, fcntl.LOCK_UN)
            lock_f.close()
        return
    try:
        while True:
            pending.unlink(missing_ok=True)
            _model_viewer_run(ctx, rebuild_index, reuse_index)
            rebuild_index = reuse_index = False
            if not pending.exists():
                break
            click.echo('  queued deploy request found - running another incremental pass')
    finally:
        fcntl.flock(lock_f, fcntl.LOCK_UN)
        lock_f.close()


def _model_viewer_spells(ctx):
    """ACT-216A: the Spells tab's data, the stock files of its scenes and the page files into the live viewer."""
    from lib import model_sources as ms, spell_viewer
    from lib.model_viewer_deploy import publish_page
    craft_root = ctx.obj['craft_root']
    out = craft_root.parent / 'nginx' / 'wow' / 'modelviewer'
    if not (out / 'data' / 'v2').is_dir():
        raise click.ClickException('no deployed viewer yet - run `zep model viewer` first')
    spell_viewer.build(craft_root, ms.discover_sources(craft_root), out / 'data' / 'v2', click.echo)
    for f in ('glcache.js', 'glkeep.html', 'spellscene.js', 'pane.html', 'layers.html'):
        publish_page(f, out)
    (out / 'layers.html').replace(out / 'index.html')
    click.echo('  Open /modelviewer/?layer=spell')


def _model_viewer_run(ctx, rebuild_index, reuse_index):
    """F-216 layered picker: 3D asset tabs + the texture tab (nginx /modelviewer/layers.html).

    \b
    Layers: 1. 3D asset (mesh)  2. 2D asset (texture)  3. customise (per display).
    Packs shipping byte-identical files are one option; texture defaults are the
    largest option compatible with the picked mesh.
    """
    import json
    import pickle
    import shutil
    import time
    from lib import asset_index as ai
    from lib.model_sources import run_scan, scan_gobjects, scan_items
    from lib.viewer_v2 import deploy_v2
    from lib.model_viewer_deploy import ASSET_DIR

    t0 = time.time()
    craft_root = ctx.obj['craft_root']
    logs = craft_root.parent / 'logs'
    out = craft_root.parent / 'nginx' / 'wow' / 'modelviewer'
    # a new retail build: fetch only its new / changed files into the local CASC store first
    try:
        from lib import casc_store, retail_wardrobe
        if casc_store.store_build() and casc_store.store_build() != casc_store.CDN().version:
            casc_store.sync(extra=retail_wardrobe.region_fdids('both'), log=click.echo)
    except Exception as ex:                              # never block a deploy on it
        click.echo(f'  casc: build check skipped - {ex}')
    cache = logs / 'model_sources_cache.pkl'
    click.echo('  Scanning sources ...')
    result = run_scan(craft_root, cache, include_disabled=True)
    items = scan_items(result, cache)
    result['displays'] = {**result['displays'], **scan_gobjects(result, cache), **items}
    if rebuild_index and ai.HASH_CACHE.exists():
        ai.HASH_CACHE.unlink()
    ixp = logs / 'asset_index.pkl'
    # the index is a pure function of the sources: reuse it when their fingerprint is unchanged
    from lib.model_sources import _scan_fingerprint
    ix_fp = _scan_fingerprint(result['sources'], craft_root, True) + f'|index v{ai.INDEX_VERSION}'   # code changes rebuild too
    fpp = logs / 'asset_index.fingerprint'
    if not rebuild_index and ixp.exists() and fpp.exists() and fpp.read_text() == ix_fp:
        reuse_index = True
    if reuse_index and ixp.exists():
        click.echo(f'  Reusing the asset index from {ixp} ...')
        ix = pickle.loads(ixp.read_bytes())
        ix.hash.__init__()
        ix.log = click.echo
        if not hasattr(ix, 'retail'):
            ix.retail = {}                     # indexes pickled before the Retail option existed
    else:
        click.echo(f'  Indexing assets ({time.time() - t0:.0f}s) ...')
        ix = ai.AssetIndex(result['sources'], log=click.echo)
        ix.build_meshes()
        ix.link_dbc(result)
        ix.link_items(items)
        ix.build_textures()
        ix.log = None
        ixp.write_bytes(pickle.dumps(ix))          # before Retail: a later --reuse-index starts here
        fpp.write_text(ix_fp)
        ix.log = click.echo
    # Retail is LIVE in the picker (straight from wago.tools, data/v2/retail.json); the
    # WXL-converted file is made only for models picked as Retail, by `zep model curate`.
    ix.pack_refs(result)                       # orphan pack skins never pass as upscales
    click.echo(f'  {len(ix.meshes):,} meshes, {len(ix.textures):,} textures ({time.time() - t0:.0f}s)'
               + (f'; {ix.__dict__.get("same_look_merged", 0):,} same-look options merged' if ix.__dict__.get('same_look_merged') else ''))
    names, equipment, idi_names = _world_context()
    for k, v in items.items():
        names[k] = sorted({n for i in v['idi'] for n in idi_names.get(i, [])}, key=len)[:6]

    cpath = out / 'choices' / 'layers.json'
    if cpath.exists():
        choices = json.loads(cpath.read_text())
    else:
        v1p = out / 'choices' / 'model_choices.json'
        v1 = json.loads(v1p.read_text())['choices'] if v1p.exists() else {}
        choices = {'version': 2, 'mesh': migrate_v1_choices(result, ix, v1), 'texture': {}, 'custom': {}}
        cpath.parent.mkdir(parents=True, exist_ok=True)
        cpath.write_text(json.dumps(choices, indent=1))
        click.echo(f"  migrated {len(v1):,} v1 display choices -> {len(choices['mesh']):,} mesh picks ({cpath})")
    # creature-level edits (creatures our zpaks moved off stock displays) for the Displays tab
    from commands.sql import run_mysql_query
    from lib.model_sources import creature_edits
    ok, ctm_rows = run_mysql_query(
        "SELECT ctm.CreatureID, ctm.Idx, ctm.CreatureDisplayID, ctm.DisplayScale, ct.name "
        "FROM creature_template_model ctm JOIN creature_template ct ON ct.entry = ctm.CreatureID")
    live, cnames = [], {}
    for line in (ctm_rows.splitlines()[1:] if ok else []):
        cid, idx, did, sc, cname = line.split('\t')
        live.append((int(cid), int(idx), int(did), float(sc)))
        cnames[int(cid)] = cname
    edits = creature_edits(live, craft_root) if live else {}
    stats = deploy_v2(result, ix, out, choices, names, equipment, log=click.echo, edits=edits, cnames=cnames,
                      mount_riders=_mount_riders())
    from lib.model_viewer_deploy import publish_page
    # ONE picker: the layered page is /modelviewer/ itself (the old display-based page is retired)
    for f in ('layers.html', 'pane.html', 'glkeep.html', 'glcache.js', 'blp.js', 'white.blp', 'water.js', 'spellscene.js'):
        publish_page(f, out)
    # animation names for the picker's animation menu (AnimationData.dbc)
    try:
        import subprocess, sys as _sys
        r = subprocess.run([_sys.executable, '-m', 'cli.zep', 'dbc', 'info', 'query', 'SELECT id, name FROM animationdata'],
                           cwd=str(craft_root), capture_output=True, text=True)
        names_ = {int(a): b for a, _, b in (l.partition('\t') for l in r.stdout.splitlines()) if a.isdigit()}
        (out / 'data' / 'v2.new' / 'anims.json').write_text(json.dumps(names_, separators=(',', ':')))
    except Exception as ex:
        click.echo(f'  animation names: skipped - {ex}')
    # models used as MOUNTS (the picker's rider toggle only seats a rider on these): creatures
    # summoned by mount spells (aura 78) or flight paths, plus displays NPCs ride (addon mount)
    try:
        import subprocess, sys as _sys
        def dbcq(q):
            r = subprocess.run([_sys.executable, '-m', 'cli.zep', 'dbc', 'info', 'query', q],
                               cwd=str(craft_root), capture_output=True, text=True)
            return [l.split('\t') for l in r.stdout.splitlines()[1:] if l and l[0].isdigit()]
        entries = set()
        for k in (1, 2, 3):
            entries |= {int(r[0]) for r in dbcq(f'SELECT DISTINCT effect_misc_value_a_{k} FROM spell '
                                                f'WHERE effect_apply_aura_name_{k} = 78 AND effect_misc_value_a_{k} > 0')}
        for r in dbcq('SELECT mount_creature_id_1, mount_creature_id_2 FROM taxinodes'):
            entries |= {int(x) for x in r if x.isdigit() and int(x) > 0}
        dids = set()
        if entries:
            ok_, rows_ = run_mysql_query('SELECT CreatureDisplayID FROM creature_template_model WHERE CreatureID IN (%s)'
                                         % ','.join(map(str, sorted(entries))))
            dids |= {int(l) for l in (rows_.splitlines()[1:] if ok_ else []) if l.strip().isdigit()}
        for q in ('SELECT DISTINCT mount FROM creature_template_addon WHERE mount > 0',
                  'SELECT DISTINCT mount FROM creature_addon WHERE mount > 0'):
            ok_, rows_ = run_mysql_query(q)
            dids |= {int(l) for l in (rows_.splitlines()[1:] if ok_ else []) if l.strip().isdigit()}
        cdi_, cmd_ = result['effective_dbc']
        from lib import model_sources as _ms
        path_of = lambda d: _ms.norm(str((cmd_.get(int(cdi_[d].get('model_id') or 0)) or {}).get('model_path') or '')) if d in cdi_ else ''
        # {model path: [attachment id, dx, dy, dz]} - mounts seat the rider at attachment 0
        seats = {p_: [0, 0, 0, 0] for p_ in {path_of(d) for d in dids} - {''}}
        # vehicles: the driver seat's attachment + offset (Vehicle.seat_id_1 -> VehicleSeat)
        vs = {int(r[0]): [int(r[1]), float(r[2]), float(r[3]), float(r[4])] for r in dbcq(
            'SELECT v.id, s.attachment_id, s.attachment_offset_x, s.attachment_offset_y, s.attachment_offset_z '
            'FROM vehicle v JOIN vehicleseat s ON s.id = v.seat_id_1')}
        ok_, rows_ = run_mysql_query('SELECT ct.VehicleId, ctm.CreatureDisplayID FROM creature_template ct '
                                     'JOIN creature_template_model ctm ON ctm.CreatureID = ct.entry WHERE ct.VehicleId > 0')
        n_veh = 0
        for l in (rows_.splitlines()[1:] if ok_ else []):
            vid, did_ = (int(x) for x in l.split('\t')[:2])
            p_ = path_of(did_)
            if p_ and vid in vs and p_ not in seats:
                seats[p_] = vs[vid]
                n_veh += 1
        (out / 'data' / 'v2.new' / 'mounts.json').write_text(json.dumps(seats))
        click.echo(f'  mounts: {len(seats) - n_veh} mount models + {n_veh} vehicle models ({len(dids)} mount displays)')
    except Exception as ex:
        click.echo(f'  mounts: skipped - {ex}')
    from lib import spell_viewer
    try:                                             # the Spells tab (ACT-216A)
        spell_viewer.build(craft_root, result['sources'], out / 'data' / 'v2.new', click.echo)
    except Exception as ex:                          # never block a deploy: keep the last good file
        click.echo(f'  spells: kept the last file - {ex}')
        if (out / 'data' / 'v2' / 'spells.json').exists():
            shutil.copy2(out / 'data' / 'v2' / 'spells.json', out / 'data' / 'v2.new' / 'spells.json')
    from lib.viewer_v2 import swap_v2
    swap_v2(out)
    (out / 'index.html').write_text((out / 'layers.html').read_text())
    (out / 'layers.html').unlink()
    ix.log = None
    (logs / 'asset_index.pkl').write_bytes(pickle.dumps(ix))
    click.echo(f"  {stats['assets']:,} assets, {stats['textures']:,} textures, {stats['maps']:,} panes "
               f"({time.time() - t0:.0f}s). Open /modelviewer/")


# ---------------------------------------------------------------------------------------------------------
# I-490: portrait camera framing scan
# ---------------------------------------------------------------------------------------------------------

_SHIPPED_LISTING: Dict[str, "set | None"] = {}


def _shipped_listing(letter: str) -> "set | None":
    """Normalised paths packed in the served PATCH-<letter> MPQ(s) (split pieces included); None when no MPQ
    for the letter is served. Cached per process."""
    if letter not in _SHIPPED_LISTING:
        from lib.env import NGINX_PATH
        from lib.hd_curate import mpq_listing
        mpqs = [f for f in (NGINX_PATH / 'MPQ').glob(f'{letter}*.MPQ')
                if f.stem.upper() == letter or f.stem.upper()[len(letter):].lstrip('-').isdigit()]
        got = None
        for f in mpqs:
            lst = mpq_listing(f)
            if lst is not None:
                got = (got or set()) | lst
        _SHIPPED_LISTING[letter] = got
    return _SHIPPED_LISTING[letter]


def _winning_m2_files(exts: Tuple[str, ...] = ('.m2',), shipped: bool = False) -> Dict[str, Tuple[str, Path]]:
    """Normalised path -> (source, file) for every .m2 (or `exts`) the client loads from our patches: enabled
    zpaks with a client_patch, ordered by (patch letter, priority), later wins (the client loads patch-*.MPQ
    sorted).
    shipped=True keeps a zpak's file only when its letter's served MPQ lists it: parsed-assets can hold files
    the build never packs (2026-12-17: zep-gilneas-start's MineSpiderSkinCave.blp is in parsed-assets, not in
    PATCH-Z.MPQ, so the client draws PATCH-Q's). A letter with no served MPQ keeps all its files."""
    import json
    from lib.model_sources import index_zpak_assets
    root = Path(__file__).resolve().parents[2] / 'zpaks'
    srcs = []
    for d in sorted(root.iterdir()):
        mf = d / 'zpak.json'
        if not mf.is_file():
            continue
        man = json.loads(mf.read_text())
        if not man.get('enabled', True) or not man.get('client_patch'):
            continue
        assets = {k: v for k, v in index_zpak_assets(d / 'mpq' / 'parsed-assets').items() if k.endswith(exts)}
        if assets and shipped:
            lst = _shipped_listing(man['client_patch'].upper())
            if lst is not None:
                assets = {k: v for k, v in assets.items() if k in lst}
        if assets:
            srcs.append(((man['client_patch'].upper(), int(man.get('priority', 0) or 0)), d.name, assets))
    win: Dict[str, Tuple[str, Path]] = {}
    for _, name, assets in sorted(srcs, key=lambda s: s[0]):
        for k, v in assets.items():
            win[k] = (name, v)
    return win


def _creature_model_rows() -> List[Tuple[int, str]]:
    from commands.terrain import _dbc_query
    ok, out = _dbc_query('SELECT id, model_path FROM creaturemodeldata')
    if not ok:
        raise click.ClickException(f'CreatureModelData query failed: {out}')
    rows = []
    for line in out.splitlines()[1:]:
        mid, _, path = line.partition('\t')
        if mid.isdigit() and path:
            rows.append((int(mid), path.replace('\\\\', '\\')))
    return rows


BAKED_ENTRIES: set = set()     # creatures with a CreatureDisplayInfoExtra (baked) display, filled below


def _spawns_per_model() -> Dict[int, Tuple[int, str, int]]:
    """CreatureModelData id -> (creature spawns using it, most-spawned creature name, safe entry).

    safe entry = the creature with no C++ ScriptName that shows this model for sure (its only display, else its
    first), most-spawned first; 0 when there is none:
    portrait-sheet .npc add temps it next to the GM to fill the client's creature cache, and a boss AI
    spawned outside its instance is the one way that could hurt the shared worldserver."""
    from commands.sql import run_mysql_query
    from commands.terrain import _dbc_query
    ok, out = _dbc_query('SELECT id, model_id, extended_display_info_id FROM creaturedisplayinfo')
    disp_model, disp_extra = {}, {}
    for line in (out.splitlines()[1:] if ok else []):
        parts = line.split('\t')
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            disp_model[int(parts[0])] = int(parts[1])
            disp_extra[int(parts[0])] = int(parts[2] or 0)
    # rank: 2 = the creature's only display, 1 = its first (Idx 0), 0 = a later one. SetCreature draws a
    # random pick of a multi-display creature (Hired Looter: 3 humans and a gnoll), so only rank 2 is certain.
    ok, out = run_mysql_query(
        'SELECT ctm.CreatureDisplayID, ct.entry, ct.name, ct.ScriptName = \'\', '
        '(SELECT COUNT(*) FROM creature c WHERE c.id = ct.entry), '
        'IF((SELECT COUNT(*) FROM creature_template_model x WHERE x.CreatureID = ct.entry) = 1, 2, ctm.Idx = 0) '
        'FROM creature_template_model ctm JOIN creature_template ct ON ct.entry = ctm.CreatureID')
    res: Dict[int, Tuple[int, str, int]] = {}
    best: Dict[int, int] = {}
    best_safe: Dict[int, int] = {}
    for line in (out.splitlines()[1:] if ok else []):
        parts = line.split('\t')
        if len(parts) != 6 or not parts[0].isdigit():
            continue
        mid = disp_model.get(int(parts[0]))
        if mid is None:
            continue
        entry, name, safe, n, rank = int(parts[1]), parts[2], parts[3] == '1', int(parts[4]), int(parts[5])
        if disp_extra.get(int(parts[0])):
            BAKED_ENTRIES.add(entry)
        total, who, sentry = res.get(mid, (0, '', 0))
        if n > best.get(mid, -1):
            best[mid], who = n, name
        if safe and rank >= 1 and (rank, n) > best_safe.get(mid, (-1, -1)):
            best_safe[mid], sentry = (rank, n), entry
        res[mid] = (total + n, who, sentry)
    return res


@model.command('portrait-scan')
@click.option('--out', 'out_path', type=click.Path(dir_okay=False), default=None,
              help='TSV report (default: logs/portrait-camera-scan.tsv)')
@click.option('--all', 'show_all', is_flag=True, help='Print every scanned model, not only flagged ones')
@click.option('--spawned-only', is_flag=True, help='Only models a spawned creature uses')
@click.option('--limit', '-n', type=int, default=60, show_default=True, help='Rows to print')
@click.option('--model', 'only', multiple=True, help='Only these model paths (substring match, repeatable)')
def model_portrait_scan(out_path, show_all, spawned_only, limit, only):
    """I-490: check every creature/character model's PORTRAIT camera framing.

    Reads the M2 the client actually loads for each CreatureModelData row (our enabled zpaks by patch letter
    and priority, else the stock client), finds the portrait camera through the camera lookup (what the x64
    client's SetCamera(0) uses since patch 0136), and projects the Head attachment and the rest-pose mesh
    through it. Thresholds come from the STOCK files of the same rows, so a flag means "frames unlike stock".

    \b
    Flags:
      NO_PORTRAIT_CAMERA  creature/character model with no type-0 camera: the portrait shows the whole model
      HEAD_OFF_FRAME      the Head attachment projects outside the frame (or behind the camera)
      TOO_CLOSE           subject zoom (frame height at the near side of what is in frame / mesh height) under
                          stock's 2nd percentile: the HD murloc's eye close-up
      TOO_FAR             subject zoom over stock's 98th percentile: a body shot
      EMPTY_FRAME         no rest-pose vertex projects inside the frame: the camera looks past the model
      TIGHTER_THAN_STOCK  our file's subject zoom is under 0.75x the stock file's at the same path (the HD
                          murloc: stock camera kept, fov cut 0.95 -> 0.70 = eye close-up in game)
      WIDER_THAN_STOCK    over 1.5x the stock file's
      CLIPPED             over 5% of the rest mesh is behind the camera or inside its near clip
      STOCK_CAM_NEW_MESH  the portrait camera is stock's, byte for byte, but the mesh height or head moved >15%
      NO_HEAD             no Head attachment (framing judged at the camera target; informational)
      SLOT_ORDER          camera slot 0 is not the portrait camera (retail order; the x64 client copes since 0136)

    \b
    Traps:
      - Framing is measured on the REST pose. Retail meshes often stand differently in their Stand animation
        (the HD murloc leans its face into the lens), so a pass here is not proof; F-219 is.
      - The track part of a camera is ignored (static portrait cameras have all-zero tracks).
      - Doodads, portals and vehicles used as creatures commonly have no camera; NO_PORTRAIT_CAMERA is only
        raised for creature/ and character/ paths.
      - Verify a flag in F-219 before editing a file: the probe kit is in
        Zeppelin-Tools/f219-runs/i442ui/portrait (run.sh + overlay addon); fix with the m2.camera.pan recipe.

    \b
    Examples:
      zep model portrait-scan --spawned-only
      zep model portrait-scan --model murloc --all
    """
    from lib import portrait_camera as pc
    from lib.model_sources import norm, stock_asset

    rows = _creature_model_rows()
    win = _winning_m2_files()
    spawns = _spawns_per_model()
    by_path: Dict[str, List[int]] = {}
    for mid, p in rows:
        n = norm(re.sub(r'\.(mdx|mdl)$', '.m2', p, flags=re.I))
        by_path.setdefault(n, []).append(mid)

    def load(path: Path):
        try:
            return pc.decode(path.read_bytes())
        except OSError as e:
            return pc.ModelFrame(error=str(e)), []

    # calibration on stock
    stock_zoom: List[float] = []
    stock_frames: Dict[str, Tuple] = {}
    for p in by_path:
        sp = stock_asset(p)
        if not sp:
            continue
        mf, verts = load(sp)
        stock_frames[p] = (mf, verts)
        fr = pc.measure(mf, verts)
        if fr and fr.subject_zoom:
            stock_zoom.append(fr.subject_zoom)
    if only:
        by_path = {k: v for k, v in by_path.items() if any(o.lower() in k for o in only)}
    if len(stock_zoom) < 20:
        raise click.ClickException(f'only {len(stock_zoom)} stock portraits to calibrate on')
    lo, hi = pc.percentile(stock_zoom, 0.02), pc.percentile(stock_zoom, 0.98)
    click.echo(f'calibration: {len(stock_zoom)} stock portrait cameras; subject zoom band '
               f'{lo:.3f}..{hi:.3f} (median {pc.percentile(stock_zoom, 0.5):.3f})')

    report = []
    for p, mids in sorted(by_path.items()):
        src, f = win.get(p, ('STOCK', stock_asset(p)))
        if not f:
            continue
        if src == 'STOCK' and p in stock_frames:
            mf, verts = stock_frames[p]
        else:
            mf, verts = load(f)
        if mf.error:
            continue
        fr = pc.measure(mf, verts)
        flags = []
        creature_like = p.startswith(('creature/', 'character/'))
        if mf.portrait() is None:
            if creature_like and mf.n_vertices:
                flags.append('NO_PORTRAIT_CAMERA')
        else:
            if mf.portrait_index != 0:
                flags.append('SLOT_ORDER')
            if mf.head is None:
                flags.append('NO_HEAD')
            if fr:
                if mf.head is not None and (fr.head_depth is None or fr.head_depth <= 0 or fr.head_x is None
                                            or max(abs(fr.head_x), abs(fr.head_y)) > 1.0):
                    flags.append('HEAD_OFF_FRAME')
                if fr.subject_zoom is None:
                    flags.append('EMPTY_FRAME')
                elif fr.subject_zoom < lo:
                    flags.append('TOO_CLOSE')
                elif fr.subject_zoom > hi:
                    flags.append('TOO_FAR')
                if fr.clipped > 0.05:
                    flags.append('CLIPPED')
            if src != 'STOCK' and p in stock_frames and fr and fr.subject_zoom:
                sfr = pc.measure(*stock_frames[p])
                if sfr and sfr.subject_zoom:
                    ratio_z = fr.subject_zoom / sfr.subject_zoom
                    if ratio_z < 0.75:
                        flags.append('TIGHTER_THAN_STOCK')
                    elif ratio_z > 1.5:
                        flags.append('WIDER_THAN_STOCK')
            if src != 'STOCK' and p in stock_frames:
                smf = stock_frames[p][0]
                if pc.same_camera(mf.portrait(), smf.portrait()) and smf.height > 0:
                    ratio = mf.height / smf.height
                    moved = (mf.head and smf.head and
                             math.dist(mf.head, smf.head) > 0.15 * smf.height)
                    if not (0.85 <= ratio <= 1.18) or moved:
                        flags.append('STOCK_CAM_NEW_MESH')
        n_sp, who, entry, best_n = 0, '', 0, -1
        for mid in mids:
            a, b, e = spawns.get(mid, (0, '', 0))
            if a > best_n:
                best_n, who, entry = a, b or who, e or entry
            elif not entry:
                entry = e
            n_sp += a
        if spawned_only and n_sp == 0:
            continue
        report.append({
            'path': p, 'model_ids': ','.join(map(str, mids)), 'source': src, 'spawns': n_sp, 'creature': who,
            'entry': entry, 'baked': int(entry in BAKED_ENTRIES),
            'flags': ' '.join(flags), 'cam_slot': '' if mf.portrait_index is None else mf.portrait_index,
            'zoom': '' if not fr or fr.subject_zoom is None else round(fr.subject_zoom, 3),
            'target_zoom': '' if not fr or fr.zoom is None else round(fr.zoom, 3),
            'in_frame': '' if not fr else round(fr.in_frame, 3),
            'head_xy': '' if not fr or fr.head_x is None else f'{fr.head_x:.2f},{fr.head_y:.2f}',
            'clipped': '' if not fr else round(fr.clipped, 3),
            'height': round(mf.height, 2), 'head': '' if mf.head is None else ','.join(f'{x:.2f}' for x in mf.head),
        })

    # displays used by a creature whose CreatureDisplayInfoExtra (bake) row does not exist: the creature has no
    # look to bake (drawn white / risk of #132, memory reference_blank_bake_needs_char_model_flag)
    from commands.sql import run_mysql_query
    from commands.terrain import _dbc_query
    ok, dx = _dbc_query('SELECT d.id, d.extended_display_info_id FROM creaturedisplayinfo d LEFT JOIN '
                        'creaturedisplayinfoextra x ON x.id = d.extended_display_info_id '
                        'WHERE d.extended_display_info_id > 0 AND x.id IS NULL')
    bad = {int(a): int(b) for a, b in (l.split('\t') for l in (dx.splitlines()[1:] if ok else []) if '\t' in l)}
    missing_extra = []
    if bad:
        ok, cr = run_mysql_query('SELECT ctm.CreatureDisplayID, ct.entry, ct.name, '
                                 '(SELECT COUNT(*) FROM creature c WHERE c.id = ct.entry) FROM creature_template_model ctm '
                                 'JOIN creature_template ct ON ct.entry = ctm.CreatureID WHERE ctm.CreatureDisplayID IN ('
                                 + ','.join(map(str, bad)) + ')')
        for l in (cr.splitlines()[1:] if ok else []):
            d, e, n, s = l.split('\t')
            missing_extra.append((int(s), int(d), bad[int(d)], int(e), n))
    mx = (Path(out_path).parent if out_path else Path(__file__).resolve().parents[2] / 'logs') \
        / 'portrait-missing-display-extra.tsv'
    mx.parent.mkdir(parents=True, exist_ok=True)
    with mx.open('w') as fh:
        fh.write('spawns\tdisplay\tmissing_extra\tentry\tcreature\n')
        for row in sorted(missing_extra, reverse=True):
            fh.write('\t'.join(map(str, row)) + '\n')

    serious = {'NO_PORTRAIT_CAMERA', 'HEAD_OFF_FRAME', 'TOO_CLOSE', 'TOO_FAR', 'CLIPPED', 'STOCK_CAM_NEW_MESH',
               'EMPTY_FRAME', 'TIGHTER_THAN_STOCK', 'WIDER_THAN_STOCK'}
    flagged = [r for r in report if serious & set(r['flags'].split())]
    out = Path(out_path) if out_path else Path(__file__).resolve().parents[2] / 'logs' / 'portrait-camera-scan.tsv'
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = list(report[0].keys()) if report else []
    with out.open('w') as fh:
        fh.write('\t'.join(cols) + '\n')
        for r in sorted(report, key=lambda r: (-r['spawns'], r['path'])):
            fh.write('\t'.join(str(r[c]) for c in cols) + '\n')

    from collections import Counter
    counts = Counter(f for r in report for f in r['flags'].split())
    click.echo(f'scanned {len(report)} models; flagged {len(flagged)} '
               f'({", ".join(f"{k} {v}" for k, v in counts.most_common())})')
    shown = report if show_all else flagged
    shown = sorted(shown, key=lambda r: (-r['spawns'], r['path']))[:limit]
    if shown:
        click.echo(f'{"spawns":>6}  {"zoom":>6}  {"head x,y":>11}  {"source":<16} {"flags":<34} path (creature)')
    for r in shown:
        click.echo(f'{r["spawns"]:>6}  {str(r["zoom"]):>6}  {r["head_xy"]:>11}  {r["source"][:16]:<16} '
                   f'{r["flags"][:34]:<34} {r["path"]}' + (f' ({r["creature"]})' if r['creature'] else ''))
    click.echo(f'report: {out}')
    if missing_extra:
        click.echo(f'{len(missing_extra)} creatures use a display whose CreatureDisplayInfoExtra row is missing '
                   f'(top: {missing_extra and sorted(missing_extra, reverse=True)[0][4]}): {mx}')


@model.command('portrait-sheet')
@click.argument('outdir', type=click.Path(file_okay=False))
@click.option('--scope', type=click.Choice(['flagged', 'spawned', 'all']), default='spawned', show_default=True,
              help='Models from the last portrait-scan report: its flagged rows, every spawned model, or all')
@click.option('--report', 'report_path', type=click.Path(exists=True, dir_okay=False), default=None,
              help='portrait-scan TSV (default: logs/portrait-camera-scan.tsv)')
@click.option('--model', 'only', multiple=True, help='Only these model paths (substring, repeatable)')
@click.option('--slot', type=int, default=0, show_default=True)
@click.option('-a', '--account', default='ZEPI490', show_default=True)
@click.option('--char', 'char_name', default='Portraitpage', show_default=True)
@click.option('--exe', 'exe_path', type=click.Path(exists=True, dir_okay=False), default=None,
              help='Test WowClient64.exe to copy into the slot (restored with refresh afterwards)')
@click.option('--start-delay', type=float, default=75.0, show_default=True,
              help='Seconds after entering the world before page 0 (drive returns ~45-60 s after world)')
@click.option('--untextured', is_flag=True,
              help='Bare meshes via SetModel (no spawns, faster, white silhouettes): framing only')
@click.option('--max-passes', type=int, default=2, show_default=True,
              help='Client sessions: pages a dropped/crashed session never showed are rendered again in the next')
@click.option('--analyse-only', is_flag=True, help='Re-analyse OUTDIR/pass-*/shots without running the client')
@click.option('--overlay', 'overlay_dir', type=click.Path(exists=True, file_okay=False), default=None,
              help='Files to test, at their client paths (e.g. `portrait-fix --out`): packed into the probe overlay')
def model_portrait_sheet(outdir, scope, report_path, only, slot, account, char_name, exe_path, start_delay,
                         untextured, max_passes, analyse_only, overlay_dir):
    """I-490: render every portrait in an F-219 slot and classify each one from its pixels.

    The probe (local PATCH-ZZ overlay, never shipped) pages through the models with PlayerModel:SetCreature +
    SetCamera(0), what oUF/ElvUI portraits do, so each tile shows the creature's real display: skins,
    textures, geosets. SetCreature only draws creatures already in the client's creature cache and never
    queries the server, so each page first `.npc add temp`s its creatures next to the GM on GM Island (the
    character is teleported there; the temp spawns go away at the next worldserver restart). Only creatures
    with no C++ ScriptName are spawned (a boss AI outside its instance is a worldserver risk); a model used
    only by scripted creatures is drawn as a bare mesh with SetModel (white, no skins; textured=0 in the
    report). Each page carries a barcode of its number, so shots map to pages whatever the timing; the last
    shot of each page is analysed.

    \b
    Classes (lib/portrait_sheet.py):
      EMPTY    under 2% of the tile is model: the camera looks past it, or it did not load
      CLOSEUP  92%+ of the tile is model: the frame is filled edge to edge (the HD murloc's eye)
      BODY     the model does not reach the tile's bottom edge: a full-body shot
      WHITE    textured tile whose model pixels are mostly unlit white: the monster skin did not load
               (missing/unshipped BLP, wrong CreatureDisplayInfo texture field) - a data bug. Never raised
               for baked (character-model) NPCs: SetCreature applies no bake (stock), so they always draw
               white here while real SetUnit portraits are fine. portrait-scan lists their real defect
               instead: a display pointing at a missing CreatureDisplayInfoExtra row.
      OK       reaches the bottom, background left above: a head-and-shoulders portrait

    \b
    Verdicts: SUSPECT = WHITE, or CLOSEUP on one of our files that portrait-scan measured tighter than stock
    (a full tile alone is normal for bulky creatures: stock elementals fill it too). REVIEW = EMPTY or BODY on
    one of our files. Stock files never get a verdict: stock framing is the reference.

    \b
    Rerunning into the same OUTDIR resumes: only models no earlier pass showed are rendered.
    Output in OUTDIR: pass-N/ (shots, probe, drive log, the client's Logs/ and Errors/ of that session),
    report.tsv (model, entry, class, coverage, white share, margins, shot), missing.txt (never rendered),
    sheet-<CLASS>.png (labelled crops of every tile in that class, for review).
    A session that loses the probe (client dropped or crashed) ends early; the pages it never showed are
    rendered in a new session (--max-passes). A page missing from every pass points at a crashing model:
    check pass-N/client-errors and the client-crash tag before anything else.

    \b
    Traps:
      - Run `zep model portrait-scan` first: it writes the model list and spawn counts this reads.
      - Uses the slot's exe: the x64 client picks the portrait camera by type only from patch 0136 on.
        Pass --exe to test a build.
      - A page whose shot was missed (drive returned late) is listed as missing; raise --start-delay.
      - The probe frame has no parent: ElvUI's AFK screen (5 min without input) hides UIParent, and a probe
        under it vanished mid-run (it looked like a dropped client; the connection log shows none).
      - Always the LOCAL host (--host local): the overlay is copied into this container's slot. Takes the
        slot's client lock; `zep client --slot N release` happens at the end.

    \b
    Examples:
      zep model portrait-scan --spawned-only
      zep model portrait-sheet /workspace/project/Zeppelin-Tools/f219-runs/portrait-sheet --scope spawned
    """
    import shutil
    import subprocess
    import time
    from PIL import Image, ImageDraw
    from lib import portrait_sheet as ps

    out = Path(outdir).resolve()
    craft = Path(__file__).resolve().parents[2]
    rp = Path(report_path) if report_path else craft / 'logs' / 'portrait-camera-scan.tsv'
    if not rp.is_file():
        raise click.ClickException(f'{rp} missing: run `zep model portrait-scan` first')
    lines = rp.read_text().splitlines()
    cols = lines[0].split('\t')
    rows = [dict(zip(cols, ln.split('\t'))) for ln in lines[1:]]
    serious = {'NO_PORTRAIT_CAMERA', 'HEAD_OFF_FRAME', 'TOO_CLOSE', 'TOO_FAR', 'CLIPPED', 'STOCK_CAM_NEW_MESH',
               'EMPTY_FRAME', 'TIGHTER_THAN_STOCK', 'WIDER_THAN_STOCK'}
    if scope == 'flagged':
        rows = [r for r in rows if serious & set(r['flags'].split())]
    elif scope == 'spawned':
        rows = [r for r in rows if int(r['spawns'] or 0) > 0]
    if only:
        rows = [r for r in rows if any(o.lower() in r['path'] for o in only)]
    rows = [r for r in rows if r.get('cam_slot', '') != '']    # no portrait camera: nothing to frame
    if not rows:
        raise click.ClickException('no models to render')
    models = [r['path'].replace('/', '\\') for r in rows]
    entries = [int(r.get('entry') or 0) for r in rows]
    if not untextured and 'entry' not in cols:
        raise click.ClickException(f'{rp} has no entry column: rerun `zep model portrait-scan`')
    page_s = ps.PAGE_SECONDS if untextured else ps.PAGE_SECONDS_TEXTURED
    pages = (len(models) + ps.PER_PAGE - 1) // ps.PER_PAGE
    click.echo(f'{len(models)} models ({sum(1 for e in entries if e)} with a spawn-safe creature), '
               f'{pages} pages of {ps.PER_PAGE}, {page_s:.0f} s each')

    import json
    # --host local: the probe overlay and the shots live in this container's slot, never a remote host (F-241)
    zep = ['python3', '-m', 'cli.zep', 'client', '--host', 'local', '--slot', str(slot)]
    slot_dir = Path.home() / ('wowtest' if slot == 0 else f'wowtest-{slot}')

    def pages_of(shot_dir: Path) -> Dict[int, Path]:
        """page -> last shot showing it."""
        last: Dict[int, Path] = {}
        for f in sorted(shot_dir.glob('shot-*.png')):
            pg = ps.read_page(Image.open(f))
            if pg is not None:
                last[pg] = f
        return last

    def run_pass(pdir: Path, idx: List[int]) -> None:
        """Render the models at these indices: one client session, PATCH-ZZ probe, shots in pdir/shots."""
        from commands.sql import run_mysql_query
        (pdir / 'shots').mkdir(parents=True, exist_ok=True)
        (pdir / 'models.json').write_text(json.dumps([rows[i]['path'] for i in idx]))
        n_pages = (len(idx) + ps.PER_PAGE - 1) // ps.PER_PAGE
        ovl = pdir / 'ovl' / 'INTERFACE' / 'ADDONS' / 'ZEPPORTRAITSHEET'
        ovl.mkdir(parents=True, exist_ok=True)
        toc, lua = ps.build_addon([models[i] for i in idx], [entries[i] for i in idx], start_delay,
                                  not untextured, page_s)
        (ovl / 'ZepPortraitSheet.toc').write_text(toc)
        (ovl / 'ZepPortraitSheet.lua').write_text(lua)
        if overlay_dir:
            shutil.copytree(overlay_dir, pdir / 'ovl', dirs_exist_ok=True)
        mpq = pdir / 'PATCH-ZZ-PSHEET.MPQ'
        mpq.unlink(missing_ok=True)
        mpqcli = craft.parent / 'Zeppelin-Tools' / 'mpqcli' / 'mpqcli'
        subprocess.run([str(mpqcli), 'create', str(pdir / 'ovl'), '-o', str(mpq), '-v', '2'], check=True,
                       stdout=subprocess.DEVNULL)
        data_mpq = slot_dir / 'Data' / mpq.name
        shutil.copy(mpq, data_mpq)
        if exe_path:
            shutil.copy(exe_path, slot_dir / 'WowClient64.exe')
        for _ in range(60):     # a stopped client stays online server-side for a while; drive refuses until then
            ok, o = run_mysql_query(f"SELECT COUNT(*) FROM characters c JOIN acore_auth.account a ON a.id = c.account "
                                    f"WHERE a.username = '{account.upper()}' AND c.online = 1", 'acore_characters')
            if ok and o.splitlines()[-1].strip() == '0':
                break
            time.sleep(3)
        t_start = time.time()
        try:
            r = subprocess.run(zep + ['drive', str(pdir / 'drive'), '-a', account, '--char', char_name,
                                      '--world-wait', '30', '--purpose', 'I-490 portrait contact sheet'],
                               cwd=craft, capture_output=True, text=True)
            (pdir / 'drive.log').write_text(r.stdout + r.stderr)
            if r.returncode != 0:
                raise click.ClickException(f'drive failed, see {pdir / "drive.log"}')
            # shoot until every page has been on screen for its whole slot (models load in its first seconds);
            # stop early when the probe is gone for 30 s (client dropped or crashed: the rest goes to a new pass)
            first: Dict[int, float] = {}
            deadline, k, lost = time.time() + start_delay + n_pages * page_s + 90, 0, None
            while time.time() < deadline:
                f = pdir / 'shots' / f'shot-{k:04d}.png'
                subprocess.run(zep + ['shot', str(f)], cwd=craft, capture_output=True)
                k += 1
                pg = ps.read_page(Image.open(f)) if f.is_file() else None
                if pg is not None:
                    first.setdefault(pg, time.time())
                    lost = None
                elif first:
                    lost = lost or time.time()
                    if time.time() - lost > 30:
                        click.echo(f'  probe gone after page {max(first)} ({f.name}): client dropped or crashed')
                        break
                if len(first) == n_pages and time.time() - first[n_pages - 1] >= page_s - 1.5:
                    break
                time.sleep(2.0)
            click.echo(f'  {pdir.name}: {k} shots, {len(first)}/{n_pages} pages seen')
        finally:
            subprocess.run(zep + ['stop'], cwd=craft, capture_output=True)
            data_mpq.unlink(missing_ok=True)
            # keep the client's own record of the session (a later run overwrites Logs/)
            for sub in ('Logs', 'Errors'):
                src = slot_dir / sub
                if src.is_dir():
                    dst = pdir / f'client-{sub.lower()}'
                    dst.mkdir(exist_ok=True)
                    for f in src.iterdir():
                        if f.is_file() and f.stat().st_mtime >= t_start - 5:
                            shutil.copy2(f, dst / f.name)

    def pass_dirs() -> List[Path]:
        return sorted(d for d in out.glob('pass-*') if (d / 'models.json').is_file())

    at = {r['path']: i for i, r in enumerate(rows)}

    def covered() -> Dict[int, Tuple[Path, int, int]]:
        """model index -> (shot, page, slot), later passes win. Passes record model paths, so an earlier run
        into the same OUTDIR counts whatever list it rendered."""
        res = {}
        for d in pass_dirs():
            paths = json.loads((d / 'models.json').read_text())
            for pg, f in pages_of(d / 'shots').items():
                for sl in range(ps.PER_PAGE):
                    j = pg * ps.PER_PAGE + sl
                    if j < len(paths) and paths[j] in at:
                        res[at[paths[j]]] = (f, pg, sl)
        return res

    if not analyse_only:
        out.mkdir(parents=True, exist_ok=True)
        try:
            done0 = covered()     # resume: a rerun into the same OUTDIR renders only what no pass showed
            todo = [i for i in range(len(models)) if i not in done0]
            for n in range(1, max_passes + 1):
                if not todo:
                    break
                click.echo(f'pass {n}: {len(todo)} models')
                run_pass(out / f'pass-{len(pass_dirs()) + 1}', todo)
                done = covered()
                todo = [i for i in todo if i not in done]
                if todo:
                    click.echo(f'  {len(todo)} models not seen (first: {rows[todo[0]]["path"]})')
        finally:
            if exe_path:
                subprocess.run(zep + ['refresh'], cwd=craft, capture_output=True)
            subprocess.run(zep + ['release'], cwd=craft, capture_output=True)

    # analyse: the last shot of each page of each pass
    done = covered()
    results = []
    tiles_cache: Dict[Path, list] = {}
    for i, (f, pg, sl) in sorted(done.items()):
        img = Image.open(f).convert('RGB')
        rects = tiles_cache.setdefault(f, ps.find_tiles(img))
        if sl >= len(rects):
            continue
        cov, reach, top, bottom, white, cls = ps.classify(img, rects[sl])
        row = rows[i]
        textured = 0 if untextured or not int(row.get('entry') or 0) else 1
        # SetCreature applies the monster skin only, never a CreatureDisplayInfoExtra bake (stock 0x00597700):
        # a baked (character-model) NPC always draws white here, so WHITE means something only when not baked
        if textured and not int(row.get('baked') or 0) and cls != 'EMPTY' and white >= ps.WHITE_SHARE:
            cls = 'WHITE'
        sflags = set(row['flags'].split())
        # a full tile is normal for bulky creatures (stock elementals fill it too): suspect only our files that
        # the static scan also measured tighter than stock; an unskinned textured tile is always a data bug
        if cls == 'WHITE' or (cls == 'CLOSEUP' and row['source'] != 'STOCK'
                              and sflags & {'TIGHTER_THAN_STOCK', 'TOO_CLOSE', 'CLIPPED'}):
            verdict = 'SUSPECT'
        elif cls in ('EMPTY', 'BODY') and row['source'] != 'STOCK':
            verdict = 'REVIEW'
        else:
            verdict = ''
        results.append({'path': row['path'], 'spawns': row['spawns'], 'creature': row['creature'],
                        'entry': row.get('entry', ''), 'source': row['source'], 'verdict': verdict,
                        'scan_flags': row['flags'], 'class': cls,
                        'textured': textured, 'coverage': round(cov, 3), 'white': round(white, 3),
                        'top_margin': round(top, 3), 'bottom_margin': round(bottom, 3),
                        'shot': str(f.relative_to(out)), 'page': pg, 'slot': sl,
                        'rect': ','.join(map(str, rects[sl]))})
    missing = [rows[i]['path'] for i in range(len(models)) if i not in done]
    rc = list(results[0].keys()) if results else []
    with (out / 'report.tsv').open('w') as fh:
        fh.write('\t'.join(rc) + '\n')
        for r in sorted(results, key=lambda r: (r['class'], -int(r['spawns'] or 0))):
            fh.write('\t'.join(str(r[c]) for c in rc) + '\n')
    (out / 'missing.txt').write_text(''.join(m + '\n' for m in missing))
    from collections import Counter
    counts = Counter(r['class'] for r in results)
    click.echo('classes: ' + ', '.join(f'{k} {v}' for k, v in counts.most_common()))
    vc = Counter(r['verdict'] for r in results if r['verdict'])
    click.echo('verdicts: ' + (', '.join(f'{k} {v}' for k, v in vc.most_common()) or 'none'))
    if missing:
        click.echo(f'{len(missing)} models never rendered (missing.txt; a crash/drop page repeats in every pass)')
    # review sheets: labelled crops per class (not OK)
    for cls in ('SUSPECT', 'REVIEW', 'CLOSEUP', 'WHITE', 'BODY', 'EMPTY'):
        sel = sorted((r for r in results if cls in (r['class'], r['verdict'])), key=lambda r: -int(r['spawns'] or 0))
        if not sel:
            continue
        cell, lab, per_row = 140, 26, 8
        sheet = Image.new('RGB', (per_row * cell, ((len(sel) + per_row - 1) // per_row) * (cell + lab)), (0, 0, 0))
        dr = ImageDraw.Draw(sheet)
        cache: Dict[str, Image.Image] = {}
        for j, r in enumerate(sel):
            img = cache.setdefault(r['shot'], Image.open(out / r['shot']).convert('RGB'))
            x0, y0, x1, y1 = map(int, r['rect'].split(','))
            tile = img.crop((x0, y0, x1 + 1, y1 + 1)).resize((cell - 4, cell - 4))
            cx, cy = (j % per_row) * cell, (j // per_row) * (cell + lab)
            sheet.paste(tile, (cx + 2, cy + 2))
            name = r['path'].rsplit('/', 1)[-1][:-3]
            dr.text((cx + 2, cy + cell), name[:22], fill=(255, 255, 255))
            dr.text((cx + 2, cy + cell + 12), f"{r['spawns']} sp #{r['entry']}", fill=(180, 180, 180))
        sheet.save(out / f'sheet-{cls}.png')
    click.echo(f'report: {out / "report.tsv"}')


PORTRAIT_FIX_MARK = 'I-490 portrait camera'


def _portrait_humanoid_counts() -> Dict[str, Tuple[int, int]]:
    """Model path -> (humanoid creatures, all creatures) using it: creature_template.type 7 through
    creature_template_model -> CreatureDisplayInfo -> CreatureModelData."""
    from commands.sql import run_mysql_query
    from commands.terrain import _dbc_query
    ok, out = _dbc_query('SELECT d.id, m.model_path FROM creaturedisplayinfo d '
                         'JOIN creaturemodeldata m ON m.id = d.model_id')
    if not ok:
        raise click.ClickException(f'display query failed: {out}')
    model_of = {}
    for line in out.splitlines()[1:]:
        did, _, path = line.partition('\t')
        if did.isdigit():
            p = re.sub(r'[\\/]+', '/', path).lower()
            model_of[int(did)] = re.sub(r'\.(mdx|mdl)$', '.m2', p)
    ok, out = run_mysql_query('SELECT m.CreatureDisplayID, t.type FROM creature_template_model m '
                              'JOIN creature_template t ON t.entry = m.CreatureID')
    if not ok:
        raise click.ClickException(f'creature query failed: {out}')
    counts: Dict[str, List[int]] = {}
    for line in out.splitlines()[1:]:
        did, _, typ = line.partition('\t')
        mp = model_of.get(int(did)) if did.isdigit() else None
        if mp and typ.strip().isdigit():
            c = counts.setdefault(mp, [0, 0])
            c[0] += int(typ) == 7
            c[1] += 1
    return {k: (v[0], v[1]) for k, v in counts.items()}


def _portrait_humanoid(path: str, counts: Dict[str, Tuple[int, int]]) -> bool:
    if path.startswith('character/'):
        return True
    h, n = counts.get(path, (0, 0))
    return n > 0 and h * 2 > n


@model.command('portrait-fix')
@click.option('--sheet', 'sheet_dir', type=click.Path(exists=True, file_okay=False), default=None,
              help='A portrait-sheet OUTDIR: fix our files whose verdict there is SUSPECT or REVIEW (not WHITE)')
@click.option('--model', 'only', multiple=True, help='Also these model paths (substring of the path, repeatable)')
@click.option('--ratio', type=float, default=1.6, show_default=True,
              help='Frame height at the head / head size (stock median ~1.2 = head only; 1.6 = head and shoulders)')
@click.option('--y', 'y_pos', type=float, default=0.2, show_default=True,
              help='Head centre height in the frame, -1 bottom .. 1 top')
@click.option('--preview', 'preview_png', type=click.Path(dir_okay=False), default=None,
              help='PNG: per model the sheet tile (if any), the current camera and the new one (offline render)')
@click.option('--out', 'out_dir', type=click.Path(file_okay=False), default=None,
              help='Write the fixed .m2 files here at their client paths (portrait-sheet --overlay tests them)')
@click.option('--skip', multiple=True, help='Leave these model paths out (substring, repeatable)')
@click.option('--head', 'head_mode', type=click.Choice(['bone', 'front']), default='bone', show_default=True,
              help='bone: key bone 6 / attachment 11. front: the front tip of the mesh (beasts whose head bone '
                   'is missing or on the body: rat, mine spider, warhorse, void terror)')
@click.option('--front-share', type=float, default=0.18, show_default=True,
              help='--head front: share of the body length counted as head')
@click.option('--min-share', type=float, default=0.3, show_default=True,
              help='Smallest frame height as a share of the model height (a small head on big shoulders)')
@click.option('--head-bone', 'head_bones', type=int, multiple=True,
              help='The head is these bones\' subtrees (bone index, repeatable), in place of key bone 6: the '
                   'nian\'s two heads. One model per run')
@click.option('--head-at', 'head_at', default=None,
              help='"X,Y,Z,SIZE": the head is this ball (model coordinates, Stand pose), for a face that is part of '
                   'a body bone (fel golem). One model per run')
@click.option('--view', 'view_opt', default=None,
              help='"AZ,EL": look from this azimuth / elevation (degrees; 0,0 = straight at the face) instead of '
                   'the least blocked view')
@click.option('--fit', 'fit_mode', type=click.Choice(['auto', 'humanoid', 'creature', 'ratio']), default='auto',
              show_default=True,
              help='auto: humanoid (character/ paths, models whose creatures are mostly type 7) = the head alone '
                   'like stock; others = the whole head plus a little, no wasted background. ratio: the old '
                   '--ratio / --y / --min-share framing')
@click.option('--write', is_flag=True, help='Record the fixes in zep-hd-curated/curate_transforms.json')
def model_portrait_fix(sheet_dir, only, ratio, y_pos, preview_png, out_dir, skip, head_mode, front_share, min_share,
                       head_bones, head_at, view_opt, fit_mode, write):
    """I-490: aim portrait cameras at the head, head and shoulders, in the Stand pose.

    For each model, from the file the client loads:
      auto  the model has a Head key bone (or Head attachment 11): the head's centre and size are taken over
            the whole Stand loop (portraits play Stand), and the camera is placed so the frame is --ratio head
            sizes tall (at least --min-share of the model's height: a small head on big shoulders, the Infernal) with
            the head at --y. The view keeps the camera's own direction when it looks at the model's front and
            nothing blocks the head, else the least blocked front three-quarter view.
      fov   no head data, and a close-up: the camera stays put and only its fov is corrected. The HD/retroport converters wrote
            a constant 0.70 for every camera (stock uses 0.95 / 1.14 / 0.785): the stock fov when the camera is
            stock's, else 0.95.
    The previews are textured offline renders of the frame the client freezes on (Stand t=0, v67; lib/portrait_render,
    `zep model portrait-render` - matched client tiles at IoU 0.88-0.99 on 34 models, 2026-12-17): judge the
    --preview and ship; no F-219 run per fix. A client shot is still needed only when the framing depends on
    particles or lighting, which the offline render does not model.

    \b
      zep model portrait-fix --model mistfox --preview fix.png --out /tmp/fix
      zep model portrait-fix --model mistfox --write        # zep-hd-curated: then zep model curate --apply, PATCH-Q

    Recipes: an `m2.camera.set` op (absolute pos / target / fov) appended to the path's curate_transforms recipe
    (an earlier I-490 op is replaced), result_sha256 recomputed; a path with no recipe for the shipped file (none at all, or
    only recipes for another source's file) gets one with base_sha256 = the file curate ships today, and base_winner: true (curate applies it also where no pick
    ships the file, and to its own retail conversions). Only zep-hd-curated files are written; others are listed: for those copy the --out file over the owning
    zpak's source-assets and parsed-assets copies and build its patch (zep-gilneas-start mistfox, PATCH-Z).

    \b
    Hand framing, for a model the head finders miss (one model per run; read --preview, then F-219):
      --head-bone N [--head-bone M]  the head is these bones' subtrees (list them with the bone table in I-490)
      --head-at X,Y,Z,SIZE           the head is a ball given by hand
      --view AZ,EL                   a fixed view; with --ratio below 1.6 when the measured head carries horns
                                     or a mane (elite wyvern 0.7)

    Traps:
      - Camera tracks must be all zero (m2.camera.set refuses otherwise); every HD camera checked was.
      - A model without a Stand sequence, or with its Stand keys in a missing .anim, is posed at rest
        (the note column says so).
      - The head is centred on the still frame (Stand variation 0, t=0) and sized over the Stand loop, so an
        animated portrait (portraitStill 0) keeps it in frame too.
    """
    import csv
    import hashlib
    import json
    from PIL import Image, ImageDraw
    from lib import m2_ops
    from lib import portrait_camera as pc
    from lib.model_sources import stock_asset

    win = _winning_m2_files(('.m2', '.anim', '.skin'))

    def read(k: str):
        if k in win:
            return win[k][1].read_bytes()
        sp = stock_asset(k)
        return sp.read_bytes() if sp else None

    targets: Dict[str, dict] = {}
    if sheet_dir:
        for r in csv.DictReader(open(Path(sheet_dir) / 'report.tsv'), delimiter='\t'):
            if r['source'] != 'STOCK' and r['verdict'] in ('SUSPECT', 'REVIEW') and r['class'] != 'WHITE' \
                    and r['path'].startswith('creature/'):
                r['_sheet'] = sheet_dir
                targets[r['path']] = r
    if only:
        for p in win:
            if p.endswith('.m2') and p.startswith(('creature/', 'character/')) and any(o.lower() in p for o in only):
                targets.setdefault(p, {'path': p})
    if not targets:
        raise click.ClickException('nothing selected: give --sheet and/or --model')
    if (head_bones or head_at) and len([p for p in targets if not any(k.lower() in p for k in skip)]) > 1:
        raise click.ClickException(f'--head-bone / --head-at fit one model; this selects {len(targets)}: '
                                   + ', '.join(sorted(targets)))
    try:
        at = tuple(float(v) for v in head_at.split(',')) if head_at else None
        vw = tuple(float(v) for v in view_opt.split(',')) if view_opt else None
    except ValueError:
        raise click.ClickException('--head-at takes X,Y,Z,SIZE and --view AZ,EL (numbers)')
    if (at and len(at) != 4) or (vw and len(vw) != 2):
        raise click.ClickException('--head-at takes X,Y,Z,SIZE and --view AZ,EL')
    head_fn = None
    if at:
        head_fn = lambda q: pc.fixed_head(q, at[:3], at[3])      # noqa: E731
    elif head_mode == 'front':
        head_fn = lambda q: pc.front_head(q, front_share)        # noqa: E731

    humanoid = _portrait_humanoid_counts() if fit_mode == 'auto' else {}
    results = []
    for p in sorted(targets):
        if any(k.lower() in p for k in skip):
            continue
        if p not in win:
            click.echo(f'  {p}: stock file, skipped')
            continue
        src, f = win[p]
        data = f.read_bytes()
        mf, _v = pc.decode(data)
        cam = mf.portrait()
        if cam is None or mf.version != 264:
            click.echo(f'  {p}: {"no portrait camera" if cam is None else f"v{mf.version}"}, skipped')
            continue
        pose = pc.stand_pose_range(data, lambda a, b: read(re.sub(r'\.m2$', f'{a:04d}-{b:02d}.anim', p)),
                                   head_fn=head_fn, head_bones=list(head_bones) or None)
        if fit_mode == 'ratio':
            a = pc.auto_portrait(cam, pose, ratio, y_pos, min_share=min_share, view=vw)
        else:
            kind = fit_mode if fit_mode != 'auto' else ('humanoid' if _portrait_humanoid(p, humanoid) else 'creature')
            a = pc.fit_portrait(cam, pose, *(pc.FIT_HUMANOID if kind == 'humanoid' else pc.FIT_CREATURE), view=vw)
            if a:
                a = (a[0], a[1], a[2], f'{kind} fit, {a[3]}')
        if a:
            method, (pos, tgt, fov, view) = 'auto', a
        else:
            sp = stock_asset(p)
            scam = pc.decode(sp.read_bytes())[0].portrait() if sp else None
            if abs(cam.fov - 0.70) > 1e-3:
                click.echo(f'  {p}: no head data and fov {cam.fov:.3f} (not the converter constant), skipped')
                continue
            if targets[p].get('class') not in (None, 'CLOSEUP'):
                click.echo(f'  {p}: no head data and not a close-up (a wider fov would not help), skipped')
                continue
            fov = scam.fov if scam and pc.same_camera(cam, scam) else 0.95
            method, pos, tgt, view = 'fov', cam.pos, cam.target, 'own'
        new = pc.Camera(cam.index, cam.type, fov, cam.near, cam.far, tuple(pos), tuple(tgt))
        op = {'op': 'm2.camera.set', 'index': cam.index, 'pos': [round(c, 4) for c in pos],
              'target': [round(c, 4) for c in tgt], 'fov': round(fov, 4)}
        try:
            fixed, _log = m2_ops.apply_ops_bytes(data, [op])
        except (m2_ops.M2OpError, ValueError) as e:
            click.echo(f'  {p}: {e}, skipped')
            continue
        results.append(dict(path=p, src=src, file=f, data=data, fixed=fixed, op=op, method=method, view=view,
                             cam=cam, new=new, pose=pose, row=targets[p]))
        click.echo(f'  {p}: {method} ({view}) {pose.note}')

    if preview_png:
        from lib import portrait_render as pr
        prf = pr.Files()
        S, lab = 120, 14
        img = Image.new('RGB', (3 * (S + 4), len(results) * (S + lab)), (0, 0, 0))
        dr = ImageDraw.Draw(img)
        for i, r in enumerate(results):
            y0 = i * (S + lab)
            row = r['row']
            if row.get('rect'):
                x0_, y0_, x1_, y1_ = map(int, row['rect'].split(','))
                img.paste(Image.open(Path(row['_sheet']) / row['shot']).convert('RGB')
                          .crop((x0_, y0_, x1_ + 1, y1_ + 1)).resize((S, S)), (0, y0))
            try:   # textured, as the client draws it since v67 (lib/portrait_render.py)
                for col, m2b in ((1, r['data']), (2, r['fixed'])):
                    tile, _info, _row = pr.render_display(prf, model=r['path'], size=(S, S), m2_override=m2b)
                    img.paste(tile, (col * (S + 4), y0))
            except LookupError as e:
                click.echo(f"  {r['path']}: flat preview ({e})")
                skin = read(re.sub(r'\.m2$', '00.skin', r['path']))
                tris = pc.skin_triangles(skin) if skin else []
                img.paste(pc.render_preview(r['cam'], r['pose'].verts, tris, S, r['pose'].head_center), (S + 4, y0))
                img.paste(pc.render_preview(r['new'], r['pose'].verts, tris, S, r['pose'].head_center), (2 * (S + 4), y0))
            dr.text((2, y0 + S), f"{r['path'].rsplit('/', 1)[-1][:-3][:24]}  {r['method']}", fill=(255, 255, 255))
        img.save(preview_png)
        click.echo(f'preview: {preview_png} (sheet tile | current | new)')

    if out_dir:
        for r in results:
            dst = Path(out_dir) / r['path'].upper()
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(r['fixed'])
        click.echo(f'{len(results)} fixed files in {out_dir}')

    if write:
        from lib import hd_curate_fixes as hcf
        raw = json.loads(hcf.RECIPES.read_text())
        written = 0
        for r in results:
            if r['src'] != 'zep-hd-curated':
                click.echo(f'  not written ({r["src"]} ships it): {r["path"]}')
                continue
            sha = hashlib.sha256(r['data']).hexdigest()
            key = next((k for k in raw if k.lower() == r['path']), r['path'])
            entries = raw.get(key)
            lst = entries if isinstance(entries, list) else ([entries] if entries else [])
            rec = next((e for e in lst if e.get('result_sha256') == sha), None) or \
                next((e for e in lst if e.get('base_sha256') == sha and not e.get('result_sha256')), None)
            pending = next((e for e in lst if e.get('base_sha256') == sha), None)
            if rec is None and pending is not None:
                # written but not applied by curate yet: a camera-only recipe is rewritten (a rerun before curate);
                # one with other ops would lose them, since the fixed bytes carry only the camera
                if any(o.get('op') != 'm2.camera.set' for o in pending.get('ops', [])):
                    click.echo(f'  not written: {r["path"]} ships the unapplied base of a recipe with other ops '
                               '(run curate first)')
                    continue
                rec = pending
            if rec is None and any(PORTRAIT_FIX_MARK in (e.get('note') or '') for e in lst):
                # the camera recipe already exists for another file: today's winner is still the output of an older
                # write (a rerun before curate --apply); a second recipe on that stale file would never apply
                click.echo(f'  not written: {r["path"]} has an I-490 recipe for another file (run curate --apply first)')
                continue
            if rec is None:
                # no recipe, or recipes for another source's file only (viciouswarkodo: the pack file has a particle
                # recipe, the retail-retroport conversion ships): a recipe of its own, matched by base_sha256
                rec = {'source': '?', 'note': '', 'base_sha256': sha, 'ops': []}
                try:
                    man = json.loads((hcf.RECIPES.parent / 'curate_manifest.json').read_text())['files']
                    rec['source'] = (man.get(r['path'].upper()) or ['?'])[0]
                except (OSError, ValueError, KeyError):
                    pass
                lst.append(rec)
            rec['ops'] = [o for o in rec.get('ops', []) if not (o.get('op') == 'm2.camera.set' and
                                                              o.get('index') == r['op']['index'])] + [r['op']]
            # only the same camera's op is replaced: the fixed bytes were made from today's winner, which
            # carries the recipe's other ops (ghost.m2: camera 1 from the first pass, camera 0 now)
            hand = ''.join([f', head bones {list(head_bones)}' if head_bones else '',
                            f', head at {head_at}' if head_at else '',
                            ', head front ' + str(front_share) if head_mode == 'front' and not head_at else '',
                            f', view {view_opt}' if view_opt else ''])
            note = (f"{PORTRAIT_FIX_MARK}: {r['method']} framing (zep model portrait-fix, ratio {ratio}, y {y_pos}, "
                    f"min share {min_share}{hand})")
            rec['note'] = (re.sub(r'(\S*, y [-\d.]+(, min share [\d.]+)?\)\.\s*)?' + re.escape(PORTRAIT_FIX_MARK) +
                                  r'.*?\)\.\s*', '', rec.get('note') or '').strip()
                           + (' ' if rec.get('note') else '') + note + '.').strip()
            rec['result_sha256'] = hashlib.sha256(r['fixed']).hexdigest()
            rec['base_winner'] = True      # curate applies it even where no pick ships the file (today's winner)
            raw[key] = lst if len(lst) > 1 or isinstance(entries, list) else lst[0]
            written += 1
        hcf.RECIPES.write_text(json.dumps(raw, indent=1) + '\n')
        click.echo(f'{written} recipes written to {hcf.RECIPES}; next: zep model curate --apply, PATCH-Q build')


@model.command('portrait-triage')
@click.option('--paths', 'paths_file', type=click.Path(exists=True, dir_okay=False), default=None,
              help='Model paths, one per line (default: every spawned path of logs/portrait-camera-scan.tsv)')
@click.option('-o', '--out', 'out_tsv', type=click.Path(dir_okay=False), required=True, help='TSV report')
def model_portrait_triage(paths_file, out_tsv):
    """I-490: score every model's frozen portrait frame (Stand t=0, what the v67 client freezes on).

    For the file the client loads (served MPQs, `_winning_m2_files(shipped=True)`) and the STOCK file of the same
    path, the portrait camera and the Stand t=0 pose give the head framing (lib/portrait_camera.head_framing):
    ratio = frame height at the head / head size, x / y = head centre in the frame (-1..1). Thresholds are the
    stock files' own spread, so a flag means "frames unlike stock". Read the flagged tiles before fixing:
    `zep model portrait-render` (offline, matches the client) then `portrait-fix`.

    \b
    Flags:
      FOV0        camera fov ~0: the portrait is blank (HD beholder, nerubiancaster, quirajgladiator)
      NO_CAMERA   no portrait camera: the client frames the whole model
      HEAD_OFF    the head centre is outside the frame or behind the camera
      HEAD_CUT    the head reaches past the frame edge by more than a quarter of its size (top / sides)
      TOO_CLOSE   ratio under stock's 2nd percentile (eye / jaw close-up: Blackwald Fox mistfox)
      TOO_FAR     ratio over stock's 98th percentile (body shot)
      NO_HEAD     no Head bone / attachment: judge the tile by eye (informational)
    Example:
      zep model portrait-triage -o Zeppelin-Tools/f219-runs/i490-harpy/sweep/triage.tsv
    """
    import csv
    import re
    from lib import portrait_camera as pc
    from lib.model_sources import stock_asset
    root = Path(__file__).resolve().parents[2]
    if paths_file:
        paths = [ln.strip().lower() for ln in open(paths_file) if ln.strip()]
    else:
        rep = root / 'logs' / 'portrait-camera-scan.tsv'
        paths = sorted({r['path'] for r in csv.DictReader(open(rep), delimiter='\t')
                        if r['spawns'] not in ('', '0')})
    win = _winning_m2_files(('.m2', '.anim', '.skin'), shipped=True)

    def reader(stock: bool):
        def read(k: str):
            if not stock and k in win:
                return win[k][1].read_bytes()
            sp = stock_asset(k)
            return sp.read_bytes() if sp else None
        return read

    def frame(p: str, stock: bool) -> dict:
        read = reader(stock)
        data = read(p)
        if not data:
            return {'state': 'missing'}
        try:
            mf, _v = pc.decode(data)
        except Exception as e:                  # noqa: BLE001 - a model the decoder refuses is reported
            return {'state': f'decode: {e}'}
        cam = mf.portrait()
        if cam is None:
            return {'state': 'no_camera'}
        d = {'state': 'ok', 'fov': cam.fov}
        try:
            pose = pc.stand_pose(data, lambda a, b: read(re.sub(r'\.m2$', f'{a:04d}-{b:02d}.anim', p)))
        except Exception as e:                  # noqa: BLE001
            d['state'] = f'pose: {e}'
            return d
        hf = pc.head_framing(cam, pose)
        if hf is None:
            d['state'] = 'no_head'
            return d
        d.update(ratio=hf.ratio, x=hf.x, y=hf.y, front=hf.in_front)
        return d

    rows = []
    for i, p in enumerate(paths):
        ours = frame(p, False)
        st = frame(p, True) if p in win else ours
        rows.append((p, win[p][0] if p in win else 'STOCK', ours, st))
        if i % 100 == 99:
            click.echo(f'  {i + 1}/{len(paths)}')
    sr = sorted(st['ratio'] for _p, _s, _o, st in rows if 'ratio' in st and st.get('front'))
    lo, hi = pc.percentile(sr, 0.02), pc.percentile(sr, 0.98)
    click.echo(f'stock head ratio: p2 {lo:.2f}, median {pc.percentile(sr, 0.5):.2f}, p98 {hi:.2f} ({len(sr)} files)')
    counts: Dict[str, int] = {}
    with open(out_tsv, 'w', newline='') as fh:
        w = csv.writer(fh, delimiter='\t')
        w.writerow(['path', 'source', 'flags', 'fov', 'ratio', 'x', 'y', 'stock_ratio', 'state'])
        for p, src, o, st in rows:
            fl = []
            if o['state'] == 'no_camera':
                fl.append('NO_CAMERA')
            if o.get('fov') is not None and o['fov'] < 0.05:
                fl.append('FOV0')
            elif 'ratio' in o:
                half = 1.0 / max(o['ratio'], 1e-6)      # head half-size in frame units (-1..1)
                if not o['front'] or abs(o['x']) > 1 or abs(o['y']) > 1:
                    fl.append('HEAD_OFF')
                elif o['y'] + half > 1 + half / 2 or abs(o['x']) + half > 1 + half / 2:
                    fl.append('HEAD_CUT')
                if o['front'] and o['ratio'] < lo:
                    fl.append('TOO_CLOSE')
                if o['front'] and o['ratio'] > hi:
                    fl.append('TOO_FAR')
            elif o['state'] == 'no_head':
                fl.append('NO_HEAD')
            for f in fl:
                counts[f] = counts.get(f, 0) + 1
            fmt = lambda v: f'{v:.3f}' if isinstance(v, float) else ''   # noqa: E731
            w.writerow([p, src, ','.join(fl), fmt(o.get('fov')), fmt(o.get('ratio')), fmt(o.get('x')),
                        fmt(o.get('y')), fmt(st.get('ratio')), o['state']])
    click.echo('flags: ' + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())) + f'\nreport: {out_tsv}')


@model.command('portrait-render')
@click.argument('specs', nargs=-1, required=True)
@click.option('-o', '--out', 'out_dir', type=click.Path(file_okay=False), required=True,
              help='Output folder: a PNG per spec and sheet.png')
@click.option('--size', default='120x120', show_default=True,
              help='Frame size WxH in pixels: the aspect decides the view (the M2 fov is diagonal). ElvUI target '
                   'portrait ~78x76, portrait-sheet tiles 120x120')
@click.option('--overlay', type=click.Path(exists=True, file_okay=False), default=None,
              help='Files at their client paths that win over the shipped ones (`portrait-fix --out`): render a '
                   'candidate fix before writing or shipping it')
@click.option('--compare', 'sheet_dir', type=click.Path(exists=True, file_okay=False), default=None,
              help='A portrait-sheet OUTDIR: put the client tile beside each render and print the silhouette IoU')
@click.option('--before', is_flag=True, help='With --overlay: also render the shipped file, beside the candidate')
def model_portrait_render(specs, out_dir, size, overlay, sheet_dir, before):
    """I-490: textured OFFLINE render of 3D unit portraits, as the client draws them since WowClient64 v67.

    \b
    SPEC = display:<CreatureDisplayInfo id> | entry:<creature entry> | an M2 path (creature/wolf/wolf.m2;
    drawn with the skins of its lowest display), optionally "Label=SPEC".
      zep model portrait-render -o /tmp/pr display:1132 entry:1860 creature/scorpion/scorpion.m2
      zep model portrait-fix --model scorpion --out /tmp/fix ...      # a candidate camera
      zep model portrait-render -o /tmp/pr --overlay /tmp/fix --before creature/scorpion/scorpion.m2

    Follows the client source (lib/portrait_render.py has the full list): Stand variation 0 at t=0 (the still
    portrait's frame since v67), the camera SetCameraByIndex(0) picks (I-442 rule, camera tracks at t=0), the
    DIAGONAL M2 fov with the frame's aspect, near-plane clipping, the display's skins and geoset data, materials
    (alpha key 224/255 or 128/255 per M2AlphaKey.txt, translucent, additive), skin 00.

    Traps:
      - Lighting is approximate: judge framing and textures, not shading.
      - Not drawn: particles/ribbons (none at the freeze anyway), attached weapons/helmets, texture animation.
      - Character-model NPCs (extended display info) draw with their bake, hair and ears, without helmet, shoulders.
      - A missing or unreadable texture draws magenta and is listed: that is a renderer or data fault, never
        "how it looks". Chase it.
      - portraitStill 0 (animated portraits) plays the whole Stand loop: this shows its first frame only.
    """
    import csv
    from PIL import Image, ImageDraw
    from lib import portrait_render as pr
    from lib.display_reach import _q

    try:
        W, H = (int(v) for v in size.lower().split('x'))
    except ValueError:
        raise click.ClickException('--size takes WxH, e.g. 120x120')
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    shipped = pr.Files()
    cand = pr.Files(Path(overlay)) if overlay else shipped
    client = {}
    if sheet_dir:
        for r in csv.DictReader(open(Path(sheet_dir) / 'report.tsv'), delimiter='\t'):
            if r.get('rect') and r.get('shot'):
                client[r['path']] = r

    rows = []
    for i, raw in enumerate(specs):
        label, spec = raw.split('=', 1) if '=' in raw and not raw.startswith(('display:', 'entry:')) else ('', raw)
        did, model = None, None
        try:
            if spec.startswith('display:'):
                did = int(spec[8:])
            elif spec.startswith('entry:'):
                r = _q(f'SELECT CreatureDisplayID FROM creature_template_model WHERE CreatureID = {int(spec[6:])} '
                       f'ORDER BY Idx LIMIT 1')
                if not r:
                    raise LookupError(f'{spec}: no creature_template_model row')
                did = int(r[0][0])
            else:
                model = spec.replace('\\', '/').lower()
            tiles = []
            if overlay and before:
                img0, info0, row = pr.render_display(shipped, did, model, (W, H))
                tiles.append(('shipped', img0, info0))
            img, info, row = pr.render_display(cand, did, model, (W, H))
            tiles.append(('overlay' if overlay else 'offline', img, info))
        except (LookupError, ValueError) as e:
            click.echo(f'  {spec}: {e}')
            continue
        except Exception as e:                  # one bad model is reported, it never stops a sweep
            click.echo(f'  {spec}: RENDER FAILED {type(e).__name__}: {e}')
            continue
        mp = row['model']
        ct = None
        if mp in client:
            r = client[mp]
            x0, y0, x1, y1 = map(int, r['rect'].split(','))
            ct = Image.open(Path(sheet_dir) / r['shot']).convert('RGB').crop((x0, y0, x1 + 1, y1 + 1)).resize((W, H), Image.LANCZOS)
        name = f'{i:02d}-{mp.rsplit("/", 1)[-1][:-3]}'
        for tag, im, inf in tiles:
            im.save(out / f'{name}-{tag}.png')
        score = pr.iou(pr.coverage(ct), pr.coverage(tiles[-1][1])) if ct is not None else None
        missing = sorted({m for _t, _im, inf in tiles for m in inf.missing})
        notes = sorted({n for _t, _im, inf in tiles for n in inf.notes})
        rows.append(dict(label=label or (f'display {row["id"]}' if row['id'] else mp.rsplit('/', 1)[-1]), model=mp,
                         source=cand.source(mp), tiles=tiles, client=ct, iou=score, missing=missing, notes=notes))
        click.echo(f'  {name}: display {row["id"]} {cand.source(mp)} cam {tiles[-1][2].camera_index} '
                   f'fov {tiles[-1][2].fov:.3f}' + (f' IoU {score:.2f}' if score is not None else '')
                   + (f'  MISSING {", ".join(missing)}' if missing else '') + (f'  ({"; ".join(notes)})' if notes else ''))
    if not rows:
        raise click.ClickException('nothing rendered')
    S, lab = 200, 34
    cols = max(len(r['tiles']) + (r['client'] is not None) for r in rows)
    sheet = Image.new('RGB', (cols * (S + 4), len(rows) * (S + lab)), (14, 14, 18))
    dr = ImageDraw.Draw(sheet)
    for k, r in enumerate(rows):
        y = k * (S + lab)
        cells = ([('client v67', r['client'])] if r['client'] is not None else []) + [(t, im) for t, im, _ in r['tiles']]
        for c, (tag, im) in enumerate(cells):
            sheet.paste(im.resize((S, int(S * H / W)), Image.LANCZOS), (c * (S + 4), y))
            dr.text((c * (S + 4) + 3, y + 3), tag, fill=(255, 255, 255))
        txt = f"{r['label']}  {r['model'].rsplit('/', 1)[-1]}  [{r['source']}]"
        if r['iou'] is not None:
            txt += f"  IoU {r['iou']:.2f}"
        dr.text((3, y + S + 2), txt, fill=(255, 209, 0))
        if r['missing']:
            dr.text((3, y + S + 17), 'MISSING ' + ', '.join(r['missing'])[:80], fill=(255, 80, 80))
    sheet.save(out / 'sheet.png')
    click.echo(f'sheet: {out / "sheet.png"}')


@model.command('render')
@click.argument('specs', nargs=-1, required=True)
@click.option('--out', '-o', type=click.Path(file_okay=False), required=True, help='output folder (a PNG per model)')
@click.option('--sheet', 'sheet_name', default='sheet.png', show_default=True, help='labelled sheet file in --out ("" = none)')
@click.option('--cols', type=int, default=5, show_default=True)
def model_render(specs, out, sheet_name, cols):
    """Render models in the ACF-216 model viewer (headless Chromium) and lay them out on a labelled sheet (ACF-247).

    \b
    SPEC = go:<GameObjectDisplayInfo id> | creature:<CreatureDisplayInfo id> | an M2/MDX path,
    optionally prefixed "Label=":
        zep model render -o renders/camp "Banner=go:10510" "Rope=go:7538" go:6479 \\
            "world/generic/passivedoodads/feathers/featherbigbrown.m2" creature:4900
    Props/paths use the pane of the model option that ships (viewer pick, else current); creature displays get
    their own skins mapped (lib.rare_render.pane_url). Tiles are cropped to the model: NOT to scale.
    For a whole scene (terrain, NPCs, lighting, animation) use `zep client scene` - the real client.
    """
    from lib import model_render as mr
    parsed = [tuple(s.split('=', 1)) if '=' in s and not s.startswith(('go:', 'creature:')) else ('', s) for s in specs]
    rows = mr.render(parsed, Path(out), log=click.echo)
    for r in rows:
        click.echo(f"  {r['label']:24s} {r['png']}  ({r['path']})")
    if sheet_name:
        click.echo(mr.sheet(rows, Path(out) / sheet_name, cols=cols))


@model.command('scene')
@click.option('--at', 'at', required=True, help='scene centre "x y z" (world coordinates, as .gps)')
@click.option('--map', 'map_id', type=int, default=1, show_default=True)
@click.option('--out', '-o', type=click.Path(dir_okay=False), required=True, help='output .webm (video, full colour), .gif, or .png with --still')
@click.option('--facing', type=float, default=0.0, show_default=True, help='direction the camera looks (radians, as an orientation)')
@click.option('--distance', type=float, default=22, show_default=True, help='camera distance from the centre (yd)')
@click.option('--pitch', type=float, default=20, show_default=True, help='camera height angle (degrees)')
@click.option('--turn', type=float, default=40, show_default=True, help='orbit swept (degrees), centred on --facing')
@click.option('--slide', type=float, default=6, show_default=True,
              help='yd the camera slides sideways over the clip, with the orbit (0 = orbit only)')
@click.option('--bounce/--no-bounce', default=False, show_default=True, help='go there and back (a clean loop)')
@click.option('--seconds', type=float, default=4, show_default=True)
@click.option('--fps', type=int, default=None, help='frames a second [default: 24 for .webm, 8 for .gif]')
@click.option('--width', type=int, default=800, show_default=True)
@click.option('--height', type=int, default=500, show_default=True)
@click.option('--radius', type=float, default=150, show_default=True, help='spawns within this many yd are placed')
@click.option('--still', is_flag=True, help='one PNG at --facing instead of a GIF')
@click.option('--no-creatures', is_flag=True, help='gameobjects only')
@click.option('--max-mb', type=float, default=9.5, show_default=True, help='GIF size budget (Discord: 10 MB)')
@click.option('--time', 'light_time', default='12:00', show_default=True,
              help="time of day HH:MM for the zone's Light.dbc light and fog")
@click.option('--no-light', is_flag=True, help="the engine's default light, no fog (as before ACF-247 step 3)")
@click.option('--no-water', is_flag=True, help='skip the liquids (water.js draws MH2O water, ocean, lava, slime)')
@click.option('--pane-arg', 'pane_args', multiple=True, help='extra pane.html flag k=v (debug, e.g. nomips=1)')
def model_scene(at, map_id, out, facing, distance, pitch, turn, slide, bounce, seconds, fps, width, height, radius, still,
                no_creatures, max_mb, light_time, no_light, no_water, pane_args):
    """Render a map scene OFFLINE - terrain, ADT doodads and WMOs, plus the world DB's gameobject and creature
    spawns - to a WebM video or GIF with a moving camera, or a still PNG (ACF-247). No client, no worldserver, no restart: a
    spawn shows as soon as its SQL is applied. Use it to check placement before handing content back.

    \b
        zep model scene --at "-5304 -2840 -55" --facing 0.75 --distance 18 -o camp.webm
        zep model scene --at "-5304 -2840 -55" --facing 0.75 --distance 24 -o camp.gif
        zep model scene --at "-5304 -2840 -55" --facing 0.75 --still -o camp.png

    \b
    Camera: one eased move over --seconds: an orbit of --turn degrees plus a sideways slide of --slide yd
    (the middle frame frames --at). WebM = VP8 at the bitrate that fits --max-mb, full colour (Discord plays it
    inline); GIF = 96-192 colours, autoplays everywhere but bands on terrain.

    \b
    Files resolve in client load order (enabled zpaks' parsed-assets, then STOCK), so it shows what ships.
    Drawn by the ACF-216 viewer engine in headless Chromium (lib/scene_offline.py has the engine traps):
      * creatures wear their display skins and play their default (Stand) animation; doodads animate
      * character-model NPCs (dwarves, tauren, ...) wear their NPC bake, hair and gear geosets, helmet and
        shoulders; every NPC holds or sheathes its creature_equip_template weapons as in game (addon bytes2 =
        sheath state). The output lists each item and why one is not drawn. No weapon glows or item particles
      * every NPC stands idle: emote states (work, sit, talk) are not played
      * zone light and fog from Light.dbc at --time (the client's light blend for the spot); no shadows, no sun or
        moon, no weather.
      * water, ocean, lava and slime from the tiles' MH2O, drawn by the page (cli/assets/modelviewer/water.js: the
        engine itself never draws liquids): zone river/ocean colours and alphas by depth, animated surface
        texture, zone fog; no reflections, waves or shore foam. `zep client scene` is still the exact in-game look (needs the spawns live)
      * WMO gameobject displays are skipped; GO/creature rotation is yaw only
    Takes ~2 min on the host iGPU (WebGL on RADV via ANGLE Vulkan): ~30 s to stream the area, a settle phase,
    ~0.6 s a 720p frame incl. capture. ZEP_SCENE_GPU=cpu = SwiftShader, ~10x slower (~1 s a frame + slow load).
    """
    from lib import scene_offline as so
    x, y, z = (float(v) for v in at.replace(',', ' ').split())
    fps = fps or (24 if str(out).lower().endswith('.webm') else 8)
    rep = so.render(map_id, (x, y, z), Path(out), facing=facing, distance=distance, pitch_deg=pitch, turn_deg=turn, slide=slide,
                    light_time=None if no_light else light_time, water=not no_water,
                    bounce=bounce, seconds=seconds, fps=fps, width=width, height=height, radius=radius, still=still,
                    max_mb=max_mb, creatures=not no_creatures,
                    pane_args=dict(a.split('=', 1) for a in pane_args), log=click.echo)
    for s in rep['skipped']:
        click.echo(f"  skipped creature guid {s['guid']} entry {s['entry']} display {s['display']}: {s['why']}")
    names = {}
    for s in rep['spawns']:
        if 'key' in s:
            names.setdefault(s['key'], set()).add(s['entry'])
    for a in rep['attached']:
        click.echo(f"  {'item' if a['status'] == 'drawn' else 'ITEM'} on entry {'/'.join(map(str, sorted(names[a['key']])))}"
                   f" (display {a['key'].split('_')[0]}): {a['slot']} {a['model'].rsplit('/', 1)[-1]} - {a['status']}")
    for m in rep['missing'][:20]:
        click.echo(f'  missing file: {m}')
    ld = rep['load']
    click.echo(f"loaded in {ld['load_s']:.0f} s ({rep['requests']} files, {ld['pending']} still pending), "
               f"settled in {ld['settle']} rounds ({100 * ld.get('dark', 0):.1f}% black pixels), "
               f"{ld['frames']} frames in {ld['render_s']:.0f} s" + (f"; page errors: {ld['errors']}" if ld['errors'] else ''))
    if still:
        click.echo(f"{rep['png']}  ({rep['size'] // 1024} KB)")
    elif 'video' in rep:
        click.echo(f"{rep['video']}  {rep['frames']} frames {rep['width']}x{rep['height']}, VP8 {rep['kbps']} kbit/s, "
                   f"{rep['size'] / 1e6:.1f} MB")
    else:
        click.echo(f"{rep['gif']}  {rep['frames']} frames {rep['width']}x{rep['height']}, {rep['colours']} colours, "
                   f"{rep['size'] / 1e6:.1f} MB")


@model.command('skin-slots')
@click.option('--zpak', 'zpaks', multiple=True,
              help='Only displays this zpak\'s dbc/ SQL writes (repeatable), e.g. zep-gilneas-start')
@click.option('--display', 'displays', multiple=True, type=int, help='Only these display ids (repeatable)')
@click.option('--spawned-only', is_flag=True, help='Only displays a creature_template_model row uses')
@click.option('--fill-sql', type=click.Path(dir_okay=False),
              help='Write an idempotent DBC SQL file filling each BLANK slot from its siblings (lib.skin_slots.sibling_fill)')
@click.option('--layout', is_flag=True,
              help='Also list shipped skins with the STOCK picture layout on a swapped mesh whose UVs differ (LAYOUT)')
@click.option('--tag', default='I-604', show_default=True, help='Tracker tag for the --fill-sql header')
def model_skin_slots(zpaks, displays, spawned_only, fill_sql, layout, tag):
    """ACI-564: displays whose LOADED model reads a skin slot the display leaves blank (draws WHITE).

    For every live CreatureDisplayInfo row (character-model rows with an extra are skipped) it loads the
    M2 the client loads (enabled zpaks by patch letter + priority, only files the served MPQ lists, else
    stock) and checks each texture record of type 11/12/13 against texture_variation_1/2/3:

    \b
      BLANK    the slot the model reads is empty          -> untextured white batch
      MISSING  the name has no <model dir>/<name>.blp in any served patch or the stock client
      EFFECT   the slot is blank and only blended overlay passes (layer > 0, blend >= 2) read it: still a
               defect, the unset texture binds the renderer's white default, an additive white wash
               (HD water elemental slot 2, which the pack's own row 28992 fills with watersplasharm)
      STOCK    blank, but the mesh is the stock one: the row draws as in the stock client (Blizzard test rows)
      LAYOUT   (--layout only) the skin ships, but it is the stock picture on a mesh with other UVs, so it
               lands on the wrong body parts; candidates, look at each one (lib.skin_slots.stock_layout)

    A slot counts only when a batch of the loaded <name>00.skin, on a geoset the display shows
    (creature_geoset_data), samples it: HD meshes carry type 11/12/13 records no batch reads (ACI-604).
    --fill-sql FILE writes one UPDATE per BLANK display, each blank slot taken from the displays on the
    same model when that BLP ships (rules match / stem / colour / common / lone, lib.skin_slots.display_fill),
    EFFECT slots too; a slot with no usable sibling stays listed. STOCK rows are never filled. It reads the rows from the
    zpak SQL without FILE, not from the live DBC database, so running it again gives the whole file. Put the file in the zpak that
    ships the mesh (zep-hd-curated/dbc/[I-604]_creaturedisplayinfo.sql), `zep dbc db apply --changed`, PATCH-Z.

    Typical cause: an HD/retroport mesh adds a skin slot (zep-hd-curated Ogre02: type 13 loincloth) and a
    display row from ANOTHER zpak (a faithful Cata port) never fills it. Fix in the later-applying zpak; the
    goblin/Gilneas gen does it with profile flag fill_skin_slots (goblin_gen/skin_slots.py).
    Memory: reference_hd_model_swap_blank_monster_skins, feedback_m2_texture_type_dbc.

    \b
    Examples:
        zep model skin-slots --zpak zep-gilneas-start --zpak zep-goblin-start
        zep model skin-slots --display 30492
        zep model skin-slots --spawned-only --layout
        zep model skin-slots --spawned-only --fill-sql 'zpaks/zep-hd-curated/dbc/[I-604]_creaturedisplayinfo.sql'
    """
    from commands.terrain import _dbc_query
    from commands.sql import run_mysql_query
    from lib import model_sources as ms
    from lib import skin_slots
    from lib import skin_fill as sf

    def rows(sql):
        ok, out = _dbc_query(sql)
        if not ok:
            raise click.ClickException(out)
        lines = out.splitlines()
        hdr = lines[0].split('\t')
        return [dict(zip(hdr, l.split('\t'))) for l in lines[1:]]

    if fill_sql:
        # the rows as the zpak files build them WITHOUT the file being written: live rows already hold its
        # fills, so they would not count as blank and would drop out of the regenerated file (ACI-604)
        cdi, cmd = skin_slots.shipped_rows(Path(__file__).resolve().parents[2], skip_file=Path(fill_sql))
    else:
        cdi = {int(r['id']): r for r in rows('SELECT id, model_id, extended_display_info_id, texture_variation_1, '
                                             'texture_variation_2, texture_variation_3, creature_geoset_data '
                                             'FROM creaturedisplayinfo')}
        cmd = {int(r['id']): r for r in rows('SELECT id, model_path FROM creaturemodeldata')}

    only = set(displays) or None
    root = Path(__file__).resolve().parents[2] / 'zpaks'
    owner: Dict[int, str] = {}
    for z in zpaks:
        delta = ms.parse_zpak_dbc(root / z / 'dbc')
        ids = {k for _, k, _ in delta.ops['creaturedisplayinfo'] if isinstance(k, int)}
        for d in ids:
            owner.setdefault(d, z)
        only = (only or set()) | ids
    users: Dict[int, List[str]] = {}
    ok, out = run_mysql_query('SELECT ctm.CreatureDisplayID, ct.entry, ct.name FROM creature_template_model ctm '
                              'JOIN creature_template ct ON ct.entry = ctm.CreatureID')
    for line in (out.splitlines()[1:] if ok else []):
        p = line.split('\t')
        if len(p) == 3 and p[0].isdigit():
            users.setdefault(int(p[0]), []).append(f'{p[1]} {p[2]}')
    if spawned_only:
        only = (only if only is not None else set(cdi)) & set(users)

    win = _winning_m2_files(('.m2', '.blp', '.skin'), shipped=True)

    def m2_file(p):
        return win[p][1] if p in win else ms.stock_asset(p)

    def skin_file(p):
        return m2_file(p[:-3] + '00.skin')

    def has_blp(p):
        return p in win or ms.stock_asset(p) is not None

    found = skin_slots.audit(cdi, cmd, m2_file, has_blp, only, skin_file=skin_file)
    if layout:
        found += skin_slots.stock_layout(cdi, cmd, m2_file, m2_file, only, swapped=lambda p: p in win)
    for f in found:
        src = win.get(f['model'], ('stock',))[0]
        if f['kind'] == 'BLANK' and src == 'stock':
            f['kind'] = 'STOCK'                          # stock mesh + stock row: draws as the stock client does
        who = '; '.join(users.get(f['display'], [])[:3]) or '-'
        click.echo(f"{f['display']:>6}  slot{f['slot']} {f['kind']:<7} {f['name'] or '-':<28} "
                   f"{f['model']} [{src}]  {owner.get(f['display'], '')}  {who}")
    click.echo(f'{len(found)} finding(s) over {len(only) if only is not None else len(cdi)} display(s)')
    if fill_sql:
        sibs: Dict[str, List[Tuple[str, str, str]]] = {}
        for r in cdi.values():
            m = cmd.get(int(r.get('model_id') or 0))
            if m and not int(r.get('extended_display_info_id') or 0):
                sibs.setdefault(skin_slots.norm_model(m.get('model_path')), []).append(skin_slots.names(r))
        blank: Dict[int, List[int]] = {}
        for f in found:
            if f['kind'] in ('BLANK', 'EFFECT'):    # STOCK rows are listed, never filled
                blank.setdefault(f['display'], []).append(f['slot'])
        colours: Dict[str, object] = {}

        def colour_of(path_n):
            if path_n not in colours:
                colours[path_n] = None
                f = win[path_n][1] if path_n in win else ms.stock_asset(path_n)
                if f:
                    try:
                        from PIL import Image
                        colours[path_n] = Image.open(f).convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
                    except Exception:
                        pass
            return colours[path_n]

        lines, left = [], []
        for did in sorted(blank):
            path = next(f['model'] for f in found if f['display'] == did)
            folder = path.rsplit('/', 1)[0] + '/'
            hard = {n for _, n in sf.texture_table(m2_file(path).read_bytes())}
            spare = sorted(k[len(folder):-4] for k in win if k.startswith(folder) and k.endswith('.blp')
                           and '/' not in k[len(folder):] and k not in hard)
            got, how = skin_slots.display_fill(
                skin_slots.names(cdi[did]), sibs.get(path, []),
                lambda n: has_blp(folder + n.lower() + '.blp'), lambda n: colour_of(folder + n.lower() + '.blp'),
                spare=spare, want=[i - 1 for i in blank[did]])
            sets = [f"`{skin_slots.SLOTS[i - 1]}` = '{got[i - 1].replace(chr(39), chr(39) * 2)}'"
                    for i in blank[did] if got[i - 1]]
            left += [f'{did} slot{i}' for i in blank[did] if not got[i - 1]]
            if sets:
                who = '; '.join(users.get(did, [])[:2])
                rule = ','.join(f'{i + 1}:{r}' for i, r in sorted(how.items()))
                lines.append(f"UPDATE `creaturedisplayinfo` SET {', '.join(sets)} WHERE `id` = {did};"
                             f"  -- {path} [{rule}] {who}")
        Path(fill_sql).write_text(
            f'-- [{tag}] stock displays on a mesh this zpak swaps: fill each skin slot a visible batch of the\n'
            f'-- loaded mesh samples but the row leaves blank (draws untextured white), from the displays on the\n'
            f'-- same model. Generated by `zep model skin-slots --spawned-only --fill-sql`; regenerate, do not edit.\n'
            f'-- Applies after [F-216]_creaturedisplayinfo.sql (filename order). Idempotent UPDATEs.\n\n'
            + '\n'.join(lines) + '\n')
        click.echo(f'{fill_sql}: {len(lines)} display(s) filled; no sibling for: {", ".join(left) or "none"}')


@model.command('anim-weights')
@click.argument('paths', nargs=-1, required=True, type=click.Path(exists=True, dir_okay=False))
@click.option('--anim', 'anim_id', type=int, help='animation id to change (AnimationData id, e.g. 135 Fly)')
@click.option('--weight', 'weights', multiple=True,
              help='VARIATION=WEIGHT, repeat for every variation; weights sum to 32767 (0x7FFF)')
def model_anim_weights(paths, anim_id, weights):
    """List or set an M2's animation variation weights (M2Sequence.frequency), in place (ACI-537).

    The 3.3.5 client picks one variation of an animation by these weights every time it starts
    the animation. A model can carry a variation that does not look like its name. RAVEN.M2
    Fly (135) var 1 is a 4 s glide with the wings held still, at weight 16383 = half the time, so
    Gilnean Crows took off without flapping at random. Find such a variation with
    the list view (duration, flags) plus a bone-motion check, then zero its weight.

    Without --anim it only lists the sequences. With --anim, name EVERY variation of that id and
    make the weights sum to 32767, so the weighted pick never falls through. Same file size,
    nothing else moves. Edit the source-assets file AND its parsed-assets copy (a same-size
    edit is skipped by --parse-build), then build the zpak's patch.

    \b
    Example (ACI-537, Gilnean Crow always flaps):
        zep model anim-weights --anim 135 --weight 0=32767 --weight 1=0 \\
          zpaks/zep-gilneas-start/mpq/source-assets/CREATURE/Raven/raven.M2 \\
          zpaks/zep-gilneas-start/mpq/parsed-assets/CREATURE/RAVEN/RAVEN.M2
    """
    from lib.m2_anim_weights import sequences, set_weights
    for p in paths:
        data = Path(p).read_bytes()
        if anim_id is not None:
            w = {}
            for spec in weights:
                v, _, f = spec.partition('=')
                w[int(v)] = int(f)
            try:
                new = set_weights(data, anim_id, w)
            except ValueError as e:
                raise click.ClickException(f"{p}: {e}")
            if new != data:
                Path(p).write_bytes(new)
            data = new
        click.echo(p)
        for i, aid, var, dur, flags, freq, vnext, alias in sequences(data):
            if anim_id is None or aid == anim_id:
                click.echo(f"  seq {i:3d}  anim {aid:4d} var {var}  {dur:6d} ms  flags 0x{flags:x}  "
                           f"weight {freq:5d}  next {vnext} alias {alias}")


@model.command('split-bone')
@click.argument('m2_path', type=click.Path(exists=True, dir_okay=False))
@click.option('--bone', type=int, default=None, help='Body root bone to make the torso key bone')
@click.option('--blend', type=int, default=None, help='Also set the blend time (ms) of attack and wound sequences')
def model_split_bone(m2_path, bone, blend):
    """ACI-191: make a SWIMMING or FLYING creature attack with its whole body.

    While a unit swims, flies or moves, the 3.3.5a client plays its attack, wound
    and cast on one key bone and what hangs under it: key bone 4 (SpineLow) if the
    model has it, else 6 (Head). The rest keeps the swim loop. With neither, no
    attack plays at all. Many retail models have only Head, so only the head bites.

    Without --bone: report which skinned bones an attack drives in water.
    With --bone N: make N key bone 4 and hang it under bone 0 (it needs a parent,
    or the attack never ends and the client hangs).

    \b
    Traps: v264 only; bone 0 must be still; use the untouched attack keys, not a
    head-rebased copy; edits in place and clears the parsed-assets copy (the file
    size does not change, so a parse build would skip it).

    \b
    Example:
        zep model split-bone zpaks/zep-models/mpq/source-assets/Creature/MonstrousEel/monstrouseel.m2 --bone 1 --blend 150
    """
    from lib.m2_split_bone import report, split_at
    p = Path(m2_path)
    data = p.read_bytes()

    def show(label, d):
        key, idx, drives, rest = report(d)
        click.echo(f'{label}: torso key bone {key} on bone {idx}; attack in water drives skinned bones '
                   f'{sorted(drives)}, not {sorted(rest)}')
    try:
        show('Now', data)
        if bone is None:
            return
        out, lines = split_at(data, bone, blend)
    except ValueError as e:
        raise click.ClickException(str(e))
    p.write_bytes(out)
    for line in lines:
        click.echo('  ' + line)
    show('After', out)
    _invalidate_parsed(p)


@model.command('wheel-spin')
@click.argument('m2_path', type=click.Path(exists=True, dir_okay=False))
@click.option('--turns', 'turns_spec', default=None,
              help='anim:turns per loop, comma separated, e.g. "5:4,4:1,13:-1" (Run 4 turns, Walk 1, WalkBackwards -1)')
@click.option('--force', is_flag=True, help='Replace rotation keys the wheel bones already have')
def model_wheel_spin(m2_path, turns_spec, force):
    """ACI-548: key a wheel spin into an M2 whose wheels ride as a vehicle PASSENGER.

    The 3.3.5a client turns wheel key bones (key-bone id 27..34) procedurally from
    the unit's OWN forward movement (CGUnit_C::RotateWheels). A model carried in a
    vehicle seat (Gilneas stagecoach carriage 38756 in harness 43353's seat 2) has
    no movement of its own, so its wheels never turn. This writes +Y rotation keys
    (whole turns per loop: seamless whatever the spoke count) onto every wheel key
    bone in the listed sequences; the carriage plays them through the vehicle's
    mirrored animation (VehicleSeat flags_b 0x10000).

    Without --turns: report the wheel bones and their keys only.

    \b
    Pick turns from the ride speed: turns = speed(yd/s) * length(s) / (2 pi r),
    r = the wheel bone pivot z (what the client uses), rounded to a whole number.
    Traps: v264 only; a Flying spline freezes procedural wheels but not these keys;
    edits source-assets in place and clears the parsed-assets copy.

    \b
    Example:
        zep model wheel-spin zpaks/zep-gilneas-start/mpq/source-assets/CREATURE/GilneasStagecoach/GilneasStagecoach_Carriage.M2 --turns 5:4,4:1,13:-1
    """
    from lib.m2_wheels import add_spin, wheel_bones
    p = Path(m2_path)
    data = p.read_bytes()
    for w in wheel_bones(data):
        click.echo(f"bone {w['bone']} Wheel{w['key'] - 26} pivot {tuple(round(v, 2) for v in w['pivot'])} "
                   f"rotation keys per sequence {w['rot_keys']}")
    if not turns_spec:
        return
    turns = {}
    for part in turns_spec.split(','):
        aid, _, t = part.partition(':')
        turns[int(aid)] = float(t)
    try:
        out, rep = add_spin(data, turns, force)
    except ValueError as e:
        raise click.ClickException(str(e))
    p.write_bytes(out)
    for line in rep:
        click.echo('  ' + line)
    click.echo(f'Wrote {p} ({len(data)} -> {len(out)} bytes)')
    _invalidate_parsed(p)
