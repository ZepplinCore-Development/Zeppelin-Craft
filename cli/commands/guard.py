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
        click.option('--pause-gb', type=float, default=bg.Limits.pause_gb, show_default=True,
                     help='Pause the build (SIGSTOP) when free memory drops below this.'),
        click.option('--kill-gb', type=float, default=bg.Limits.kill_gb, show_default=True,
                     help='Stop the build when free memory drops below this.'),
        click.option('--proc-mem-gb', type=float, default=bg.Limits.proc_mem_gb, show_default=True,
                     help='Address-space limit per process (0 = off).'),
    ]):
        f = opt(f)
    return f


def limits_from(kw) -> bg.Limits:
    return bg.Limits(jobs=kw.get('jobs'), per_job_gb=kw['per_job_gb'], reserve_gb=kw['reserve_gb'],
                     pause_gb=kw['pause_gb'], resume_gb=kw['pause_gb'] + 3.0, kill_gb=kw['kill_gb'],
                     proc_mem_gb=kw['proc_mem_gb'])


@click.group('guard')
def guard():
    """Resource guard for heavy builds (make, cmake, compilers).

    Every local compile (the x64 client, WarcraftXL, worktree builds) goes through it:

    \b
      - jobs = min(half the cores, (host free - 10 GB) / 2.5 GB), at least 1
      - nice 15 + ionice idle
      - each process limited to 6 GB of address space (one runaway compiler fails alone)
      - a watchdog pauses the build below 6 GB host free, resumes above 9 GB,
        and stops it below 3 GB

    The planned job count reaches scripts as ZEP_BUILD_JOBS (and MAKEFLAGS=-jN); a build.sh
    uses `make -j"${ZEP_BUILD_JOBS:-2}"`, never `-j$(nproc)`.

    Trap: a paused build keeps the memory it already has; the pause only stops it growing.
    Trap: this container's cgroup tree is read-only, so there is no hard kernel cap - the
    watchdog is the cap. The container itself is capped at 15 GiB / 6 threads by Docker.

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
