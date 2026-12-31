"""zep build dev - the launcher DEV channel (F-241): test builds for test hosts, never for players.

    zep build dev status                        DEV entries next to their release versions
    zep build dev publish-exe                   the current bin/Win WowClient64 build (test builds allowed)
    zep build dev publish-mpq FILE [--as NAME]  one MPQ, e.g. a hand-packed PATCH-Z.MPQ
    zep build patch-mpq -p Z --build --channel dev
                                                build a letter straight into DEV/ (the release MPQ/ and register
                                                are not touched)
    zep build dev publish-launcher              Launcher/dist binaries as the DEV launcher (test hosts self-update)
    zep build dev publish-tools                 the test-host agent bundle (DEV/TOOLS/: agent code, Wine, d3dcompiler)
    zep build dev publish-stock                 the stock 3.3.5a MPQs (DEV/TOOLS/stock/, hard links) for a new host
    zep build dev clear NAME... [--launcher]    drop DEV entries: hosts go back to release on their next sync

Test hosts run `Zeppelin --headless --channel dev --base-url http://192.168.0.55:8111/` (launcher 3.4.0+),
which the agent does before every client launch. DEV/ is served unprotected on 8111 like the rest of
nginx (Justin, 2026-12-06): anything published here is downloadable by anyone who knows the path.

Traps:
- A DEV `launcher` block hides the release launcher, a newer one too: `clear --launcher` once it ships to release.
- A DEV entry replaces the release entry WHOLE: a DEV WowClient64 lists both members, always.
- DEV versions sit 0x80000 above release (vCF -> v800D0): a version shared by DEV and release leaves a host on
  whichever file it fetched first. Clear a DEV entry once its change ships to release.
- `patch-mpq --channel dev` of PATCH-Z still exports DBCs to the server's dbc dir, as a release build does:
  the server side of a DBC change is live either way.
- Launcher groups cannot be overridden letter by letter (refused).
"""
from pathlib import Path

import click

from lib import dev_channel
from lib.patch_register import format_version


@click.group('dev')
def dev():
    """Launcher DEV channel: publish test builds for test hosts (F-241)."""


@dev.command('status')
def dev_status():
    """DEV entries next to their release versions."""
    rows = dev_channel.status()
    if not rows:
        click.echo(f'DEV channel empty ({dev_channel.DEV_DIR}): test hosts run the release build')
        return
    for r in rows:
        fv = lambda v: format_version(v) if isinstance(v, int) else (v or '-')
        click.echo(f"{r['name']:16s} dev v{fv(r['dev_version'])}  release v{fv(r['release_version'])}  "
                   f"{r.get('last_modified') or ''}  {r.get('source') or ''}")


@dev.command('publish-exe')
@click.option('--from', 'src_dir', type=click.Path(file_okay=False, path_type=Path), default=None,
              help='directory with WowClient64.exe + XvidDecoder.dll (default: the wowdecomp build bin/Win)')
@click.option('--label', default='', help='free text stored in the entry (e.g. "I-489 pending-slot fix")')
def dev_publish_exe(src_dir, label):
    """Publish a WowClient64 build to DEV/EXE64/. Test builds (uncommitted source) are allowed."""
    from commands.exe import SOURCE_BUILD_DIR, SOURCE_KEY, SOURCE_MEMBERS, SOURCE_SERVE_DIR
    src_dir = src_dir or SOURCE_BUILD_DIR / 'src' / 'bin' / 'Win'
    files = []
    for name in SOURCE_MEMBERS:
        p = src_dir / name
        if not p.is_file():
            raise click.ClickException(f'{p} missing')
        files.append((p, name))
    source = label
    stamp = src_dir / 'build-source.json'
    if stamp.is_file():
        import json
        s = json.loads(stamp.read_text())
        source = f"{s.get('head')}{'' if s.get('captured') else ' TEST BUILD'}{' - ' + label if label else ''}"
    entry = dev_channel.publish_entry(SOURCE_KEY, SOURCE_SERVE_DIR, files, {
        'name': 'Zeppelin Client (DEV build)', 'description': 'Test build for test hosts (F-241)',
        'build_source': 'dev', 'source': source})
    click.echo(click.style(f"DEV {SOURCE_KEY} v{format_version(entry['version'])} md5 {entry['checksum']} ({source})", fg='green'))


@dev.command('publish-mpq')
@click.argument('mpq', type=click.Path(dir_okay=False, exists=True, path_type=Path))
@click.option('--as', 'as_name', default=None, help='served name (default: the file name), e.g. PATCH-Z.MPQ')
@click.option('--label', default='', help='free text stored in the entry')
def dev_publish_mpq(mpq, as_name, label):
    """Publish one MPQ to DEV/MPQ/."""
    name = as_name or mpq.name
    if not name.upper().endswith('.MPQ'):
        raise click.ClickException(f'{name}: not an .MPQ name')
    rel = dev_channel.release_entry(name) or {}
    try:
        entry = dev_channel.publish_entry(name, 'MPQ', [(mpq, name)], {
            'name': rel.get('name', name), 'description': rel.get('description', 'DEV build'), 'source': label})
    except ValueError as e:
        raise click.ClickException(str(e))
    click.echo(click.style(f"DEV {name} v{format_version(entry['version'])} md5 {entry['checksum']}", fg='green'))


@dev.command('publish-launcher')
@click.pass_context
def dev_publish_launcher(ctx):
    """Publish Launcher/dist as the DEV launcher. Test hosts self-update to it when its AppVersion is above theirs."""
    from commands.launcher import LAUNCHER_ASSETS, _app_version, _launcher_dir
    d = _launcher_dir(ctx)
    binaries = {}
    # Linux only: test hosts are Linux, and dist/Zeppelin.exe may be from an older build than AppVersion.
    p = d / 'dist' / LAUNCHER_ASSETS['linux']
    if p.is_file():
        binaries['linux'] = p
    if 'linux' not in binaries:
        raise click.ClickException(f"{d / 'dist' / 'Zeppelin'} missing: `make -C Launcher build-linux`")
    block = dev_channel.publish_launcher(binaries, _app_version(d))
    click.echo(click.style(f"DEV launcher v{block['version']} ({', '.join(binaries)})", fg='green'))


@dev.command('publish-tools')
def dev_publish_tools():
    """Publish the test-host agent bundle to DEV/TOOLS/ (zep client + its libs, portable Wine, Xvfb debs).

    The agent on a test host checks DEV/TOOLS/manifest.json before every job and unpacks what changed."""
    from lib import test_host
    files = test_host.build_tools_bundle()
    manifest = dev_channel.publish_tools(files)
    for name in files:
        m = manifest[name]
        click.echo(f"  TOOLS/{name:28s} {m['size'] / 1048576:8.1f} MB  {m['md5']}")


@dev.command('publish-stock')
def dev_publish_stock():
    """Hard-link the stock 3.3.5a MPQs into DEV/TOOLS/stock/ for a new test host's bootstrap (no extra disk)."""
    from lib import test_host
    total = dev_channel.publish_stock(test_host.stock_files())
    click.echo(f'stock base in DEV/TOOLS/stock: {total / 2**30:.1f} GB')


@dev.command('clear')
@click.argument('names', nargs=-1)
@click.option('--launcher', is_flag=True, help='also drop the DEV launcher block and its binaries')
def dev_clear(names, launcher):
    """Drop DEV entries and their files. Test hosts return to the release build on their next sync."""
    gone = dev_channel.clear(list(names), launcher)
    click.echo(f"cleared: {', '.join(gone) or 'nothing'}")
