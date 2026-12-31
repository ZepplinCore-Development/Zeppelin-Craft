"""Resource guard for heavy local builds (client, WarcraftXL, anything that runs make/cmake).

Why: on 2026-11-28 a cold `make -j6` of the x64 client ran while the Nasus host had ~11 GB
available and no swap; the host went down mid-build. This container has a cgroup cap that the memory
service on Nasus moves (15 GB by day, 36 GB while the Windows VM is off), but its cgroup tree is
read-only, so no hard sub-cap can be made here.
The guard is therefore enforced by the runner:

* jobs   = min(cpus // 2, (host MemAvailable - reserve) // per_job), at least 1 (per_job 1 GB).
* nice 15 + ionice idle for the whole process tree, so the host's own services win.
* RLIMIT_AS per process (ulimit -v): one runaway compiler fails alone instead of eating the host.
* a watchdog thread reads host MemAvailable, this container's cgroup use and its cap every 2 s:
  below `pause_gb` the build's process group is stopped (SIGSTOP) and resumed above
  `resume_gb`; below `kill_gb` it is terminated and the build reported as stopped by the guard (137).
* a build paused longer than `max_pause_min` in one go is ended with exit 75 (nothing built, try later).

Those four limits come from the memory service (STATUS_ENV, rewritten every few seconds) and are read
again on every check; FALLBACK is used when the file is missing or older than STATUS_MAX_AGE.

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
from typing import Callable, Dict, List, Optional

GB = 1024 ** 3
CGROUP = Path('/sys/fs/cgroup')
STATUS_ENV = Path('/workspace/project/deployer/memory/status.env')
STATUS_MAX_AGE = 120            # seconds; older = the memory service is not running
FALLBACK = {'pause_gb': 6.0, 'resume_gb': 9.0, 'kill_gb': 3.0, 'max_pause_min': 15.0}
RC_GAVE_UP = 75                 # EX_TEMPFAIL, the same code ac-heavy uses for "no memory in time"


def service_limits() -> Optional[Dict[str, float]]:
    """The guard_* values of the memory service, or None when its file is missing, old or unusable."""
    try:
        kv = dict(line.split('=', 1) for line in STATUS_ENV.read_text().splitlines() if '=' in line)
        if time.time() - int(kv['updated']) > STATUS_MAX_AGE:
            return None
        lim = {k: float(kv[f'guard_{k}']) for k in FALLBACK}
    except (OSError, ValueError, KeyError):
        return None
    return lim if 0 < lim['kill_gb'] < lim['pause_gb'] < lim['resume_gb'] and lim['max_pause_min'] >= 0 else None


def host_available() -> int:
    """MemAvailable of the host in bytes (/proc/meminfo is not namespaced)."""
    for line in Path('/proc/meminfo').read_text().splitlines():
        if line.startswith('MemAvailable:'):
            return int(line.split()[1]) * 1024
    return 0


def cgroup_cap() -> Optional[int]:
    """This container's memory.max in bytes, or None when uncapped/unreadable. It changes while builds run."""
    try:
        return int((CGROUP / 'memory.max').read_text())     # 'max' = uncapped: ValueError
    except (OSError, ValueError):
        return None


def cgroup_headroom() -> Optional[int]:
    """Bytes left under this container's memory.max, or None when uncapped/unreadable.

    Used = anon + kernel + shmem - slab_reclaimable, the memory service's own formula. All file cache,
    active or not, and reclaimable slab are dropped before the cgroup OOMs, so they are headroom:
    counting them as used held builds paused for nothing (2026-12-13, 2026-12-21, 2026-12-31).
    """
    cap = cgroup_cap()
    if cap is None:
        return None
    try:
        stat = dict(line.split() for line in (CGROUP / 'memory.stat').read_text().splitlines())
        return cap - (int(stat['anon']) + int(stat['kernel']) + int(stat['shmem']) - int(stat['slab_reclaimable']))
    except (OSError, ValueError, KeyError):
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
    # None = follow the memory service (FALLBACK without it), read again on every check
    pause_gb: Optional[float] = None        # free below this: SIGSTOP the build
    resume_gb: Optional[float] = None       # free above this: SIGCONT (default with a set pause_gb: 3 GB above it)
    kill_gb: Optional[float] = None         # free below this: terminate the build
    max_pause_min: Optional[float] = None   # paused this long in one go: give up, exit 75 (0 = never)
    nice: int = 15

    def now(self) -> Dict[str, float]:
        """The four memory limits in force at this moment."""
        cur = dict(service_limits() or FALLBACK)
        if self.pause_gb is not None:
            cur['resume_gb'] = self.pause_gb + 3.0
        cur.update({k: getattr(self, k) for k in FALLBACK if getattr(self, k) is not None})
        return cur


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
    gave_up: bool = False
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
    first = lim.now()
    echo(f"build guard: {jobs} job(s) (cores {cpu_count()}, free {out.low_gb:.1f} GB); "
         f"pause < {first['pause_gb']:g} GB, stop < {first['kill_gb']:g} GB, give up after "
         f"{first['max_pause_min']:g} min paused, {lim.proc_mem_gb:g} GB per process")
    proc = subprocess.Popen(wrapped, cwd=cwd, env=e, start_new_session=True)
    stop = threading.Event()

    def end_build():
        os.killpg(proc.pid, signal.SIGCONT)
        os.killpg(proc.pid, signal.SIGTERM)
        for _ in range(25):
            if proc.poll() is not None:
                return
            time.sleep(0.2)
        os.killpg(proc.pid, signal.SIGKILL)

    def watch():
        paused_at = None
        cap, cur = cgroup_cap(), first
        while not stop.wait(2.0):
            was, cur = cur, lim.now()
            if cur != was:
                echo(f"build guard: limits now pause < {cur['pause_gb']:g} GB, resume > {cur['resume_gb']:g} GB, "
                     f"stop < {cur['kill_gb']:g} GB, give up after {cur['max_pause_min']:g} min")
            free = free_bytes() / GB
            new_cap = cgroup_cap()
            if new_cap != cap:
                echo(f"build guard: container limit {(cap or 0) / GB:g} -> {(new_cap or 0) / GB:g} GB, "
                     f"free now {free:.1f} GB")
                cap = new_cap
            out.low_gb = min(out.low_gb, free)
            try:
                if free < cur['kill_gb']:
                    out.killed = True
                    if paused_at is not None:
                        out.paused_s += time.time() - paused_at
                    out.events.append(f"{time.strftime('%H:%M:%S')} free {free:.1f} GB: build stopped")
                    end_build()
                    return
                if paused_at is None and free < cur['pause_gb']:
                    os.killpg(proc.pid, signal.SIGSTOP)
                    paused_at = time.time()
                    out.pauses += 1
                    out.events.append(f"{time.strftime('%H:%M:%S')} free {free:.1f} GB: paused")
                    echo(f"build guard: host free {free:.1f} GB - build paused")
                elif paused_at is not None and free > cur['resume_gb']:
                    os.killpg(proc.pid, signal.SIGCONT)
                    out.paused_s += time.time() - paused_at
                    paused_at = None
                    echo(f"build guard: host free {free:.1f} GB - build resumed")
                elif paused_at is not None and 0 < cur['max_pause_min'] * 60 < time.time() - paused_at:
                    out.paused_s += time.time() - paused_at
                    out.gave_up = True
                    out.events.append(f"{time.strftime('%H:%M:%S')} free {free:.1f} GB: gave up")
                    echo(f"build guard: GAVE UP: paused {cur['max_pause_min']:g} min, free {free:.1f} GB, needs "
                         f"{cur['resume_gb']:g} GB to go on. The build is not finished; run it again later.")
                    end_build()
                    return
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
    elif out.gave_up:
        out.rc = RC_GAVE_UP
    echo(f"build guard: exit {out.rc}, lowest free {out.low_gb:.1f} GB, "
         f"{out.pauses} pause(s) {out.paused_s:.0f} s{' - STOPPED BY GUARD' if out.killed else ' - GAVE UP WAITING' if out.gave_up else ''}")
    return out


def describe() -> str:
    lim = Limits()
    cur = lim.now()
    src = 'memory service' if service_limits() else 'fallback, no fresh status.env'
    return (f"cores {cpu_count()}, host free {host_available() / GB:.1f} GB, container headroom "
            f"{(cgroup_headroom() or 0) / GB:.1f} GB of {(cgroup_cap() or 0) / GB:g} GB -> {plan_jobs(lim)} job(s)\n"
            f"limits ({src}): pause < {cur['pause_gb']:g} GB, resume > {cur['resume_gb']:g} GB, "
            f"stop < {cur['kill_gb']:g} GB, give up after {cur['max_pause_min']:g} min paused")


def shell_join(cmd: List[str]) -> str:
    return ' '.join(shlex.quote(c) for c in cmd)
