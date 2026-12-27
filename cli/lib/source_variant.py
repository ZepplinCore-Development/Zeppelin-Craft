"""Client builds that leave out chosen patches (ACI-608): `zep build exe source build|ship --without`.

One untested client patch must not hold back the tested ones, and a build must not depend on what
another session is editing. So a build made here never reads the shared source tree
(Zeppelin-Tools/wowdecomp-build/src). It starts from the frozen upstream commit the patch set is
based on and applies the wowdecomp-client patches COMMITTED in Zeppelin-Craft, minus the left-out
ones, in a checkout of its own:

    Zeppelin-Tools/wowdecomp-variants/<slot>/
        repo.git/          clone of upstream with the applied patches
        src/               checkout of the result (src/bin/Win = the output)
        build-x64/ ...     object files, build.log, WowClient64.map
        compat/, build.sh, llvm-mingw64.cmake    copies: build.sh rewrites compat/lib on every run

Each slot has a lock, so two builds never share a folder; give parallel builds different slots.
Patches are applied in a scratch worktree and `src` then moves to the finished commit, so only files
that differ get a new timestamp and a rebuild in the same slot is incremental.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

VARIANTS_DIR = Path('/workspace/project/Zeppelin-Tools/wowdecomp-variants')
UPSTREAM = Path('/workspace/project/Zeppelin-Tools/wowdecomp-upstream.git')
# The patch set starts here, which is older than the upstream branch tip (20f9120e): 0002 does not
# apply to the tip. Same as `git merge-base upstream/main HEAD` in wowdecomp-build/src.
BASE = 'b1c71b8b'
DEFAULT_SLOT = 'ship'
_IDENT = ['-c', 'user.name=Zeppelin', '-c', 'user.email=zeppelin@localhost', '-c', 'core.autocrlf=false',
          '-c', 'commit.gpgsign=false', '-c', 'gc.auto=0']


class VariantError(Exception):
    pass


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(['git', *_IDENT, '-C', str(repo), *args], capture_output=True, text=True, errors='replace')
    if check and r.returncode != 0:
        raise VariantError(f"git {' '.join(args[:3])} failed in {repo}: {r.stderr.strip()[-600:]}")
    return r


def committed_patches(craft_root: Path, zpak: str) -> Dict[str, bytes]:
    """{file name: content} of the zpak's patches in Craft's HEAD (never the working tree)."""
    rel = f'zpaks/{zpak}/patches'
    names = _git(craft_root, 'ls-tree', '--name-only', 'HEAD', f'{rel}/').stdout.split()
    out = {}
    for path in sorted(n for n in names if n.endswith('.patch')):
        out[Path(path).name] = subprocess.run(['git', '-C', str(craft_root), 'cat-file', 'blob', f'HEAD:{path}'],
                                              capture_output=True, check=True).stdout
    if not out:
        raise VariantError(f'no committed patches in {rel}')
    return out


def split(names: Iterable[str], without: Iterable[str]) -> Tuple[List[str], List[str]]:
    """(held, left out). `without` = patch numbers, also comma separated ("0191,0194")."""
    names = list(names)
    wanted = [w for arg in without for w in re.split(r'[,\s]+', arg) if w]
    out = []
    for w in wanted:
        if not w.isdigit():
            raise VariantError(f"--without {w}: give the patch number, e.g. 0191")
        hit = [n for n in names if n.startswith(f'{int(w):04d}-')]
        if len(hit) != 1:
            raise VariantError(f"--without {w}: no such committed patch (last is {names[-1]})")
        out += hit
    return [n for n in names if n not in out], [n for n in names if n in out]


def fingerprint(patches: Dict[str, bytes], held: Iterable[str]) -> Dict[str, str]:
    return {n: hashlib.md5(patches[n]).hexdigest() for n in held}


@contextlib.contextmanager
def slot_lock(slot: str):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', slot):
        raise VariantError(f"slot name {slot!r}: use small letters, digits and -")
    root = VARIANTS_DIR / slot
    root.mkdir(parents=True, exist_ok=True)
    with open(root / '.lock', 'w') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise VariantError(f"slot '{slot}' is in use by another build or ship: pass --slot <other name>")
        yield root


def _apply(repo: Path, work: Path, patches: Dict[str, bytes], held: List[str], pdir: Path):
    """Apply `held` on BASE in the scratch worktree. Returns the patch that failed, or None."""
    _git(work, 'am', '--abort', check=False)
    _git(work, 'checkout', '-q', '-f', '--detach', BASE)
    _git(work, 'clean', '-fdq')
    # Dates and identity are fixed, so the same patch list always gives the same commit.
    r = _git(work, 'am', '-q', '--keep-cr', '--committer-date-is-author-date',
             *[str(pdir / n) for n in held], check=False)
    if r.returncode == 0:
        return None
    # The number of commits made = the index of the patch that failed.
    done = int(_git(work, 'rev-list', '--count', f'{BASE}..HEAD').stdout)
    _git(work, 'am', '--abort', check=False)
    return held[done]


def checkout(root: Path, patches: Dict[str, bytes], held: List[str], left_out: List[str]) -> str:
    """Bring <slot>/src to upstream + held patches; returns the commit."""
    repo, work, src, pdir = root / 'repo.git', root / 'apply', root / 'src', root / 'patches'
    if not repo.is_dir():
        subprocess.run(['git', 'clone', '-q', '--bare', str(UPSTREAM), str(repo)], check=True)
    if not work.is_dir():
        _git(repo, 'worktree', 'prune')
        _git(repo, 'worktree', 'add', '-q', '--detach', str(work), BASE)
    shutil.rmtree(pdir, ignore_errors=True)
    pdir.mkdir()
    for n, data in patches.items():
        (pdir / n).write_bytes(data)
    failed = _apply(repo, work, patches, held, pdir)
    if failed:
        i = held.index(failed)
        needs = [w for w in left_out if w < failed and
                 _apply(repo, work, patches, sorted(held[:i + 1] + [w]), pdir) is None]
        why = (f"it needs left-out {', '.join(needs)}" if needs else
               "no single left-out patch makes it apply" if left_out else "the patch set itself is broken")
        raise VariantError(f"{failed} does not apply: {why}. Nothing built. Leave it out too, or keep what it needs.")
    commit = _git(work, 'rev-parse', 'HEAD').stdout.strip()
    if not src.is_dir():
        _git(repo, 'worktree', 'add', '-q', '--detach', str(src), commit)
    else:
        _git(src, 'checkout', '-q', '-f', '--detach', commit)
        _git(src, 'clean', '-fdq')          # bin/ is git-ignored and stays
    return commit


def checkout_state(root: Path) -> Tuple[str, bool]:
    """(commit, has edits) of <slot>/src."""
    src = root / 'src'
    return (_git(src, 'rev-parse', 'HEAD').stdout.strip(),
            bool(_git(src, 'status', '--porcelain').stdout.strip()))


def _sync(a: Path, b: Path):
    """Copy a to b only when the content differs (timestamps drive the rebuild)."""
    if a.is_dir():
        b.mkdir(exist_ok=True)
        for child in a.iterdir():
            if child.name != 'lib' or a.name != 'compat':     # compat/lib is build.sh's own output
                _sync(child, b / child.name)
    elif not b.is_file() or a.read_bytes() != b.read_bytes():
        shutil.copy2(a, b)


def prepare(root: Path, build_dir: Path):
    """Give the slot its own copy of the build scripts and compat files."""
    for name in ('build.sh', 'llvm-mingw64.cmake', 'compat'):
        _sync(build_dir / name, root / name)
    link = VARIANTS_DIR / 'llvm-mingw'                         # build.sh looks for ../llvm-mingw
    if not link.exists():
        link.symlink_to('../llvm-mingw')
