"""zep build guard - run heavy builds without tanking the host (see lib/build_guard.py)."""

import click

from lib import build_guard as bg


def limit_options(f):
    """Shared options for every guarded build command."""
    for opt in reversed([
        click.option('--jobs', '-j', type=int, default=None,
                     help='Parallel jobs (default: planned from free memory, at most half the cores).'),
        click.option('--per-job-gb', type=float, default=bg.Limits.per_job_gb, show_default=True,
                     help='Memory one job may take, for planning.'),
        click.option('--reserve-gb', type=float, default=bg.Limits.reserve_gb, show_default=True,
                     help='Host memory left untouched when planning jobs.'),
        click.option('--pause-gb', type=float, default=None,
                     help='Pause the build (SIGSTOP) when free memory drops below this, resume 3 GB above it '
                          '(default: the memory service, else 6 and 9).'),
        click.option('--kill-gb', type=float, default=None,
                     help='Stop the build when free memory drops below this (default: the memory service, else 3).'),
        click.option('--max-pause-min', type=float, default=None,
                     help='Give up (exit 75) after being paused this long in one go, 0 = never '
                          '(default: the memory service, else 15).'),
        click.option('--proc-mem-gb', type=float, default=bg.Limits.proc_mem_gb, show_default=True,
                     help='Address-space limit per process (0 = off).'),
    ]):
        f = opt(f)
    return f


def limits_from(kw) -> bg.Limits:
    return bg.Limits(jobs=kw.get('jobs'), per_job_gb=kw['per_job_gb'], reserve_gb=kw['reserve_gb'],
                     pause_gb=kw['pause_gb'], kill_gb=kw['kill_gb'],
                     max_pause_min=kw['max_pause_min'], proc_mem_gb=kw['proc_mem_gb'])


@click.group('guard')
def guard():
    """Resource guard for heavy builds (make, cmake, compilers).

    Every local compile (the x64 client, WarcraftXL, worktree builds) goes through it:

    \b
      - jobs = min(half the cores, (host free - 10 GB) / 1 GB), at least 1
      - nice 15 + ionice idle
      - each process limited to 6 GB of address space (one runaway compiler fails alone)
      - a watchdog pauses the build below 6 GB free, resumes above 9 GB, stops it below
        3 GB (exit 137) and gives up after 15 min paused in one go (exit 75, try later)
      - those four values come from the memory service on Nasus (deployer/memory/status.env)
        and are followed while the build runs; the numbers here are the fallback
      - free = the smaller of host MemAvailable and container cap - (anon + kernel + shmem
        - reclaimable slab); file cache counts as free

    The planned job count reaches scripts as ZEP_BUILD_JOBS (and MAKEFLAGS=-jN); a build.sh
    uses `make -j"${ZEP_BUILD_JOBS:-2}"`, never `-j$(nproc)`.

    Trap: a paused build keeps the memory it already has; the pause only stops it growing.
    Trap: this container's cgroup tree is read-only, so there is no hard kernel cap - the
    watchdog is the cap. The container's own cap moves (15 GB by day, 36 GB while the VM is off).

    \b
    Examples:
      zep build guard status
      zep build guard run -- bash f219-runs/i475b/build.sh
      zep build guard run -j 2 -- make -C build-x64 WowClient
    """


@guard.command('status')
def guard_status():
    """Show cores, free memory and the job count a build would get now."""
    click.echo(bg.describe())


@guard.command('run', context_settings={'ignore_unknown_options': True})
@limit_options
@click.argument('cmd', nargs=-1, required=True, type=click.UNPROCESSED)
def guard_run(cmd, **kw):
    """Run CMD under the guard; exits with CMD's exit code."""
    out = bg.run(list(cmd), limits_from(kw), echo=click.echo)
    raise SystemExit(out.rc)
