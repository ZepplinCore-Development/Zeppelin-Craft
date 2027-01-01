"""ACF-007: compare the Encounter Journal data in the shipped PATCH-A with what journal.build() makes from the live
databases now. Read-only: nothing is written into a zpak or a patch.

Both sides are the Lua text of ZepJournalData.lua, parsed here and compared by meaning, not by line:
  * encounters are found through their instance (enc = indices), so one new boss does not shift every later one;
  * loot pool numbers are matched by the items they hold before they are compared;
  * what is inside a cache item is compared per class, like a boss's loot per difficulty;
  * item names / quality / icons live in one shared table, so a changed item is one line that names its bosses.
Anything that differs but fits no rule still gets an "other difference" line: silence means the data is the same.
"""
from __future__ import annotations

import re
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

from lib.journal_caches import CLASSES

MPQ_FILE = 'INTERFACE\\FRAMEXML\\ZEPJOURNALDATA.LUA'
ITEM_FIELDS = ('name', 'quality', 'icon', 'slot', 'class', 'subclass', 'allowed classes', 'item level')
ENC_FIELDS = ('creature', 'level', 'trash', 'optional', 'only', 'quests')
INST_FIELDS = ('name', 'mname', 'exp', 'raid', 'tex', 'diffs', 'lore', 'dmap', 'floors', 'art', 'cont')
LONG = {'lore', 'diffs'}

_TOK = re.compile(r'\s+|--[^\n]*|(?P<str>"(?:[^"\\]|\\.)*")|(?P<num>-?\d+(?:\.\d+)?(?:e[-+]?\d+)?)|(?P<id>[A-Za-z_]\w*)|(?P<p>[{}\[\]=,;])',
                  re.S)
_ESC = {'n': '\n'}


def parse(text: str) -> dict:
    """The generated file's subset of Lua: global = table; tables become a list (positional only) or a dict."""
    toks, pos = [], 0
    while pos < len(text):
        m = _TOK.match(text, pos)
        if not m:
            raise ValueError(f'ZepJournalData.lua: cannot read {text[pos:pos + 40]!r}')
        pos = m.end()
        if m.lastgroup:
            toks.append((m.lastgroup, m.group(m.lastgroup)))
    toks.append(('end', ''))
    i = 0

    def expect(p):
        nonlocal i
        if toks[i] != ('p', p):
            raise ValueError(f'ZepJournalData.lua: expected {p!r}, found {toks[i][1]!r}')
        i += 1

    def value():
        nonlocal i
        kind, t = toks[i]
        i += 1
        if kind == 'str':
            return re.sub(r'\\(.)', lambda m: _ESC.get(m.group(1), m.group(1)), t[1:-1], flags=re.S)
        if kind == 'num':
            return float(t) if '.' in t or 'e' in t else int(t)
        if kind == 'id' and t in ('true', 'false', 'nil'):
            return {'true': True, 'false': False, 'nil': None}[t]
        if (kind, t) != ('p', '{'):
            raise ValueError(f'ZepJournalData.lua: unexpected {t!r}')
        arr, keyed = [], {}
        while toks[i] != ('p', '}'):
            if toks[i] == ('p', '['):
                i += 1
                k = value()
                expect(']')
                expect('=')
                keyed[k] = value()
            elif toks[i][0] == 'id' and toks[i + 1] == ('p', '='):
                k = toks[i][1]
                i += 2
                keyed[k] = value()
            else:
                arr.append(value())
            if toks[i] in (('p', ','), ('p', ';')):
                i += 1
        i += 1
        if keyed:
            keyed.update(enumerate(arr, 1))
            return keyed
        return arr

    out = {}
    while toks[i][0] != 'end':
        if toks[i] == ('p', ';'):
            i += 1
            continue
        name = toks[i][1]
        i += 1
        expect('=')
        out[name] = value()
    for need in ('ZepJournalData', 'ZepJournalItems'):
        if need not in out:
            raise ValueError(f'not a ZepJournalData.lua: no {need}')
    return out


def shipped_text(mpq: Path) -> str:
    """ZepJournalData.lua out of a built PATCH-A."""
    from commands.mpq import run_mpqcli
    if not mpq.is_file():
        raise FileNotFoundError(f'no such patch: {mpq}')
    with tempfile.TemporaryDirectory() as tmp:
        r = run_mpqcli(['extract', str(mpq), '-o', tmp, '-f', MPQ_FILE], capture_output=True)
        got = [p for p in Path(tmp).rglob('*') if p.is_file()]
        if not got:
            raise FileNotFoundError(f'{MPQ_FILE} not read from {mpq} (is a build writing it?): '
                                    f'{(r.stderr or r.stdout).strip()[:200]}')
        return got[0].read_text(encoding='utf-8')


def _map(v) -> dict:
    return v if isinstance(v, dict) else {}


def _short(v) -> str:
    s = 'none' if v is None or v == [] else str(v)
    return s if len(s) <= 60 else s[:57] + '...'


def _pair(old: list, new: list, keys) -> Tuple[List[tuple], list, list]:
    """Pair two lists by the first key function that agrees, best key first. Returns (pairs, only old, only new)."""
    pairs, old, new = [], list(enumerate(old)), list(enumerate(new))
    for key in keys:
        pool = defaultdict(list)
        for n in new:
            k = key(n[1])
            if k is not None:
                pool[k].append(n)
        rest = []
        for o in old:
            k = key(o[1])
            if k is not None and pool.get(k):
                n = pool[k].pop(0)
                new.remove(n)
                pairs.append((o, n))
            else:
                rest.append(o)
        old = rest
    return pairs, old, new


def _rows(flat) -> List[tuple]:
    flat = flat or []
    return [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]


def _loot(old: dict, new: dict, items_old: dict, items_new: dict, labels: Dict[int, str]) -> List[str]:
    out = []
    lo, ln = _map(old.get('loot')), _map(new.get('loot'))
    po, pn = _map(old.get('picks')), _map(new.get('picks'))

    def nm(i):
        it = items_new.get(i) or items_old.get(i)
        return f'{it[0] if it else "?"} ({i})'

    for d in sorted(set(lo) | set(ln)):
        a, b = _rows(lo.get(d)), _rows(ln.get(d))
        if a == b and _map(po).get(d) == _map(pn).get(d):
            continue
        lab, start = labels.get(d, f'difficulty {d}'), len(out)
        members_a, members_b = defaultdict(set), defaultdict(set)
        for rows, mem in ((a, members_a), (b, members_b)):
            for i, _, g in rows:
                if g:
                    mem[g].add(i)
        same_pool, taken = {0: 0}, set()       # old pool number -> new pool number, by shared items
        for n, ga, gb in sorted(((len(x & y), ga, gb) for ga, x in members_a.items() for gb, y in members_b.items()
                                 if x & y), key=lambda t: (-t[0], t[1], t[2])):
            if ga not in same_pool and gb not in taken:
                same_pool[ga] = gb
                taken.add(gb)
        pairs, gone, added = _pair(a, b, (lambda r: r, lambda r: (r[0], r[2]), lambda r: r[0]))
        for _, (i, p, _g) in added:
            out.append(f'loot {lab}: + {nm(i)} {p / 10:g}%')
        for _, (i, p, _g) in gone:
            out.append(f'loot {lab}: - {nm(i)} {p / 10:g}%')
        for (_, (i, p, g)), (_, (_, p2, g2)) in sorted(pairs):
            if p != p2:
                out.append(f'loot {lab}: {nm(i)} {p / 10:g}% -> {p2 / 10:g}%')
            if same_pool.get(g) != g2:
                out.append(f"loot {lab}: {nm(i)} {'moved to another loot pool' if g2 else 'left its loot pool, now rolls alone'}")
        ka, kb = _map(po).get(d) or [], _map(pn).get(d) or []
        for ga, gb in sorted(same_pool.items()):
            x = ka[ga - 1] if 0 < ga <= len(ka) else None
            y = kb[gb - 1] if 0 < gb <= len(kb) else None
            if x != y:
                out.append(f'loot {lab}: pool with {nm(min(members_a[ga]))} drops {_short(x)} -> {_short(y)}')
        if len(out) == start:
            out.append(f'loot {lab}: order or pool numbering changed')
    return out


def _sections(old: list, new: list) -> List[str]:
    if old == new:
        return []
    out = []
    pairs, gone, added = _pair(old, new, (lambda s: repr(s), lambda s: (s[1], s[2], s[5]), lambda s: (s[1], s[2]),
                                          lambda s: s[5] or None))
    out += [f'ability: + {s[2]}' for _, s in added] + [f'ability: - {s[2]}' for _, s in gone]
    for (_, s), (_, t) in sorted(pairs, key=lambda p: p[0][0]):
        if s != t:
            what = [n for k, n in ((2, 'name'), (3, 'text'), (4, 'icon'), (5, 'spell'), (6, 'timing'))
                    if (s[k] if len(s) > k else '') != (t[k] if len(t) > k else '')]
            out.append(f"ability: {t[2]} {', '.join(what) or 'difficulties or place'} changed")
    return out or ['ability: order changed']


def _encounter(old: dict, new: dict, items_old, items_new, labels) -> List[str]:
    if old == new:
        return []
    out = []
    if old['name'] != new['name']:
        out.append(f"renamed from {old['name']!r}")
    for f in ENC_FIELDS:
        if old.get(f) != new.get(f):
            out.append(f'{f}: {_short(old.get(f))} -> {_short(new.get(f))}')
    out += _loot(old, new, items_old, items_new, labels)
    if old.get('desc') != new.get('desc'):
        out.append('description changed')
    out += _sections(old.get('sections') or [], new.get('sections') or [])
    if old.get('pins') != new.get('pins') or any(old.get(k) != new.get(k) for k in ('mark', 'also')):
        a, b = (len(x.get('pins') or []) // 2 for x in (old, new))
        out.append(f'map: spawn points changed ({a} -> {b})' if a or b else 'map: marker moved')
    if old.get('paths') != new.get('paths'):
        a, b = (len(x.get('paths') or []) for x in (old, new))
        out.append(f'map: patrol route changed ({a} -> {b} route{"" if b == 1 else "s"})')
    return out or ['other difference']


def compare(shipped: str, live: str, only: str = '') -> List[Tuple[str, str, str]]:
    """(instance or zone, boss, difference) rows, shipped -> live. Empty = the same data. only = part of an instance
    or zone name; a changed item counts when one of its bosses is in there."""
    a, b = parse(shipped), parse(live)
    if a == b:
        return []
    da, db_ = a['ZepJournalData'], b['ZepJournalData']
    ia, ib = _map(a['ZepJournalItems']), _map(b['ZepJournalItems'])
    out = []
    pairs, gone, added = _pair(da['instances'], db_['instances'], (
        lambda i: (i['map'], i.get('zone'), i['exp'], i['name']), lambda i: (i['map'], i.get('zone'), i['exp']),
        lambda i: (i['map'], i.get('zone'))))
    out += [(i['name'], '', 'new in the live data (not in the shipped journal)') for _, i in added]
    out += [(i['name'], '', 'in the shipped journal, gone from the live data') for _, i in gone]
    for (_, x), (_, y) in sorted(pairs, key=lambda p: p[1][0]):
        name = y['name']
        labels = {d[0]: d[1] for d in (x['diffs'] + y['diffs'])}
        if y.get('zone'):
            labels = {0: ''}
        for f in INST_FIELDS:
            if x.get(f) != y.get(f):
                out.append((name, '', f'{f} changed' if f in LONG else f'{f}: {_short(x.get(f))} -> {_short(y.get(f))}'))
        ea = [da['encounters'][n - 1] for n in x['enc']]
        eb = [db_['encounters'][n - 1] for n in y['enc']]
        ep, eg, en = _pair(ea, eb, (lambda e: (e['name'], e['creature']), lambda e: e['name'],
                                    lambda e: e['creature'] or None))
        out += [(name, e['name'], 'new in the live data (not in the shipped journal)') for _, e in en]
        out += [(name, e['name'], 'in the shipped journal, gone from the live data') for _, e in eg]
        ep.sort(key=lambda p: p[1][0])
        for (_, e), (_, f) in ep:
            out += [(name, f['name'], re.sub(r'^loot :', 'loot:', l)) for l in _encounter(e, f, ia, ib, labels)]
        order = [o[0] for o, _ in ep]
        if order != sorted(order):
            out.append((name, '', 'boss order changed'))
    drops = defaultdict(list)
    for inst in db_['instances']:
        for n in inst['enc']:
            e = db_['encounters'][n - 1]
            for i in {r[0] for rows in _map(e.get('loot')).values() for r in _rows(rows)}:
                drops[i].append(f"{e['name']} ({inst['name']})")
    ca, cb = _map(a.get('ZepJournalCaches')), _map(b.get('ZepJournalCaches'))
    here = {c for c in set(ca) | set(cb) if not only or any(only.lower() in w.rsplit(' (', 1)[1].lower() for w in drops.get(c, []))}
    for c in sorted(here):
        who = f'{(ib.get(c) or ia.get(c) or ["?"])[0]} ({c})'
        if c not in ca or c not in cb:
            out.append(('Caches', who, 'contents new in the live data (not in the shipped journal)' if c in cb else
                        'contents in the shipped journal, gone from the live data'))
        elif ca[c] != cb[c]:
            out += [('Caches', who, l.replace('loot ', 'inside, ', 1)) for l in _loot(ca[c], cb[c], ia, ib, CLASSES)]
    for c in cb:                                  # a changed item that only a cache holds still names where it is
        for i in {r[0] for rows in _map(cb[c].get('loot')).values() for r in _rows(rows)}:
            drops[i] += [w for w in drops.get(c, []) if w not in drops[i]]
    for i in sorted(set(ia) & set(ib)):
        if ia[i] != ib[i]:
            who = drops.get(i, [])
            if only and not any(only.lower() in w.rsplit(' (', 1)[1].lower() for w in who):
                continue
            what = ', '.join(f'{f} {_short(p)} -> {_short(q)}' for f, p, q in zip(ITEM_FIELDS, ia[i], ib[i]) if p != q)
            out.append(('Items', f'{ib[i][0]} ({i})', f"{what}; dropped by {', '.join(who[:3])}"
                        + (f' and {len(who) - 3} more' if len(who) > 3 else '')))
    if da.get('fold') != db_.get('fold') or da.get('tiers') != db_.get('tiers'):
        out.append(('Journal', '', 'tier or city list changed'))
    out = out or [('Journal', '', 'instance order or another difference')]
    return [r for r in out if r[0] in ('Items', 'Caches') or only.lower() in r[0].lower()] if only else out
