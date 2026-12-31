"""Tracker (task) IDs: ACF-NNN features, ACT-NNN tools, ACI-NNN issues, with the legacy bare form still accepted.

Since 2026-12-11 (STANDARDS.md "ID Numbering System") every tracker ID carries the project's
two-letter prefix. Ours is AC, so feature F-164D is now ACF-164D and issue I-236 is ACI-236.
The number never changes.

Rules this module enforces for the whole zep CLI:
- Canonical form is the prefixed one: ``ACF-164D``. ``normalize()`` turns F-164d, f-164D,
  acf-164d, F164D and a bare 164 (a feature) into it.
- The legacy bare form (``F-164D``, ``I-236``) is accepted everywhere: in filenames, --task
  options, zpak.json ``feature_id`` / ``disabled_features`` and the registry, because older
  files, branches and commit messages use it. Two spellings of one ID always compare equal
  after ``normalize()``.
- Filenames keep the BARE tag, for new files too: ``zz_[F-164D]_spell.sql``, ``[I-320]_spell.sql``.
  The AC prefix is implicit inside this repo. Two reasons: (1) every SQL / DBC collector applies a
  zpak's files in plain filename sort order, and ``[ACF-`` sorts BEFORE ``[AUTO,`` and ``[BASE,``
  ('[AC' < '[AU' < '[BA') while ``[F-`` sorts after them, so a prefixed override file would run
  before the generated rows it overrides and be clobbered; (2) the apply trackers key on the path,
  so renaming an existing file re-applies it and everything after it. ``file_tag()`` gives the
  spelling to put in a filename; ``prefixed_filename_warning()`` flags a hand-named ``[ACF-...]`` file.
  Readers still accept a prefixed filename (``find_ids``, ``filename_task``, ``task_matches_file``).
- ``ACT-NNN`` is an internal tool. Tools share the feature counter and most are former features, so
  ``ACT-044``, ``ACF-044`` and ``F-044`` are one item: ``normalize()`` gives ``ACF-044`` for all three
  and filenames carry ``[F-044]``. Bare ``T-NNN`` is a global tool code and never ours.
"""

import re
from typing import Iterable, Optional, Set

PREFIX = "AC"

# One tracker ID anywhere in a string (filenames, commit messages). Group 1 = optional prefix,
# 2 = kind letter, 3 = number, 4 = sub-feature letter. The lookarounds stop it matching inside
# longer words (PATCH-F..., UTF-8) while still finding IDs in "[AUTO,F-011]_" and "zz_[I-377]_".
ID_RE = re.compile(r'(?<![A-Za-z0-9])(AC(?=[FIT])|(?=[FI]))([FIT])-(\d{3})([A-Z]?)(?![A-Za-z0-9])')
# A whole string that is one ID, case-insensitive, dash optional (for user input).
_INPUT_RE = re.compile(r'^(AC)?([FIT])-?(\d{1,4})([A-Z]?)$', re.I)


def normalize(value: Optional[str]) -> Optional[str]:
    """Canonical prefixed ID, or None if value is not a tracker ID.

    'F-164d' -> 'ACF-164D', 'acf-4' -> 'ACF-004', 'I-236' -> 'ACI-236', '164' -> 'ACF-164'.
    'ACT-044' (an internal tool) -> 'ACF-044': tools and features share one counter, so the number
    names one item in every spelling. A bare 'T-...' is a global tool code and returns None.
    """
    if not value:
        return None
    v = value.strip().upper()
    if v.isdigit():
        return f"{PREFIX}F-{int(v):03d}"
    m = _INPUT_RE.match(v)
    if not m:
        return None
    prefix, kind, num, sub = m.groups()
    if kind == 'T':
        if not prefix:
            return None
        kind = 'F'
    return f"{PREFIX}{kind}-{int(num):03d}{sub}"


def is_valid(value: Optional[str]) -> bool:
    """True for ACF-NNN[X] / ACI-NNN[X] / ACT-NNN[X] and the legacy F-NNN[X] / I-NNN[X], case-sensitive."""
    return bool(value) and bool(re.fullmatch(r'(AC)?[FI]-\d{3}[A-Z]?|ACT-\d{3}[A-Z]?', value))


def legacy(value: str) -> str:
    """Bare spelling of an ID, as in filenames: 'ACF-164D' -> 'F-164D', 'ACT-044' -> 'F-044'."""
    n = normalize(value) or value
    return n[len(PREFIX):] if n.startswith(PREFIX) else n


def spellings(value: str) -> tuple:
    """Every spelling of an ID, canonical first: ('ACF-044', 'F-044', 'ACT-044'), ('ACI-236', 'I-236')."""
    n = normalize(value) or value
    old = legacy(n)
    return (n, old, f"{PREFIX}T{old[1:]}") if n.startswith(f"{PREFIX}F-") else (n, old)


def same(a: Optional[str], b: Optional[str]) -> bool:
    """True if two strings name the same tracker ID in any spelling."""
    na, nb = normalize(a), normalize(b)
    return na is not None and na == nb


def parent(value: str) -> str:
    """Parent of a sub-feature, canonical: 'F-164C' -> 'ACF-164'; a base ID is returned normalised."""
    n = normalize(value) or value
    return n[:-1] if n[-1:].isalpha() else n


def find_ids(text: str) -> Set[str]:
    """Every tracker ID in a string (e.g. a filename), canonical: '[BASE,F-044]_spell.sql' -> {'ACF-044'}."""
    return {f"{PREFIX}{'F' if k == 'T' else k}-{n}{s}" for _, k, n, s in ID_RE.findall(text or '')}


def normalize_set(values: Iterable[str]) -> Set[str]:
    """Canonical set of IDs (unparseable entries kept as-is so nothing is silently dropped)."""
    return {normalize(v) or v for v in (values or [])}


def file_task_ids(filename: str) -> Set[str]:
    """IDs in a filename's leading bracket tag: '[AUTO,F-011]_spell.sql' -> {'ACF-011'}."""
    m = re.match(r'^(?:zz_)?\[([^\]]+)\]', filename)
    return find_ids(m.group(1)) if m else set()


def filename_task(filename: str) -> Optional[str]:
    """The task ID a DBC/SQL filename belongs to (first ID in brackets), canonical, or None."""
    m = re.search(r'\[(?:[A-Z]+,)?((?:(?:AC)?[FI]|ACT)-\d{3}[A-Z]?)\]', filename)
    return normalize(m.group(1)) if m else None


def task_matches_file(task_id: str, filename: str) -> bool:
    """True if a '[<task>]_...' filename belongs to task_id, in any spelling.

    A base feature rolls up to its lettered sub-features (--task ACF-164 matches
    [F-164C]_* and [ACF-164R]_*); a sub-feature matches only its own files.
    """
    m = re.match(r'^\[((?:(?:AC)?[FI]|ACT)-\d{3}[A-Z]?)\]_', filename)
    if not m:
        return False
    file_id, want = normalize(m.group(1)), normalize(task_id)
    if not want:
        return False
    return file_id == want or (not want[-1].isalpha() and parent(file_id) == want and file_id != want)


def file_tag(task_id: str) -> str:
    """Spelling of a task ID inside a filename: always bare ('ACF-164D' -> 'F-164D'). See module doc."""
    return legacy(task_id)


def tag_variants(task_id: str, fmt: str) -> tuple:
    """fmt filled with each spelling, bare first: tag_variants('ACI-4', '[BASE,{}]_') -> ('[BASE,I-004]_', '[BASE,ACI-004]_')."""
    n, old, *tool = spellings(task_id)
    return tuple(dict.fromkeys(fmt.format(s) for s in (old, n, *tool)))


def prefixed_filename_warning(filename: str) -> Optional[str]:
    """Warning text if a filename carries a prefixed tag ([ACF-...] / [AUTO,ACF-...]), else None."""
    if re.search(r'\[(?:[A-Z]+,)?AC[FIT]-', filename):
        return (f"{filename}: use the bare tag in filenames ([{legacy(filename_task(filename) or 'F-NNN')}]_...). "
                "[ACF- sorts before [AUTO,/[BASE, files, so this file applies before the rows it overrides.")
    return None
