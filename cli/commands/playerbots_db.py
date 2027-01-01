"""zep world playerbots-db: make and update the mod-playerbots database (ACF-221)"""
import hashlib
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import click

from commands import sql as q

DB = 'acore_playerbots'


def _root(query: str, db: str = None) -> str:
    ok, out = q.run_mysql_query_as_root(query, db)
    if not ok:
        raise click.ClickException(out)
    return out


def _rows(out: str) -> list:
    return [line.split('\t') for line in out.split('\n')[1:]] if out.strip() else []


def _run_file(path: Path) -> int:
    cnf = q._create_mysql_config('characters')
    start = time.time()
    try:
        r = subprocess.run(['mysql', f'--defaults-extra-file={cnf}', '--default-character-set=utf8mb4', DB],
                           input=b'SET autocommit=0;\n' + path.read_bytes() + b'\n;\nCOMMIT;\n', capture_output=True)
    finally:
        Path(cnf).unlink()
    if r.returncode:
        raise click.ClickException(f'{path.name} failed: {r.stderr.decode(errors="replace")[:600]}')
    return int((time.time() - start) * 1000)


@click.command('playerbots-db')
@click.option('--apply', 'do_apply', is_flag=True, help='Create / update (without it: only show what is missing)')
@click.pass_context
def playerbots_db(ctx, do_apply):
    """Make and update acore_playerbots, the database of mod-playerbots.

    The worldserver does not do it itself: its image holds no SQL files and its login may not create a
    database. Without this database the worldserver does NOT start once the module is in the image, so run
    it before the first recreate, and after every update of the module.

    \b
    What --apply does:
      1. CREATE DATABASE and full rights on it (on nothing else) for the characters login, with the root login of cli/.env
      2. the module's base files, only while the database has no tables
      3. the module's updates that are not in its `updates` table yet, in name order, recorded there with the
         same SHA1 the worldserver's own updater uses

    The folder comes from sql_playerbots_path in zpaks/mod-playerbots/zpak.json. The module's few tables in the
    world and characters databases (playerbots_*) go through `zep world sql changed` like all other SQL.

    \b
    Examples:
      zep world playerbots-db
      zep world playerbots-db --apply
    """
    craft = ctx.obj['craft_root']
    manifest = json.loads((craft / 'zpaks/mod-playerbots/zpak.json').read_text())
    src = (craft / manifest['sql_playerbots_path']).resolve()
    base, updates = sorted((src / 'base').glob('*.sql')), sorted((src / 'updates').glob('*.sql'))
    if not base:
        raise click.ClickException(f'no base files in {src}: is the module checked out?')
    if not re.fullmatch(r'[\w-]+', q.CHARS_DB_USER):
        raise click.ClickException('unexpected characters login name in cli/.env')

    exists = bool(_rows(_root(f"SELECT 1 FROM information_schema.schemata WHERE schema_name = '{DB}'")))
    if not exists:
        click.echo(f'{DB}: missing')
        if do_apply:
            _root(f'CREATE DATABASE `{DB}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
    if do_apply:
        _root(f"GRANT ALL PRIVILEGES ON `{DB}`.* TO '{q.CHARS_DB_USER}'@'%'")

    tables = exists and bool(_rows(_root(f"SELECT 1 FROM information_schema.tables WHERE table_schema = '{DB}' LIMIT 1")))
    if not tables:
        click.echo(f'base files to load: {len(base)}')
        if do_apply:
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(_run_file, base))
    done = {r[0]: r[1] for r in _rows(_root('SELECT name, hash FROM updates', DB))} if tables or do_apply else {}

    todo = [f for f in updates if f.name not in done]
    for f in updates:
        if f.name in done and done[f.name] != hashlib.sha1(f.read_bytes()).hexdigest().upper():
            click.echo(f'  note: {f.name} changed since it was applied (not run again)')
    click.echo(f'updates: {len(updates) - len(todo)} applied, {len(todo)} waiting')
    for f in todo:
        if do_apply:
            ms = _run_file(f)
            digest = hashlib.sha1(f.read_bytes()).hexdigest().upper()
            _root(f"REPLACE INTO updates (name, hash, state, speed) VALUES ('{f.name}', '{digest}', 'RELEASED', {ms})", DB)
        else:
            click.echo(f'  {f.name}')
    if do_apply:
        n = _rows(_root(f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = '{DB}'"))[0][0]
        click.secho(f'OK: {DB} has {n} tables and every update', fg='green')
