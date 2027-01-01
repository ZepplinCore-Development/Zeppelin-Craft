"""zep world dbc-check: is the server's data/dbc our DBC set? (ACI-570)"""
import sys
from pathlib import Path

import click

from commands.core_update import deployer_action, pending_core_updates
from lib.server_dbc import EXPORTS_DIR, SERVER_DBC_DIR, check_server_dbc, fix_server_dbc


@click.command('dbc-check')
@click.option('--data-dir', type=click.Path(file_okay=False, path_type=Path), default=SERVER_DBC_DIR,
              show_default=True, help='Server dbc directory to check')
@click.option('--fix', is_flag=True, help='Copy the mismatching/missing files from cli/DBC Exports into --data-dir')
@click.option('-v', '--verbose', is_flag=True, help='List the matching files too')
@click.pass_context
def dbc_check(ctx, data_dir, fix, verbose):
    """Check that every cli/DBC Exports/*.dbc is byte-identical in the server's data/dbc.

    Run this BEFORE EVERY worldserver restart that follows a map/vmap/mmap extraction or any
    copy into data/. Exit code 0 = all match, 1 = mismatch (after --fix: 0 if the fix left
    everything matching).

    \b
    The trap (ACI-570, 2026-12-18):
    - map_extractor defaults to -e 7 = MAP(1) | DBC(2) | CAMERA(4). Its dbc/ output is the
      client's DBC set, which has none of our server-only custom rows.
    - "cp -r dbc maps Cameras vmaps mmaps /output/" in ac-tools copies that set over data/dbc.
    - A boot on stock DBCs DELETES custom achievements/criteria from character_achievement(_progress)
      for ALL characters (AchievementMgr boot cleanup), loses Gilneas areas (phases), and per-login
      cleanups strip skills (633) and mail off gear. There is no binlog to undo it.
    - Extract maps with "map_extractor -e 5" (maps + cameras) and never copy dbc/ into /output.
    - Since core ACI-570 the worldserver also aborts the boot when sentinel custom rows are
      missing (Zeppelin.DbcGuard.Enable); this command catches it before the restart.

    When the host deployer calls it for a recreate it also fails while upstream database updates
    wait (`zep world core-update`): the new core does not start on the old tables (ACF-221).

    data/dbc may hold extra stock files (248 vs 161 exports); only the exports are compared.

    \b
    Examples:
      zep world dbc-check
      zep world dbc-check --fix
      zep world dbc-check --data-dir /some/copy/dbc
    """
    if deployer_action() == 'recreate' and (wait := pending_core_updates(ctx.obj['craft_root'])):
        click.secho(f'FAIL: {len(wait)} upstream database updates wait for the newer core. Do NOT recreate before '
                    '`zep world core-update --apply` (see its --help, ACF-221).', fg='red')
        sys.exit(1)
    try:
        res = check_server_dbc(data_dir)
    except FileNotFoundError as e:
        click.secho(str(e), fg='red')
        sys.exit(2)

    if verbose:
        for n in res.matching:
            click.echo(f'  OK      {n}')
    for n in res.differ:
        click.secho(f'  DIFFERS {n}', fg='red')
    for n in res.missing:
        click.secho(f'  MISSING {n}', fg='red')

    bad = res.differ + res.missing
    if not bad:
        click.secho(f'OK: all {res.exports} cli/DBC Exports files match {data_dir}', fg='green')
        sys.exit(0)

    click.secho(f'FAIL: {len(bad)} of {res.exports} DBC files in {data_dir} do not match {EXPORTS_DIR}. '
                'Do NOT restart the worldserver on this set (ACI-570).', fg='red')
    if not fix:
        click.echo('Restore with: zep world dbc-check --fix')
        sys.exit(1)

    fix_server_dbc(bad, data_dir)
    after = check_server_dbc(data_dir)
    if after.ok:
        click.secho(f'FIXED: copied {len(bad)} file(s); all {after.exports} now match.', fg='green')
        sys.exit(0)
    click.secho(f'Still mismatching after fix: {after.differ + after.missing}', fg='red')
    sys.exit(1)
