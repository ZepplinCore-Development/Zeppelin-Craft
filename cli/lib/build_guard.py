"""Resource guard for heavy local builds (client, WarcraftXL, anything that runs make/cmake).

Why: on 2026-11-28 a cold `make -j6` of the x64 client ran while the Nasus host had ~11 GB
available and no swap; the host went down mid-build. This container has a 15 GiB cgroup cap and
6 of the host's 24 threads, but its cgroup tree is read-only, so no hard sub-cap can be made here.
The guard is therefore enforced by the runner:

* jobs   = min(cpus // 2, (host MemAvailable - reserve) // per_job), at least 1 (per_job 1 GB).
* nice 15 + ionice idle for the whole process tree, so the host's own services win.
* RLIMIT_AS per process (ulimit -v): one runaway compiler fails alone instead of eating the host.
* a watchdog thread reads host MemAvailable (and this container's cgroup use) every 2 s:
  below `pause_gb` the build's process group is stopped (SIGSTOP) and resumed above
  `resume_gb`; below `kill_gb` it is terminated and the build reported as stopped by the guard.

The job count reaches build scripts through ZEP_BUILD_JOBS (build.sh: `-j"${ZEP_BUILD_JOBS:-2}"`).
"""

from __future__ import annotations

import os
import shlex
import signal
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

GB = 1024 ** 3
CGROUP = Path('/sys/fs/cgroup')


def host_available() -> int:
    """MemAvailable of the host in bytes (/proc/meminfo is not namespaced)."""
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1]) * 1024
    return 0


def cgroup_headroom() -> Optional[int]:
    """Bytes left under this container's memory.max, or None when uncapped/unreadable."""
    try:
        cap = (CGROUP / 'memory.max').read_text().strip()
        if cap == 'max':
            return None
        used = int((CGROUP / 'memory.current').read_text())
        # memory.current counts page cache; inactive file pages are dropped before the cgroup OOMs,
        # so they are headroom (2026-12-13: 3.8 GB of cache made the guard stop builds at "2.8 GB free").
        # Reclaimable slab (dentry/inode caches) is dropped the same way and the host's MemAvailable already
        # counts it (2026-12-21: a file tree walk left 5.2 GB of it and held a build paused at "6.6 GB free").
        for line in (CGROUP / 'memory.stat').read_text().splitlines():
            if line.startswith(('inactive_file ', 'slab_reclaimable ')):
                used -= int(line.split()[1])
        return int(cap) - used
    except (OSError, ValueError):
        return None


def free_bytes() -> int:
    """The tighter of host MemAvailable and the container's cgroup headroom."""
    host = host_available()
    cg = cgroup_headroom()
    return min(host, cg) if cg is not None else host


def cpu_count() -> int:
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return os.cpu_count() or 1


@dataclass
class Limits:
    jobs: Optional[int] = None      # None = planned from memory and cores
    per_job_gb: float = 1.0         # one clang job of the client: whole -j1 build + link peaked at 1.65 GB container-wide (2026-11-28)
    reserve_gb: float = 10.0        # left for the host when planning jobs
    max_cpu_frac: float = 0.5       # never more than this share of our cores
    proc_mem_gb: float = 6.0        # RLIMIT_AS per process (0 = off)
    pause_gb: float = 6.0           # free below this: SIGSTOP the build
    resume_gb: float = 9.0          # free above this: SIGCONT
    kill_gb: float = 3.0            # free below this: terminate the build
    nice: int = 15


def plan_jobs(lim: Limits) -> int:
    if lim.jobs:
        return max(1, lim.jobs)
    by_cpu = max(1, int(cpu_count() * lim.max_cpu_frac))
    by_mem = int((free_bytes() / GB - lim.reserve_gb) // lim.per_job_gb)
    return max(1, min(by_cpu, by_mem))


@dataclass
class Outcome:
    rc: int
    jobs: int
    paused_s: float = 0.0
    pauses: int = 0
    killed: bool = False
    low_gb: float = 0.0
    events: List[str] = field(default_factory=list)


def run(cmd: List[str], lim: Optional[Limits] = None, cwd: Optional[str] = None,
        env: Optional[dict] = None, echo: Callable[[str], None] = print) -> Outcome:
    """Run cmd under the guard. cmd gets ZEP_BUILD_JOBS in its environment."""
    lim = lim or Limits()
    jobs = plan_jobs(lim)
    e = dict(os.environ if env is None else env)
    e['ZEP_BUILD_JOBS'] = str(jobs)
    e.setdefault('MAKEFLAGS', f'-j{jobs}')
    wrapped = ['nice', '-n', str(lim.nice), 'ionice', '-c', '3']
    if lim.proc_mem_gb > 0:
        kb = int(lim.proc_mem_gb * 1024 * 1024)
        wrapped += ['bash', '-c', f'ulimit -v {kb}; exec "$@"', 'zep-guard']
    wrapped += list(cmd)
    out = Outcome(rc=-1, jobs=jobs, low_gb=free_bytes() / GB)
    echo(f"build guard: {jobs} job(s) (cores {cpu_count()}, free {out.low_gb:.1f} GB); "
         f"pause < {lim.pause_gb:g} GB, stop < {lim.kill_gb:g} GB, {lim.proc_mem_gb:g} GB per process")
    proc = subprocess.Popen(wrapped, cwd=cwd, env=e, start_new_session=True)
    stop = threading.Event()

    def watch():
        paused_at = None
        while not stop.wait(2.0):
            free = free_bytes() / GB
            out.low_gb = min(out.low_gb, free)
            try:
                if free < lim.kill_gb:
                    out.killed = True
                    out.events.append(f"{time.strftime('%H:%M:%S')} free {free:.1f} GB: build stopped")
                    os.killpg(proc.pid, signal.SIGCONT)
                    os.killpg(proc.pid, signal.SIGTERM)
                    for _ in range(25):
                        if proc.poll() is not None:
                            break
                        time.sleep(0.2)
                    else:
                        os.killpg(proc.pid, signal.SIGKILL)
                    return
                if paused_at is None and free < lim.pause_gb:
                    os.killpg(proc.pid, signal.SIGSTOP)
                    paused_at = time.time()
                    out.pauses += 1
                    out.events.append(f"{time.strftime('%H:%M:%S')} free {free:.1f} GB: paused")
                    echo(f"build guard: host free {free:.1f} GB - build paused")
                elif paused_at is not None and free > lim.resume_gb:
                    os.killpg(proc.pid, signal.SIGCONT)
                    out.paused_s += time.time() - paused_at
                    paused_at = None
                    echo(f"build guard: host free {free:.1f} GB - build resumed")
            except ProcessLookupError:
                return

    t = threading.Thread(target=watch, daemon=True)
    t.start()
    try:
        out.rc = proc.wait()
    except KeyboardInterrupt:
        os.killpg(proc.pid, signal.SIGCONT)
        os.killpg(proc.pid, signal.SIGTERM)
        out.rc = proc.wait()
    finally:
        stop.set()
        t.join(timeout=3)
    if out.rc < 0:
        out.rc = 128 - out.rc          # killed by a signal: shell convention
    if out.killed:
        out.rc = 137
    echo(f"build guard: exit {out.rc}, lowest free {out.low_gb:.1f} GB, "
         f"{out.pauses} pause(s) {out.paused_s:.0f} s{' - STOPPED BY GUARD' if out.killed else ''}")
    return out


def describe() -> str:
    lim = Limits()
    return (f"cores {cpu_count()}, host free {host_available() / GB:.1f} GB, container headroom "
            f"{(cgroup_headroom() or 0) / GB:.1f} GB -> {plan_jobs(lim)} job(s)")


def shell_join(cmd: List[str]) -> str:
    return ' '.join(shlex.quote(c) for c in cmd)
