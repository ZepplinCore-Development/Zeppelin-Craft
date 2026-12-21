"""Read the client's Logs/CataRenderPerf.log (hdCataRenderPerf 1, F-223A / I-480 / ACI-475).

The client writes one block per ~2 s window:
  <date> <time> renderer=... fps=.. frame_ms avg=.. | cpu_ms world=.. scene=.. outside_world=.. | gpu_ms avg=..
  gpu_stages_ms Name=ms ...            GPU time of each Vulkan effect stage
  outside_ms ui_update=.. ui_draw=.. present_wait=.. other=..
  addons_ms total=.. <addon>=..        only with scriptProfile 1
  window_ms=.. scenes=N
  <stage> ms/scene=.. max_call_ms=.. calls=..   CPU scopes; nested scopes are INCLUSIVE (shadows holds shadowGather...)
  wmoDefs=.. ... shadowM2Batches2=..   counters: totals over the window (divide by scenes)

Traps:
- present_wait includes VSync and the maxFPS wait: with VSync on, frame_ms snaps to refresh steps, so a setting's
  "cost" in frame time can be a whole step (14 ms) while the CPU/GPU work moved 1 ms. Compare cpu/gpu numbers.
- Log times are the player's local clock (Nasus F-219 slots: AWST = UTC+8). Marks files written with `date -u`
  need --marks-offset 8.
- shadowBand0 also times the character-shadow map and the player-area map (CShadowCache draws them through the
  same callback with band 0), so it shows 2-3 draws per frame; its casters per draw are an average of the three.
- calls of shadowBand0..2 = bands actually redrawn in the window; hdShadowWorldUpdate 0 redraws the far bands on
  a rota, so their calls are below the scene count.
"""
import re
import statistics as st

_HEAD = re.compile(r'^\d{4}-\d\d-\d\d (\d\d):(\d\d):(\d\d(?:\.\d+)?) renderer=')
_STAGE = re.compile(r'^(\w+) ms/scene=([0-9.]+) max_call_ms=([0-9.]+) calls=(\d+)')
_COUNTERS = re.compile(r'^wmoDefs=')

SHADOW_STAGES = ('shadowGather', 'shadowQueryWmo', 'shadowQueryTerrain', 'shadowBand0', 'shadowBand1', 'shadowBand2',
                 'shadowDrawWmo', 'shadowDrawM2', 'shadowBillboards', 'shadowCapture')


def parse(path):
    """-> list of windows: {t: seconds of day, scenes, head: {...}, stages: {name: (ms, calls)}, counters, outside, gpu}"""
    wins, w = [], None
    for line in open(path, errors='replace'):
        line = line.rstrip('\n')
        m = _HEAD.match(line)
        if m:
            w = {'t': int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), 'scenes': 0, 'head': {}, 'stages': {},
                 'counters': {}, 'outside': {}, 'gpu': {}}
            wins.append(w)
            for k, v in (('fps', r'fps=([0-9.]+)'), ('frame', r'frame_ms avg=([0-9.]+)'),
                         ('cpu_world', r'cpu_ms world=([0-9.]+)'), ('gpu', r'gpu_ms avg=([0-9.]+)')):
                mm = re.search(v, line)
                if mm:
                    w['head'][k] = float(mm[1])
            continue
        if w is None:
            continue
        if line.startswith('window_ms='):
            mm = re.search(r'scenes=(\d+)', line)
            w['scenes'] = int(mm[1]) if mm else 0
        elif line.startswith('gpu_stages_ms '):
            w['gpu'] = {k: float(v) for k, v in re.findall(r'([\w.]+)=([0-9.]+)', line.split('(GPU')[0])}
        elif line.startswith('outside_ms '):
            w['outside'] = {k: float(v) for k, v in re.findall(r'(\w+)=([0-9.]+)', line.split('(')[0])}
        elif _COUNTERS.match(line):
            w['counters'] = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line)}
        else:
            m = _STAGE.match(line)
            if m:
                w['stages'][m[1]] = (float(m[2]), int(m[4]))
    return [w for w in wins if w['scenes']]


def load_marks(path, offset_h=0.0):
    """marks.txt lines 'HH:MM:SS label' -> [(seconds, label)], shifted by offset_h hours."""
    out = []
    for line in open(path):
        p = line.split()
        if len(p) < 2:
            continue
        h, m, s = p[0].split(':')
        out.append(((int(h) * 3600 + int(m) * 60 + float(s) + offset_h * 3600) % 86400, ' '.join(p[1:])))
    return out


def group(wins, marks=None, settle=6.0):
    """-> {label: [windows]}; without marks one group 'all'. Windows within `settle` s after a mark are dropped."""
    if not marks:
        return {'all': wins}
    out = {}
    for w in wins:
        for i, (t, label) in enumerate(marks):
            nxt = marks[i + 1][0] if i + 1 < len(marks) else None
            if w['t'] >= t + settle and (nxt is None or w['t'] < nxt):
                if label != 'end':
                    out.setdefault(label, []).append(w)
                break
    return out


def _med(vals):
    return st.median(vals) if vals else 0.0


def summary(wins):
    """Median per-frame numbers of one group: head, stages (ms/scene), shadow breakdown with per-band casters."""
    s = {'windows': len(wins), 'head': {}, 'stages': {}, 'outside': {}, 'gpu': {}, 'bands': []}
    for k in ('fps', 'frame', 'cpu_world', 'gpu'):
        s['head'][k] = _med([w['head'][k] for w in wins if k in w['head']])
    names = {n for w in wins for n in w['stages']}
    for n in names:
        s['stages'][n] = _med([w['stages'][n][0] for w in wins if n in w['stages']])
    for n in {n for w in wins for n in w['outside']}:
        s['outside'][n] = _med([w['outside'][n] for w in wins if n in w['outside']])
    for n in {n for w in wins for n in w['gpu']}:
        s['gpu'][n] = _med([w['gpu'][n] for w in wins if n in w['gpu']])
    for b in range(3):
        calls = [w['stages'].get(f'shadowBand{b}', (0, 0))[1] for w in wins]
        draws = [c / w['scenes'] for c, w in zip(calls, wins)]                       # bands redrawn per frame
        groups = [w['counters'].get(f'shadowWmoGroups{b}', 0) / c for c, w in zip(calls, wins) if c]
        batches = [w['counters'].get(f'shadowM2Batches{b}', 0) / c for c, w in zip(calls, wins) if c]
        ms_draw = [w['stages'][f'shadowBand{b}'][0] * w['scenes'] / c
                   for c, w in zip(calls, wins) if c and f'shadowBand{b}' in w['stages']]
        s['bands'].append({'per_frame': _med(draws), 'ms_per_frame': s['stages'].get(f'shadowBand{b}', 0.0),
                           'ms_per_draw': _med(ms_draw), 'wmo_groups': _med(groups), 'm2_batches': _med(batches)})
    return s


def render(label, s, top=18):
    st_ = s['stages']
    h = s['head']
    lines = [f'== {label}: {s["windows"]} windows  fps {h["fps"]:.1f}  frame {h["frame"]:.2f} ms  '
             f'cpu world {h["cpu_world"]:.2f} ms  gpu {h["gpu"]:.2f} ms  present_wait {s["outside"].get("present_wait", 0):.2f} ms']
    sh = st_.get('shadows')
    if sh is not None:
        lines.append(f'  shadows {sh:.2f} ms/frame (CPU)')
        if 'shadowGather' in st_:
            bands = sum(st_.get(f'shadowBand{b}', 0) for b in range(3))
            parts = [('M2 caster gather (entities -> band lists)', st_.get('shadowGather', 0)),
                     ('map object caster query', st_.get('shadowQueryWmo', 0)),
                     ('terrain caster query', st_.get('shadowQueryTerrain', 0)),
                     ('band draws (below)', bands),
                     ('PCSS map copy (Vulkan)', st_.get('shadowCapture', 0))]
            rest = sh - sum(p[1] for p in parts)
            parts.append(('other (cache update, matrices, frustums)', rest))
            for n, v in parts:
                lines.append(f'    {v:6.2f}  {n}')
            lines.append(f'      inside the band draws: map object groups {st_.get("shadowDrawWmo", 0):.2f}, '
                         f'M2 batches {st_.get("shadowDrawM2", 0):.2f}, sun billboards {st_.get("shadowBillboards", 0):.2f}')
            for b, bd in enumerate(s['bands']):
                name = 'band 0 + char/player maps' if b == 0 else f'band {b}'
                lines.append(f'      {name}: {bd["ms_per_frame"]:5.2f} ms/frame, redrawn {bd["per_frame"]:.2f}x/frame, '
                             f'{bd["ms_per_draw"]:5.2f} ms per draw, casters per draw: {bd["wmo_groups"]:.0f} map object groups, '
                             f'{bd["m2_batches"]:.0f} M2 batches')
        else:
            lines.append('    (no shadow breakdown in this log: client older than v6F)')
    skip = set(SHADOW_STAGES) | {'frame', 'loopPaint', 'uiRender', 'worldFrame', 'render', 'worldRender'}
    lines.append('  largest CPU scopes (ms/frame, inclusive; nested scopes overlap):')
    for n, v in sorted(((n, v) for n, v in st_.items() if n not in skip), key=lambda x: -x[1])[:top]:
        lines.append(f'    {v:6.2f}  {n}')
    if s['gpu']:
        g = sorted(s['gpu'].items(), key=lambda x: -x[1])[:8]
        lines.append('  GPU stages: ' + '  '.join(f'{n} {v:.2f}' for n, v in g))
    return '\n'.join(lines)
