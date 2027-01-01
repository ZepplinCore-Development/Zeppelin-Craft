"""
NPC wardrobe commands (F-198): dress character-model NPCs in retail items.

Commands:
    zep wardrobe build     Build every outfit manifest in a zpak (assets, bakes, SQL)
    zep wardrobe item      Show how a retail item would import (what 3.3.5 can show)
    zep wardrobe pool      List the stock appearance pool for a race/sex
    zep wardrobe fel-orc-bake  Bake a FelOrcMale NPC from the fel orc skin and its own clothes (ACI-691)

Manifests live in <zpak>/outfits/*.json. `kind` is "unique" (one appearance) or
"uniform" (up to 10 variants of one outfit). See the F-198 Joplin note for the format.
"""

import json
from pathlib import Path

import click

from lib.env import ASSET_LIBRARY_PATH

CLI_DIR = Path(__file__).parent.parent
CRAFT_ROOT = CLI_DIR.parent
ENV_PATH = CRAFT_ROOT / 'Scripts' / 'Patch Builder' / '.env'
TOOLS_ROOT = ASSET_LIBRARY_PATH.parent
RETAIL_BUILD = '12.1.0.69875'
RETAIL_CACHE = TOOLS_ROOT / 'wago-retail-cache'
LISTFILE = TOOLS_ROOT / 'Retroport' / 'retroport_tools' / 'MultiConverter2' / 'listfile.csv'
WXL_CORE = TOOLS_ROOT / 'WarcraftXL' / 'wxl-core-main'
# client roots below our zpak, highest priority first (character/item art only): every ENABLED zpak's
# source assets by priority, then the Asset Library. Not just the HD pack: the client loads the custom
# orc skins' faces from zep-legacy (F-230B), and the Asset Library holds an older classic file of the
# same name (OrcMaleFaceLower00_101) that baked a classic face onto the HD orc.
def _external_roots():
    from commands.sql import get_enabled_zpaks_by_priority
    roots = []
    for n, _m in reversed(get_enabled_zpaks_by_priority(CRAFT_ROOT)):
        if n == 'zep-npc-wardrobe':
            continue
        # parsed-assets too: zep-hd-curated ships ONLY parsed-assets (curate writes them), so the HD character
        # skins / faces it carries were invisible here (I-449: HumanMaleSkin00_06 'not found in any client root')
        roots += [CRAFT_ROOT / 'zpaks' / n / 'mpq' / sub for sub in ('source-assets', 'parsed-assets')]
    # the stock client by MPQ, newest first (Asset Library/STOCK/files/<mpq>)
    stock = ASSET_LIBRARY_PATH / 'STOCK' / 'files'
    roots += [stock / m for m in ('patch-3', 'patch-2', 'patch', 'lichking', 'expansion', 'common-2', 'common')]
    return [r for r in roots if r.is_dir()]   # the old GAME ASSETS fallback resolved nothing these roots lack


EXTERNAL_ROOTS = _external_roots()


def _dbc_query_fn(database_attr: str):
    from lib.dbc_utils import DBCConfig, DBCConnection
    config = DBCConfig.from_env(ENV_PATH)
    conn = DBCConnection(config).get_connection(getattr(config, database_attr))

    def query(sql):
        cur = conn.cursor(dictionary=True)
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        return rows
    return query


def _world_query(sql):
    from commands.sql import run_mysql_query
    ok, out = run_mysql_query(sql)
    if not ok:
        raise click.ClickException(f'world query failed: {out}\n{sql}')
    lines = [l for l in out.splitlines() if l]
    if not lines:
        return []
    hdr = lines[0].split('\t')
    return [dict(zip(hdr, l.split('\t'))) for l in lines[1:]]


def _retail(build):
    from lib.wardrobe.retail import RetailData
    return RetailData(RETAIL_CACHE, build, LISTFILE)


@click.group()
def wardrobe():
    """NPC wardrobe: dress character-model NPCs in retail items (F-198)."""
    pass


@wardrobe.command('build')
@click.option('--zpak', 'zpak_name', default='zep-npc-wardrobe', show_default=True)
@click.option('--retail-build', default=RETAIL_BUILD, show_default=True)
def wardrobe_build(zpak_name, retail_build):
    """Build all outfit manifests in a zpak.

    Regenerates [AUTO,<task>] DBC/world SQL, item assets and NPC bakes, and removes
    files a previous build produced that are no longer needed. A display id that stops
    being built gets an alias row to a current display of the same model and sex (registry:
    wardrobe_ids.json "displays"; "deleted": "<why>" on an entry turns that off).
    Warns, naming the display id, when an id's sex differs from the previous build (a manifest's gender
    counts or order changed): every NPC on that id changes sex. Reorder display_ids to keep each id's sex.
    --zpak also takes an absolute path (a scratch copy; keep the folder name). Apply afterwards with
    `zep dbc db apply --changed`, `zep world sql changed`, `zep build patch-mpq -p Z --parse-build`.
    """
    from lib.wardrobe.builder import WardrobeBuilder
    from lib.wardrobe.m2 import ensure_harness

    zpak = CRAFT_ROOT / 'zpaks' / zpak_name
    manifests = sorted((zpak / 'outfits').glob('*.json'))
    if not manifests:
        raise click.ClickException(f'no manifests in {zpak / "outfits"}')
    retail = _retail(retail_build)
    harness = ensure_harness(retail.dir, WXL_CORE)
    b = WardrobeBuilder(zpak, retail, EXTERNAL_ROOTS, _dbc_query_fn('live'), _dbc_query_fn('original'),
                        _world_query, harness, echo=click.echo)
    try:
        files = b.build(manifests)
    except (ValueError, FileNotFoundError) as e:
        raise click.ClickException(str(e))
    written = []
    for task, fs in files.items():
        for sub in ('dbc', 'sql'):
            for old in (zpak / sub).glob(f'*[[]AUTO,{task}]*'):
                if f'{sub}/{old.name}' not in fs:
                    old.unlink()
                    click.echo(f'   removed stale {sub}/{old.name}')
        for rel, content in fs.items():
            p = zpak / rel
            if not p.exists() or p.read_text() != content:
                p.write_text(content)
                written.append(rel)
    # a task with no manifest and no retired display left: its files would name bakes finish() deletes
    kept = {rel for fs in files.values() for rel in fs}
    for pat in ('dbc/[[]AUTO,*[]]_itemdisplayinfo.sql', 'dbc/[[]AUTO,*[]]_item.sql',
                'dbc/[[]AUTO,*[]]_creaturedisplayinfoextra.sql', 'dbc/[[]AUTO,*[]]_creaturedisplayinfo.sql',
                'sql/zz_[[]AUTO,*[]]_wardrobe.sql'):
        for old in zpak.glob(pat):
            if str(old.relative_to(zpak)) not in kept:
                old.unlink()
                click.echo(f'   removed stale {old.relative_to(zpak)}')
    removed = b.finish()
    click.echo(f'\nSQL changed: {", ".join(written) or "none"}')
    if removed:
        click.echo(f'Removed {len(removed)} stale asset(s): ' + ', '.join(removed))
    click.echo(f'Assets: {len(b.produced)} files (asset_provenance.json)')
    if b.skipped_existing:
        click.echo(f'Not shipped (the client already has them): {len(set(b.skipped_existing))} file(s)')
    if b.sex_changes:
        click.secho(f'\nWARNING: {len(b.sex_changes)} display id(s) changed sex since the previous build. NPCs using them '
                    'change sex too; reorder display_ids in the manifest to keep each id\'s sex.', fg='yellow')
        for c in b.sex_changes:
            click.secho(f'   {c}', fg='yellow')


@wardrobe.command('item')
@click.argument('item_id', type=int)
@click.option('--mod', type=int, default=None, help='ItemAppearanceModifierID (default: lowest)')
@click.option('--race', type=int, default=2, show_default=True, help='Race used to filter race-specific parts')
@click.option('--retail-build', default=RETAIL_BUILD, show_default=True)
def wardrobe_item(item_id, mod, race, retail_build):
    """Show a retail item's parts and which ones 3.3.5 can show."""
    it = _retail(retail_build).resolve_item(item_id, mod)
    click.echo(f'{it.item_id} {it.name} | slot {it.slot} | appearance mod {it.appearance_mod} | display {it.display_id} | geosets {it.geosets[:3]}')
    regions = sorted({t.region for t in it.textures if t.race in (0, race)})
    if regions:
        click.echo(f'  textures  ✓ {", ".join(regions)}')
    for m in it.models:
        if m.race not in (0, race) and it.slot != 'helm':
            continue
        folder = (m.path or '?/?/?').split('/')[2]
        ok = it.slot in ('shoulders', 'weapon', 'helm')
        click.echo(f'  model     {"✓" if ok else "✗"} {m.path}' + ('' if ok else f'  ({folder}: no 3.3.5 support)'))


@wardrobe.command('pool')
@click.option('--race', type=int, required=True)
@click.option('--gender', type=int, required=True)
def wardrobe_pool(race, gender):
    """List the stock appearances (with shipped HD bakes) uniform manifests draw from."""
    from lib.wardrobe.builder import WardrobeBuilder
    b = WardrobeBuilder(CRAFT_ROOT / 'zpaks' / 'zep-npc-wardrobe', None, EXTERNAL_ROOTS, _dbc_query_fn('live'),
                        _dbc_query_fn('original'), _world_query, None)
    pool = b.appearance_pool(race, gender)
    for p in pool:
        click.echo(f'  extra {p["source_extra"]:>6}: skin {p["skin_color"]} face {p["face_type"]} '
                   f'hair {p["hair_style"]}/{p["hair_color"]} facial {p["facial_hair"]}')
    click.echo(f'{len(pool)} distinct appearances')


def _fel_orc_sections(base, typ, color):
    """CharSections of the FelOrcMale mesh, by file name: mod-worgoblin gave their race (12) to the worgen, so no row
    is left. Tone 0-2, one face, no hair or beard (tusks, spikes and ears are painted in the face regions)."""
    c = 'Character\\FelOrc\\Male\\FelOrcMale'
    if base == 0:
        return {'texture_1': f'{c}Skin00_{color:02d}.blp'}
    if base == 1:
        return {'texture_1': f'{c}FaceLower00_{color:02d}.blp', 'texture_2': f'{c}FaceUpper00_{color:02d}.blp'}
    if base == 4:
        return {'texture_1': f'{c}NakedPelvisSkin00_{color:02d}.blp', 'texture_2': ''}
    return None


@wardrobe.command('fel-orc-bake')
@click.argument('extra_id', type=int)
@click.option('--tone', type=click.IntRange(0, 2), required=True, help='Fel orc skin: FelOrcMaleSkin00_<tone>')
@click.option('--name', help='Bake file name without .blp  [default: CreatureDisplayExtra-<id>_FelOrc]')
@click.option('--out', type=click.Path(file_okay=False, path_type=Path),
              help='Write PNG + BLP here for a look, not into zep-npc-wardrobe')
def wardrobe_fel_orc_bake(extra_id, tone, name, out):
    """Bake a FelOrcMale NPC from the fel orc skin and the clothes of its own CreatureDisplayInfoExtra row (ACI-691).

    The FelOrcMale mesh (model 2299, Project Reforged's since ACF-049) reads the fel orc atlas: face in profile, tusks, spikes and
    ears beside it. A bake made with ORC skin files (extra race 2) paints an orc face, beard and braids on those parts;
    an HD orc bake (face from the front) is worse. The item layers come from the live row, the skin from the HD pack.
    The extra row must then name the bake: UPDATE creaturedisplayinfoextra SET texture = '<name>.blp'.

    \b
    Example (Dragonmaw Foreman 23376):
        zep wardrobe fel-orc-bake 14575 --tone 0
        zep dbc db apply --changed ; zep build patch-mpq -p Z --parse-build
    """
    from lib.wardrobe import blp, extra_bake
    from lib.wardrobe.compositor import FileResolver
    q = _dbc_query_fn('live')
    rows = q(f'SELECT * FROM creaturedisplayinfoextra WHERE id = {extra_id}')
    if not rows:
        raise click.ClickException(f'no CreatureDisplayInfoExtra row {extra_id}')
    row = dict(rows[0], skin_color=tone, face_type=0)
    hd = ASSET_LIBRARY_PATH / 'COMMUNITY' / 'patch-hd-everything' / 'mpq' / 'source-assets'
    res = FileResolver([hd, *EXTERNAL_ROOTS])
    idi = lambda did: next(iter(q(f'SELECT * FROM itemdisplayinfo WHERE id = {did}')), None)   # noqa: E731
    img, log, problems = extra_bake.bake_extra(row, _fel_orc_sections, idi, res)
    for line in log + [f'PROBLEM {p}' for p in problems]:
        click.echo(f'  {line}')
    from lib.wardrobe.fel_orc_neck import bare_skin, soften
    img = soften(img, bare_skin(hd, tone))   # the HD mesh joins face and torso paint at the neck (ACF-049)
    name = name or f'CreatureDisplayExtra-{extra_id}_FelOrc'
    mpq = CRAFT_ROOT / 'zpaks' / 'zep-npc-wardrobe' / 'mpq'
    dest = (out or mpq / 'source-assets' / 'Textures' / 'BakedNpcTextures') / f'{name}.blp'
    dest.parent.mkdir(parents=True, exist_ok=True)
    blp.write_blp_dxt(img, dest)
    if out:
        img.convert('RGB').save(dest.with_suffix('.png'))
    else:   # same byte count after a rebake: --parse-build would keep the old parsed copy
        (mpq / 'parsed-assets' / 'TEXTURES' / 'BAKEDNPCTEXTURES' / f'{name}.blp'.upper()).unlink(missing_ok=True)
    click.echo(f'{dest}')


@wardrobe.command('extra-bake')
@click.argument('extra_ids', type=int, nargs=-1, required=True)
@click.option('--out', type=click.Path(file_okay=False, path_type=Path),
              help='Write PNG + BLP here for a look, not into zep-npc-wardrobe')
def wardrobe_extra_bake(extra_ids, out):
    """Bake plain character NPCs from their own CreatureDisplayInfoExtra rows (ACT-216).

    Some stock rows name no bake at all. The client then never sets the body texture, so the NPC draws without skin
    or clothes. This composes the live row (HD skin, face, hair, items) to <CreatureDisplayExtra-id_HD>.blp.
    The row must then name it: texture = 'CreatureDisplayExtra-<id>_HD.blp'.

    \b
    Example:
        zep wardrobe extra-bake 10565 10566 --out /tmp/look
        zep wardrobe extra-bake 10565 10566 ; zep build patch-mpq -p Z --parse-build
    """
    from lib.wardrobe import blp, extra_bake
    from lib.wardrobe.compositor import FileResolver
    q = _dbc_query_fn('live')
    res = FileResolver(list(EXTERNAL_ROOTS))
    idi = lambda did: next(iter(q(f'SELECT * FROM itemdisplayinfo WHERE id = {did}')), None)   # noqa: E731
    mpq = CRAFT_ROOT / 'zpaks' / 'zep-npc-wardrobe' / 'mpq'
    for extra_id in extra_ids:
        rows = q(f'SELECT * FROM creaturedisplayinfoextra WHERE id = {extra_id}')
        if not rows:
            raise click.ClickException(f'no CreatureDisplayInfoExtra row {extra_id}')
        sections = extra_bake.charsection_fn(q, int(rows[0]['race']), int(rows[0]['gender']))
        img, log, problems = extra_bake.bake_extra(rows[0], sections, idi, res)
        for line in log + [f'PROBLEM {p}' for p in problems]:
            click.echo(f'  {line}')
        name = f'CreatureDisplayExtra-{extra_id}_HD'
        dest = (out or mpq / 'source-assets' / 'Textures' / 'BakedNpcTextures') / f'{name}.blp'
        dest.parent.mkdir(parents=True, exist_ok=True)
        blp.write_blp_dxt(img, dest)
        if out:
            img.convert('RGB').save(dest.with_suffix('.png'))
        else:   # same byte count after a rebake: --parse-build would keep the old parsed copy
            (mpq / 'parsed-assets' / 'TEXTURES' / 'BAKEDNPCTEXTURES' / f'{name}.blp'.upper()).unlink(missing_ok=True)
        click.echo(f'{dest}')
