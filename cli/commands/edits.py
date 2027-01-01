#!/usr/bin/env python3
"""
zep world edits — drain the in-game spawn editor's journal into tagged zpak SQL.

F-208. The editor module (Zeppelin-Core/modules/mod-gobject-editor) records every
edit as rows in `zep_edit_journal`. The worldserver container has no mount for the
content repo, so it cannot write a .sql file itself — this command is the other
half of the hand-off.

    zep world edits list  [--task I-359] [--pending]
    zep world edits diff  [--task I-359] [--id N]
    zep world edits emit  --task I-359 --zpak zep-goblin-start
    zep world edits drain --task I-359

`emit` writes one idempotent `zz_[<bare task tag, e.g. I-359>]_<slug>.sql` per task, following the
project's SQL conventions: a single consolidated UPDATE per row we do not own, a
DELETE + INSERT for rows we do, one column per line.
"""

import re
import struct
import sys
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import click

from commands.sql import run_mysql_query
from lib import task_ids

# Spawn tables the editor can journal, with the columns we are willing to emit.
EMITTABLE = {
    'gameobject': ['position_x', 'position_y', 'position_z', 'orientation',
                   'rotation0', 'rotation1', 'rotation2', 'rotation3'],
    'creature': ['position_x', 'position_y', 'position_z', 'orientation'],
}

# (table, column) rows that hang off a spawn and go with it. All but gameobject_addon are
# also deleted live by the core; left behind, they are boot errors, or end up on a later
# spawn that gets the same guid.
DEPENDENTS = {
    'gameobject': [('gameobject_addon', 'guid'), ('game_event_gameobject', 'guid')],
    'creature': [('creature_addon', 'guid'), ('creature_multispawn', 'spawnId'),
                 ('game_event_creature', 'guid'), ('game_event_model_equip', 'guid')],
}
DEPENDENT_OF = {dep: table for table, deps in DEPENDENTS.items() for dep, _ in deps}

NUMERIC_TYPES = {'tinyint', 'smallint', 'mediumint', 'int', 'bigint', 'float', 'double', 'decimal'}

TASK_RE = re.compile(r'^((AC)?[FI]|ACT)-\d{3}[A-Z]?$')


def _rows(query: str) -> List[Dict[str, str]]:
    """Run a query and return rows as dicts (mysql tab output, first line = header)."""
    ok, out = run_mysql_query(query)
    if not ok:
        raise click.ClickException(f"Query failed: {out}")
    lines = out.splitlines()
    if len(lines) < 2:
        return []
    header = lines[0].split('\t')
    rows = []
    for line in lines[1:]:
        # run_mysql_query strips the whole output, so the final row loses its
        # trailing tabs when its last columns are empty — pad back to the header.
        fields = line.split('\t')
        fields += [''] * (len(header) - len(fields))
        rows.append(dict(zip(header, fields)))
    return rows


def _sql_str(value: str) -> str:
    return "'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def _validate_task(task: str) -> str:
    """Canonical ACF-/ACI- id; the legacy bare F-/I- form is accepted (lib/task_ids.py)."""
    task = task.strip().upper()
    if not TASK_RE.match(task):
        raise click.ClickException(
            f"'{task}' is not a valid task id — expected ACF-xxx, ACI-xxx or ACT-xxx (e.g. ACI-359, ACF-164D; "
            "legacy I-359 accepted)")
    return task_ids.normalize(task)


def _file_tag(task: str) -> str:
    """Tag for the filename. Tool files keep the feature letter: ACT-208 -> F-208 (STANDARDS.md)."""
    return task_ids.file_tag(task)


def _task_clause(task: str) -> str:
    """WHERE fragment matching a task in any spelling (the in-game editor may have stored I-359 or ACI-359)."""
    return " AND `task_id` IN (" + ", ".join(_sql_str(t) for t in task_ids.spellings(task)) + ")"


def _pending_clause(pending_only: bool) -> str:
    return " AND `emitted_at` IS NULL" if pending_only else ""


def _fetch(task: Optional[str], pending_only: bool, entry_id: Optional[int] = None
           ) -> List[Dict[str, str]]:
    where = "1=1"
    if task:
        where += _task_clause(task)
    if entry_id:
        where += f" AND `id` = {int(entry_id)}"
    where += _pending_clause(pending_only)
    return _rows(
        "SELECT `id`, `task_id`, `op`, `table_name`, `pk_value`, `column_name`, "
        "`old_value`, `new_value`, `character_name`, `created_at`, "
        "IFNULL(`emitted_at`, '') AS `emitted_at`, `emitted_file` "
        f"FROM `zep_edit_journal` WHERE {where} ORDER BY `id`")


def _collapse(entries: List[Dict[str, str]]) -> "OrderedDict":
    """Fold repeated edits to the same cell into one net change.

    A builder nudges the same object many times; only the first `old_value` and
    the last `new_value` matter. Keyed (table, pk) -> {column: (old, new)}, with
    the op recorded per target. `existed` says whether the row was there before the
    first of these edits: a spawn placed and deleted again is no edit at all.
    """
    targets: "OrderedDict[Tuple[str, int], Dict]" = OrderedDict()
    for e in entries:
        key = (e['table_name'], int(e['pk_value']))
        target = targets.setdefault(key, {
            'op': e['op'], 'cols': OrderedDict(), 'ids': [], 'entry': '',
            'existed': e['op'] != 'insert'})
        target['ids'].append(int(e['id']))

        # insert/delete outrank an update on the same row: the row's existence
        # changed, so emitting a column UPDATE for it would be meaningless.
        if e['op'] in ('insert', 'delete'):
            target['op'] = e['op']
            target['entry'] = e['old_value'] or e['new_value']

        if e['column_name'] == '*':
            continue
        if e['column_name'] in target['cols']:
            first_old = target['cols'][e['column_name']][0]
            target['cols'][e['column_name']] = (first_old, e['new_value'])
        else:
            target['cols'][e['column_name']] = (e['old_value'], e['new_value'])
    return targets


_COLUMNS: Dict[str, List[Tuple[str, str]]] = {}


def _table_columns(table: str) -> List[Tuple[str, str]]:
    """[(column, data type)] of a spawn table, in table order."""
    if table not in _COLUMNS:
        _COLUMNS[table] = [(r['c'], r['t'].lower()) for r in _rows(
            "SELECT COLUMN_NAME AS c, DATA_TYPE AS t FROM information_schema.COLUMNS "
            f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = {_sql_str(table)} ORDER BY ORDINAL_POSITION")]
    return _COLUMNS[table]


def _float32_text(value: str) -> str:
    """Shortest decimal that MySQL stores as exactly this FLOAT."""
    number = float(value)
    for digits in range(6, 10):
        text = f"{number:.{digits}g}"
        if struct.pack('f', float(text)) == struct.pack('f', number):
            return text
    return repr(number)


def _live_row(table: str, guid: int) -> Optional[Dict[str, Optional[str]]]:
    """The live row, exact: NULL as None, FLOAT at full precision, text unescaped.

    MySQL prints a FLOAT with 6 digits (16220.65137 -> 16220.7), which would move a
    spawn by up to 5 cm. Adding 0e0 makes it a DOUBLE, printed in full. Text comes as
    hex, so a tab, a newline or the word NULL in it cannot be misread.
    """
    columns = _table_columns(table)
    selected = ", ".join(
        f"`{c}` + 0e0 AS `{c}`" if t == 'float' else
        f"`{c}`" if t in NUMERIC_TYPES else
        f"HEX(CONVERT(`{c}` USING utf8mb4)) AS `{c}`" for c, t in columns)
    rows = _rows(f"SELECT {selected} FROM `{table}` WHERE `guid` = {guid}")
    if not rows:
        return None
    live: Dict[str, Optional[str]] = {}
    for column, data_type in columns:
        value = rows[0][column]
        if value == 'NULL':
            live[column] = None
        elif data_type == 'float':
            live[column] = _float32_text(value)
        elif data_type in NUMERIC_TYPES:
            live[column] = value
        else:
            live[column] = bytes.fromhex(value).decode('utf-8')
    return live


def _literal(data_type: str, value: Optional[str]) -> str:
    """SQL literal for a live value, by column type (a comment of '123' stays text)."""
    if value is None:
        return 'NULL'
    return value if data_type in NUMERIC_TYPES else _sql_str(value)


# A comment, or a string literal (which may hold `--` or `;`).
_COMMENT_OR_STRING = re.compile(r"--[^\n]*|'(?:[^'\\]|\\.|'')*'", re.S)

_STATEMENT_RES = (
    re.compile(r"^UPDATE\s+`?(?P<table>\w+)`?\s+SET\s+(?P<sets>.*?)\s+WHERE\s+`?guid`?\s*=\s*(?P<guid>\d+)$", re.S | re.I),
    re.compile(r"^DELETE\s+FROM\s+`?(?P<table>\w+)`?\s+WHERE\s+`?(?:guid|spawnId)`?\s*=\s*(?P<guid>\d+)$", re.S | re.I),
    re.compile(r"^INSERT\s+INTO\s+`?(?P<table>\w+)`?\s+SET\s+`?guid`?\s*=\s*(?P<guid>\d+)\s*,.*$", re.S | re.I),
)


def _uncovered(sql_text: str, targets) -> List[str]:
    """Edits in an existing file that the journal cannot reproduce.

    `emit` rewrites the whole file from the journal, so anything listed here (hand
    additions, or rows purged from the journal) would be lost.
    """
    lost = []
    bare = _COMMENT_OR_STRING.sub(lambda m: "" if m[0].startswith('--') else "''", sql_text)
    for statement in bare.split(';'):
        statement = statement.strip()
        if not statement:
            continue
        match = next((m for m in (r.match(statement) for r in _STATEMENT_RES) if m), None)
        if not match:
            lost.append(" ".join(statement.split())[:90])
            continue
        table, guid = match['table'], int(match['guid'])
        target = targets.get((DEPENDENT_OF.get(table, table), guid))
        if target is None or (table in DEPENDENT_OF and target['op'] == 'update'):
            lost.append(f"{table}#{guid}")
        elif target['op'] == 'update':
            if not statement.upper().startswith('UPDATE'):
                lost.append(f"{table}#{guid} (whole row)")
                continue
            columns = re.findall(r"(?:^|,)\s*`?(\w+)`?\s*=", match['sets'])
            lost.extend(f"{table}#{guid}.{c}" for c in columns if c not in target['cols'])
    return lost


@click.group('edits')
def edits():
    """In-game spawn editor journal (F-208)."""
    pass


@edits.command('list')
@click.option('--task', '-t', help='Only this ACF-xxx / ACT-xxx / ACI-xxx (legacy F-/I- accepted)')
@click.option('--pending', '-p', is_flag=True, help='Only edits not yet emitted')
def edits_list(task: Optional[str], pending: bool):
    """List journalled edits."""
    task = _validate_task(task) if task else None
    entries = _fetch(task, pending)
    if not entries:
        click.echo("No journalled edits." if not pending else "No pending edits.")
        return

    click.echo(f"\n{len(entries)} edit(s):\n")
    click.echo(f"{'id':>5}  {'task':<9} {'op':<7} {'target':<28} {'column':<12} "
               f"{'old':>12} -> {'new':<12} {'by':<14} state")
    click.echo("-" * 122)
    for e in entries:
        target = f"{e['table_name']}#{e['pk_value']}"
        state = 'pending' if not e['emitted_at'] else f"emitted {e['emitted_file']}"
        click.echo(f"{e['id']:>5}  {e['task_id']:<9} {e['op']:<7} {target:<28} "
                   f"{e['column_name']:<12} {e['old_value']:>12} -> {e['new_value']:<12} "
                   f"{e['character_name']:<14} {state}")

    targets = _collapse(entries)
    click.echo(f"\n{len(targets)} distinct row(s) touched.")


@edits.command('diff')
@click.option('--task', '-t', help='Only this ACF-xxx / ACT-xxx / ACI-xxx (legacy F-/I- accepted)')
@click.option('--id', 'entry_id', type=int, help='A single journal row')
@click.option('--pending/--all', default=True, help='Pending only (default) or everything')
def edits_diff(task: Optional[str], entry_id: Optional[int], pending: bool):
    """Compare journalled edits against the current live rows.

    A journalled `new_value` that no longer matches the live row means something
    overwrote the edit after it was made — a regen, a rebuild, or another editor.
    """
    task = _validate_task(task) if task else None
    entries = _fetch(task, pending, entry_id)
    if not entries:
        click.echo("Nothing to diff.")
        return

    drift = 0
    for (table, guid), target in _collapse(entries).items():
        live = _live_row(table, guid)
        if target['op'] == 'delete':
            click.echo(f" {'!' if live else ' '} {table}#{guid} deleted in the editor"
                       f"{', but the row is BACK in the live database' if live else ', and gone'}")
            drift += bool(live)
            continue
        if live is None:
            click.echo(f" ! {table}#{guid}: row is GONE from the live database")
            drift += 1
            continue
        if target['op'] == 'insert':
            click.echo(f"   {table}#{guid} placed in the editor (entry {target['entry']})")
        for column, (old, new) in target['cols'].items():
            current = live.get(column, '')
            same = _same_value(current, new)
            mark = ' ' if same else '!'
            if not same:
                drift += 1
            click.echo(f" {mark} {table}#{guid} {column:<12} journal {old} -> {new}"
                       f"{'' if same else f'   LIVE IS {current}'}")

    click.echo("\nAll journalled edits still match the live rows." if not drift
               else f"\n{drift} value(s) drifted from the journal — investigate before emitting.")


def _same_value(a: str, b: str) -> bool:
    if _isfloat(a) and _isfloat(b):
        # The journal rounds to 4 decimals, and a FLOAT column steps by about 1e-7 of its value.
        x, y = float(a), float(b)
        return abs(x - y) < 0.0001 + max(abs(x), abs(y)) * 1.2e-7
    return a == b


def _isfloat(value: str) -> bool:
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


@edits.command('emit')
@click.option('--task', '-t', required=True, help='ACF-xxx / ACT-xxx / ACI-xxx to emit (legacy F-/I- accepted)')
@click.option('--zpak', '-z', 'zpak_name', required=True, help='Target zpak (file lands in its sql/)')
@click.option('--file', 'filename', help='Override the generated filename')
@click.option('--slug', default='spawn_transforms', help='Filename slug (default: spawn_transforms)')
@click.option('--all', 'include_emitted', is_flag=True, help='Include already-emitted edits')
@click.option('--dry-run', '-n', is_flag=True, help='Print the SQL instead of writing it')
@click.pass_context
def edits_emit(ctx, task: str, zpak_name: str, filename: Optional[str], slug: str,
               include_emitted: bool, dry_run: bool):
    """Write journalled edits to a tagged, idempotent zpak SQL file.

    The file is rewritten whole: pending edits plus those already emitted to the same
    file. If the file holds something the journal cannot reproduce, nothing is written.
    """
    task = _validate_task(task)
    craft_root: Path = ctx.obj['craft_root']

    zpak_dir = craft_root / 'zpaks' / zpak_name
    if not zpak_dir.is_dir():
        raise click.ClickException(f"No such zpak: {zpak_name}")
    sql_dir = zpak_dir / 'sql'
    if not sql_dir.is_dir():
        raise click.ClickException(f"{zpak_name} has no sql/ directory")

    out_name = filename or f"zz_[{_file_tag(task)}]_{slug}.sql"  # bare tag in filenames
    out_path = sql_dir / out_name
    out_rel = str(out_path.relative_to(craft_root))

    entries = _fetch(task, False)
    if not include_emitted:
        if all(e['emitted_at'] for e in entries):
            click.echo(f"No pending edits for {task}.")
            return
        entries = [e for e in entries if not e['emitted_at'] or e['emitted_file'] == out_rel]
    if not entries:
        click.echo(f"No edits for {task}.")
        return

    targets = _collapse(entries)
    if out_path.exists():
        lost = _uncovered(out_path.read_text(encoding='utf-8'), targets)
        if lost:
            raise click.ClickException(
                f"{out_rel} holds edits the journal does not have, and emit would drop them:\n    "
                + "\n    ".join(lost) + "\n  Nothing written. Use --slug for a second file.")

    body, emitted_ids, skipped, drifted = _build_sql(task, targets)
    if not body:
        if not emitted_ids:
            click.echo("\n".join(drifted) or
                       "Nothing emittable (all edits were on columns outside the allow-list).")
            return
        body = "-- No net change left: every edit was moved back.\n"

    header = [
        "-- " + "=" * 74,
        f"-- {task}  spawn transforms captured with the in-game editor (F-208)",
        "--",
        f"-- Generated by `zep world edits emit` on "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M')}. Idempotent: re-running it",
        "-- restores exactly these values.",
        "--",
        "-- `-- was:` records the value the row held when the edit was made. If a row no",
        "-- longer holds that value, something overwrote the edit — check with",
        f"-- `zep world edits diff --task {task}` before trusting this file.",
        "-- " + "=" * 74,
        "",
    ]
    sql_text = "\n".join(header) + body

    if drifted:
        click.echo(click.style(
            "\n  WARNING: the live row no longer matches the journal for:", fg='yellow'))
        for d in drifted:
            click.echo(f"    {d}")
        click.echo("  Emitting the LIVE state — it is what the server actually holds.")
        click.echo("  If that is not what you intended, a regen or another editor may have")
        click.echo("  overwritten the work: check `zep world edits diff` before applying.\n")

    if dry_run:
        click.echo(sql_text)
        click.echo(f"\n-- would write {out_path} ({len(emitted_ids)} journal row(s))")
        return

    out_path.write_text(sql_text, encoding='utf-8')
    click.echo(f"✓ Wrote {out_path.relative_to(craft_root)} "
               f"({len(targets)} row(s), {len(emitted_ids)} journal entr(ies))")

    ids = ",".join(str(i) for i in emitted_ids)
    ok, err = run_mysql_query(
        f"UPDATE `zep_edit_journal` SET `emitted_at` = NOW(), "
        f"`emitted_file` = {_sql_str(out_rel)} "
        f"WHERE `id` IN ({ids})")
    if not ok:
        raise click.ClickException(f"Wrote the file but failed to mark the journal: {err}")

    if skipped:
        click.echo(f"  ({skipped} edit(s) skipped — column outside the allow-list)")
    click.echo(f"\nApply with: zep world sql changed")


def _build_sql(task: str, targets) -> Tuple[str, List[int], int, List[str]]:
    """Render collapsed targets as idempotent SQL.

    Rows we merely adjust get ONE consolidated UPDATE, so the diff from the
    shipped state is reviewable. Rows the editor created get DELETE + INSERT,
    because we own them and the INSERT is their final state.
    """
    chunks: List[str] = []
    emitted_ids: List[int] = []
    skipped = 0
    drifted: List[str] = []

    for (table, guid), target in targets.items():
        if table not in EMITTABLE:
            skipped += len(target['ids'])
            continue

        removal = f"DELETE FROM `{table}` WHERE `guid` = {guid};\n"
        if target['existed']:
            removal += "".join(f"DELETE FROM `{dep}` WHERE `{column}` = {guid};\n"
                               for dep, column in DEPENDENTS[table])

        if target['op'] == 'delete':
            # Placed and deleted again: nothing to write. A DELETE would only be a trap
            # for a later spawn that gets this guid.
            if target['existed']:
                chunks.append(f"-- editor deleted this spawn (entry {target['entry']})\n{removal}")
            emitted_ids.extend(target['ids'])
            continue

        if target['op'] == 'insert':
            live = _live_row(table, guid)
            if live is None:
                drifted.append(f"{table}#{guid}: placed in the editor, but the row is gone (not emitted)")
                continue
            sets = ",\n".join(f"  `{c}` = {_literal(t, live[c])}"
                              for c, t in _table_columns(table) if c != 'guid')
            chunks.append(
                f"-- editor-placed spawn\n{removal}"
                f"INSERT INTO `{table}` SET\n  `guid` = {guid},\n{sets};\n")
            emitted_ids.extend(target['ids'])
            continue

        # Drop columns whose net change is nothing — a builder who nudged out and
        # back leaves journal rows that describe no edit at all.
        emittable = [(c, ov, nv) for c, (ov, nv) in target['cols'].items() if c in EMITTABLE[table]]
        if not emittable:
            skipped += len(target['ids'])
            continue
        allowed = [(c, ov, nv) for c, ov, nv in emittable if not _same_value(ov, nv)]
        if not allowed:
            emitted_ids.extend(target['ids'])  # dealt with: there is nothing to write
            continue

        # Emit the LIVE value, not the journal's copy. The module journals through
        # a 4-decimal formatter, and that rounding is enough to push a rotation
        # quaternion outside AzerothCore's unit test
        # (`fabs(x*x+y*y+z*z+w*w - 1.0f) >= 1e-5f`, ObjectMgr.cpp:3064) — the row
        # would still render correctly, because the core falls back to deriving the
        # rotation from `orientation`, but it would log an sql.sql error for that
        # row on EVERY startup. The live row holds what the editor actually wrote,
        # at full precision, so prefer it whenever it still agrees with the journal.
        # The journal says WHICH rows and columns were touched; the LIVE row is the
        # authority on the values. Two independent reasons to prefer live:
        #
        # 1. precision — the module journals through a 4-decimal formatter, and that
        #    rounding alone can push a rotation quaternion outside AzerothCore's unit
        #    test (`fabs(x*x+y*y+z*z+w*w - 1.0f) >= 1e-5f`, ObjectMgr.cpp:3064). The
        #    row would still render right (the core falls back to deriving rotation
        #    from `orientation`) but would log an sql.sql error on EVERY startup.
        #
        # 2. completeness — the editor's baseline is ObjectMgr's startup cache, which
        #    its own saves do not refresh, so a second editing session starts from
        #    stale values and a column returned to its startup value is never
        #    journalled at all. The journal can therefore be a column short of the
        #    truth. (I-359 valve #1: orientation went 4.7997 -> 4.8870 -> 4.7997, and
        #    only the first leg was recorded.)
        #
        # Disagreement is still reported, because it can equally mean a regen or
        # another editor overwrote the work.
        live = _live_row(table, guid)
        rescued = []
        for c, ov, nv in allowed:
            actual = live.get(c) if live else None
            if actual is None:
                rescued.append((c, ov, nv))
                continue
            if not _same_value(actual, nv):
                drifted.append(f"{table}#{guid}.{c}: journal {nv}, live {actual} (emitting live)")
            rescued.append((c, ov, actual))

        # Re-run the no-op filter against the LIVE values. Substituting live can turn
        # a journalled change back into a no-op — exactly what happens when a column
        # was moved and then moved back across two editing sessions.
        allowed = [(c, ov, nv) for c, ov, nv in rescued if not _same_value(ov, nv)]
        if not allowed:
            emitted_ids.extend(target['ids'])
            continue

        # The comma must precede the comment: `--` runs to end of line, so a
        # trailing comma inside it would be swallowed and break the statement.
        lines = []
        for i, (c, ov, nv) in enumerate(allowed):
            comma = ',' if i < len(allowed) - 1 else ''
            lines.append(f"  `{c}` = {nv}{comma}   -- was: {ov}")
        sets = "\n".join(lines)
        chunks.append(f"UPDATE `{table}` SET\n{sets}\nWHERE `guid` = {guid};\n")
        emitted_ids.extend(target['ids'])

    return "\n".join(chunks), emitted_ids, skipped, drifted


@edits.command('drain')
@click.option('--task', '-t', help='Only this ACF-xxx / ACT-xxx / ACI-xxx (legacy F-/I- accepted)')
@click.option('--purge', is_flag=True, help='Delete the rows instead of marking them emitted')
@click.option('--force', '-f', is_flag=True, help='Skip confirmation')
def edits_drain(task: Optional[str], purge: bool, force: bool):
    """Mark journal entries emitted, or purge them.

    Use after emitting by hand, or to discard experiments that were never meant
    to reach a SQL file.
    """
    task = _validate_task(task) if task else None
    entries = _fetch(task, pending_only=True)
    if not entries:
        click.echo("No pending edits.")
        return

    what = "purge" if purge else "mark emitted"
    if not force and not click.confirm(f"{what.capitalize()} {len(entries)} pending edit(s)"
                                       f"{' for ' + task if task else ''}?"):
        click.echo("Aborted.")
        return

    where = "`emitted_at` IS NULL"
    if task:
        where += _task_clause(task)
    query = (f"DELETE FROM `zep_edit_journal` WHERE {where}" if purge
             else f"UPDATE `zep_edit_journal` SET `emitted_at` = NOW(), "
                  f"`emitted_file` = 'drained-by-hand' WHERE {where}")
    ok, err = run_mysql_query(query)
    if not ok:
        raise click.ClickException(f"Failed: {err}")
    click.echo(f"✓ {len(entries)} edit(s) {'purged' if purge else 'marked emitted'}.")
