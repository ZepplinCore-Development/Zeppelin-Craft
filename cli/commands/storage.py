"""zep storage: keep the cache disk from filling up (ACT note "Cache disk housekeeping")."""
import sys

import click

from lib import storage as S


@click.group()
def storage():
    """Cache disk space: move cold folders to the Games share, clean temp files.

    Moved folders go to /workspace/reference/ac-archive/<path below /workspace/project>, and a link stays at the old
    path, so tools keep working. The share has hard disks: small files read 3 to 4 times slower, so never move what
    builds read (Asset Library files, zpaks, retail cache). A script inside a moved folder that opens '../x' ends up
    on the share: use absolute paths.
    """


def speed_options(f):
    f = click.option('--jobs', default=8, show_default=True, type=click.IntRange(1, 16),
                     help='Files copied at the same time.')(f)
    return click.option('--mbps', type=click.FloatRange(min=1),
                        help='Speed limit in MB/s for the whole run, copy and read-back; without it, full speed.')(f)


@storage.command('move')
@click.argument('paths', nargs=-1, required=True)
@speed_options
def move_cmd(paths, mbps, jobs):
    """Move folders or files to the share and leave a link. Every file is read back and compared first.

    Refuses anything open in a running process, changed during the copy, or holding relative links that leave the
    folder. A refusal changes nothing.

    Big folders on Nasus: --mbps 40 --jobs 1, by day, with no build running (rules in ACT-260). Every byte is read
    twice, so 8 GB at 40 MB/s take about 7 minutes.
    """
    bad = 0
    limit = S.Limit(mbps) if mbps else None
    for p in paths:
        try:
            n, b = S.move(p, jobs, limit)
            click.echo(f'moved {b / 1e9:.2f} GB, {n} files: {p}')
        except (S.Refused, OSError) as e:
            bad += 1
            S.log(action='refused', src=str(p), why=str(e))
            click.echo(f'SKIPPED {p}: {e}')
    sys.exit(1 if bad else 0)


@storage.command('nightly')
@click.option('--apply', is_flag=True, help='Really do it; without it only says what would happen.')
@click.option('--run-days', default=14, show_default=True, help='Move test runs untouched for this many days.')
@click.option('--tmp-days', default=3, show_default=True, help='Delete temp files unused for this many days.')
@click.option('--warn-gb', default=100, show_default=True, help='Warn below this much free space.')
@speed_options
def nightly(apply, run_days, tmp_days, warn_gb, mbps, jobs):
    """Old test runs to the share, old temp files away, then a free space check.

    Test runs named in NOTES.md or the CLI are kits in use and stay. Exit 3 = less than --warn-gb free, 1 = a folder
    was skipped.
    """
    runs = S.old_runs(run_days)
    click.echo(f'test runs older than {run_days} days: {len(runs)}, {sum(r[1] for r in runs) / 1e9:.1f} GB')
    bad = 0
    limit = S.Limit(mbps) if mbps else None
    for path, size, _ in runs:
        if not apply:
            click.echo(f'  would move {size / 1e9:.2f} GB {path.name}')
            continue
        try:
            n, b = S.move(path, jobs, limit)
            click.echo(f'  moved {b / 1e9:.2f} GB, {n} files: {path.name}')
        except (S.Refused, OSError) as e:
            bad += 1
            S.log(action='refused', src=str(path), why=str(e))
            click.echo(f'  SKIPPED {path.name}: {e}')
    n, b = S.clean_tmp(tmp_days, apply)
    click.echo(f'temp files {"deleted" if apply else "to delete"}: {n}, {b / 1e9:.1f} GB')
    free = S.free_gb()
    click.echo(f'free on the cache disk: {free:.0f} GB')
    if free < warn_gb:
        click.echo(f'WARNING: less than {warn_gb} GB free')
        sys.exit(3)
    sys.exit(1 if bad else 0)
