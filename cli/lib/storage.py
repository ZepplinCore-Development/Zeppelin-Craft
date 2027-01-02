"""Disk space of the cache disk: move cold folders to the Games share, clean old temp files (see commands/storage.py)."""
import errno
import hashlib
import json
import os
import re
import shutil
import stat
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROJECT = Path('/workspace/project')
SHARE = Path('/workspace/reference')
ARCHIVE = SHARE / 'ac-archive'            # mirrors the paths below PROJECT
RUNS = PROJECT / 'Zeppelin-Tools' / 'f219-runs'
LOG = PROJECT / 'logs' / 'storage.jsonl'
NOTES = Path('/workspace/notes/NOTES.md')
CLI = Path(__file__).resolve().parent.parent
CHUNK = 1 << 22


class Refused(Exception):
    pass


class Limit:
    """At most `mbps` MB/s for all threads together: every chunk waits for its turn before it is read."""

    def __init__(self, mbps):
        self.rate, self.next, self.lock = mbps * 1e6, time.monotonic(), threading.Lock()

    def take(self, n):
        with self.lock:
            start = max(self.next, time.monotonic())
            self.next = start + n / self.rate
        time.sleep(max(0, start - time.monotonic()))


def log(**row):
    row['at'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, 'a') as f:
        f.write(json.dumps(row) + '\n')


def free_gb(path=PROJECT):
    return shutil.disk_usage(path).free / 1e9


def busy_paths():
    """Every path some process of ours has open, mapped or as its working directory."""
    out = set()
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            links = [p / 'cwd', *(p / 'fd').iterdir()]
        except OSError:
            continue
        for l in links:
            try:
                out.add(os.readlink(l))
            except OSError:
                pass
        try:
            for line in open(p / 'maps', errors='replace'):
                i = line.find('/')
                if i > 0:
                    out.add(line[i:].rstrip('\n'))
        except OSError:
            pass
    return out


def in_use(path, busy):
    s = str(path)
    return any(b == s or b.startswith(s + '/') for b in busy)


def scan(root):
    """(dirs, files, links) below root, as paths relative to it. Anything else is refused."""
    dirs, files, links = [], [], []

    def fail(e):
        raise e
    for d, ds, fs in os.walk(root, onerror=fail):
        rel = os.path.relpath(d, root)
        for n in list(ds) + fs:
            p = os.path.join(d, n)
            r = os.path.normpath(os.path.join(rel, n))
            m = os.lstat(p).st_mode
            if stat.S_ISLNK(m):
                t = os.readlink(p)
                if not os.path.isabs(t):
                    end = os.path.normpath(os.path.join(os.path.dirname(r), t))
                    if end == '..' or end.startswith('../'):
                        raise Refused(f'relative link out of the folder would break: {r} -> {t}')
                links.append(r)
            elif stat.S_ISDIR(m):
                dirs.append(r)
            elif stat.S_ISREG(m):
                files.append(r)
            else:
                raise Refused(f'not a plain file: {r}')
    return dirs, files, links


def _read(f, limit):
    left = os.fstat(f.fileno()).st_size
    while True:
        if limit and left > 0:
            limit.take(min(CHUNK, left))
        b = f.read(CHUNK)
        if not b:
            return
        left -= len(b)
        yield b


def _sha(path, limit=None):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in _read(f, limit):
            h.update(b)
    return h.digest()


def _sig(path):
    s = os.lstat(path)
    return s.st_size, s.st_mtime_ns, s.st_ino


def _copy(a, b, limit=None):
    """Copies a to b, then reads b back from the share and compares it with what was read from a."""
    before = _sig(a)
    h = hashlib.sha256()
    with open(a, 'rb') as f, open(b, 'wb') as g:
        new = 0
        for c in _read(f, limit):
            h.update(c)
            g.write(c)
            new += len(c)
            if limit and new >= 1 << 26:    # no burst of hundreds of MB at the end of a big file
                g.flush()
                os.fsync(g.fileno())
                new = 0
        g.flush()
        if before[0] > 1 << 20:
            os.fsync(g.fileno())
        try:
            os.posix_fadvise(g.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        except OSError:
            pass
    try:
        shutil.copystat(a, b)
    except OSError:
        pass
    if _sha(b, limit) != h.digest():
        raise Refused(f'copy differs: {a}')
    if _sig(a) != before:
        raise Refused(f'changed while it was copied: {a}')
    return before


def move(src, jobs=8, limit=None):
    """Moves one folder or file below PROJECT to ARCHIVE and leaves a link. Returns (files, bytes).

    limit: a Limit for the copy and the read-back together, jobs: files copied at the same time."""
    src = Path(os.path.abspath(src))
    if PROJECT not in src.parents:
        raise Refused(f'not below {PROJECT}: {src}')
    if src.is_symlink():
        raise Refused(f'already a link: {src}')
    if not src.exists():
        raise Refused(f'does not exist: {src}')
    if Path(os.path.realpath(src.parent)) != src.parent:
        raise Refused(f'its parent folder is a link: {src}')
    if not os.path.ismount(SHARE):
        raise Refused(f'{SHARE} is not mounted')
    if in_use(src, busy_paths()):
        raise Refused(f'in use by a running process: {src}')
    dst = ARCHIVE / src.relative_to(PROJECT)
    part = dst.with_name(dst.name + '.part')
    if os.path.lexists(dst):
        raise Refused(f'target exists already: {dst}')
    if part.is_dir():
        shutil.rmtree(part)                # left by a run that was cut off; the original is still whole
    elif part.exists():
        part.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_file():
        seen = {'': _copy(src, part, limit)}
        tree = None
    else:
        tree = scan(src)
        dirs, files, links = tree
        part.mkdir()
        for d in dirs:                     # os.walk is top down: parents come first
            (part / d).mkdir()
        with ThreadPoolExecutor(jobs) as ex:
            seen = dict(zip(files, ex.map(lambda r: _copy(src / r, part / r, limit), files)))
        for l in links:
            os.symlink(os.readlink(src / l), part / l)
            if os.readlink(part / l) != os.readlink(src / l):
                raise Refused(f'link differs: {l}')
        for d in reversed(dirs):
            try:
                shutil.copystat(src / d, part / d)
            except OSError:
                pass
        if scan(src) != tree or any(_sig(src / r) != s for r, s in seen.items()):
            raise Refused(f'changed while it was copied: {src}')
        if [sorted(x) for x in scan(part)] != [sorted(x) for x in tree]:
            raise Refused(f'the copy has other files than {src}')
    if in_use(src, busy_paths()):
        raise Refused(f'in use by a running process: {src}')
    os.rename(part, dst)
    os.sync()                              # small files too: the host can crash right after the original goes
    old = src.with_name(src.name + '.moved-to-share')
    os.rename(src, old)
    try:
        os.symlink(dst, src)
    except OSError:
        os.rename(old, src)
        raise
    size = sum(s[0] for s in seen.values())
    log(action='move', src=str(src), dst=str(dst), files=len(seen), bytes=size)
    shutil.rmtree(old) if old.is_dir() else old.unlink()
    return len(seen), size


def named_runs():
    """Run folders that the notes or the CLI name: kits in use, they stay on the cache disk."""
    txt = NOTES.read_text(errors='replace') if NOTES.exists() else None
    if txt is None:
        raise Refused(f'{NOTES} is missing: cannot tell which runs are kits in use')
    for p in CLI.rglob('*'):
        if p.suffix in ('.py', '.json') and p.stat().st_size < 5e6:
            txt += p.read_text(errors='replace')
    return set(re.findall(r'f219-runs/([A-Za-z0-9_.-]+)', txt))


def old_runs(days):
    """[(path, bytes, newest mtime)] of run folders nobody wrote to for `days` days and nobody names."""
    named, now = named_runs(), time.time()

    def look(e):
        size, new = 0, e.stat().st_mtime
        for d, _, fs in os.walk(e.path):
            new = max(new, os.lstat(d).st_mtime)
            for f in fs:
                s = os.lstat(os.path.join(d, f))
                size += s.st_blocks * 512
                new = max(new, s.st_mtime)
        return Path(e.path), size, new
    es = [e for e in os.scandir(RUNS) if e.is_dir(follow_symlinks=False) and e.name not in named
          and not e.name.endswith('.moved-to-share')]
    with ThreadPoolExecutor(8) as ex:
        return sorted((r for r in ex.map(look, es) if now - r[2] > days * 86400), key=lambda r: r[2])


TMP_KEEP = re.compile(r'^(\..*|cc-socks|ac-[^/]*/[^/]*|ac-[^/]*|[^/]*\.lock)$')   # sockets, session state, locks


def clean_tmp(days, apply, root='/tmp'):
    """Deletes plain files under /tmp not written or changed for `days` days and not open, then empty folders.

    The container disk is mounted noatime, so a file that is only read looks unused: keep kits out of /tmp."""
    busy, limit, me = busy_paths(), time.time() - days * 86400, os.getuid()
    n = size = 0
    for d, ds, fs in os.walk(root, topdown=False):
        for f in fs:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root)
            if TMP_KEEP.match(rel) or rel.split('/')[0].startswith('.') or p in busy:
                continue
            try:
                s = os.lstat(p)
            except OSError:
                continue
            if s.st_uid != me or not (stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode)):
                continue
            if max(s.st_mtime, s.st_ctime, s.st_atime) > limit:
                continue
            if apply:
                try:
                    os.unlink(p)
                except OSError:
                    continue
            n += 1
            size += s.st_blocks * 512
        rel = os.path.relpath(d, root)
        if apply and rel != '.' and not rel.startswith('.') and '/' in rel and not in_use(d, busy):
            try:
                s = os.lstat(d)
                # unlinking just now changed mtime, so the folder's own age cannot be tested: only empty ones go
                if s.st_uid == me and not TMP_KEEP.match(rel) and limit > s.st_atime:
                    os.rmdir(d)
            except OSError as e:
                if e.errno not in (errno.ENOTEMPTY, errno.EEXIST, errno.EACCES, errno.EPERM, errno.ENOENT):
                    raise
    if apply:
        log(action='clean-tmp', files=n, bytes=size, days=days)
    return n, size
