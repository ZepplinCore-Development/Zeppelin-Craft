"""zep world mount-check: is every learnable mount shared by mod-accountbound? (ACI-373)"""
import sys

import click

from lib.mount_share import EXCLUDED, NO_TWIN, check_mounts


def _rows(ok_out, what):
    ok, out = ok_out
    if not ok:
        raise click.ClickException(f'{what} query failed: {out}')
    return [l.split('\t') for l in (out or '').split('\n')[1:] if l]


@click.command('mount-check')
def mount_check():
    """Check that every mount a player can learn is shared across the account (ACF-212).

    Run it after adding or changing a mount. Exit code 0 = OK, 1 = problems.

    mod-accountbound shares only the spells in auth.account_bound_mount_template. This finds
    every mounted-aura spell (78) that an item, quest or trainer teaches, and fails when one is
    neither listed nor in EXCLUDED (cli/lib/mount_share.py, with a reason).

    \b
    It also checks each listed mount:
    - A one-faction item needs the mask 1101 (Alliance) or 690 (Horde) exactly, and one twin in
      account_bound_factionchange_spells. Goblins and worgen are covered by those masks.
    - A profession item's skill and rank are the template's required_skill / _rank.
    - A class trainer's mount has that class's mask.

    \b
    Fix it in zpaks/mod-accountbound/sql_auth/zz_[I-373]_mount_template_additions.sql.
    The worldserver reads the list at startup, so a change needs a restart.
    A mount that only has a spell (no item, quest or trainer) is not seen.

    \b
    Example:
      zep world mount-check
    """
    from commands.sql import AUTH_DB_NAME, run_mysql_query
    from commands.terrain import _dbc_query

    res = check_mounts(
        lambda q: _rows(run_mysql_query(q), 'world'),
        lambda q: _rows(run_mysql_query(q, AUTH_DB_NAME), 'auth'),
        lambda q: _rows(_dbc_query(q), 'DBC'))
    for p in res.problems:
        click.secho(f'  {p}', fg='red')
    summary = (f'{res.learnable} learnable mounts, {res.listed} listed, {len(EXCLUDED)} excluded, '
               f'{len(NO_TWIN)} without a twin')
    if res.problems:
        click.secho(f'FAIL: {len(res.problems)} problem(s) ({summary})', fg='red')
        sys.exit(1)
    click.secho(f'OK: {summary}', fg='green')
