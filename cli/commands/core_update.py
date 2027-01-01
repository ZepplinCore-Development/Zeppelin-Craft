"""zep world core-update: take the databases to the AzerothCore version in Zeppelin-Core (ACF-221)"""
import gzip
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import click

from commands import sql as q

BACKUPS = Path('/workspace/project/recovery')
DEPLOYER_STATUS = Path('/workspace/project/deployer/status')


def pending_core_updates(craft_root: Path):
    """[(file, zpak, source, database)] of upstream's own updates the live databases do not have yet."""
    out = []
    for f, z, s, db in q.collect_all_sql_files(craft_root, 'core-azerothcore', source_filter=sorted(q.CORE_UPDATE_SOURCES)):
        if not q.is_file_applied(q._tracking_key(f.name, db), q.calculate_file_hash(f), database=db,
                                 native_name=f.name, custom_only=db in ('auth', 'characters')):
            out.append((f, z, s, db))
    return out


def deployer_action() -> str:
    """'restart' or 'recreate' while the host deployer runs dbc-check (its output file exists, still empty), else ''."""
    try:
        newest = max(DEPLOYER_STATUS.glob('dbc-check-*.txt'), key=lambda p: p.stat().st_mtime)
        if newest.stat().st_size or time.time() - newest.stat().st_mtime > 300:
            return ''
    except (OSError, ValueError):
        return ''
    return next((a for a in ('recreate', 'restart') if f'-{a}-' in newest.name), '')


def online() -> list:
    # the WoWChat relay (account CHAT) is always online and has nothing to lose: a failed save of it is harmless
    ok, relay = q.run_mysql_query("SELECT id FROM account WHERE username = 'CHAT'", q.AUTH_DB_NAME)
    relay = [x for x in relay.split() if x.isdigit()] if ok else []
    ok, out = q.run_mysql_query(f"SELECT name FROM characters WHERE online = 1 AND account NOT IN ({','.join(relay or ['0'])})",
                                q.CHARS_DB_NAME)
    if not ok:
        raise click.ClickException(f'cannot read who is online: {out}')
    return out.split('\n')[1:] if out.strip() else []


def dump(db: str, folder: Path) -> str:
    """Full dump of one database to folder/db.sql.gz, read back to its last line."""
    kind = {q.CHARS_DB_NAME: 'characters', q.AUTH_DB_NAME: 'auth'}.get(db, 'world')
    cnf, path = q._create_mysql_config(kind), folder / f'{db}.sql.gz'
    try:
        p = subprocess.Popen(['mysqldump', f'--defaults-extra-file={cnf}', '--single-transaction', '--no-tablespaces',
                              '--skip-lock-tables', '--set-gtid-purged=OFF', '--column-statistics=0', '--routines',
                              '--triggers', '--databases', db], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with gzip.open(path, 'wb', compresslevel=3) as f:
            shutil.copyfileobj(p.stdout, f, 1 << 20)
        err = p.stderr.read().decode(errors='replace')
        if p.wait():
            raise click.ClickException(f'backup of {db} failed: {err[:400]}')
    finally:
        os.unlink(cnf)
    tail, tables = b'', 0
    with gzip.open(path, 'rb') as f:
        for line in f:
            tables += line.startswith(b'CREATE TABLE ')
            tail = line if line.strip() else tail
    if not tail.startswith(b'-- Dump completed') or not tables:
        raise click.ClickException(f'backup of {db} is incomplete: {path}')
    return f'{path} ({tables} tables, {path.stat().st_size / 1e6:.0f} MB)'


def apply_files(files) -> None:
    for f, z, s, db in files:
        ok, msg, ms = q.execute_sql_file(f, False, db)
        if not ok:
            raise click.ClickException(f'{f.name} ({db}) failed: {msg}\nThe files before it are applied and recorded; '
                                       'fix it and run the command again. The backup above is from before the start.')
        h = q.calculate_file_hash(f)
        q.update_tracking(q._tracking_key(f.name, db), h, z, ms)
        q.record_native_tracking(f, h, db, ms)
        click.echo(f'  ok {db:10} {f.name} ({ms}ms)')


@click.command('core-update')
@click.option('--apply', 'do_apply', is_flag=True, help='Back up and apply (without it: only list)')
@click.option('--backup-only', is_flag=True, help='Only make and check the backup')
@click.pass_context
def core_update(ctx, do_apply, backup_only):
    """Take the live databases to the AzerothCore version in Zeppelin-Core.

    Our worldserver image never updates a database itself, so after Zeppelin-Core moved to a newer upstream
    its data/sql/updates have to be applied here, together with the recreate onto the new image.

    \b
    Order with --apply:
      1. refuses while any character is online (the WoWChat relay's does not count)
      2. backup of world, characters, auth and item_vault to /workspace/project/recovery/core-update-<time>/, read back
      3. upstream's world and auth updates
      4. all of our own zpak SQL again on top (the updates overwrite some of our rows)
      5. upstream's characters updates, last: from here the OLD worldserver can no longer save cooldowns,
         so recreate at once
    An error stops it; run it again after the fix, applied files are not repeated.

    \b
    Around it:
      - `zep world sql changed` refuses to run while upstream updates wait, it would put them under the old server.
        Apply single files with `zep world sql modify -f`.
      - `zep world dbc-check` fails on a recreate while updates wait: the new core does not start on old tables.
      - updates we do not want are listed with the reason in zpaks/core-azerothcore/zpak.json, sql_updates_skip.

    \b
    Examples:
      zep world core-update                 what is waiting
      zep world core-update --backup-only
      /workspace/scripts/ac-bots restart -- bash -c 'python3 -m cli.zep world core-update --apply && \\
          /workspace/scripts/ac-deploy-request recreate --note ACF-nnn --wait'
    """
    craft = ctx.obj['craft_root']
    todo = pending_core_updates(craft)
    click.echo(f'{len(todo)} upstream update(s) waiting: ' + (', '.join(
        f'{sum(t[3] == d for t in todo)} {d}' for d in ('world', 'characters', 'auth')) if todo else 'the databases match the core'))
    if not (do_apply or backup_only):
        for f, _z, _s, db in todo:
            click.echo(f'  {db:10} {f.name}')
        return
    if do_apply and not todo:
        return
    if do_apply and (who := online()):
        raise click.ClickException(f'characters online: {", ".join(who)}. Nothing was changed.')

    folder = BACKUPS / time.strftime('core-update-%Y%m%d-%H%M%S')
    folder.mkdir(parents=True, mode=0o700)
    with ThreadPoolExecutor(4) as ex:
        for line in ex.map(lambda d: dump(d, folder), (q.DB_NAME, q.CHARS_DB_NAME, q.AUTH_DB_NAME, 'item_vault')):
            click.echo(f'backup: {line}')
    if not do_apply:
        return

    apply_files([t for t in todo if t[3] != 'characters'])
    done, bad = q._execute_changed_files(craft, core_updates=True)
    if bad:
        raise click.ClickException('our own SQL failed on top of the updates (above). The characters updates were not applied yet: '
                                   'fix the file, `zep world core-update --apply` again. The old server still runs.')
    click.echo(f'our SQL: {done} files')
    if who := online():
        raise click.ClickException(f'characters came online: {", ".join(who)}. World and login are done, the characters updates are '
                                   'not: run the command again when they are out.')
    apply_files([t for t in todo if t[3] == 'characters'])
    left = pending_core_updates(craft)
    if left:
        raise click.ClickException(f'{len(left)} still waiting after the run: {left[0][0].name} ...')
    click.secho('OK: all databases match the core. Recreate the worldserver NOW.', fg='green')
    sys.exit(0)
