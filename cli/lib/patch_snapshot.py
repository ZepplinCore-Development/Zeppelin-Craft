"""A patch snapshot per test client slot (ACT-219): a patch build never changes the files a test client reads.

A build packs to a temp file and renames it over the live MPQ, so a hardlink keeps the old version. Every
`zep client start|drive` hardlinks the served PATCH-*.MPQ into the slot's own folder and points the slot's
Data/PATCH-*.MPQ symlinks there. No bytes are copied; an old version uses disk only while a slot still has it.

    nginx/test-client-patches/        beside nginx/wow, so not served, and on the filesystem of nginx/wow/MPQ
        wowtest/, wowtest-1/ ...      one folder per slot, replaced at the slot's next start
        _building/                    the complete set from before the running build(s), gone when they end
        .mutex, .build                flock files

A build replaces its files one at a time. While one runs (begin_build .. end) a start links from _building/,
the set from before it, so a client never gets half a build and never waits for one. A build that dies drops its
flock with the process; the next start or build clears _building/.

Rule: never write into a served MPQ in place (pack to a temp file, then rename), or every snapshot changes too.
"""
import contextlib
import fcntl
import os
import shutil
from pathlib import Path

DIR_NAME = 'test-client-patches'
BUILDING = '_building'


def root(nginx):
    """nginx = the served folder (nginx/wow); the snapshots sit beside it."""
    return Path(nginx).parent / DIR_NAME


def live_files(nginx):
    return {f.name: f for f in (Path(nginx) / 'MPQ').glob('PATCH-*.MPQ')}


@contextlib.contextmanager
def _mutex(nginx):
    """Held for the few milliseconds of linking, never for a build."""
    r = root(nginx)
    r.mkdir(parents=True, exist_ok=True)
    with open(r / '.mutex', 'w') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield r


def _try_exclusive(fh):
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except BlockingIOError:
        return False


def _link_set(files, dest):
    """Make dest hold exactly hardlinks to `files`: filled under a temp name, then swapped in."""
    new = dest.with_name(dest.name + '.new')
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(parents=True)
    for name, src in files.items():
        os.link(src, new / name)
    if dest.exists():
        shutil.rmtree(dest)
    new.rename(dest)


class Build:
    """A running patch build. Builds share the .build flock, so several can run at once."""

    def __init__(self, nginx):
        self.nginx = nginx
        with _mutex(nginx) as r:
            self.fh = open(r / '.build', 'w')
            if _try_exclusive(self.fh):   # no other build: the live set is complete, keep it for starts
                _link_set(live_files(nginx), r / BUILDING)
            fcntl.flock(self.fh, fcntl.LOCK_SH)

    def end(self):
        if self.fh is None:
            return
        with _mutex(self.nginx) as r:
            if _try_exclusive(self.fh):   # the last build out
                shutil.rmtree(r / BUILDING, ignore_errors=True)
            self.fh.close()
            self.fh = None


def begin_build(nginx):
    """Call before a build writes its first MPQ, and .end() after its last (register clean-up included)."""
    return Build(nginx)


def take(nginx, slot_dir, keep_foreign=False, allowed=None):
    """Snapshot the served patches for the slot at slot_dir and link its Data/ to them.

    Returns (changed, foreign): how many patches differ from the slot's previous snapshot, and the Data links
    that point outside both the snapshots and the live folder (set by hand for a control run), which
    keep_foreign leaves alone. `allowed` is asked under the mutex; False = nothing done, (0, [])."""
    slot_dir = Path(slot_dir)
    data = slot_dir / 'Data'
    with _mutex(nginx) as r:
        if allowed is not None and not allowed():
            return 0, []
        with open(r / '.build', 'w') as fh:
            idle = _try_exclusive(fh)
        if idle:
            shutil.rmtree(r / BUILDING, ignore_errors=True)   # left by a build that died
            files = live_files(nginx)
        else:
            files = {f.name: f for f in (r / BUILDING).glob('PATCH-*.MPQ')}
        if not files:
            raise RuntimeError(f'no PATCH-*.MPQ to snapshot under {nginx}/MPQ')
        snap = r / slot_dir.name
        old = {f.name: f.stat().st_ino for f in snap.glob('PATCH-*.MPQ')}
        new = {n: f.stat().st_ino for n, f in files.items()}
        changed = sum(old.get(n) != new.get(n) for n in old.keys() | new.keys())
        if changed:
            _link_set(files, snap)
        ours = (str(r) + '/', str(Path(nginx) / 'MPQ') + '/')
        foreign = []
        for f in data.glob('PATCH-*.MPQ'):
            if not f.is_symlink():
                continue   # a staged PATCH-ZZ overlay is a real file
            target = os.readlink(f)
            if keep_foreign and not target.startswith(ours):
                foreign.append(f.name)
            elif f.name not in files or target != str(snap / f.name):
                f.unlink()
        for name in files:
            link = data / name
            if not link.is_symlink():
                link.unlink(missing_ok=True)
                link.symlink_to(snap / name)
    return changed, sorted(foreign)


def behind(nginx, slot_dir):
    """Names whose live file is not the one in the slot's snapshot; None when the slot has no snapshot."""
    snap = root(nginx) / Path(slot_dir).name
    if not snap.is_dir():
        return None
    live = {n: f.stat().st_ino for n, f in live_files(nginx).items()}
    mine = {f.name: f.stat().st_ino for f in snap.glob('PATCH-*.MPQ')}
    return sorted(n for n in live.keys() | mine.keys() if live.get(n) != mine.get(n))
