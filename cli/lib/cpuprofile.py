"""Symbolise the client's Logs/CpuProfile.log (hdCpuProfile 1 ... 0, I-480 / F-223A) against the build's linker map.

Dump format: line 1 'cpuprofile 1 exe_base=.. exe_size=.. samples=.. failed=.. seconds=.. callers=..', then one line per
distinct stack: '<count> <ip> <caller1> ...' in hex. The map is the lld -Map output of the SAME build
(wowdecomp-build/WowClient64.map is overwritten by every build: copy it next to the exe you test).

Traps:
- Samples outside the exe (driver, Wine, the system) have callers recovered by stack scan: the first in-exe caller is
  right, deeper ones may be stale return addresses.
- --skip drops samples with NAME anywhere in the chain (e.g. FlushRings / present = waiting, not working).
"""
import bisect
import collections
import re

OUTSIDE = 'outside the exe (system / driver)'


def load_map(path):
    syms = []
    for line in open(path, errors='replace'):
        m = re.match(r'^\s*([0-9a-f]+)\s+([0-9a-f]+)\s+(\d+) {17}(\S.*)$', line)
        if m:
            syms.append((int(m.group(1), 16), m.group(4).strip()))
    syms.sort()
    return syms


def analyse(log, mapfile, skip=None, under=None):
    syms = load_map(mapfile)
    keys = [s[0] for s in syms]
    lines = open(log).read().replace('\r', '').split('\n')
    head = dict(re.findall(r'(\w+)=([0-9a-f.]+)', lines[0]))
    base, size = int(head['exe_base'], 16), int(head['exe_size'], 16)
    rebase = 0x140000000 if keys and keys[-1] >= 0x140000000 else 0

    def name(a):
        if not (base <= a < base + size):
            return OUTSIDE
        i = bisect.bisect_right(keys, a - base + rebase) - 1
        return syms[i][1][:110] if i >= 0 else hex(a)

    out = {'head': head, 'skipped': 0, 'self': collections.Counter(), 'incl': collections.Counter(),
           'outside_by_caller': collections.Counter(), 'under_total': 0, 'under_child': collections.Counter(),
           'under_self': collections.Counter()}
    for line in lines[1:]:
        p = line.split()
        if len(p) < 2:
            continue
        c = int(p[0])
        names = [name(int(x, 16)) for x in p[1:]]
        if skip and any(skip in n for n in names):
            out['skipped'] += c
            continue
        out['self'][names[0]] += c
        for n in set(names):
            out['incl'][n] += c
        if names[0] == OUTSIDE and len(names) > 1:
            out['outside_by_caller'][names[1]] += c
        if under:
            idx = [k for k, n in enumerate(names) if under in n]
            if idx:
                k = idx[0]
                out['under_total'] += c
                out['under_child'][names[k - 1] if k > 0 else '(self)'] += c
                out['under_self'][names[0]] += c
    out['total'] = int(head['samples']) - out['skipped']
    return out


def render(r, top=40, under=None):
    t = max(r['total'], 1)
    h = r['head']
    pct = lambda c: f'{100 * c / t:6.2f}'
    lines = [f"samples {h.get('samples')}, {h.get('seconds')} s, failed {h.get('failed')}, skipped {r['skipped']}",
             '--- self % (the function the main thread was in)']
    lines += [f'{pct(c)}  {n}' for n, c in r['self'].most_common(top)]
    lines.append('--- inclusive % (anywhere in the caller chain)')
    lines += [f'{pct(c)}  {n}' for n, c in r['incl'].most_common(top)]
    lines.append('--- outside the exe, by nearest caller %')
    lines += [f'{pct(c)}  {n}' for n, c in r['outside_by_caller'].most_common(25)]
    if under:
        lines.append(f"--- under {under}: {100 * r['under_total'] / t:.2f}% of samples; by direct child")
        lines += [f'{pct(c)}  {n}' for n, c in r['under_child'].most_common(25)]
        lines.append('--- under it, by the function running (self)')
        lines += [f'{pct(c)}  {n}' for n, c in r['under_self'].most_common(25)]
    return '\n'.join(lines)
