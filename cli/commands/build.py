"""
Build operations for Zeppelin-Craft CLI.

Commands:
    zep build patch-mpq            Build client patches (MPQ files)
    zep build patch-register       Manage patch register
    zep build mpq-tools            MPQ archive operations
    zep build exe                  WoW.exe binary patcher
"""

import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import click

from lib.logging_config import get_logger
from lib.manifest import load_manifest
from lib.patch_builder import (
    build_patch as run_patch_build,
    discover_patches,
    get_zpak_parsed_assets,
    get_zpak_preprocessors,
)
from lib.patch_register import (
    DEFAULT_NGINX_PATH,
    format_register_summary,
    format_version,
    get_patch_output_path,
    load_register,
    regenerate_register,
    save_register,
    update_patch_entry,
)

logger = get_logger('commands.build')


@click.group(invoke_without_command=True)
@click.pass_context
def build(ctx):
    """Build operations."""
    if ctx.invoked_subcommand is None:
        # Interactive: choose patch-mpq or patch-register
        choice = _top_level_menu()
        if choice == 'patch-mpq':
            ctx.invoke(build_patch)
        elif choice == 'patch-register':
            ctx.invoke(build_register, show=True)


# =============================================================================
# build patch
# =============================================================================

@build.command('patch-mpq')
@click.option('--patch', '-p', 'patch_letter',
              help='Patch letter to build (e.g., Z, O, B)')
@click.option('--build', '-b', 'build_only', is_flag=True,
              help='Pack existing parsed-assets into MPQ (no preprocessing)')
@click.option('--parse', is_flag=True,
              help='Run preprocessors only (no packing)')
@click.option('--parse-build', 'parse_build', is_flag=True,
              help='Run preprocessors then pack into MPQ')
@click.option('--dry-run', '-n', is_flag=True,
              help='Show what would be built without building')
@click.option('--channel', type=click.Choice(['release', 'dev']), default='release', show_default=True,
              help='dev = build into nginx DEV/ for test hosts (F-241); release MPQ/ and register untouched')
@click.pass_context
def build_patch(ctx, patch_letter: Optional[str],
                build_only: bool, parse: bool, parse_build: bool,
                dry_run: bool, channel: str):
    """Build client patches (MPQ files).

    Interactive mode walks through patch selection and build options.
    Flags allow fully non-interactive builds for scripting.

    Examples:
        zep build patch-mpq                     # Interactive guided flow
        zep build patch-mpq -p Z               # Select PATCH-Z, choose build mode
        zep build patch-mpq -p Z --build       # Pack PATCH-Z (no preprocessing)
        zep build patch-mpq -p Z --parse       # Run preprocessors only (no pack)
        zep build patch-mpq -p Z --parse-build # Run preprocessors then pack
        zep build patch-mpq --dry-run          # Preview what would be built
        zep build patch-mpq -p Z --build --channel dev   # test build for test hosts (F-241, `zep build dev`)
    """
    # --parse = preprocessors only (no pack)
    # --parse-build = preprocessors + pack
    parse_only = False
    if parse:
        parse_only = True  # --parse means preprocess only
    if parse_build:
        parse = True       # --parse-build means preprocess + pack
        parse_only = False
    craft_root = ctx.obj['craft_root']
    nginx_path = DEFAULT_NGINX_PATH
    dev = channel == 'dev'
    if dev:
        # F-241: the same build into DEV/ with DEV's own register. Release MPQ/, its register, the test-client
        # links, register regeneration and the talent browser are not touched.
        from lib import dev_channel
        if not patch_letter:
            raise click.ClickException('--channel dev needs -p LETTER')
        nginx_path = dev_channel.DEV_DIR
        nginx_path.mkdir(parents=True, exist_ok=True)

    # Discover patches
    patches = discover_patches(craft_root)
    if not patches:
        click.echo("No zpaks with client_patch assignments found")
        return

    # Load register
    register = load_register(nginx_path)

    # --- Step 1: Select patch ---
    if patch_letter:
        letter = patch_letter.upper()
        if letter not in patches:
            click.echo(f"No zpaks assigned to PATCH-{letter}")
            click.echo(f"Available: {', '.join(sorted(patches.keys()))}")
            return
        selected = [letter]
        # If no explicit mode flags, show build mode menu
        if not parse and not build_only and not dry_run:
            mode = _build_mode_menu(letter, patches, register, nginx_path)
            if mode is None:
                return
            modes = {letter: mode}
        else:
            modes = {letter: {'parse': parse, 'parse_only': parse_only}}
    else:
        # Interactive: pick a patch
        result = _select_patch_menu(patches, register, nginx_path)
        if result is None:
            return
        if result == 'ALL':
            selected = sorted(patches.keys())
            all_mode = _build_all_mode_menu(patches)
            if all_mode is None:
                return
            modes = {letter: all_mode.copy() for letter in selected}
        else:
            selected = [result]
            # Show build mode menu
            mode = _build_mode_menu(result, patches, register, nginx_path)
            if mode is None:
                return
            modes = {result: mode}

    if dry_run:
        click.echo("\n[DRY RUN] Preview of build operations:\n")

    # --- Step 2: Build selected patches ---
    # ACT-219: until building.end() a starting test client gets the complete set from before this build.
    building = None
    if not dry_run and not dev and any(not m.get('parse_only') for m in modes.values()):
        from lib import patch_snapshot
        building = patch_snapshot.begin_build(nginx_path)
    start = time.time()
    built = 0
    failed = 0
    built_patches = []

    # Capture old versions before building
    old_versions = {}
    for letter in selected:
        patch_name = f"PATCH-{letter}.MPQ"
        old_versions[patch_name] = register.get('patches', {}).get(patch_name, {}).get('version', 0)

    for letter in selected:
        zpaks = patches[letter]
        patch_name = f"PATCH-{letter}.MPQ"
        zpak_names = ', '.join(z['name'] for z in zpaks)
        mode = modes.get(letter, {})

        click.echo(f"\n{'=' * 60}")
        click.echo(f"  {patch_name}  ({zpak_names})")
        click.echo(f"{'=' * 60}")

        ok = run_patch_build(letter, zpaks, nginx_path, register,
                             parse=mode.get('parse', False),
                             parse_only=mode.get('parse_only', False),
                             dry_run=dry_run)

        if ok:
            built += 1
            built_patches.append(patch_name)
        else:
            failed += 1

    if dev and not dry_run and built > 0:
        for pname in list(register.get('patches', {})):
            if pname not in [f"PATCH-{l}.MPQ" for l in selected] + [f"PATCH-{l}" for l in selected]:
                continue
            entry = register['patches'][pname]
            if entry.get('group'):
                raise click.ClickException(f"{pname} is in launcher group {entry['group']!r}: DEV cannot override one letter")
            floor = dev_channel.dev_floor(pname)
            if entry.get('version', 0) <= floor:   # the DEV band: never a version release has used or will use
                from lib.patch_register import next_version
                entry['version'] = next_version(floor)
            entry['build_source'] = 'dev'
        dev_channel.save_dev(register)
        for pname in built_patches:
            v = register.get('patches', {}).get(pname, register.get('patches', {}).get(pname.replace('.MPQ', ''), {})).get('version')
            click.echo(click.style(f"\nDEV {pname} v{format_version(v) if v else '?'} - test hosts get it on their next sync", fg='green'))

    if building and not built:
        building.end()

    # Save register and regenerate to keep in sync with manifests (release channel only)
    if not dry_run and built > 0 and not dev:
        if save_register(register, nginx_path):
            for pname in built_patches:
                new_ver = register.get('patches', {}).get(pname, {}).get('version', '?')
                old_ver = old_versions.get(pname, 0)
                click.echo(f"\n{pname} register updated "
                           f"(v{format_version(old_ver)} -> v{format_version(new_ver)})")
        else:
            click.echo(click.style("\nWarning: Failed to save patch register", fg='yellow'))

        # Auto-regenerate to sync metadata from zpak manifests
        regen = regenerate_register(craft_root, nginx_path)
        orphans = regen.get('orphans', [])
        if orphans:
            click.echo(f"  Cleaned {len(orphans)} orphan register entries")

        # F-219: idle test client slots take the new patches; a locked or running one does at its next start.
        if building:
            building.end()
        from commands.client import refresh_if_present
        refresh_if_present()

        # PATCH-Z just exported the DBC database to .dbc files; regenerate the
        # talent browser from that same data so client + web stay in sync.
        if 'PATCH-Z.MPQ' in built_patches:
            click.echo(f"\n{'=' * 60}")
            click.echo("  Talent Tree Browser (F-185)")
            click.echo(f"{'=' * 60}")
            try:
                _deploy_talent_browser(ctx, nginx_path / 'talents')
            except Exception as e:
                click.echo(click.style(
                    f"  Talent browser regen failed (patch build OK): {e}", fg='yellow'))
            click.echo(f"\n{'=' * 60}")
            click.echo("  Zeppelin Database (F-246)")
            click.echo(f"{'=' * 60}")
            try:
                _deploy_db_site(ctx, nginx_path / 'db')
            except Exception as e:
                click.echo(click.style(
                    f"  Database site regen failed (patch build OK): {e}", fg='yellow'))

        # PATCH-I carries the custom icons; sync them into the desktop TalentEditor's
        # on-disk overlay so new custom talent icons show there (no editor rebuild).
        if 'PATCH-I.MPQ' in built_patches:
            click.echo(f"\n{'=' * 60}")
            click.echo("  TalentEditor Icon Sync")
            click.echo(f"{'=' * 60}")
            try:
                _sync_talent_editor_icons(ctx)
            except Exception as e:
                click.echo(click.style(
                    f"  TalentEditor icon sync failed (patch build OK): {e}", fg='yellow'))

    # Summary
    elapsed = time.time() - start
    click.echo(f"\n{'=' * 60}")
    if dry_run:
        click.echo(f"  [DRY RUN] Would build {built} patch(es)")
    elif failed == 0 and built > 0:
        click.echo(click.style(f"  Built {built} patch(es) in {elapsed:.1f}s{' (DEV channel)' if dev else ''}", fg='green'))
    elif failed > 0:
        click.echo(click.style(
            f"  Built {built}, failed {failed} in {elapsed:.1f}s", fg='yellow'))

# Tell zep-menu.py to skip flag picker — this command has its own interactive menus
build_patch.menu_passthrough = True


# =============================================================================
# Interactive Menus
# =============================================================================

def _top_level_menu() -> Optional[str]:
    """Show top-level build menu: client or register."""
    try:
        from simple_term_menu import TerminalMenu
    except ImportError:
        click.echo("Specify a subcommand: client, register, all")
        return None

    options = [
        "Patch MPQ         Build MPQ patch files",
        "Patch Register    View patch versions and checksums",
    ]

    menu = TerminalMenu(
        options,
        title="\n  zep build\n",
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    result = menu.show()

    if result is None:
        return None
    return ['patch-mpq', 'patch-register'][result]


def _select_patch_menu(patches: dict, register: dict,
                        nginx_path: Path) -> Optional[str]:
    """Show patch selection menu. Returns letter, 'ALL', or None."""
    try:
        from simple_term_menu import TerminalMenu
    except ImportError:
        click.echo("Specify --patch <letter> (e.g., -p Z)")
        return None

    options = []
    letters = []

    for letter in sorted(patches.keys()):
        zpaks = patches[letter]
        patch_name = f"PATCH-{letter}.MPQ"
        reg_entry = register.get('patches', {}).get(patch_name, {})

        name = reg_entry.get('name', zpaks[0]['name'])

        # File size
        output_path = get_patch_output_path(nginx_path, patch_name, register)
        if output_path.exists():
            size_mb = output_path.stat().st_size / (1024 * 1024)
            size_str = f"{size_mb/1024:.1f} GB" if size_mb >= 1024 else f"{size_mb:.0f} MB"
        else:
            size_str = "not built"

        option = f"PATCH-{letter}   {name[:30]:<30} {size_str:>10}"
        options.append(option)
        letters.append(letter)

    options.append("Build All")

    menu = TerminalMenu(
        options,
        title="\n  Select a patch to build:\n",
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    result = menu.show()

    if result is None:
        return None
    if result == len(options) - 1:  # "Build All"
        return 'ALL'
    return letters[result]


def _build_mode_menu(letter: str, patches: dict, register: dict,
                     nginx_path: Path) -> Optional[dict]:
    """Show build mode options for a specific patch.

    All patches get the same menu structure. If the patch has
    preprocessors or source-assets, shows Process + Build options.
    Otherwise just Build.

    Returns dict with mode flags, or None if cancelled.
    """
    try:
        from simple_term_menu import TerminalMenu
    except ImportError:
        return {'parse': False}

    zpaks = patches.get(letter, [])
    patch_name = f"PATCH-{letter}.MPQ"
    reg_entry = register.get('patches', {}).get(patch_name, {})
    name = reg_entry.get('name', zpaks[0]['name'] if zpaks else letter)

    # Check if any zpak has source-assets or named preprocessors
    has_source_assets = any(
        (Path(z['path']) / 'mpq' / 'source-assets').exists()
        for z in zpaks
    )
    all_preprocessors = []
    for z in zpaks:
        all_preprocessors.extend(get_zpak_preprocessors(z))

    options = []
    modes = []

    if has_source_assets or all_preprocessors:
        # Build preprocessor summary for display
        steps = ['resource-parser']
        steps.extend(all_preprocessors)
        steps_str = ', '.join(steps)

        options = [
            "Build            Pack existing parsed-assets into MPQ",
            "Process          Run preprocessors only (no pack)",
            "Process + Build  Run preprocessors, then pack into MPQ",
        ]
        modes = [
            {'parse': False},
            {'parse': True, 'parse_only': True},
            {'parse': True},
        ]

        # Show what preprocessors will run
        title = f"\n  PATCH-{letter} — {name}\n  Preprocessors: {steps_str}\n"
    else:
        options = [
            f"Build            Pack into {patch_name}",
        ]
        modes = [
            {'parse': False},
        ]
        title = f"\n  PATCH-{letter} — {name}\n"

    menu = TerminalMenu(
        options,
        title=title,
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    result = menu.show()

    if result is None:
        return None
    return modes[result]


def _build_all_mode_menu(patches: dict) -> Optional[dict]:
    """Show build mode options when building all patches.

    Checks if any patch has a preprocessor and offers parse options
    accordingly. Returns dict with mode flags, or None if cancelled.
    """
    try:
        from simple_term_menu import TerminalMenu
    except ImportError:
        return {'quick': False, 'parse': False}

    has_source_assets = any(
        (Path(z['path']) / 'mpq' / 'source-assets').exists()
        for zpaks in patches.values()
        for z in zpaks
    )

    options = []
    modes = []

    if has_source_assets:
        options = [
            "Build            Pack all patches from existing parsed-assets",
            "Process + Build  Run preprocessors first, then pack all",
            "Process Only     Run preprocessors only (no packing)",
        ]
        modes = [
            {'parse': False},
            {'parse': True},
            {'parse': True, 'parse_only': True},
        ]
    else:
        options = [
            "Build All        Pack all patches",
        ]
        modes = [
            {'parse': False},
        ]

    menu = TerminalMenu(
        options,
        title="\n  Build All Patches\n",
        menu_cursor="> ",
        menu_cursor_style=("fg_cyan", "bold"),
        menu_highlight_style=("fg_cyan", "bold"),
    )
    result = menu.show()

    if result is None:
        return None
    return modes[result]


# =============================================================================
# build skin-check (F-151)
# =============================================================================

@build.command('skin-check')
@click.option('--race', '-r', 'races', multiple=True, type=int, help='Race id(s) to check (default: playable 1-11)')
@click.option('--sex', '-s', 'sexes', multiple=True, type=int, help='Sex id(s): 0 male, 1 female (default: both)')
@click.option('--colour', '-c', 'colours', multiple=True, type=int, help='Only report these skin colours')
@click.option('--face', '-f', 'faces', multiple=True, type=int, help='Only report these face types (face findings)')
@click.option('--baked', is_flag=True, help='Also run the baked-marking detector (slow: aim it with -r/-s)')
@click.pass_context
def skin_check_cmd(ctx, races, sexes, colours, faces, baked):
    """Check the playable character skins as a build would ship them.

    Resolves every CharSections texture through the enabled zpaks' parsed-assets in patch load order over the
    stock client: missing / undecodable files and HD models wearing classic art are errors; faces off-colour
    from their body, stray dark blobs, missing face types and duplicate rows are warnings. Writes
    logs/skin_check/report.txt, findings.json and faces.png (a sheet of every flagged face - look at it).
    Runs before packing PATCH-L and PATCH-Q (errors stop the build) and PATCH-Z (report only).

    \b
    --baked adds the F-230 baked-marking detector (a skin or face carrying paint / tattoos its plain siblings
    lack). It compares each skin with its race/sex siblings, so it always analyses a whole race and sex
    (cached), then reports only the --colour / --face you name. Builds never run it. Example, checking the
    skins an agent just reworked:
        zep build skin-check --baked -r 4 -s 0 -c 33 -c 40 -f 5
    """
    from lib import skin_check
    errors, text, png = skin_check.run(ctx.obj['craft_root'], races or skin_check.PLAYABLE, baked=baked,
                                       sexes=set(sexes) or None, colours=set(colours) or None,
                                       faces=set(faces) or None)
    click.echo(text)
    if png:
        click.echo(f'\nflagged faces: {png}')
    if errors:
        raise SystemExit(1)


# =============================================================================
# build underwear-cloth (ACI-461)
# =============================================================================

@build.command('underwear-cloth')
@click.option('--race', '-r', required=True, type=int, help='Race id')
@click.option('--sex', '-s', required=True, type=int, help='0 male, 1 female')
@click.option('--colour', '-c', 'colours', multiple=True, required=True, type=int,
              help='Skin colours whose underwear to cut (all must wear the same garment)')
@click.option('--write', is_flag=True, help='Rewrite the textures (default: report only)')
@click.pass_context
def underwear_cloth_cmd(ctx, race, sex, colours, write):
    """Cut underwear textures down to the cloth, so body markings show on the skin round it.

    The client pastes underwear over the body markings on the upper legs (and the female upper torso). An
    underwear texture that also paints the skin there cuts every marking off in a straight line at the region's
    edge. This finds the cloth by comparing each texture with its own body skin, over all the colours given, and
    writes only the alpha planes in zep-skin-expansion's source-assets and parsed-assets. Pack PATCH-L after it.

    \b
    - Colours wearing a different garment (troll male 37 and 38) need their own run.
    - A texture shared by several colours changes for all of them.
    - An HD pack texture (death knight and stock colours, PATCH-Q) gets a cut copy <stem>_cloth.blp in
      zep-skin-expansion; point its charsections row at the copy, then ship PATCH-Z too.
    - The files are gitignored: re-run after mod907_import.py writes them again.
    Example, Sand Troll male:
        zep build underwear-cloth -r 8 -s 0 -c 22 -c 32 -c 33 -c 34 -c 35 -c 36 -c 39 -c 40 --write
    Dark Troll male: -s 0, colours 24-30 and 15-17 (death knight).
    Troll female: -s 1, colours 22, 24-30, 32-36, 39, 40, and 15-17 (death knight).
    Night elf female: -r 4 -s 1, colours 0-11, 13-24, 39-43, 45-48; then 44 alone (own garment).
    Illidari male: -r 4 -s 0, colours 40-44 (their runes run over the hips); again after `markings_regroup.py --clean 4:0:34`.
    `clean-skin --write` writes night elf 44-48 opaque again: run both night elf cuts after it.
    """
    from commands.wardrobe import _dbc_query_fn
    from lib import underwear_cloth
    for path, cloth in underwear_cloth.run(Path(ctx.obj['craft_root']), _dbc_query_fn('live'), race, sex, colours, write):
        click.echo(f"{'wrote' if write else 'would write'} {path.name}: {cloth:.0%} cloth")


# =============================================================================
# build marked-extra (ACI-461)
# =============================================================================

@build.command('marked-extra')
@click.option('--write', is_flag=True, help='Write the textures (default: report only)')
@click.option('--preview', type=click.Path(dir_okay=False), help='Save a sheet of the painted textures (PNG)')
@click.pass_context
def marked_extra_cmd(ctx, write, preview):
    """Paint a face marking onto the skins' _Extra textures (ears and the skin under the jaw of HD heads).

    The client lays markings on the composited skin only. When <extra>_Mark<...>.blp exists beside a skin's
    _Extra texture, the source client draws it in place of the plain one while that face marking is chosen.
    This writes those copies for every marking in PAINT (cli/lib/marked_extra.py) into zep-skin-expansion's
    source-assets and parsed-assets. Pack PATCH-L after it; no DBC row is needed.

    \b
    - Needs a client exe with the ACI-461 change; older ones ignore the files.
    - The paint belongs to the FACE marking: a body marking alone leaves ears and jaw plain.
    - A new skin colour for that sub-race goes into the colours of PAINT, or its ears stay plain.
    - The files are gitignored: re-run after mod907_import.py changes an _Extra texture.
    """
    import importlib.util
    from commands.wardrobe import _dbc_query_fn
    from lib import marked_extra
    craft = Path(ctx.obj['craft_root'])
    spec = importlib.util.spec_from_file_location('subrace_icons', craft / 'Scripts' / 'Character Skins' / 'subrace_icons.py')
    icons = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(icons)
    done = marked_extra.run(craft, _dbc_query_fn('live'), icons.write_blp_rgba, write)
    for rel, _, share in done:
        click.echo(f"{'wrote' if write else 'would write'} {rel}: {share:.0%} painted")
    if preview:
        from PIL import Image
        sheet = Image.new('RGB', (6 * 400, (len(done) + 5) // 6 * 400))
        for i, (_, im, _) in enumerate(done):
            sheet.paste(im.resize((396, 396)), (i % 6 * 400, i // 6 * 400))
        sheet.save(preview)


# =============================================================================
# build clean-skin (ACI-456)
# =============================================================================

@build.command('clean-skin')
@click.option('--write', is_flag=True, help='Write textures and SQL (default: report only)')
@click.option('--preview', type=click.Path(dir_okay=False), help='Save a sheet of the new textures (PNG)')
@click.option('--only', help='Limit --write / --preview to textures with this text in the name, and write no SQL')
@click.pass_context
def clean_skin_cmd(ctx, write, preview, only):
    """Build clean twins of skin colours that have markings baked in (table CLEAN in cli/lib/clean_skin.py).

    Each twin is a plain colour moved to the baked colour's tone, measured between the two colours' _Extra (HD head)
    textures, which carry the same art without the paint. Writes the textures (source- and parsed-assets of
    zep-skin-expansion), dbc/[F-230]_charsections_clean_skins.sql and the characters SQL that moves players over.

    \b
    - A new entry needs a free colour number and id block; never renumber a shipped colour.
    - Then: put the new colour in the glue list (CharacterCreate.lua), drop the baked one from BAKED in
      markings_glue.py and re-run it, apply both SQL files, build PATCH-L and PATCH-Z together.
    - The textures are gitignored: re-run after mod907_import.py.
    - It also patches single shipped textures (tables FACES, BODIES, SHINES, EXTRAS); --only za42_Extra writes one of those alone.
    - It writes opaque underwear: run `zep build underwear-cloth` for the night elf female after it (see its help).
    Example:
        zep build clean-skin --preview /abs/sheet.png
        zep build clean-skin --write
        zep build clean-skin --write --only _za42_Extra
    """
    import importlib.util
    from commands.wardrobe import _dbc_query_fn
    from lib import clean_skin
    from lib.wardrobe.eye_islands import island
    craft = Path(ctx.obj['craft_root'])
    skins = craft / 'Scripts' / 'Character Skins'
    spec = importlib.util.spec_from_file_location('markings_regroup', skins / 'markings_regroup.py')
    regroup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(regroup)
    spec = importlib.util.spec_from_file_location('body_markings', skins / 'body_markings.py')
    bm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bm)
    report, images = clean_skin.run(craft, _dbc_query_fn('live'), bm.resolver(), regroup.icons.write_blp_rgba, island,
                                    write, only)
    for line in ([] if only else report):
        click.echo(('wrote ' if write else 'would write ') + line)
    for name in (sorted(images) if only else []):
        click.echo(('wrote ' if write else 'would write ') + name)
    if preview:
        from PIL import Image, ImageDraw
        names = sorted(images)
        sheet = Image.new('RGB', (8 * 260, (len(names) + 7) // 8 * 276), (60, 120, 60))
        draw = ImageDraw.Draw(sheet)
        for i, n in enumerate(names):
            im = images[n].convert('RGB')
            im.thumbnail((256, 256))
            sheet.paste(im, (i % 8 * 260, i // 8 * 276 + 14))
            draw.text((i % 8 * 260, i // 8 * 276), n.rsplit('\\', 1)[-1][-34:], fill='white')
        sheet.save(preview)


# =============================================================================
# build mechagnome-models (ACF-230G)
# =============================================================================

@build.command('mechagnome-models')
@click.option('--write', is_flag=True, help='Write recipes, parsed-assets and manifest entries (default: report only)')
@click.option('--check', is_flag=True, help='Compare with the files and recipes in the zpak')
@click.option('--preview', type=click.Path(file_okay=False), help='Also write the files to DIR/MALE and DIR/FEMALE')
def mechagnome_models_cmd(write, check, preview):
    """Graft retail's mechagnome parts onto the gnome models (cli/lib/mechagnome_models.py has the geoset ids).

    Every run proves that the old geosets draw the same triangles, vertices, bones and batches as before, with geoset 0
    counted together with the parts it is cut into.

    \b
    - Ships with PATCH-Q: zep build patch-mpq -p Q --build. Never --parse-build.
    - The donors are pinned by sha256; facial_graft.py recipe gnome runs this again at its end.
    - New parts need ids of 2000 or less: the client always draws what is above.
    Example:
        zep build mechagnome-models --preview /abs/dir
        zep build mechagnome-models --write
    """
    from lib import mechagnome_models
    lines = mechagnome_models.run(write, check, preview)
    click.echo('\n'.join(lines))
    if any(x.startswith('DIFFERS') for x in lines):
        raise SystemExit(1)


# =============================================================================
# build skin-tones (ACI-457)
# =============================================================================

@build.command('skin-tones')
@click.option('--write', is_flag=True, help='Write textures and SQL (default: report only)')
@click.option('--preview', type=click.Path(dir_okay=False), help='Save a sheet of the new body textures (PNG)')
@click.pass_context
def skin_tones_cmd(ctx, write, preview):
    """Build new plain skin tones and sub-race copies of existing ones (table TONES in cli/lib/skin_tones.py).

    copy = same textures under a new number, blend = halfway between two colours, move = a colour moved to a target
    tone (skin pixels only). Writes the textures (source- and parsed-assets of zep-skin-expansion) and
    dbc/[I-457]_charsections_human_tones.sql.

    \b
    - Append to TONES only; never renumber or reorder a shipped colour (characters store the number).
    - Then: put the new colours in the glue lists (CharacterCreate.lua CHAR_CREATE_SUBRACES and, for plain human tones,
      CHAR_CREATE_HUMAN_FORM), apply the SQL, build PATCH-L and PATCH-Z together, restart the server (it checks a
      worgen's human form against CharSections).
    - The textures are gitignored: re-run after mod907_import.py.
    Example:
        zep build skin-tones --preview /abs/sheet.png
        zep build skin-tones --write
    """
    import importlib.util
    from commands.wardrobe import _dbc_query_fn
    from lib import skin_tones
    from lib.wardrobe.eye_islands import island
    craft = Path(ctx.obj['craft_root'])
    mods = {}
    for name in ('subrace_icons', 'body_markings'):
        spec = importlib.util.spec_from_file_location(name, craft / 'Scripts' / 'Character Skins' / f'{name}.py')
        mods[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mods[name])
    report, images = skin_tones.run(craft, _dbc_query_fn('live'), mods['body_markings'].resolver(),
                                    mods['subrace_icons'].write_blp_rgba, island, write)
    for line in report:
        click.echo(('wrote ' if write else 'would write ') + line)
    if preview:
        from PIL import Image, ImageDraw
        names = [n for n in sorted(images) if 'Naked' in n or 'Skin00_' in n]
        sheet = Image.new('RGB', (8 * 260, (len(names) + 7) // 8 * 276), (60, 120, 60))
        draw = ImageDraw.Draw(sheet)
        for i, n in enumerate(names):
            im = images[n].convert('RGB')
            im.thumbnail((256, 256))
            sheet.paste(im, (i % 8 * 260, i // 8 * 276 + 14))
            draw.text((i % 8 * 260, i // 8 * 276), n.rsplit('\\', 1)[-1][-34:], fill='white')
        sheet.save(preview)


# =============================================================================
# build female-blindfold (ACI-456)
# =============================================================================

@build.command('female-blindfold')
@click.option('--write', is_flag=True, help='Write textures and SQL (default: report only)')
@click.option('--preview', type=click.Path(file_okay=False), help='Save the layers as PNG into this folder')
@click.pass_context
def female_blindfold_cmd(ctx, write, preview):
    """Build the night elf female's Illidari blindfolds from the male ones (cli/lib/blindfold.py).

    The male layers (Face Markings 22 gold, 23 dark) are moved onto the female face by their place on the head, read
    from the two HD models. Writes Face Markings 24 / 25 (source- and parsed-assets of zep-skin-expansion) and
    dbc/[I-456]_charsections_female_blindfold.sql.

    \b
    - Re-run after markings_regroup.py changed the male layers, or after either night elf head mesh changed.
    - The creator offers them through ADDED in Scripts/Character Skins/markings_glue.py: re-run that script, apply the
      SQL, build PATCH-L and PATCH-Z together. The textures are gitignored.
    Example:
        zep build female-blindfold --preview /abs/dir
        zep build female-blindfold --write
    """
    import importlib.util
    from lib import blindfold
    from lib.wardrobe.blp import read_blp
    craft = Path(ctx.obj['craft_root'])
    mods = {}
    for name in ('subrace_icons', 'body_markings'):
        spec = importlib.util.spec_from_file_location(name, craft / 'Scripts' / 'Character Skins' / f'{name}.py')
        mods[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mods[name])
    report, images = blindfold.run(craft, mods['body_markings'].resolver(), mods['subrace_icons'].write_blp_rgba,
                                   read_blp, write)
    for line in report:
        click.echo(('wrote ' if write else 'would write ') + line if '.' in line.split(' ')[0] else line)
    if preview:
        Path(preview).mkdir(parents=True, exist_ok=True)
        for value, im in images.items():
            im.save(Path(preview) / f'NightElfFemaleBlindfold{value}.png')


# =============================================================================
# build register
# =============================================================================

@build.command('ground-decal')
@click.option('--zpak', '-z', required=True, help='zpak with a ground_decals.json')
@click.option('--preview', type=click.Path(file_okay=False), help='also write the textures as PNG here')
def build_ground_decal(zpak, preview):
    """Build flat ground pictures for boss mechanics from ground_decals.json (ACI-569).

    Pools, danger rings and burning ground as projected M2s with their own textures, sized in yards. Written to
    source-assets and parsed-assets (gitignored: the JSON is the source). Then ship with patch-mpq.

    Also lanes (a straight strip in front of the caster: `box`, painter `lane`) and head countdowns
    (`countdowns`: a billboard that counts down once from N seconds, for a head_effect). `on_top` (yards) draws a
    decal over others it overlaps, such as a warning over oil.

    \b
    The spell needs attributes_ex_5 0x40000000, or players with Projected Textures off (the client
    default) see nothing. Use a SpellVisualEffectName row with scale = min = max = 1.

    \b
    zep build ground-decal -z zep-dungeons --preview /tmp/decals
    """
    from lib.ground_decal import run
    craft = Path(__file__).resolve().parents[2]
    for f in run(craft / 'zpaks' / zpak, craft.parent / 'Zeppelin-Tools', Path(preview) if preview else None):
        click.echo('wrote ' + f)


@build.command('crucible')
@click.option('--pose', type=click.IntRange(0, 3), help='PREVIEW ONLY: the standing model is a still of this pour')
def build_crucible(pose):
    """Build the Deadmines crucible that tips and pours (ACI-569, Gilnid Mythic).

    Splits the stock GoblinMeltingPot doodad: the doodad keeps the cauldron, chains and small pots, the basin on
    the pillar becomes gameobject model Zep_Crucible.m2 with a pour over each corner (Custom0-3). Written to
    zep-dungeons source-assets and parsed-assets (gitignored: lib/crucible.py is the source). Ship with PATCH-Z.

    \b
    Never ship a --pose build. Preview (the offline scene renderer draws no gameobjects inside a dungeon building):
      zep build crucible --pose 0
      python3 ../Zeppelin-Tools/i569-blade/cruc_preview.py OUT.png 0.3 48 8
      zep build crucible
    """
    from lib.crucible import build as run
    craft = Path(__file__).resolve().parents[2]
    for f in run(craft / 'zpaks/zep-dungeons', craft.parent / 'Zeppelin-Tools', pose):
        click.echo('wrote ' + f)


@build.command('asset-mods')
@click.option('--verify', is_flag=True, help='Check every recipe (the only mode; required)')
@click.option('-z', '--zpak', 'only', multiple=True, help='Only this zpak (repeatable)')
@click.option('-q', '--quiet', is_flag=True, help='Leave out the list of recipes without a hash')
def build_asset_mods(verify, only, quiet):
    """Check the model and texture edit recipes against the files on disk (ACT-203).

    \b
    Reads model_transforms.json and asset_recipes*.json of every zpak:
      model_transforms.json  replays each recipe into a scratch folder (base hash, ops, result hash)
                             and compares the result with the file in parsed-assets
      asset_recipes*.json    base file, and the copies in source-assets and parsed-assets, by hash

    Every missing or drifted file is listed with its recipe (file:line) and where its base comes from;
    the command then exits 1. Recipes without a base or result hash are listed but do not fail. Writes
    nothing into a zpak. `zep doctor` runs the same check.

    A parsed-assets file that differs was edited by hand, or its recipe changed after the last parse
    build: record the edit in the recipe, or run the parse build again.

    \b
    Examples:
      zep build asset-mods --verify
      zep build asset-mods --verify -z zep-models
    """
    from lib.asset_verify import CRAFT, verify as run_verify
    if not verify:
        raise click.UsageError('Use --verify')
    zpaks = CRAFT / 'zpaks'
    for name in only:
        if not (zpaks / name).is_dir():
            raise click.BadParameter(f'no zpak named {name}', param_hint='--zpak')
    rep = run_verify(zpaks, only)
    for p in rep.problems:
        click.echo(f"{click.style('FAIL', fg='red')}  {p['recipe']}\n      {p['problem']}\n"
                   f"      recipe {p['where']}\n      base   {p['origin']}")
    if not quiet:
        for label, names in (('No base hash', rep.no_base_hash), ('No result hash', rep.no_result_hash)):
            if names:
                click.echo(f'{label} ({len(names)}):')
                for n in names:
                    click.echo(f'  {n}')
    bad = len({(p['where'], p['recipe']) for p in rep.problems})
    click.echo(f'{rep.checked} recipes checked, {bad} with a missing or drifted file, '
               f'{len(rep.no_base_hash)} without a base hash, {len(rep.no_result_hash)} without a result hash')
    if bad:
        sys.exit(1)


@build.command('adt-place')
@click.option('--recipe', '-r', 'recipe_path', required=True,
              type=click.Path(exists=True, dir_okay=False),
              help='adt_placements.json to apply')
@click.option('--dry-run', '-n', is_flag=True, help='Report what would change, write nothing')
@click.option('--force', is_flag=True,
              help='Apply even if the tile no longer matches base_sha256')
@click.option('--tile', '-t', 'tiles', multiple=True,
              help='Only apply entries whose path contains this (repeatable), e.g. KALIMDOR_33_41')
@click.pass_context
def build_adt_place(ctx, recipe_path, dry_run, force, tiles):
    """Apply WMO/doodad placements to ADT tiles from a tracked recipe (F-011B).

    ADT binaries are gitignored, so a Noggit edit leaves nothing reviewable.
    This replays placements from JSON and records the resulting sha256, the
    same provenance model as model_transforms.json (F-203). A recipe's `wdt`
    section sets or clears WDT MPHD flags the same way (I-119).

    \b
    Per-tile steps: wmo, doodad (add), move_doodad, delete_doodad [{uid, note}] (ACI-515),
    doodad_refs, terrain_raise, terrain_clear_wmo, no_effect_doodads,
    layer_effects [{chunk, layer, texture, from, to}] (MCLY ground-effect id, ACI-568; adt-effect-diff).
    terrain_clear_wmo options for a hillside running through a room (ACI-378): clamp (vertices go to
    just below the floor), keep [[x, y]] (world vertices seen from the sky that stay), cliff_depth
    (yards below the floor for lowered vertices beside one that stays high; check for caves below).
    Traps: an entry is pinned to the tile's base_sha256, so a new edit to a tile that an
    entry already changed goes in a new entry/recipe whose base is the tile as it is now.
    A doodad crossing a tile edge is stored in each tile under one uid: delete it in every tile.
    An entry whose tile a later recipe changed (e.g. adt_refs.json) fails its base check on a
    re-run; use --tile to apply only the new entries.
    """
    from lib.adt_placement import apply_recipe, apply_wdt_recipe, load_recipe, sha256

    craft_root = Path(__file__).resolve().parents[2]
    recipe_file = Path(recipe_path)
    recipe = load_recipe(recipe_file)
    target = craft_root / 'zpaks' / recipe['target_zpak'] / 'mpq' / 'parsed-assets'

    changed = False
    for rel, entry in recipe.get('wdt', {}).items():
        if tiles and not any(t.upper() in rel.upper() for t in tiles):
            continue
        wdt = target / rel
        if not wdt.exists():
            raise click.ClickException(f'WDT not found: {wdt}')
        try:
            out, stats = apply_wdt_recipe(wdt, entry, strict=not force)
        except ValueError as exc:
            raise click.ClickException(str(exc))

        if stats.get('skipped'):
            click.echo(f'  {rel}: {stats["skipped"]}')
            continue

        click.echo(f'  {rel}: MPHD flags {stats["old_flags"]:#x} -> {stats["flags"]:#x}')
        if dry_run:
            click.echo(f'    [DRY RUN] would become {stats["result_sha256"][:16]}')
            continue
        wdt.write_bytes(out)
        if entry.get('result_sha256') != stats['result_sha256']:
            entry['result_sha256'] = stats['result_sha256']
            changed = True

    for rel, entry in recipe.get('placements', {}).items():
        if tiles and not any(t.upper() in rel.upper() for t in tiles):
            continue
        adt = target / rel
        if not adt.exists():
            raise click.ClickException(f'tile not found: {adt}')
        try:
            out, stats = apply_recipe(adt, entry, strict=not force)
        except ValueError as exc:
            raise click.ClickException(str(exc))

        if stats.get('skipped'):
            click.echo(f'  {rel}: {stats["skipped"]}')
            continue

        click.echo(f'  {rel}: +{stats["wmos_added"]} WMO, +{stats["doodads_added"]} doodad, '
                   f'{stats.get("doodads_moved", 0)} moved, {stats.get("doodads_deleted", 0)} deleted, '
                   f'{stats["chunks_touched"]} MCNK updated, {stats.get("doodad_refs_added", 0)} doodad refs added, '
                   f'{stats["size_delta"]:+d} bytes'
                   + (f', {len(stats["layer_effects"])} layer effects' if stats.get('layer_effects') else ''))
        for cl in stats.get('terrain_cleared', []):
            click.echo(f'    terrain under WMO uid {cl["uid"]}: {cl["vertices_lowered"]} vertices lowered '
                       f'(max {cl["max_lower"]}), {cl["samples"]} floor samples, min floor-ground gap now '
                       f'{cl["min_gap_after"]}, {cl["tile_edge_vertices_lowered"]} on the tile edge, '
                       f'{len(cl["doodads_carried"])} doodads carried')
        if dry_run:
            click.echo(f'    [DRY RUN] would become {stats["result_sha256"][:16]}')
            continue
        adt.write_bytes(out)
        if entry.get('result_sha256') != stats['result_sha256']:
            entry['result_sha256'] = stats['result_sha256']
            changed = True

    if changed and not dry_run:
        import json as _json
        recipe_file.write_text(_json.dumps(recipe, indent=2) + '\n')
        click.echo('  recorded result_sha256 in the recipe')


@build.command('adt-server-tile')
@click.argument('tile')
@click.option('--map-id', type=int, required=True, help='Map id of the tile, e.g. 1 for Kalimdor')
@click.option('--zpak', default='patch-open-azeroth', show_default=True, help='Zpak whose parsed-assets hold the ADT')
@click.option('--install', is_flag=True, help='Replace the .map and .mmtile in data/ (default: build in the stage only)')
@click.option('--keep-stage', is_flag=True, help='Leave the work folder data/adt-TILE in place after an install')
def build_adt_server_tile(tile, map_id, zpak, install, keep_stage):
    """Bring the server's ground heights and navmesh of one tile in line with its edited ADT (ACI-378).

    TILE is the ADT name, e.g. KALIMDOR_40_28. Run it after an adt-place step that moves terrain
    (terrain_raise, terrain_clear_wmo): adt-place changes only what the client draws. Writes every
    height that differs by more than 0.05 yd into data/maps and rebuilds that tile's navmesh
    (under a minute), no extraction needed. The navmesh goes in only when a control build with the old
    heights equals the live tile, otherwise a newer mmaps_generator would change the whole tile. Read the printed list first: heights you did not edit mean
    the server file is older than the ADT in other places too. A height below the lowest one
    the tile can store goes in as that lowest one. Needs a worldserver restart.

    Not for tiles whose navmesh holds an injected deck: run `zep world terrain deck-navmesh` again after it.

    Example: zep build adt-server-tile KALIMDOR_40_28 --map-id 1 --install
    """
    import shutil
    from lib.adt_server_tile import sync
    from lib.terrain_swap_build import DATA
    craft_root = Path(__file__).resolve().parents[2]
    name = tile.upper()
    world_map, x, y = name.rsplit('_', 2)
    adt = craft_root / 'zpaks' / zpak / 'mpq/parsed-assets/WORLD/MAPS' / world_map / f'{name}.ADT'
    if not adt.exists():
        raise click.ClickException(f'tile not found: {adt}')
    stage = f'{DATA}/adt-{name}'
    if sync(adt, map_id, int(x), int(y), stage, install=install, log=click.echo):
        if install and not keep_stage:
            shutil.rmtree(stage)
        else:
            click.echo(f'built in {stage}')


@build.command('adt-donor-diff')
@click.argument('tiles', nargs=-1)
@click.option('--donor-dir', default='Gilneas2', show_default=True, help='Donor map directory (Cata map 654 = Gilneas2)')
@click.option('--donor-mpq', default='expansion3.MPQ', show_default=True,
              help='MPQ in whitemane-15595/Data to extract missing donor tiles from')
@click.option('--target-dir', default='Azeroth', show_default=True, help='Our map directory (offset 0 only)')
@click.option('--zpak', default='patch-open-azeroth', show_default=True, help='zpak whose parsed-assets hold our tiles')
@click.option('--map', 'map_id', default=0, show_default=True, help='Our map id (gameobject spawns over the tiles count as ours)')
@click.option('--zone', 'zones', multiple=True, type=int, default=(4714,), show_default=True,
              help='Keep placements over these zones (AreaTable children included)')
@click.option('--sea-area', 'sea_areas', multiple=True, type=int, default=(214, 2365, 2397, 2398), show_default=True,
              help='Our area ids of open sea where the donor chunk decides')
@click.option('--tol', default=1.0, show_default=True, help='Same model within this many yd = already placed')
@click.option('--moved', default=3.0, show_default=True, help='Same model within this many yd = nudged copy, skip')
@click.option('--conflict', default=0.75, show_default=True, help='Other model this close to the pivot = variant, skip')
@click.option('--ground-tol', default=1.0, show_default=True, help='Ground delta above which a placement is snapped or skipped')
@click.option('--recipe', '-r', 'recipe_out', type=click.Path(dir_okay=False),
              help='Write the recipe here (one adt_placements file of its own; existing applied tiles are kept)')
@click.option('--report', 'report_out', type=click.Path(dir_okay=False), help='Write the full JSON report here')
@click.option('--issue', default='ACI-566', show_default=True, help='Recipe _comment key')
@click.option('--exclude', 'exclude', multiple=True, default=('COLLISIONWALL',), show_default=True,
              help='Skip models whose path contains this (invisible collision walls)')
@click.option('--ship-to', 'ship_to', help='Copy missing models from --library into this zpak (asset_recipes.json), then re-diff')
@click.option('--library', 'library', default='COMMUNITY/cata-sl-retroport-2025-07/files/PATCH-9', show_default=True,
              help='v264 retroport library under the Asset Library')
def build_adt_donor_diff(tiles, donor_dir, donor_mpq, target_dir, zpak, map_id, zones, sea_areas, tol, moved, conflict,
                         ground_tol, recipe_out, report_out, issue, exclude, ship_to, library):
    """Diff a Cata donor map's tiles against ours and write the missing scenery as an adt-place recipe (ACI-566).

    TILES are X_Y (e.g. 28_35); none = every tile the donor map has an _obj0 for. Donor tiles come from
    Zeppelin-Tools/whitemane-15595/extracted/World/Maps/<donor-dir>/, extracted on demand from the donor MPQ.

    \b
    Rules (lib/adt_donor_diff.py): match = same model within --tol yd in our tile or a neighbour (OA renumbered
    uids, so never by uid); --moved = nudged copy, skipped; --conflict = another model at the pivot (variant),
    skipped; only over --zone chunks (or --sea-area chunks whose donor chunk is in the zone); every model,
    WMO group and WMO doodad must resolve in client load order (enabled zpaks then STOCK) as M2 <= v264, else
    reported as missing, never shipped; ground moved > --ground-tol: ground-standing doodads (pivot -3..+2 yd
    of donor ground) are snapped by the delta, the rest skipped; a uid used on our map by another object
    becomes 900000000 + donor uid; MCRF radius = M2 bounding radius * scale + 1.
    Traps: compare against the dry base donor (Gilneas2 = 654), never the flood swaps 655/656. Regenerating
    after the recipe was applied keeps applied tiles (their current sha == result_sha256) untouched.
    Server collision (vmaps) only sees the new doodads after a full map re-extraction; the report lists them.
    --ship-to copies a missing model's closure (v264 M2 + 00.skin, or v17 WMO root + groups without MOBS, plus
    unshipped textures) from the retroport library into a zpak and records it in its asset_recipes.json.

    \b
        zep build adt-donor-diff -r zpaks/patch-open-azeroth/adt_donor_gilneas.json --report /tmp/r.json
        zep build adt-place -r zpaks/patch-open-azeroth/adt_donor_gilneas.json
        zep build patch-mpq -p O --build
    """
    import json as _json
    import re as _re
    from lib.adt_donor_diff import AssetCheck, DonorSource, diff_tiles, write_recipe
    from lib.node_overlap import ClientFiles
    from lib.env import ASSET_LIBRARY_PATH
    from commands.mpq import MPQCLI_PATH
    from commands.terrain import _dbc_query

    craft_root = Path(__file__).resolve().parents[2]
    tools = craft_root.parent / 'Zeppelin-Tools' / 'whitemane-15595'
    cache = tools / 'extracted' / 'World' / 'Maps' / donor_dir
    donor = DonorSource(cache, tools / 'Data' / donor_mpq, donor_dir, MPQCLI_PATH)
    if not tiles:
        from commands.mpq import run_mpqcli
        r = run_mpqcli(['list', str(tools / 'Data' / donor_mpq)], capture_output=True)
        pat = _re.compile(rf'\\{donor_dir}_(\d+)_(\d+)_obj0\.adt$', _re.I)
        found = {(int(m.group(1)), int(m.group(2))) for m in map(pat.search, r.stdout.splitlines()) if m}
        tile_list = sorted(found)
    else:
        tile_list = [tuple(int(v) for v in t.split('_')[-2:]) for t in tiles]

    ok, out = _dbc_query('SELECT a.id FROM areatable a LEFT JOIN areatable p ON p.id = a.zone_id '
                         f'WHERE a.id IN ({",".join(map(str, zones))}) OR a.zone_id IN ({",".join(map(str, zones))}) '
                         f'OR p.zone_id IN ({",".join(map(str, zones))})')
    if not ok:
        raise click.ClickException(f'AreaTable query failed: {out}')
    areas = {int(v) for v in out.split()[1:]}

    target_root = craft_root / 'zpaks' / zpak / 'mpq' / 'parsed-assets'
    # our gameobject spawns over the tiles: a ported GO (ship, cart) where the donor ADT has the same thing
    from commands.sql import run_mysql_query
    xs = [17066.666 - (ty + 1) * 533.33333 for _, ty in tile_list] + [17066.666 - ty * 533.33333 for _, ty in tile_list]
    ys = [17066.666 - (tx + 1) * 533.33333 for tx, _ in tile_list] + [17066.666 - tx * 533.33333 for tx, _ in tile_list]
    ok, out = run_mysql_query(f'SELECT g.guid, t.displayId, g.position_x, g.position_y, g.position_z FROM gameobject g '
                              f'JOIN gameobject_template t ON t.entry = g.id WHERE g.map = {map_id} '
                              f'AND g.position_x BETWEEN {min(xs) - 60:.0f} AND {max(xs) + 60:.0f} '
                              f'AND g.position_y BETWEEN {min(ys) - 60:.0f} AND {max(ys) + 60:.0f}')
    gos = [ln.split('\t') for ln in (out or '').splitlines()[1:]] if ok else []
    spawned = []
    if gos:
        ok2, out2 = _dbc_query('SELECT id, model_name FROM gameobjectdisplayinfo WHERE id IN (%s)'
                               % ','.join(sorted({g[1] for g in gos})))
        names = dict(ln.split('\t', 1) for ln in out2.splitlines()[1:]) if ok2 else {}
        from lib.adt_donor_diff import norm_model
        for guid, disp, x, y, z in gos:
            if names.get(disp):
                spawned.append({'key': norm_model(names[disp].replace('\\\\', '\\')), 'world': (float(x), float(y), float(z)),
                                'uid': -int(guid)})
    click.echo(f'{len(spawned)} gameobject spawns over the tiles count as ours')
    assets = AssetCheck(ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files'))
    def run():
        return diff_tiles(tile_list, donor=donor, target_root=target_root, target_dir=target_dir, areas=areas,
                          sea_areas=set(sea_areas), assets=assets, tol=tol, moved=moved, conflict=conflict,
                          ground_tol=ground_tol, exclude=exclude, spawned=spawned)
    res = run()
    if ship_to and res['report']['missing_assets']:
        from lib.adt_donor_diff import ship_library
        sh = ship_library([m['model'] for m in res['report']['missing_assets']], ASSET_LIBRARY_PATH / library,
                          assets.f, craft_root / 'zpaks' / ship_to, issue, craft_root)
        click.echo(f'shipped {len(sh["shipped"])} files into {ship_to} (pack with patch-mpq --build):')
        for f in sh['shipped']:
            click.echo(f'  + {f}')
        for k, why in sh['refused'].items():
            click.echo(f'  REFUSED {k}: {why}')
        assets = AssetCheck(ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files'))
        res = run()
    rep = res['report']
    tot = {}
    for rel, c in sorted(rep['tiles'].items()):
        if any(k.startswith(('add_', 'skip_')) for k in c) or 'note' in c:
            click.echo(f'  {rel.rsplit("/", 1)[-1]}: ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items())))
        for k, v in c.items():
            if k != 'note':
                tot[k] = tot.get(k, 0) + v
    click.echo('TOTAL: ' + ', '.join(f'{k} {v}' for k, v in sorted(tot.items())))
    click.echo(f'with collision (need a server vmap re-extract): {len(rep["collision"])}')
    for m in rep['missing_assets'][:40]:
        click.echo(f'  MISSING {m["model"]} ({m["why"]}) x{m["placements"]}')

    if recipe_out:
        path = Path(recipe_out)
        entries = res['entries']
        if path.exists():
            old = _json.loads(path.read_text()).get('placements', {})
            for rel, e in old.items():
                cur = (target_root / rel)
                import hashlib
                if cur.exists() and hashlib.sha256(cur.read_bytes()).hexdigest() == e.get('result_sha256'):
                    entries[rel] = e          # already applied: our tile now matches, keep the entry as is
        write_recipe(path, zpak, issue,
                     f'{issue}: Cata scenery our {target_dir} tiles lack, diffed from {donor_dir} '
                     f'({donor_mpq}) by `zep build adt-donor-diff` (rules in its --help). Client-only until a '
                     f'server vmap re-extraction.', entries)
        click.echo(f'recipe: {path} ({len(entries)} tiles)')
    if report_out:
        Path(report_out).write_text(_json.dumps(rep, indent=1))
        click.echo(f'report: {report_out}')


@build.command('adt-effect-diff')
@click.argument('tiles', nargs=-1)
@click.option('--donor-dir', 'donor_dirs', multiple=True, default=('Gilneas2',), show_default=True,
              help='Donor map directory; repeat for more (tried in order per chunk; all feed the texture majority)')
@click.option('--donor-root', type=click.Path(file_okay=False, path_type=Path),
              help='Directory holding the donor map dirs (Cata split _tex0.adt); default whitemane-15595 '
                   'extracted/World/Maps with --donor-mpq extraction')
@click.option('--donor-mpq', default='expansion3.MPQ', show_default=True,
              help='MPQ in whitemane-15595/Data to extract missing donor _tex0 tiles from (not with --donor-root)')
@click.option('--tile-shift', nargs=2, type=int, default=(0, 0), show_default=True,
              help='Our tile = donor tile + (DX, DY), e.g. 24 1 for Lost Isles/Kezan on Kalimdor')
@click.option('--swap-zone', type=int,
              help='Take donor root, donor dirs (also_copy first, then the swap maps) and tile_shift from '
                   'cli/data/terrain_swaps.json for this zone (4720 = Lost Isles + Kezan, map 648)')
@click.option('--target-dir', default='Azeroth', show_default=True, help='Our map directory')
@click.option('--zpak', default='patch-open-azeroth', show_default=True, help='zpak whose parsed-assets hold our tiles')
@click.option('--zone', 'zones', multiple=True, type=int, default=(4714,), show_default=True,
              help='Only chunks over these zones (AreaTable children included)')
@click.option('--no-texture-fallback', is_flag=True, help='Only take the donor chunk\'s own effect, never the map majority')
@click.option('--recipe', '-r', 'recipe_out', type=click.Path(dir_okay=False),
              help='Write the adt-place recipe here (its own file; applied tiles are kept)')
@click.option('--issue', default='ACI-568', show_default=True, help='Recipe _comment key')
def build_adt_effect_diff(tiles, donor_dirs, donor_root, donor_mpq, tile_shift, swap_zone, target_dir, zpak, zones,
                          no_texture_fallback, recipe_out, issue):
    """Give our tiles' dead ground-clutter layers the Cata donor's effect ids (ACI-568).

    Ground clutter = per cell, the dominant MCLY layer's effectId -> GroundEffectTexture -> GroundEffectDoodad
    -> WORLD\\NODXT\\DETAIL\\<model>.M2. An id with no row, density 0 or no model in load order draws nothing.
    TILES are X_Y (e.g. 29_35); none = every tile of ours with a chunk over --zone. Prints per tile the share of
    clutter-capable cells that draw clutter, now and after the recipe.

    \b
    Rules (lib/adt_ground_effects.py): a live layer is never changed (the port only adds clutter);
    a dead layer takes the live effect of a donor chunk's layer with the same texture (same chunk index,
    donor tile = our tile - --tile-shift; donor dirs tried in order); failing that, the live effect the donor
    maps use most for that texture (--no-texture-fallback turns that off); a texture with no live effect
    anywhere in the donors (Gilneas dirt, rock, cobble, sand; Lost Isles volcanic rock, sea-floor sand) stays
    bare, as in Cata.
    Traps: OA Gilneas came from Cata map 638, whose ids (18230-18826) are in NO client DBC, Cata 4.3.4
    included; compare with the dry base 654, never the flood swaps 655/656. The goblin tiles (Kalimdor
    X 44-56) carry map 648's ids, which are just as dead in 648 itself: only its swap maps
    LostIslesPhase1/2 hold live ids, so use --swap-zone 4720. Effect validity is read from the DBCs and models
    the client loads (enabled zpaks' parsed-assets, then STOCK), not the dbc database.
    Client-only: the server never reads ground effects.

    \b
        zep build adt-effect-diff -r zpaks/patch-open-azeroth/adt_effects_gilneas.json
        zep build adt-effect-diff --swap-zone 4720 --target-dir Kalimdor --zone 4720 --zone 4737 \\
            -r zpaks/patch-open-azeroth/adt_effects_goblin.json
        zep build adt-place -r <recipe>
        zep build patch-mpq -p O --build
    """
    import hashlib
    import json as _json
    import re as _re
    import struct
    from lib.adt_donor_diff import DonorSource
    from lib.adt_ground_effects import (EffectTable, donor_layers, plan_tile, result_sha, texture_majority,
                                        write_recipe as write_effect_recipe)
    from lib.adt_placement import AdtFile
    from lib.node_overlap import ClientFiles
    from lib.env import ASSET_LIBRARY_PATH
    from commands.mpq import MPQCLI_PATH, run_mpqcli
    from commands.terrain import _dbc_query

    craft_root = Path(__file__).resolve().parents[2]
    tools = craft_root.parent / 'Zeppelin-Tools' / 'whitemane-15595'
    if swap_zone:
        cfg = _json.loads((craft_root / 'cli' / 'data' / 'terrain_swaps.json').read_text()).get(str(swap_zone))
        if not cfg:
            raise click.ClickException(f'zone {swap_zone} not in cli/data/terrain_swaps.json')
        donor_root = craft_root / cfg['source']
        dirs = sorted(p.name for p in donor_root.iterdir() if p.is_dir())
        donor_dirs = tuple(cfg.get('also_copy', [])) + tuple(d for d in dirs if d not in cfg.get('also_copy', []))
        tile_shift = tuple(cfg['tile_shift'])
    dx, dy = tile_shift
    src_desc = f'{", ".join(donor_dirs)} ({donor_root or donor_mpq}), tile shift {dx} {dy}'

    target_root = craft_root / 'zpaks' / zpak / 'mpq' / 'parsed-assets'
    tile_dir = target_root / 'WORLD' / 'MAPS' / target_dir.upper()

    zl = ','.join(map(str, zones))
    ok, out = _dbc_query('SELECT a.id FROM areatable a LEFT JOIN areatable p ON p.id = a.zone_id '
                         f'WHERE a.id IN ({zl}) OR a.zone_id IN ({zl}) OR p.zone_id IN ({zl})')
    if not ok:
        raise click.ClickException(f'AreaTable query failed: {out}')
    areas = {int(v) for v in out.split()[1:]}
    table = EffectTable(ClientFiles(ASSET_LIBRARY_PATH / 'STOCK' / 'files'))
    click.echo(f'effects from {table.sources[0]}')

    dl = {}                                   # (donor dir, x, y) -> per-MCNK layers
    for ddir in donor_dirs:
        if donor_root:
            pat = _re.compile(rf'^{_re.escape(ddir)}_(\d+)_(\d+)_tex0\.adt$', _re.I)
            for p in sorted((Path(donor_root) / ddir).iterdir()):
                m = pat.match(p.name)
                if m:
                    dl[(ddir, int(m.group(1)), int(m.group(2)))] = donor_layers(p.read_bytes())
            continue
        donor = DonorSource(tools / 'extracted' / 'World' / 'Maps' / ddir, tools / 'Data' / donor_mpq,
                            ddir, MPQCLI_PATH)
        r = run_mpqcli(['list', str(tools / 'Data' / donor_mpq)], capture_output=True)
        pat = _re.compile(rf'\\{_re.escape(ddir)}_(\d+)_(\d+)_tex0\.adt$', _re.I)
        for x, y in sorted({(int(m.group(1)), int(m.group(2))) for m in map(pat.search, r.stdout.splitlines()) if m}):
            data = donor.get(f'{ddir}_{x}_{y}_tex0.adt')
            if data:
                dl[(ddir, x, y)] = donor_layers(data)
    majority = texture_majority(dl.values(), table)
    click.echo(f'{len(dl)} donor tiles from {src_desc}; {len(majority)} textures with a live donor effect')

    if tiles:
        tile_list = [tuple(int(v) for v in t.split('_')[-2:]) for t in tiles]
    else:
        tile_list = []
        for p in sorted(tile_dir.glob(f'{target_dir.upper()}_*_*.ADT')):
            parts = p.stem.split('_')
            if len(parts) != 3:
                continue
            a = AdtFile(p.read_bytes())
            if any(struct.unpack_from('<I', c, 0x34)[0] in areas for c in a.mcnks()):
                tile_list.append((int(parts[1]), int(parts[2])))

    entries, tot_b, tot_a = {}, [0, 0], [0, 0]
    for x, y in tile_list:
        rel = f'WORLD/MAPS/{target_dir.upper()}/{target_dir.upper()}_{x}_{y}.ADT'
        data = (target_root / rel).read_bytes()
        donors = [dl.get((d, x - dx, y - dy)) for d in donor_dirs]
        plan = plan_tile(AdtFile(data), donors, table, areas, majority, not no_texture_fallback)
        (lb, nb), (la, na) = plan['coverage_before'], plan['coverage_after']
        tot_b = [tot_b[0] + lb, tot_b[1] + nb]
        tot_a = [tot_a[0] + la, tot_a[1] + na]
        pct = lambda a, n: f'{100 * a / n:5.1f}%' if n else '  -  '
        click.echo(f'  {x}_{y}: clutter cells {pct(lb, nb)} -> {pct(la, na)}  '
                   + ', '.join(f'{k} {v}' for k, v in sorted(plan['counts'].items()))
                   + ('' if any(donors) else '  (no donor tile)'))
        if plan['steps']:
            entries[rel] = {'base_sha256': hashlib.sha256(data).hexdigest(), 'layer_effects': plan['steps'],
                            'result_sha256': result_sha(data, plan['steps'])}
    if tot_b[1]:
        click.echo(f'TOTAL clutter cells {100 * tot_b[0] / tot_b[1]:.1f}% -> {100 * tot_a[0] / tot_a[1]:.1f}% '
                   f'of {tot_b[1]}; {sum(len(e["layer_effects"]) for e in entries.values())} layers on {len(entries)} tiles')

    if recipe_out:
        path = Path(recipe_out)
        if path.exists():
            for rel, e in _json.loads(path.read_text()).get('placements', {}).items():
                cur = target_root / rel
                if cur.exists() and hashlib.sha256(cur.read_bytes()).hexdigest() == e.get('result_sha256'):
                    entries[rel] = e          # already applied: keep the entry as is
        write_effect_recipe(path, zpak, issue,
                            f'{issue}: dead MCLY ground-effect ids on our {target_dir} tiles replaced by the live '
                            f'ids {src_desc} uses for the same texture, by `zep build '
                            f'adt-effect-diff` (rules in its --help). Client-only.', entries)
        click.echo(f'recipe: {path} ({len(entries)} tiles)')


@build.command('patch-register')
@click.option('--show', '-s', is_flag=True, help='Show current patch versions')
@click.option('--update', '-u', is_flag=True,
              help='Recalculate checksums and sizes for all existing patches')
@click.option('--regenerate', '-r', is_flag=True,
              help='Regenerate register from zpak manifests, removing orphan entries')
@click.option('--dry-run', '-n', is_flag=True,
              help='Preview changes without modifying files (use with --regenerate)')
@click.pass_context
def build_register(ctx, show, update, regenerate, dry_run):
    """Manage the patch register.

    The patch register tracks version, checksum, and size metadata
    for each MPQ patch file. The launcher uses this for update detection.

    Examples:
        zep build patch-register --show              # Show current state
        zep build patch-register --update            # Recalculate all checksums
        zep build patch-register --regenerate        # Sync register with zpak manifests
        zep build patch-register -r --dry-run        # Preview regeneration
    """
    craft_root = ctx.obj['craft_root']
    nginx_path = DEFAULT_NGINX_PATH

    if regenerate:
        _run_regenerate(craft_root, nginx_path, dry_run)
        return

    register = load_register(nginx_path)

    if show or (not show and not update):
        click.echo(f"\nPatch Register ({nginx_path / 'patch_register.json'})\n")
        click.echo(format_register_summary(register, nginx_path))
        click.echo()
        return

    if update:
        patches = register.get('patches', {})
        updated = 0

        for patch_name, entry in patches.items():
            output_path = get_patch_output_path(nginx_path, patch_name, register)
            if output_path.exists():
                update_patch_entry(register, patch_name, output_path)
                updated += 1
                click.echo(f"  Updated {patch_name}: "
                           f"{entry.get('size_mb', 0)} MB, "
                           f"checksum {entry.get('checksum', '')[:12]}...")

        if save_register(register, nginx_path):
            click.echo(click.style(f"\nUpdated {updated} patch(es)", fg='green'))
        else:
            click.echo(click.style("\nFailed to save register", fg='red'))


def _run_regenerate(craft_root: Path, nginx_path: Path, dry_run: bool):
    """Execute register regeneration and display results."""
    prefix = "[DRY RUN] " if dry_run else ""

    click.echo(f"\n{prefix}Regenerating patch register from zpak manifests...\n")

    result = regenerate_register(craft_root, nginx_path, dry_run=dry_run)

    synced = result['synced']
    orphans = result['orphans']
    deleted_files = result['deleted_files']

    # Show synced entries
    if synced:
        click.echo(f"  {prefix}Synced {len(synced)} patch(es) from zpak manifests:")
        for key in synced:
            entry = result['register']['patches'][key]
            mpq_path = get_patch_output_path(nginx_path, key, result['register'])
            status = "ready" if mpq_path.exists() else "missing"
            click.echo(f"    {key:<16} {entry.get('name', '?'):<24} {status}")

    # Show orphans
    if orphans:
        click.echo(f"\n  {prefix}Removed {len(orphans)} orphan(s) (no matching zpak):")
        for key in orphans:
            click.echo(f"    {key}")

    # Show deleted files
    if deleted_files:
        click.echo(f"\n  {prefix}Deleted {len(deleted_files)} orphan MPQ file(s):")
        for path in deleted_files:
            click.echo(f"    {path}")
    elif orphans:
        click.echo(f"\n  No orphan MPQ files found on disk")

    # Summary
    click.echo()
    if dry_run:
        click.echo(click.style(
            f"[DRY RUN] Would sync {len(synced)} entries, "
            f"remove {len(orphans)} orphans, "
            f"delete {len(deleted_files)} MPQ files",
            fg='yellow'))
    else:
        click.echo(click.style(
            f"Register regenerated: {len(synced)} entries synced, "
            f"{len(orphans)} orphans removed, "
            f"{len(deleted_files)} MPQ files deleted",
            fg='green'))


# =============================================================================
# build atlasloot
# =============================================================================

@build.command('add-atlasloot')
@click.option('--dry-run', '-n', is_flag=True, help='Preview without modifying files')
@click.option('--verbose', '-v', is_flag=True, help='Detailed output')
@click.option('--rep', type=str, default=None,
              help='Generate rep vendor tables. Use "all", "tbc", or a faction name (e.g., CExpedition)')
@click.pass_context
def build_atlasloot(ctx, dry_run, verbose, rep):
    """Generate AtlasLoot Lua tables from database."""
    craft_root = ctx.obj['craft_root']
    addon_dir = craft_root / 'zpaks' / 'add-atlasloot' / 'mpq' / 'source-assets' / 'Interface' / 'AddOns'

    if not addon_dir.exists():
        click.echo(click.style(f"AddOns directory not found: {addon_dir}", fg='red'))
        raise SystemExit(1)

    from lib.atlasloot.core import run

    # Build targets based on options
    if rep:
        # Rep-only mode: only generate reputation vendor tables
        targets = {'rep': rep}
    else:
        targets = None  # Default: generate all boss loot (original behavior)

    success, failed = run(addon_base_dir=addon_dir, dry_run=dry_run,
                          targets=targets, verbose=verbose)

    if success > 0:
        click.echo(click.style(f"\nDone: {success} succeeded, {failed} failed", fg='green'))
    else:
        click.echo(click.style(f"\nFailed: 0 sections succeeded", fg='red'))
        raise SystemExit(1)



# =============================================================================
# build journal (ACF-248)
# =============================================================================

@build.command('journal')
@click.option('--report', '-r', is_flag=True, help='List encounters with no creature or no notable loot')
@click.option('--gaps', is_flag=True, help='Boss gap report: per instance, bosses with no mechanics, retail-only '
              'abilities, unlisted casts, no text, no or unchanged loot per difficulty')
@click.option('--gaps-tsv', type=click.Path(dir_okay=False), help='Write every gap row (instance, boss, difficulty, '
              'kind, detail) to this TSV')
@click.option('--instance', '-i', help='With --gaps: print the rows of instances whose name contains this')
@click.option('--abilities', is_flag=True, help='With -i: print what boss_spells reads for each boss (check it '
              'against the scripts; maps read this way: cli/data/journal_boss_spells.json)')
@click.option('--skulls', is_flag=True, help='First look for the boss skulls painted into the dungeon map art again '
              '(-> cli/data/journal_map_skulls.json; after map art was added or changed)')
@click.pass_context
def build_journal(ctx, report, gaps, gaps_tsv, instance, abilities, skulls):
    """Generate ZepJournalData.lua for the native Encounter Journal (ACF-248).

    Writes Interface/FrameXML/ZepJournalData.lua into zpak zep-options (source- and parsed-assets); it also runs
    on every PATCH-A parse build (preprocessor `journal-data`). Pack with `zep build patch-mpq -p A --build`.

    \b
    Sources (all live): DungeonEncounter + LFGDungeons + Map/MapDifficulty (DBC database), instance_encounters,
    creature spawns, difficulty_entry_N, creature_template.lootid, creature/gameobject/reference loot (world DB).
    Story of a boss or rare retail has no text for: cli/data/journal_stories.txt; the place of a boss a script summons:
    cli/data/journal_boss_places.json (both listed as missing by --report). A boss's marker lies on the skull painted
    into the map for him (cli/lib/journal_skulls.py, positions in cli/data/journal_map_skulls.json, found by --skulls);
    --report lists painted skulls that belong to no boss of ours.
    Chest-reward and multi-boss encounters: cli/data/journal_chests.json (+ cli/lib/loot/data/encounter_chests.json).
    Loot is filtered with the ACF-007 AtlasLoot thresholds (cli/lib/atlasloot/data/section_mappings.json).

    \b
    Traps:
      * loot follows creature_template.lootid, not entry (935 creatures differ).
      * an instance_encounters credit on a custom DungeonEncounter id is only trusted when the creature is named
        like the encounter or spawned on its map (custom ids collide: 1001 = SFK heroic Nandos vs Naxx40 Anub'Rekhan).
      * a new chest-reward boss shows "no notable loot" until its chest ids are in journal_chests.json: run --report.

    \b
    Gap report (--gaps, cli/lib/journal_gaps.py): what our bosses lack next to what the journal shows.
    NO_MECHANICS = casts nothing we can find (also per difficulty); SAME_MECHANICS = a harder difficulty casts
    exactly the easier one's abilities (never reported for TBC/WotLK 5-mans, which have a stock Heroic);
    WEAK_VARIANT = 5-man Mythic falls back to the Normal spell (no spelldifficulty slot 3); RETAIL_ONLY = a journal
    ability the boss never casts; UNLISTED = a cast the journal does not show; NO_TEXT; NO_LOOT / LOW_LOOT (< 2 on
    the first difficulty, < 4 on Classic dungeon
    Heroic/Mythic) / SAME_LOOT per difficulty; NO_CREATURE. Casts = cli/lib/boss_spells.py: SmartAI (and its
    action lists), cast calls by me/this in the ScriptName's C++ class, template auras; NOT creature_template_spell
    (the charm bar). Summons' casts and ALE Lua scripts are not read.

    \b
    Example:
      zep build journal --report
      zep build journal --gaps                       # per-instance summary
      zep build journal --gaps -i Deadmines          # + that instance's rows
      zep build journal --gaps-tsv /path/gaps.tsv    # every row
      zep build journal --abilities -i "Utgarde Keep"   # raw boss casts with source and timing

    \b
    Adding an instance to the cast-built journal (every 5-man is on it; raids one by one, Molten Core, Blackwing Lair, Zul'Gurub, Ahn'Qiraj Ruins, Ahn'Qiraj Temple, Karazhan, Gruul's Lair, Magtheridon's Lair, Tempest Keep, Serpentshrine Cavern, Hyjal, Zul'Aman, Sunwell Plateau, Black Temple, Naxxramas (Level 60 and Level 80) and Onyxia's Lair so far): add the map (or `map/expansion` where two raids share it: 533/0) to
    journal_boss_spells.json, compare --abilities -i NAME with the SmartAI rows and C++ scripts, fix what is read
    wrong in boss_spells (never boss by boss), and look for `loot -` in `zep build journal-check -i NAME`
    before the ship. `casters` there = whose casts an encounter shows; `texts` = our words for a server-side
    spell whose data says nothing (texts take the client's DBC values: check SpellInfoCorrections.cpp
    before writing a $ radius or duration), `extra` = a cast a spell script makes on the boss, or adds his script summons without a cast (C'Thun's tentacles), `timing` = a timing the script hides in a phase; open one gap issue from --gaps -i NAME (ACF-248 / ACF-252).
    """
    from lib import journal
    zpak_dir = ctx.obj['craft_root'] / 'zpaks' / 'zep-options'
    lines = []
    if skulls:
        found = journal.find_skulls()
        click.echo(f"{sum(map(len, found.values()))} painted skulls on {len(found)} map pictures")
    collected = {} if (gaps or gaps_tsv or abilities) else None
    stats = journal.write(zpak_dir, lines, collect=collected)
    click.echo(f"ZepJournalData.lua: {stats['instances']} instances, {stats['encounters']} encounters, "
               f"{stats['items']} items, {stats['loot_rows']} loot rows, {stats['bytes'] // 1024} KiB")
    if report:
        for l in sorted(set(lines)):
            click.echo(l)
    elif lines:
        click.echo(f"  {len(set(lines))} gap line(s); see --report")
    if abilities:
        from lib import boss_spells
        for l in boss_spells.dump(journal._Db(), collected, instance or ''):
            click.echo(l)
        return
    if collected is not None:
        from lib import journal_gaps
        rows = journal_gaps.report(journal._Db(), collected)
        if gaps:
            for l in journal_gaps.summary(rows, collected):
                click.echo(l)
            if instance:
                for r in rows:
                    if instance.lower() in r['instance'].lower():
                        click.echo(f"  {r['boss']}\t{r['diff']}\t{r['kind']}\t{r['detail']}")
        if gaps_tsv:
            with open(gaps_tsv, 'w') as fh:
                fh.write('instance\tboss\tdifficulty\tkind\tdetail\n')
                for r in rows:
                    fh.write(f"{r['instance']}\t{r['boss']}\t{r['diff']}\t{r['kind']}\t{r['detail']}\n")
            click.echo(f"{len(rows)} gap rows -> {gaps_tsv}")


@build.command('journal-check')
@click.option('--instance', '-i', help='Only instances and zones whose name contains this')
@click.option('--against', type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help='Compare with this PATCH-A .MPQ or ZepJournalData.lua instead of the served PATCH-A')
@click.option('--save-live', type=click.Path(dir_okay=False, path_type=Path),
              help='Also save the data the generator makes now to this file (for a later --against)')
def build_journal_check(instance, against, save_live):
    """Is the shipped Encounter Journal still what the live databases say? (ACF-007)

    Read-only: takes ZepJournalData.lua out of the served PATCH-A, runs the journal generator in memory on the live
    world + DBC databases, and lists what differs per instance or zone and boss (shipped -> live). It never writes
    ZepJournalData.lua and never builds a patch. About 40 seconds.

    Then it lists dungeon and raid loot no page shows because a hand-kept list lacks it (cli/lib/journal_chests.py): a
    chest with boss loot, the creatures of a boss group, a boss whose page is empty. Each line names the boss (or says
    he is not clear) and the chest or creature with its entry. Add it to cli/data/journal_chests.json: under chests to
    show it, under not_missing (with a reason) when the journal leaves it out on purpose.

    \b
    Reported: bosses and instances added or gone; loot per difficulty (+ item, - item, drop chance, pool); abilities
    and texts; level; spawn points and patrol routes of zone rares; changed item names, quality or icons (one line
    per item, under Items, naming its bosses); what is inside the Azeroth caches, per class (under Caches).

    \b
    Traps:
      * the generator itself counts too: a change to cli/lib/journal*.py or the chest lists since the last PATCH-A
        build also shows here.
      * a difference is cleared by the next PATCH-A parse build (a ship to players), not by this command.

    \b
    Example:
      zep build journal-check
      zep build journal-check -i Deadmines
      zep build journal-check --save-live /tmp/before.lua     # then change loot, then:
      zep build journal-check --against /tmp/before.lua       # only that change
    """
    from lib import journal, journal_chests, journal_sync
    src = against or get_patch_output_path(DEFAULT_NGINX_PATH, 'PATCH-A.MPQ', {})
    try:
        shipped = journal_sync.shipped_text(src) if src.suffix.lower() == '.mpq' else src.read_text(encoding='utf-8')
        built = {}
        live, _ = journal.build(collect=built)
        names = {i['name'] for i in built['instances']} | {
            i['name'] for i in journal_sync.parse(shipped)['ZepJournalData']['instances']}
        if instance and not any(instance.lower() in n.lower() for n in names):
            raise click.ClickException(f'no instance or zone of the journal has {instance!r} in its name')
        rows = journal_sync.compare(shipped, live, instance or '')
        missing = journal_chests.report(journal._Db(), built, instance or '')
    except (OSError, ValueError) as e:
        raise click.ClickException(str(e))
    if save_live:
        save_live.write_text(live, encoding='utf-8')

    def show(lines):
        last = None
        for inst, boss, what in lines:
            if inst != last:
                click.echo(inst)
                last = inst
            click.echo(f"  {boss + ': ' if boss else ''}{what}")

    where = f" for {instance!r}" if instance else ""
    if rows:
        show(rows)
        click.echo(f"{len(rows)} difference(s) in {len({r[0] for r in rows})} place(s), {src.name} -> live databases.")
    else:
        click.echo(f"No differences: {src.name} matches the live databases{where}.")
    click.echo()
    if missing:
        click.echo("Boss loot no journal page shows (add to cli/data/journal_chests.json):")
        show(missing)
        click.echo(f"{len(missing)} line(s) in {len({r[0] for r in missing})} instance(s).")
    else:
        click.echo(f"No boss loot is missing from the chest lists{where}.")


# =============================================================================
# Talent Tree Browser deploy (F-185)
# =============================================================================

def _deploy_talent_browser(ctx, dest: Path, database: str = 'live',
                           overwrite_icons: bool = False) -> bool:
    """Build + deploy the talent browser to dest. Returns True on success.

    Shared by the `talent-browser` command and the PATCH-Z post-build hook.
    The browser reads the live DBC database, which the PATCH-Z build has just
    exported to .dbc files, so the two stay in sync.
    """
    from lib.talent_export import deploy_site
    from commands.dbc import get_dbc_config

    craft_root = ctx.obj['craft_root']
    src = craft_root / 'web' / 'talent-browser'
    if not src.is_dir():
        click.echo(click.style(f"  Talent browser source not found: {src}", fg='yellow'))
        return False

    config = get_dbc_config(ctx)
    click.echo(f"  Exporting talents from {getattr(config, database, config.live)} -> {dest}")
    result = deploy_site(src, Path(dest), config, database=database,
                         overwrite_icons=overwrite_icons)
    data, icons = result['data'], result['icons']
    n_trees = sum(len(c['trees']) for c in data['classes'])
    n_talents = sum(len(t['talents']) for c in data['classes'] for t in c['trees'])
    click.echo(click.style(
        f"  {len(data['classes'])} classes, {n_trees} trees, {n_talents} talents, "
        f"{len(icons['converted'])} icons", fg='green'))
    if icons['missing']:
        click.echo(click.style(f"  Missing source BLP: {len(icons['missing'])}", fg='yellow'))
    if icons['failed']:
        click.echo(click.style(f"  Failed to decode: {len(icons['failed'])}", fg='yellow'))
    return True



def _deploy_db_site(ctx, dest: Path, database: str = 'live',
                    overwrite_icons: bool = False) -> bool:
    """Build + deploy the Zeppelin Database site (ACF-258) to dest. Shared by
    `zep build db-site` and the PATCH-Z post-build hook."""
    from lib.zepdb import deploy_site, PUBLIC_BASE_URL, SITE_PATH
    from commands.dbc import get_dbc_config

    src = ctx.obj['craft_root'] / 'web' / 'zepdb'
    if not src.is_dir():
        click.echo(click.style(f"  Database site source not found: {src}", fg='yellow'))
        return False
    res = deploy_site(src, Path(dest), get_dbc_config(ctx), database=database,
                      overwrite_icons=overwrite_icons)
    icons = res['icons']
    click.echo(click.style(
        f"  {res['achievements']} achievement pages ({res['statistics_skipped']} statistics skipped, "
        f"{res['removed_pages']} stale removed), {len(icons['converted'])} icons -> {dest}", fg='green'))
    it = res['items']
    click.echo(click.style(
        f"  {it['items']:,} item pages ({it['custom']:,} custom), {it['written']:,} changed, {it['removed']} removed, "
        f"{it['bytes'] / 1e6:.0f} MB", fg='green'))
    if icons['missing']:
        click.echo(click.style(f"  Icons with no source BLP (question mark used): "
                               f"{', '.join(icons['missing'][:10])}", fg='yellow'))
    if icons['failed']:
        click.echo(click.style(f"  Icons failed to decode: {', '.join(icons['failed'][:10])}", fg='yellow'))
    click.echo(f"  Public: {PUBLIC_BASE_URL}{SITE_PATH}")
    _write_wowchat_exclusions(Path(dest) / 'wowchat' / 'excluded_characters.txt')
    return True


def _write_wowchat_exclusions(path: Path) -> bool:
    from lib import wowchat_exclusions
    try:
        n = wowchat_exclusions.write(path)
    except Exception as e:
        click.echo(click.style(f"  WoWChat test-character list not written: {e}", fg='yellow'))
        return False
    click.echo(f"  WoWChat excluded test characters: {n} -> {path}")
    return True


@build.command('journal-art')
@click.argument('zones', nargs=-1)
@click.option('--missing', is_flag=True, help='only zones that have no art yet')
@click.option('--jobs', '-j', type=int, default=2, show_default=True, help='renders at once (iGPU: 2 is fine)')
@click.option('--list', 'list_only', is_flag=True, help='print the views and stop')
@click.pass_context
def build_journal_art(ctx, zones, missing, jobs, list_only):
    """Render the Encounter Journal's FALLBACK zone art (ACF-248): an aerial picture, 256 x 128, for a zone retail has
    no Adventure Board card for, or whose card shows it after Cataclysm (journal_zones.RENDER_OVER_RETAIL). With no
    ZONES it renders exactly those; name zones to render any.

    \b
    Offline (`zep model scene --still`, ~2 min a zone): no client, no server. Then `zep build journal` (it writes
    `art` only for zones whose BLP exists) and the PATCH-A parse build.
        zep build journal-art                       # the zones that need it (~4 min each)
        zep build journal-art "Thousand Needles"    # one zone again, after tuning its view
        zep build journal-art --list
    Views: cli/lib/journal_zone_art.py (camera 320 yd back, 38 deg up, on the zone's flight master, facing the
    map middle), per-zone overrides in cli/data/journal_zone_views.json ("at", "map", "facing", "pitch",
    "distance"). Renders (1024 x 512) and cards are kept in quest-renders/journal-zones/: look at them and override
    a bad view (a town inside giant trees, a view into a mountain).
    """
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    from lib import journal_zone_art as za, journal_zones as jz
    if not zones:                               # only zones the retail cards do not cover
        from lib import retail
        by_path = retail.listfile()[0]
        zones = tuple(z['name'] for z in za.zones() if not jz.retail_card(z['name'], by_path))
    views = za.viewpoints(zones) if zones else []
    if missing:
        views = [v for v in views if not jz._has_art(za.ZPAK, v['key'])]
    if list_only or not views:
        for v in views:
            click.echo(f"{v['name']:<24} map {v['map']:<3} at {v['x']:.1f} {v['y']:.1f} {v['z']:.1f}  "
                       f"facing {v['facing']:.2f}  pitch {v['pitch']}  distance {v['distance']}")
        if not views:
            click.echo('no zones to render')
        return
    pdir = za.CRAFT.parent / 'quest-renders' / 'journal-zones'
    pdir.mkdir(parents=True, exist_ok=True)

    def one(v):
        png = pdir / f"{v['key']}.png"
        r = subprocess.run(['python3', '-m', 'cli.zep', 'model', 'scene', '--at', f"{v['x']:.1f} {v['y']:.1f} {v['z']:.1f}",
                            '--map', str(v['map']), '--facing', f"{v['facing']:.3f}", '--distance', str(v['distance']),
                            '--pitch', str(v['pitch']), '--still', '--width', '1024', '--height', '512',
                            '--radius', '300', '-o', str(png)], cwd=za.CRAFT, capture_output=True, text=True)
        if r.returncode or not png.exists():
            return v['name'], f"FAILED: {(r.stderr or r.stdout).strip().splitlines()[-1:]}"
        img = za.card(png)
        za.write(v['key'], img)
        img.save(pdir / f"{v['key']}-card.png")
        return v['name'], str(png)

    bad = 0
    with ThreadPoolExecutor(max(1, jobs)) as ex:
        for name, res in ex.map(one, views):
            bad += res.startswith('FAILED')
            click.echo(f'{name}: {res}', nl=True)
    click.echo(f"{len(views) - bad} of {len(views)} zone(s) rendered into "
               f"{za.ZPAK / 'mpq' / 'source-assets' / jz.ART_DIR}. Next: zep build journal, then the PATCH-A parse build.")


@build.command('zone-icons')
@click.argument('zones', nargs=-1)
@click.option('--jobs', '-j', type=int, default=2, show_default=True, help='renders at once (iGPU: 2 is fine)')
@click.option('--no-render', is_flag=True, help='rebuild the icons from the pictures already rendered')
def build_zone_icons(zones, jobs, no_render):
    """Make achievement icons from a picture of the zone (ACF-245): Kezan, The Lost Isles, Gilneas, Tanaris, Moonglade.

    \b
    Offline (`zep model scene --still`, ~2-4 min a zone): no client, no server. Views: cli/data/zone_icons.json
    (camera, icon name, SpellIcon id); pictures and icon previews go to quest-renders/zone-icons/, look at them.
    The BLPs go to zep-legacy (PATCH-Z). Run renders under the memory gate:
        /workspace/scripts/ac-heavy 3 -- python3 -m cli.zep build zone-icons
        zep build zone-icons Moonglade --no-render      # after changing its crop
    New zone: add its entry, its row in zpaks/zep-legacy/dbc/[F-245]_spellicon.sql (`zep dbc edit modify`), run this,
    then the PATCH-Z parse build (loremaster-sync puts the icon on the achievement).
    """
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    from lib import zone_icons as zi
    want = {n.lower() for n in zones}
    views = [v for v in zi.views().values() if not want or v['name'].lower() in want]
    if not views:
        raise click.ClickException('no such zone in cli/data/zone_icons.json')
    zi.RENDERS.mkdir(parents=True, exist_ok=True)

    def one(v):
        png = zi.RENDERS / f"{v['icon']}.png"
        if not no_render:
            r = subprocess.run(['python3', '-m', 'cli.zep', 'model', 'scene', '--map', str(v['map']), '--at', v['at'],
                                '--facing', str(v['facing']), '--distance', str(v['distance']),
                                '--pitch', str(v['pitch']), '--time', v['time'], '--still', '--no-creatures',
                                '--width', str(zi.RENDER), '--height', str(zi.RENDER), '--radius', '300',
                                '-o', str(png)], cwd=zi.CRAFT, capture_output=True, text=True)
            if r.returncode:
                return f"{v['name']}: FAILED {(r.stderr or r.stdout).strip().splitlines()[-1:]}", False
        if not png.exists():
            return f"{v['name']}: FAILED no picture {png}", False
        img = zi.make_icon(png, v)
        img.resize((256, 256), 0).save(zi.RENDERS / f"{v['icon']}-icon.png")
        return f"{v['name']}: {zi.write(v['icon'], img)}", True

    with ThreadPoolExecutor(max(1, jobs)) as ex:
        res = list(ex.map(one, views))
    for line, _ in res:
        click.echo(line)
    if not all(ok for _, ok in res):
        raise SystemExit(1)


@build.command('collections')
@click.option('--show', '-s', multiple=True, metavar='NAME', help='Print the entries whose name contains this (or whose '
              'spell / item id is this), as text')
@click.option('--missing', is_flag=True, help='List the mounts, companions and tabards left out because nothing gives them')
@click.option('--dry-run', is_flag=True, help='Do not write the file')
@click.pass_context
def build_collections(ctx, show, missing, dry_run):
    """Generate ZepCollectionsData.lua: every mount, companion and tabard obtainable here (ACF-251).

    Writes Interface/FrameXML/ZepCollectionsData.lua into zpak zep-options (source- and parsed-assets), about 10
    seconds. Read-only on the databases. Each entry has where it comes from (vendor and price, quest, drop chance,
    chest, craft, achievement, event) and the reputation that needs, which races, classes, level and skill can use it,
    and its icon and model.

    \b
    Sources (all live): item_template, npc_vendor, every loot table and its references, quests, trainers,
    achievement_reward, spawns and game events, conditions (world DB); Spell, SkillLineAbility, ItemExtendedCost
    (DBC DB); the account share lists of mod-accountbound (auth DB). Flavour text = retail, kept in
    Zeppelin-Tools/wago-retail-cache/collections.

    \b
    Traps:
      * only what works is listed: an item whose vendor is not spawned, whose quest is disabled or whose event never
        runs is left out. After adding a mount, run --missing: if it is there, nothing gives it.
      * an item that core C++ hands out has no row to follow: add it to SCRIPT_ITEMS, SCRIPTED or SCRIPT_ZONES in
        cli/lib/collections_data.py.
      * who can use a mount or companion = the account share list, not the item (`zep world mount-check` compares them).
      * an NPC hidden by Individual Progression (ScriptName npc_ipp_*) counts as present; only the progression
        conditions on vendor and loot rows are shown (prog).

    \b
    Example:
      zep build collections
      zep build collections --dry-run -s "Blue Drake" -s 43155
      zep build collections --dry-run --missing
    """
    from lib import collections_data as cd
    data = cd.collect()
    for want in show:
        for kind in cd.KINDS:
            for e in data[kind]:
                if want.lower() in e['name'].lower() or want == str(e['id']):
                    click.echo('\n'.join(cd.describe(kind, e)))
    if missing:
        for kind, i, name, items in data['missing']:
            click.echo(f"no source: {kind} {i} {name} (item {', '.join(map(str, items)) or '-'})")
    counts = ', '.join(f'{len(data[k])} {k}s' for k in cd.KINDS)
    if dry_run:
        click.echo(f"{counts}; {len(data['missing'])} without a source; nothing written")
        return
    stats = cd.write(ctx.obj['craft_root'] / 'zpaks' / 'zep-options', data)
    click.echo(f"ZepCollectionsData.lua: {counts}; {stats['missing']} without a source, {stats['bytes'] // 1024} KiB")


@build.command('vault-order')
@click.pass_context
def build_vault_order(ctx):
    """Write the Vault tab order of the built-in inventory (ACF-249) to the client.

    Reads `zep_item_vault_allowed` (section, sort_order) from the live world DB and writes
    Interface/FrameXML/ZepVaultOrderData.lua into zpak zep-options (source- and parsed-assets). Pack with
    `zep build patch-mpq -p A --build`.

    \b
    The order is the old Item-Vault addon's: herbs, inscription, alchemy, first aid, cloth, silk, dye, thread,
    leather, ... each section in tier order. Change it in zpaks/mod-item-vault/sql/zz_[F-249]_item_vault_allowed.sql
    (`zep world sql changed`), then run this. An allowed item with no row sorts last (class, name).

    \b
    Example:
      zep build vault-order && zep build patch-mpq -p A --build
    """
    from lib import vault_order
    stats = vault_order.write(ctx.obj['craft_root'] / 'zpaks' / 'zep-options')
    click.echo(f"ZepVaultOrderData.lua: {stats['items']} items in {stats['sections']} sections, {stats['bytes']} bytes")


@build.command('wowchat-exclusions')
@click.option('-o', '--output', type=click.Path(path_type=Path), default=None,
              help='default: <nginx>/db/wowchat/excluded_characters.txt')
def wowchat_exclusions_cmd(output):
    """Write the test characters WoWChat never posts achievements for (ACF-246).

    Names of every character on a test account (RBAC 9, or a username starting with
    ZEP) to /db/wowchat/excluded_characters.txt; the bot (discord.exclude_characters)
    re-reads it every 5 minutes. Also written by `zep build db-site` and
    `zep world char test-setup`, so this is only needed after creating test characters
    some other way (agent-wow `char create`, the fleet).
    """
    from lib import wowchat_exclusions
    if not _write_wowchat_exclusions(output or wowchat_exclusions.DEFAULT_PATH):
        raise SystemExit(1)

def _sync_talent_editor_icons(ctx, overwrite: bool = False) -> bool:
    """Convert custom-zpak icons to PNG into the desktop TalentEditor overlay.

    The editor (Zeppelin-Tools/TalentEditor) embeds the stock icon set at build
    time but also reads a `custom_icons/` folder next to its binary at runtime.
    Dropping custom PNGs there makes new custom talent icons appear without
    rebuilding the editor. Run automatically at the end of a PATCH-I build.
    """
    from lib.talent_export import sync_editor_icons
    from commands.dbc import get_dbc_config

    craft_root = ctx.obj['craft_root']
    editor_root = craft_root.parent / 'Zeppelin-Tools' / 'TalentEditor'
    if not editor_root.is_dir():
        click.echo(click.style(f"  TalentEditor not found: {editor_root}", fg='yellow'))
        return False

    dest = editor_root / 'custom_icons'
    config = get_dbc_config(ctx)
    res = sync_editor_icons(config, dest, overwrite=overwrite)
    # 'missing' = talent icons not in the custom dirs (i.e. stock, already embedded).
    click.echo(f"  Custom talent icons -> {dest}")
    click.echo(click.style(
        f"  {len(res['converted'])} custom converted, "
        f"{len(res['missing'])} stock (embedded, skipped), {len(res['failed'])} failed",
        fg='green'))
    if res['failed']:
        click.echo(click.style(f"  Failed to decode: {', '.join(res['failed'][:8])}", fg='yellow'))
    return True


@build.command('talent-editor-icons')
@click.option('--overwrite', is_flag=True, help='Re-convert even if a PNG already exists')
@click.pass_context
def build_talent_editor_icons(ctx, overwrite):
    """Sync custom icons into the desktop TalentEditor overlay folder.

    Also runs automatically at the end of a PATCH-I build.
    """
    if not _sync_talent_editor_icons(ctx, overwrite=overwrite):
        raise click.ClickException("TalentEditor icon sync failed")


@build.command('tracking-icons')
@click.option('--preview', type=click.Path(), default=None, help='Also write a 3x PNG of the atlas here')
def build_tracking_icons(preview):
    """Generate the minimap tracking icons (ACF-075 / ACI-520) into zep-options (PATCH-A).

    Writes Interface\\Minimap\\ZepTrackingIcons.blp (8x4 cells of 32 px) and the menu icon
    Interface\\Minimap\\Tracking\\Rare.blp as uncompressed BLP2.

    Traps:
      - Cell numbers are fixed by the x64 client (MinimapFrame.cpp ZEP_ICON_*): herbs 0,
        minerals 1, treasure 2, fish 3, gas 4, rare 5, mailbox 6, town type n -> 8 + n.
        Change both sides together.
      - Town icons are the stock tracking-menu art from the Asset Library STOCK extract.
      - After regenerating, delete the parsed-assets copies (same byte size = skipped)
        and run `zep build patch-mpq --parse-build -p A`.

    Example: zep build tracking-icons --preview /tmp/atlas.png
    """
    from lib.tracking_icons import build as build_icons
    res = build_icons(preview=Path(preview) if preview else None)
    click.echo(f"atlas {res['atlas']}  cells {res['cells']}")
    click.echo(f"menu  {res['menu']}")


@build.command('talent-browser')
@click.option('--target', '-t', 'target', type=click.Path(), default=None,
              help='Deploy directory (default: <NGINX_PATH>/talents)')
@click.option('--database', '-d', 'database',
              type=click.Choice(['live', 'original', 'expected', 'scratch']),
              default='live', help='Source DBC database (default: live)')
@click.option('--overwrite-icons', is_flag=True,
              help='Re-convert icons even if a PNG already exists')
@click.pass_context
def build_talent_browser(ctx, target, database, overwrite_icons):
    """Deploy the Talent Tree Browser to the nginx webroot.

    Copies the static front-end (web/talent-browser) and regenerates
    data/talents.json + data/icons from the DBC database. Served at
    <site>/talents/. Also run automatically at the end of a PATCH-Z build.
    """
    from lib.env import NGINX_PATH

    dest = Path(target) if target else (NGINX_PATH / 'talents')
    if not _deploy_talent_browser(ctx, dest, database, overwrite_icons):
        raise click.ClickException("Talent browser deploy failed")
    click.echo(click.style(f"\nDeployed to {dest}", fg='green'))
    click.echo("Served at <site>/talents/  (ensure nginx /talents/ location is configured)")



@build.command('db-site')
@click.option('--target', '-t', 'target', type=click.Path(), default=None,
              help='Deploy directory (default: <NGINX_PATH>/db)')
@click.option('--database', '-d', 'database',
              type=click.Choice(['live', 'original', 'expected', 'scratch']),
              default='live', help='Source DBC database (default: live)')
@click.option('--overwrite-icons', is_flag=True, help='Re-convert icons even if a PNG exists')
@click.pass_context
def build_db_site(ctx, target, database, overwrite_icons):
    """Deploy the Zeppelin Database static site (ACF-258) to <NGINX_PATH>/db.

    Our own small wowhead: one static page per achievement and per item (OpenGraph
    tags, so a Discord link unfurls), a search box, and
    db/wowchat/achievements.csv (our names, for the WoWChat bot).
    Also runs automatically at the end of a PATCH-Z build.

    \b
    Served at <site>/db/; WoWChat links <site>/db/?achievement=N, which nginx
    rewrites to /db/achievement/N.html, the same for ?item=N. Types without a
    /db/<type>/index.html yet (spell, quest...) go to the old twinhead site.
    Public base for og:url/og:image: env ZEPDB_PUBLIC_URL (default the patch host).
    """
    from lib.env import NGINX_PATH

    dest = Path(target) if target else (NGINX_PATH / 'db')
    if not _deploy_db_site(ctx, dest, database, overwrite_icons):
        raise click.ClickException("Database site deploy failed")


# =============================================================================
# build tooltip-data  (F-190 Phase 1 — classifier / generator)
# =============================================================================

@build.command('tooltip-data')
@click.option('--spell', '-s', 'spell_ids', multiple=True, type=int,
              help='Report classification for specific spell ID(s). Repeatable.')
@click.option('--family', '-f', 'family', type=int, default=None,
              help='Limit the Lua/report output to one SpellFamily (spell_class_set).')
@click.option('--out', '-o', 'out_path', type=click.Path(), default=None,
              help='Write the generated Lua data table to this path.')
@click.option('--database', '-d', 'database',
              type=click.Choice(['live', 'original', 'expected', 'scratch']),
              default='live', help='Source DBC database (default: live).')
@click.pass_context
def build_tooltip_data(ctx, spell_ids, family, out_path, database):
    """F-190 Phase 1: classify spells for the addon-driven tooltip engine.

    Builds the reverse-107/108 spellmod index from the DBC `spell` table and
    reports, per spell, the modifiers that affect it, whether it is
    casterDependent (ALE routing), and whether it carries a Class-C DUMMY
    effect (a generator blind spot). With --out, emits the Lua data table.
    """
    from commands.dbc import get_dbc_config
    from lib import tooltip_gen as tg

    config = get_dbc_config(ctx)
    db_name = getattr(config, database, config.live)

    # Shared load + emit pipeline (lib.tooltip_gen) — identical to what the `tooltip-data`
    # patch-mpq preprocessor runs, so the CLI and the build produce byte-identical output.
    gen = tg.load(config, db_name, echo=click.echo)

    # --- targeted report ---
    for sid in spell_ids:
        rec = gen.classify(sid)
        if rec is None:
            click.echo(click.style(f"  spell {sid}: NOT FOUND", fg='red'))
            continue
        if rec["casterDependent"]:
            cd = click.style("casterDependent", fg='yellow') + f" ({', '.join(rec['reasons'])})"
        else:
            cd = "self-only"
        dummy = click.style(" [DUMMY/Class-C!]", fg='red') if rec["dummyWarning"] else ""
        click.echo(f"  {sid}  {rec['name']}  (fam {rec['family']})  -> {cd}{dummy}")
        for m in rec["mods"]:
            click.echo(f"        <- spellmod {m['src']} {m['src_name']} "
                       f"[{m['kind']} op={m['op_name']} base={m['base']} eff{m['eff']}]")
        if rec["sp_ap"]:
            click.echo(f"        <- sp_ap {rec['sp_ap']}")
        if rec["stat_scaling"]:
            click.echo(f"        <- stat_scaling {rec['stat_scaling']}")
        if rec.get("weapon"):
            click.echo(f"        <- weapon {rec['weapon']}")
        if not rec["casterDependent"]:
            click.echo("        (locally derivable — no caster-dependent scaling)")

    # --- Lua emission ---
    if out_path or family is not None:
        result = gen.emit(family=family, spell_ids=spell_ids if spell_ids else None)
        if result["n_dummy"]:
            click.echo(click.style(
                f"\n  WARNING: {result['n_dummy']} spell(s) in scope carry a DUMMY effect "
                f"(Class-C blind spot — not derivable from DBC).", fg='yellow'))
        if out_path:
            desc_path = tg.write_outputs(out_path, result["lua"], result["desc"])
            click.echo(click.style(
                f"\nWrote {result['n_emit']} of {result['n_total']} records "
                f"(dropped {result['n_total'] - result['n_emit']} inert) -> {out_path}", fg='green'))
            if desc_path:
                click.echo(click.style(f"Wrote desc/tt templates -> {desc_path}", fg='green'))
        else:
            click.echo("\n" + result["lua"])


# =============================================================================
# build cinematic
# =============================================================================

@build.group('cinematic')
def build_cinematic():
    """Pre-rendered cinematic (.avi) conversion and validation."""


def _echo_checks(checks) -> bool:
    """Print a validation table. Returns True if no fatal check failed."""
    fatal_failures = 0
    for c in checks:
        if c.ok:
            mark, colour = 'OK  ', 'green'
        elif c.fatal:
            mark, colour = 'FAIL', 'red'
            fatal_failures += 1
        else:
            mark, colour = 'WARN', 'yellow'
        line = f'  [{mark}] {c.field:<28} expected {c.expected!s:<18} got {c.actual!s}'
        click.echo(click.style(line, fg=colour))
        if c.note and not c.ok:
            click.echo(f'         {c.note}')
    return fatal_failures == 0


@build_cinematic.command('check')
@click.argument('files', nargs=-1, required=True,
                type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option('--any-resolution', is_flag=True,
              help='Skip the 1024x576 / 800x448 check (for post-I-279 testing)')
def cinematic_check(files, any_resolution):
    """Validate .avi files against the format the client will actually play."""
    from lib.cinematic import read_avi_info, validate

    all_ok = True
    for path in files:
        click.echo(click.style(f'\n{path.name}', bold=True))
        try:
            info = read_avi_info(path)
        except ValueError as exc:
            click.echo(click.style(f'  [FAIL] {exc}', fg='red'))
            all_ok = False
            continue

        avih = info.get('avih', {})
        click.echo(f"  {avih.get('width')}x{avih.get('height')} @ {avih.get('fps')} fps, "
                   f"{avih.get('total_frames')} frames, "
                   f"{info['file_size'] / 1048576:.1f} MB")
        if not _echo_checks(validate(info, strict_resolution=not any_resolution)):
            all_ok = False

    if all_ok:
        click.echo(click.style('\nAll files match the playable format.', fg='green'))
    else:
        click.echo(click.style(
            '\nAt least one FAIL above — the client will ignore that file silently.',
            fg='red'))
    return all_ok


@build_cinematic.command('convert')
@click.argument('source', type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option('--name', '-n', required=True,
              help='Base name, matching Movie.dbc movie_path (e.g. "Goblin")')
@click.option('--out', '-o', 'out_dir', default=None, type=click.Path(path_type=Path),
              help='Output dir (default: the zep-cinematics zpak source-assets)')
@click.option('--width', '-w', 'widths', multiple=True, type=int,
              help='Width variant(s) to emit; repeatable. Default: 1024 and 800')
@click.option('--fps', type=float, default=None, help='Force output frame rate')
@click.option('--bitrate', '-b', default=None, help='Video bitrate (e.g. 3M)')
@click.option('--audio', '-a', default=None, type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help='Separate soundtrack to mux (Blizzard movies keep it in <Name>.mp3, the .avi has none)')
@click.pass_context
def cinematic_convert(ctx, source, name, out_dir, widths, fps, bitrate, audio):
    """Convert any video (MP4, MKV, ...) into client-playable .avi variants.

    \b
    Retail source (see `fetch-retail`): the video .avi has no sound; pass the
    movie's .mp3 with --audio:
      zep build cinematic convert worgen_1280.avi -a worgen.mp3 -n Worgen -w 1280 -w 1024
    Don't emit widths above the source's own. Each width needs FileData /
    MovieFileData / MovieVariation rows (ACF-200).
    """
    from lib.cinematic import (
        convert_all, find_ffmpeg, read_avi_info, validate,
    )

    if not find_ffmpeg():
        raise click.ClickException(
            'ffmpeg not found. Install it, or `pip install imageio-ffmpeg`.')

    if out_dir is None:
        out_dir = (ctx.obj['craft_root'] / 'zpaks' / 'zep-cinematics' /
                   'mpq' / 'source-assets' / 'Interface' / 'Cinematics')

    click.echo(f'Converting {source.name} -> {name}_<width>.avi in {out_dir}')

    try:
        results = convert_all(source, out_dir, name,
                              widths=list(widths) or None,
                              fps=fps, bitrate=bitrate, audio=audio)
    except (RuntimeError, ValueError) as exc:
        raise click.ClickException(str(exc))

    all_ok = True
    for width, path in results:
        click.echo(click.style(
            f'\n{path.name}  ({path.stat().st_size / 1048576:.1f} MB)', bold=True))
        if not _echo_checks(validate(read_avi_info(path))):
            all_ok = False

    if all_ok:
        click.echo(click.style('\nDone. Next steps:', fg='green'))
        click.echo('  zep build patch-mpq -p X --parse-build')
        click.echo('  in-game:  .debug play movie <id>   '
                   '(14 = stock Wrathgate control)')
    else:
        click.echo(click.style('\nConversion produced a non-conforming file.',
                               fg='red'))


@build_cinematic.command('fetch-retail')
@click.argument('movie_id', type=int)
@click.option('--out', '-o', 'out_dir', required=True, type=click.Path(file_okay=False, path_type=Path),
              help='Directory for the downloaded files (keep it out of source-assets)')
def cinematic_fetch_retail(movie_id, out_dir):
    """Download a movie's source files from Blizzard's retail CDN by Movie id.

    \b
    Retail Movie.db2 id -> MovieVariation video .avi(s) + AudioFileDataID .mp3
    (+ subtitle .sbt). Retail movies are VP9, unencrypted (KeyID 0), so ffmpeg
    reads them; the 4.3.4 Whitemane copies (PMVX) are encrypted and cannot be
    used. Movie ids match 4.3.4 (21/32 Worgen, 22/33 Goblin).
    \b
    Example (ACI-499, Worgen movie 21):
      zep build cinematic fetch-retail 21 -o zpaks/zep-gilneas-start/cinematic-source
      zep build cinematic convert .../worgen_1280.avi -a .../worgen.mp3 -n Worgen -w 1280 -w 1024
    """
    from lib.cinematic import fetch_retail
    try:
        got = fetch_retail(movie_id, out_dir, log=click.echo)
    except ValueError as exc:
        raise click.ClickException(str(exc))
    click.echo(f'{len(got)} file(s): ' + ', '.join(sorted(got)))


# =============================================================================
# Minimap generator (F-217)
# =============================================================================

@build.command('wmo-minimap-check')
@click.argument('zones', nargs=-1, type=int)
@click.option('--all-rows', is_flag=True,
              help="Also check EVERY served md5translate row (any map, terrain or WMO) for "
                   "destinations the client truncates")
@click.option('--fix', is_flag=True,
              help="Write md5translate rows that repair GREEN quads (tile shipped under its stock "
                   "md5 name) and WRONG / NOROW quads (re-pointed at the room's stock tile)")
@click.option('--zpak', 'zpak_name', default=None,
              help="Zpak that ships the fixed tiles + SQL (required with --fix; a PATCH-Z zpak)")
@click.option('--task', 'task_id', default='ACF-217', help="Task ID for the SQL file name (bare tag)")
@click.option('--wmo', 'wmo_filter', default=None, help="Only WMOs whose path contains this text")
@click.option('--all', 'show_all', is_flag=True, help="List OK and NOROW quads too")
@click.option('--report', type=click.Path(), default=None, help="Write every record as JSON")
@click.option('--trs-from-db', is_flag=True,
              help="Judge rows from the live dbc.md5translate table (what the next PATCH-Z build "
                   "ships) instead of the served .trs. Use for --fix.")
@click.option('--cata', is_flag=True,
              help="Also find buildings without any picture whose tiles exist in Cataclysm 4.3.4; "
                   "--fix ships those tiles with their rows")
def build_wmo_minimap_check(zones, all_rows, fix, zpak_name, task_id, wmo_filter, show_all, report, trs_from_db, cata):
    """Audit (and --fix) minimap tiles the client cannot draw (ACF-217, ACI-595).

    Reads the SERVED MPQs in client load order. For each WMO on ZONES' base-map tiles and on
    every tile of their terrain-swap dirs (cli/data/terrain_swaps.json), lists each group
    quad the client can ask for while inside, and what it gets. --all-rows adds every
    served md5translate row whose destination is too long.

    \b
      OK         row + loadable tile (layout=mixed is informational, see lib docstring)
      NOROW      no md5translate row: client skips the quad, the minimap is BLACK there
      MISSING    row, but no archive has the file: solid GREEN
      TRUNCATED  destination > 39 chars: MINIMAPMD5NAME::m_md5Name[40] cuts it: GREEN
      BROKEN     truncated / not a BLP2: GREEN
      WRONG      loads, but it is another room's picture: a patch replaced the WMO and
                 numbered its groups differently (Undercity). Shows the fit (tile / room
                 overlap, 1.00 = same shape) and the stock tile that belongs there.
                 --fix re-points it; a room with no stock tile needs minimap-gen.

    \b
    Rules and traps (full list in cli/lib/wmo_minimap.py):
      * src = '<MWMO name minus World\\>_GGG_XX_YY.blp', 128 yd quads from the MOGP bbox min.
      * A swap dir can place another WMO on the same spot (Allen Farmstead cellar:
        GILNEAS_HOUSE_F on Azeroth, GILNEAS_HOUSE_F_DESTROYED on GilneasPhase1).
      * Fixes ship the same bytes as Textures\\Minimap\\<md5(src)>.blp (the stock 36-char
        naming) and re-point the row. Rows reach the client only through
        `zep dbc db apply --changed` + `zep build patch-mpq -p Z --parse-build`.
      * NOROW is fixed only where a stock tile of the room exists ("wants"); Cata ships no
        tile for many others. Render one with minimap-gen where the black is a problem.
      * --cata: a Cataclysm building added without rows (all black inside) gets Blizzard's
        own tiles. Partly mapped buildings are left alone. Without ZONES: every map (1 min).
      * All zones, terrain tiles and grain: `zep build minimap-survey`.

    \b
    Examples:
      zep build wmo-minimap-check 1497                       # Undercity (interior-only zone)
      zep build wmo-minimap-check 4714                       # Gilneas incl. GilneasPhase1/2
      zep build wmo-minimap-check 1497 --trs-from-db --fix --zpak zep-legacy --task ACI-651
      zep build wmo-minimap-check --cata --trs-from-db --fix --zpak zep-legacy --task ACI-726
      zep build wmo-minimap-check --all-rows                 # every too-long trs row
      zep build wmo-minimap-check --all-rows --fix --zpak zep-legacy --task ACI-595
      zep dbc db apply --changed && zep build patch-mpq -p Z --parse-build
    """
    import collections
    import json
    from lib.task_ids import file_tag
    from lib.wmo_minimap import WmoMinimapAudit, repair, BAD

    if fix and not zpak_name:
        raise click.UsageError('--fix needs --zpak')
    if not zones and not all_rows and not cata:
        raise click.UsageError('give ZONES, --all-rows or --cata')
    w = WmoMinimapAudit(trs_from_db=trs_from_db)
    recs = [r for r in w.scan(list(zones)) if not wmo_filter or wmo_filter.upper() in r['wmo']]
    if cata:
        from lib.minimap_survey import run
        known = {r['src'].lower() for r in recs}
        rooms = [r for r in run(list(zones), trs_from_db)[1] if r['kind'] == 'wmo' and not r.get('whole')]
        bare = {r['wmo'] for r in rooms if r['status'] == 'NOMAP' and not r.get('stock')}
        # the same building under two name sets comes twice
        more = {r['src'].lower(): dict(r, status='NOROW', map='') for r in rooms
                if r['wmo'] in bare and not r.get('dst')
                and (not wmo_filter or wmo_filter.upper() in r['wmo'])}
        recs += [r for k, r in more.items() if k not in known]
        w.add_cata(recs)
    for r in recs:
        if show_all or r['status'] in BAD or 'cata_ok' in r:
            extra = '' if r.get('fit') is None else ' fit %.2f' % r['fit']
            if r['status'] == 'WRONG':
                extra += '  ' + r['why']
            if 'cata_ok' in r:
                extra += ', Cataclysm tile %s' % ('fits' if r['cata_ok'] else 'shows another room')
            if r['status'] == 'WRONG' or r.get('want'):
                extra += ', wants %s' % (r['want'] or 'a new tile').split('\\')[-1]
                if r.get('want_fit') is not None:
                    extra += ' (fit %.2f)' % r['want_fit']
            click.echo('%-9s %-14s %s g%03d %02d_%02d  %s %s%s' % (
                r['status'], r['map'], r['wmo'].split('\\')[-1], r['group'], r['x'], r['y'],
                r.get('archive') or '', r.get('layout') or '', extra))
    if all_rows:
        longs = w.long_rows()
        known = {r['src'].lower() for r in recs}
        for r in longs:
            if r['src'].lower() not in known:
                click.echo('%-9s %s -> %s  %s' % (r['status'], r['src'], r['dst'], r.get('archive') or 'not shipped'))
                recs.append(r)
    c = collections.Counter(r['status'] for r in recs)
    click.echo('records: ' + ', '.join('%s %d' % kv for kv in sorted(c.items())))
    if report:
        Path(report).write_text(json.dumps(recs, indent=1, default=str))
    if fix:
        zdir = Path(__file__).resolve().parent.parent.parent / 'zpaks' / zpak_name
        sql = zdir / 'dbc' / ('[%s]_minimap_md5translate.sql' % file_tag(task_id))
        rows = repair(recs, w.fs, zdir, sql, task_id)
        click.echo('%d row(s) written to %s' % (len(rows), sql))
    elif any(r['status'] in BAD for r in recs):
        raise SystemExit(1)


@build.command('minimap-survey')
@click.argument('zones', nargs=-1, type=int)
@click.option('--details', is_flag=True, help="List every bad tile / quad under its zone")
@click.option('--stock/--no-stock', 'with_stock', default=False,
              help="Also count defects that Blizzard's own 3.3.5a files have (default: only ours)")
@click.option('--sheet', type=click.Path(), default=None,
              help="PNG of the worst pictures (BLOCKS, GRAIN, EMPTY, WRONG), labelled, for the eye")
@click.option('--report', type=click.Path(), default=None, help="Write every record as JSON")
@click.option('--jobs', type=int, default=5, help="Parallel readers")
@click.option('--trs-from-db', is_flag=True,
              help="Judge rows from the live dbc.md5translate table instead of the served .trs")
def build_minimap_survey(zones, details, with_stock, sheet, report, jobs, trs_from_db):
    """Survey the minimap of ZONES (default: every zone) for missing parts and grain (ACT-217).

    Reads the SERVED MPQs, terrain tiles and building interiors alike. One line per zone with a
    defect of ours, worst first. Numbers are terrain tiles (533 x 533 yd) and interior quads
    (one room or 128 x 128 yd of it).

    \b
    Missing sections
      NOROW   terrain tile with no md5translate row: nothing is drawn there
      BLOCKS  terrain tile with map chunks (33 yd squares) in a wrong or flat ground picture
      HOLE    room without a picture in a building whose other rooms have one: black
      EMPTY   room whose picture is black or clear
      NOMAP   building without any picture: all black inside
      GREEN   row whose file is absent or whose name is too long: solid green
      WRONG   room that shows another room's picture (so its own is missing)
    Grain
      GRAIN   a regular fence / screen pattern over the ground or floor

    \b
    Rules and traps (full list in cli/lib/minimap_survey.py):
      * Only what the client can ask for is counted: WMOAreaTable flags 0x20, 0x18 and 1 and the
        portal walk decide which rooms use interior pictures at all.
      * A building that stands in several zones is counted in each of them.
      * Repair interiors with `zep build wmo-minimap-check ZONE --fix` and `minimap-gen`.
      * Exit code 1 when a defect of ours is listed.

    \b
    Examples:
      zep build minimap-survey                         # every zone, under a minute
      zep build minimap-survey 12 --details            # Elwynn Forest, every bad tile
      zep build minimap-survey 1519 --sheet /abs/sw.png
    """
    import collections
    import json
    from lib.minimap_survey import BAD_ORDER, run, write_sheet
    sv, recs = run(list(zones), trs_from_db, jobs, log=lambda m: click.echo(m, err=True), with_stock=with_stock)
    bad = [r for r in recs if r['status'] in BAD_ORDER and (with_stock or not r.get('stock'))]
    per = collections.defaultdict(list)
    for r in bad:
        for z in r['zones']:
            if not zones or z in zones:
                per[z].append(r)
    total = collections.Counter(z for r in recs for z in r['zones'])
    click.echo('%5s %-28s %s' % ('zone', 'name', ' '.join('%6s' % s for s in BAD_ORDER)))
    for z, rs in sorted(per.items(), key=lambda kv: -len(kv[1])):
        c = collections.Counter(r['status'] for r in rs)
        click.echo('%5d %-28s %s  of %d' % (z, sv.name(z)[:28], ' '.join('%6s' % (c[s] or '.') for s in BAD_ORDER), total[z]))
        for r in sorted(rs, key=lambda r: (BAD_ORDER.index(r['status']), r['src'])) if details else ():
            extra = ['%s %s' % (k, r[k]) for k in ('yd2', 'n', 'grain', 'lit', 'fit') if r.get(k) is not None]
            if r.get('want'):
                extra.append('wants %s' % r['want'].split('\\')[-1])
            if r.get('go'):
                x, y, z, m = r['go']
                extra.append('.go xyz %s %s (map %s)' % (x, y, m) if z is None else '.go xyz %s %s %s %s' % (x, y, z, m))
            click.echo('        %-6s %s  %s' % (r['status'], r['src'], ', '.join(extra)))
    c = collections.Counter(r['status'] for r in bad)
    click.echo('%d zone(s): %s' % (len(per), ', '.join('%s %d' % (s, c[s]) for s in BAD_ORDER if c[s]) or 'nothing wrong'))
    if report:
        Path(report).write_text(json.dumps(recs, indent=1, default=str))
    if sheet:
        click.echo('%d picture(s) in %s' % (write_sheet(sv, bad, sheet), sheet))
    if bad:
        raise SystemExit(1)


@build.command('minimap-gen')
@click.option('--wmo-root', 'wmo_root', default=None,
              help="Tree holding the WMO to render. Default: the patch-open-azeroth zpak, "
                   "because that is the copy the client loads - OA ships its own Orgrimmar WMO "
                   "(147 groups) and its group indices ARE the client's tile indices. The Asset "
                   "Library copy is a DIFFERENT build (145 groups) and its indices are wrong. "
                   "'served' = WMO and textures out of the served MPQs; also the fallback when "
                   "the zpak tree does not hold the WMO (retail buildings, ACI-726).")
@click.option('--wmo', 'wmo_rel', required=True,
              help="WMO path under world/wmo, e.g. kalimdor/ogrimmar/ogrimmar")
@click.option('--groups', 'groups_opt', default=None,
              help="Group indices: '137,124,78' or ranges '110-114'")
@click.option('--area', 'area_name', default=None,
              help="Resolve groups from WMOAreaTable by area name, e.g. 'Cleft of Shadow'")
@click.option('--wmo-id', 'wmo_id', type=int, default=None,
              help="WMOAreaTable wmo_id, required with --area")
@click.option('--zcut', default='auto',
              help="Roof cut: 'auto' (40%% of z-range), 'none', or a fraction like 0.35")
@click.option('--headroom', type=float, default=None,
              help="Floor mode: keep the highest surface within N yards of the LOCAL floor. "
                   "Follows sloping ground and drops roofs without punching holes. "
                   "Try 6-12; overrides --zcut behaviour when set.")
@click.option('--px-per-yard', 'px_per_yard', type=float, default=2.0,
              help="Uniform render scale. Stock tile dims are pow2(yards*2), so 2.0 matches; "
                   "the tile covers W/scale x H/scale yards from the bbox minimum.")
@click.option('--gamma', type=float, default=0.70,
              help="Midtone lift (<1 brightens). Stock-matched linear lighting leaves halls "
                   "too dark to read; 0.70 brightens the floor without blowing highlights.")
@click.option('--sql', 'sql_name', default=None,
              help="Name part of the SQL file, [X-nnn]_md5translate_<NAME>.sql (default: the "
                   "WMO's folder). Runs on several buildings can share one file.")
@click.option('--light', type=click.FloatRange(0, 1), default=0.0,
              help="Lift the baked vertex light: 0 = as baked, 1 = flat light. Retail buildings "
                   "bake almost black and need 0.5 or more.")
@click.option('--preview', is_flag=True, help="Write PNG previews only, change nothing")
@click.option('--zpak', 'zpak_name', default='zep-legacy', help="Zpak that ships the tiles")
@click.option('--task', 'task_id', default='ACF-217', help="Task ID for the emitted SQL (file name gets the bare tag)")
@click.option('--allow-multi', is_flag=True, help="(legacy, unused - a room over 128 yd gets all its _XX_YY tiles)")
@click.option('--composite/--no-composite', default=False,
              help="Composite every overlapping group into each tile. OFF by default: stock "
                   "tiles hold only their OWN group's geometry, and compositing makes adjacent "
                   "tiles redraw shared geometry at different offsets, which reads as a muddled, "
                   "badly scaled map in game.")
@click.option('--client-offset', type=int, default=0,
              help="Add N to the group index when naming the tile. Our Asset Library's "
                   "Ogrimmar.wmo is numbered 9 LOWER than the client's, so Orgrimmar needs 9 "
                   "(proven in game: library groups 110-114 = Grommash Hold = client tiles 119-123).")
@click.pass_context
def build_minimap_gen(ctx, wmo_root, wmo_rel, groups_opt, area_name, wmo_id, zcut, headroom,
                      px_per_yard, gamma, sql_name, light, preview, zpak_name, task_id, allow_multi, client_offset, composite):
    """Render minimap tiles from our own WMO geometry (F-217).

    A stock tile holds only its own group's geometry, so a large room renders as
    sparse pockets (I-371). This composites every group overlapping each tile's
    cell and cuts roof geometry away, giving a complete local floor map.

    A room over 128 yd gets one tile per 128 yd cell. Rows of earlier runs in the same
    SQL file are kept, so bright and dark rooms can be rendered with their own --gamma.

    Manual by design - point it at a flagged area, check --preview, then write.

    Examples:
        zep build minimap-gen --wmo kalimdor/ogrimmar/ogrimmar --groups 110-114 --preview
        zep build minimap-gen --wmo kalimdor/ogrimmar/ogrimmar --area "Cleft of Shadow" --wmo-id 759
        zep build minimap-gen --wmo draenor/ashran/6as_orcmine --groups 0 --headroom 2.5 --light 1 --gamma 1 --preview

    Retail buildings (ACI-726): --headroom 2.5 shows the floor, 8 the furniture, beams and
    low ceilings; their baked light is almost black, so lift it with --light.
    """
    import struct
    import numpy as np
    from lib.minimap_gen import (AssetIndex, Renderer, group_data, tiles_for,
                                 auto_zcut, tile_resolution, CELL, TILE_PX)
    from lib.blp_image import write_minimap_blp
    from lib.wmo_minimap import MD5NAME_MAX, QUAD, group_quads, stock_name

    craft_root = ctx.obj['craft_root']
    # textures for the WMO: STOCK (newest MPQ first), then the legacy retroport pack (was GAME ASSETS, 2026-11-09)
    from lib.env import ASSET_LIBRARY_PATH, LEGACY_RETROPORT_PACK
    _stock = ASSET_LIBRARY_PATH / 'STOCK' / 'files'
    lib_roots = [_stock / m for m in ('patch-3', 'patch-2', 'patch', 'lichking', 'expansion', 'common-2', 'common')
                 if (_stock / m).is_dir()] + [ASSET_LIBRARY_PATH / 'COMMUNITY' / LEGACY_RETROPORT_PACK / 'files' / 'PATCH-9']
    oa_root = (Path(craft_root) / 'zpaks' / 'patch-open-azeroth' / 'mpq' / 'source-assets')
    root = Path(wmo_root) if wmo_root else oa_root
    def _ci(base: Path, *parts) -> Path:
        """Resolve a path case-insensitively - zpak trees are UPPERCASE, the
        Asset Library is lowercase."""
        cur = Path(base)
        for want in parts:
            if not cur.is_dir():
                return cur / want
            hit = next((c for c in cur.iterdir()
                        if c.is_dir() and c.name.lower() == str(want).lower()), None)
            cur = hit if hit else cur / want
        return cur
    wmo_dir = _ci(root, 'world', 'wmo', *Path(wmo_rel).parent.parts)
    stem = Path(wmo_rel).name
    root_wmo = next((f for f in (wmo_dir.iterdir() if wmo_dir.is_dir() else [])
                     if f.name.lower() == f"{stem}.wmo".lower()), None)
    served = None
    if wmo_root == 'served' or (root_wmo is None and not wmo_root):
        import atexit
        import shutil
        import tempfile
        from lib.minimap_gen import ServedAssets
        work = tempfile.mkdtemp(prefix='minimap-gen-')
        atexit.register(shutil.rmtree, work, True)
        served = ServedAssets(work)
        try:
            wmo_dir = served.stage_wmo(wmo_rel)
        except FileNotFoundError as e:
            raise click.ClickException(str(e))
        root_wmo = wmo_dir / f"{stem}.wmo".lower()
    if root_wmo is None:
        raise click.ClickException(f"root WMO not found under {wmo_dir}")
    click.echo(f"WMO source: {wmo_dir}")

    # map group index -> MOGP groupID, and bbox
    byname = {f.name.lower(): f for f in wmo_dir.iterdir() if f.is_file()}
    info = {}
    for i in range(1000):
        p = byname.get(f"{stem}_{i:03d}.wmo".lower(), wmo_dir / f"{stem}_{i:03d}.wmo")
        if not p.exists():
            if i > 8 and not info:
                break
            continue
        b = p.read_bytes()[:96]
        if b[12:16][::-1] != b"MOGP":
            continue
        info[i] = dict(gid=struct.unpack_from("<I", b, 20 + 56)[0],
                       bbox=struct.unpack_from("<6f", b, 32),
                       flags=struct.unpack_from("<I", b, 20 + 8)[0])
    if not info:
        raise click.ClickException("no group files found")
    click.echo(f"{stem}: {len(info)} groups")

    targets = []
    if groups_opt:
        for part in groups_opt.split(','):
            part = part.strip()
            if '-' in part:
                a, bnd = part.split('-', 1)
                targets += list(range(int(a), int(bnd) + 1))
            elif part:
                targets.append(int(part))
    elif area_name:
        if wmo_id is None:
            raise click.ClickException("--area requires --wmo-id")
        from lib.dbc_utils import DBCConnection, DBCConfig
        cfg = DBCConfig.from_env(Path(craft_root) / 'cli' / '.env')
        gids = []
        with DBCConnection(cfg) as conn:
            cur = conn.get_connection(cfg.live).cursor()
            cur.execute("SELECT wmo_group_id FROM wmoareatable WHERE wmo_id=%s AND name_enus=%s",
                        (wmo_id, area_name))
            gids = [r[0] for r in cur.fetchall()]
            cur.close()
        by_gid = {v['gid']: k for k, v in info.items()}
        targets = sorted({by_gid[g] for g in gids if g in by_gid})
        click.echo(f"area '{area_name}': {len(gids)} rows -> {len(targets)} groups")
    else:
        raise click.ClickException("pass --groups or --area")

    targets = [t for t in targets if t in info]
    if not targets:
        raise click.ClickException("no valid target groups")

    assets = served or AssetIndex([root] + lib_roots)
    rend = Renderer(wmo_dir, stem, assets)
    rend.light = light

    rel_dir = Path(str(Path(wmo_rel).parent).lower())
    tile_root = craft_root / 'zpaks' / zpak_name / 'mpq' / 'source-assets' / 'Textures' / 'Minimap'
    prev_dir = Path('/tmp/minimap-preview')
    if preview:
        prev_dir.mkdir(parents=True, exist_ok=True)

    # reuse the casing an existing md5translate row already uses, so a generated
    # layer never downgrades 'WMO\\Kalimdor\\Ogrimmar\\...' to lowercase
    existing_src = {}
    try:
        from lib.dbc_utils import DBCConnection, DBCConfig
        _cfg = DBCConfig.from_env(Path(craft_root) / 'cli' / '.env')
        with DBCConnection(_cfg) as _c:
            _cur = _c.get_connection(_cfg.live).cursor()
            _cur.execute("SELECT `src` FROM `md5translate`")
            existing_src = {r[0].lower(): r[0] for r in _cur.fetchall()}
            _cur.close()
    except Exception:
        pass

    rows, skipped = [], []
    for gi in targets:
        bbox = info[gi]['bbox']
        if zcut == 'none':
            zc = None
        elif zcut == 'auto':
            zc = auto_zcut(bbox)
        else:
            zc = auto_zcut(bbox, float(zcut))
        # Stock tiles hold only their own group's geometry and tile cleanly next
        # to each other. Compositing neighbours duplicates shared geometry across
        # adjacent tiles, so it is opt-in only.
        indoor = bool(info[gi]['flags'] & 0x2000)
        res = tile_resolution(bbox)
        # The cell: fixed 2 px/yd, anchored at the bbox MINIMUM (measured in game).
        # A room over 128 yd takes several quads (_XX_YY: X along world X, Y along world Y),
        # each asked for on its own (MapObj.cpp GetMinimapQuads; ACI-726).
        quads = [(x, y, (bbox[0] + x * QUAD, bbox[1] + y * QUAD, bbox[2],
                         bbox[0] + x * QUAD + res[0] / px_per_yard,
                         bbox[1] + y * QUAD + res[1] / px_per_yard,
                         bbox[5])) for x, y, _tx, _ty in group_quads(bbox)]
        if composite:
            # Composite every overlapping group of the SAME indoor/outdoor kind.
            # A coverage threshold was tried and abandoned: the cell is fixed by
            # the group's OWN bbox, so tile 123's cell contains 0% of the corridor
            # (122) and 0% of room 2 (121) - no threshold can put them in. Each
            # tile is a window fixed by its own bbox, so the picture necessarily
            # changes as the client swaps tiles. That transition "pop" is
            # STRUCTURAL to per-group tiles, not a tile-content bug. Plain overlap
            # maximises what each tile carries, which is the best available.
            over = [j for j, v in info.items()
                    if v['bbox'][3] > bbox[0] and v['bbox'][0] < bbox[3]
                    and v['bbox'][4] > bbox[1] and v['bbox'][1] < bbox[4]
                    and bool(v['flags'] & 0x2000) == indoor]
        else:
            over = [gi]
        # clamp to this room's own vertical extent (small margin for thresholds)
        zwin = (bbox[2] - 3.0, bbox[5] + 3.0) if indoor else None

        # Cut EVERY composited group at its OWN height, not the target's. Sharing
        # one plane made the corridor render differently depending on whose tile
        # drew it, which is what changed on entering the tunnel (I-371).
        if headroom is not None:
            zc_map = None
        elif zcut == 'none':
            zc_map = None
        else:
            frac = 0.40 if zcut == 'auto' else float(zcut)
            zc_map = {j: auto_zcut(info[j]['bbox'], frac) for j in over}
        for qx, qy, cover in quads:
            img = rend.render(over, cover, size=res,
                              zcut=zc_map,
                              headroom=headroom, gamma=gamma, zwindow=zwin)
            lit = float((img.mean(axis=2) > 40).mean())
            if len(quads) > 1 and not (img.sum(axis=2) > 24).any():
                click.echo(f"  group {gi:03d} quad {qx:02d}_{qy:02d} empty, no row")
                continue
            ci = gi + client_offset
            name = f"{stem}_{ci:03d}_{qx:02d}_{qy:02d}.blp"
            if preview:
                from PIL import Image
                Image.fromarray(img).save(prev_dir / name.replace('.blp', '.png'))
            else:
                src = (f"WMO\\{Path(wmo_rel).parent.as_posix().replace('/', chr(92))}"
                       f"\\{name}")
                src = existing_src.get(src.lower(), src)
                if src.lower() not in existing_src and existing_src:
                    # New row: no stored casing to reuse. Copy the casing of a sibling
                    # row in the same directory rather than emitting a lowercase path -
                    # every stock row is 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_...'.
                    pre = src.rsplit('\\', 1)[0].lower() + '\\' + stem.lower() + '_'
                    for k, v in existing_src.items():
                        if k.startswith(pre):          # same directory AND same WMO stem
                            sib_dir, sib_file = v.rsplit('\\', 1)
                            stem_cased = sib_file[:len(stem)]
                            tail = src.rsplit('\\', 1)[1][len(stem) + 1:]
                            src = f"{sib_dir}\\{stem_cased}_{tail}"
                            break
                dst = f"{str(rel_dir).replace('/', chr(92))}\\{name}"
                if len(dst) > MD5NAME_MAX:      # the client cuts it at 39 chars: solid green (ACI-595)
                    dst = stock_name(src)
                tile = tile_root.joinpath(*dst.split(chr(92)))
                tile.parent.mkdir(parents=True, exist_ok=True)
                write_minimap_blp(tile, img)
                rows.append((src, dst))
            click.echo(f"  group {gi:03d} -> tile {ci:03d} {qx:02d}_{qy:02d}  {res[0]}x{res[1]}px covering "
                       f"{cover[3]-cover[0]:.0f}x{cover[4]-cover[1]:.0f} yd "
                       f"({res[0]/(cover[3]-cover[0]):.1f}x{res[1]/(cover[4]-cover[1]):.1f} px/yd)"
                       f"  lit {lit:.0%}")

    for gi, why in skipped:
        click.echo(click.style(f"  group {gi:03d} SKIPPED ({why}) - "
                               f"use --allow-multi once tile orientation is calibrated", fg='yellow'))
    if preview:
        click.echo(click.style(f"\nPreviews written to {prev_dir} (nothing else changed)", fg='green'))
        return
    if rows:
        from lib.trs_utils import sql_str
        sql_dir = craft_root / 'zpaks' / zpak_name / 'dbc'
        sql_dir.mkdir(parents=True, exist_ok=True)
        from lib.task_ids import file_tag  # bare tag in filenames
        f = sql_dir / f"[{file_tag(task_id)}]_md5translate_{sql_name or Path(wmo_rel).parent.name.lower()}.sql"
        d = f"WMO\\{Path(wmo_rel).parent.as_posix().replace('/', chr(92))}"
        # keep the rows of earlier runs (other groups, another --gamma); this run's win
        import fcntl
        from lib.wmo_minimap import sql_rows
        lock = open('/tmp/minimap-gen-sql.lock', 'w')      # parallel runs may share the file
        fcntl.flock(lock, fcntl.LOCK_EX)
        kept = sql_rows(f)
        kept.update({s_.lower(): (s_, d_, d) for s_, d_ in rows})
        n_new, rows = len(rows), sorted(kept.values(), key=lambda v: v[0].lower())
        body = [f"-- [{task_id}] minimap rows for tiles generated by 'zep build minimap-gen'",
                "-- Source: our own WMO geometry, rendered per room with a roof cut.", ""]
        body.append("DELETE FROM `md5translate` WHERE `src` IN (%s);" %
                    ", ".join(sql_str(r[0]) for r in rows))
        body.append("INSERT INTO `md5translate` (`src`, `dst`, `dir`) VALUES")
        body.append(",\n".join("(%s, %s, %s)" % tuple(map(sql_str, r)) for r in rows) + ";")
        f.write_text("\n".join(body) + "\n")
        lock.close()
        click.echo(click.style(f"\n{n_new} tiles -> {tile_root}", fg='green'))
        click.echo(click.style(f"rows -> {f}", fg='green'))
        click.echo("next: zep dbc db rebuild -t md5translate && zep build patch-mpq -p Z --parse-build")
