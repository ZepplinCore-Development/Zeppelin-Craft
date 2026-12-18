"""What a creature actually does in a fight, read from its live scripts (ACF-248 Encounter Journal, ACI-561).

boss_abilities(db, entries) -> {entry: [Ability]} for each creature entry, from three sources:

  SmartAI  smart_scripts source_type 0 rows of the entry, plus the action lists it runs (CALL_TIMED_ACTIONLIST,
           CALL_RANDOM_(RANGE_)TIMED_ACTIONLIST, and the entry*100+n lists): every CAST / SELF_CAST / CROSS_CAST /
           INVOKER_CAST action. The event that fires it becomes `when` ("every 15-21 sec", "at 50% health", "on death").
  C++      the file that registers the ScriptName; only the class/struct of that script (a file can hold several
           bosses), only SPELL_x identifiers or literal ids inside cast calls (CastSpell, DoCast*, AddAura,
           CastCustomSpell), resolved from the enums of that file and the headers it includes with quotes.
  auras    creature_template_addon.auras (passives such as Thrash, Nimble Reflexes): source 'aura'.

Difficulty entries (difficulty_entry_N) run the BASE entry's AI, so pass base entries.

NOT a source: creature_template_spell. It is the action bar a player gets when charming / riding the creature, not
what its AI casts (Mr. Smite lists Thrash + Nimble Reflexes there; his script casts Smite Stomp + Smite Slam).

Limits: spells cast by the creature's summons are not followed; ALE (Lua) scripts are not read; C++ spells that
come only from a header outside the quoted includes are missed.
"""
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

CORE = Path('/workspace/project/Zeppelin-Core')
SCRIPT_DIRS = [CORE / 'src' / 'server' / 'scripts', CORE / 'modules']
CAST_ACTIONS = (11, 85, 86, 134)          # CAST, SELF_CAST, CROSS_CAST, INVOKER_CAST
CAST_CALL = re.compile(r'\b(?:CastSpell|CastCustomSpell|DoCast\w*|AddAura)\s*\(([^;]*?)\)\s*;', re.S)
SPELL_IDENT = re.compile(r'\b(SPELL_\w+)\b')
ENUM_VALUE = re.compile(r'\b(SPELL_\w+)\s*=\s*(\d+)\b')
LITERAL_ID = re.compile(r'(?:^|[,(]\s*)(\d{3,7})\s*(?:[,)]|$)')


@dataclass
class Ability:
    spell: int
    source: str                     # 'sai' | 'cpp' | 'aura'
    when: List[str] = field(default_factory=list)
    order: int = 0                  # first appearance in the script
    diffs: Optional[Set[int]] = None   # difficulties it is used on (None = all): SmartAI event_flags 0x02..0x10


def _secs(ms: int) -> str:
    s = ms / 1000
    return f"{s:g}"


def _sai_when(r: dict) -> Optional[str]:
    """Human text for a SmartAI event row (None = say nothing)."""
    ev, p = r['event_type'], [r[f'event_param{k}'] for k in range(1, 5)]
    if ev == 0:                                     # UPDATE_IC: initial min/max, repeat min/max
        if p[2] or p[3]:
            rep = _secs(p[2]) if p[2] == p[3] else f"{_secs(p[2])}-{_secs(p[3])}"
            return f"every {rep} sec"
        return 'once in combat'
    if ev == 1:
        return 'out of combat'
    if ev in (2, 12):                               # HEALTH_PCT / TARGET_HEALTH_PCT min max
        who = '' if ev == 2 else "target's "
        txt = (f"below {p[1]}% {who}health" if p[0] == 0 else
               f"at {p[0]}-{p[1]}% {who}health" if p[0] != p[1] else f"at {p[0]}% {who}health")
        if p[2] or p[3]:
            txt += f", every {_secs(p[2]) if p[2] == p[3] else _secs(p[2]) + '-' + _secs(p[3])} sec"
        return txt
    if ev == 4:
        return 'on pull'
    if ev == 6:
        return 'on death'
    if ev == 9:                                     # RANGE min max
        return f"on targets within {p[1]} yd" if p[1] else None
    if ev == 13:
        return 'when a target casts'
    if ev == 14:
        return 'when an ally is hurt'
    if ev == 16:
        return 'when the buff fades'
    if ev == 25:
        return 'on reset'
    if ev in (37, 63):
        return None                                 # AI init / just created: setup
    if ev == 61:
        return None                                 # LINK: inherits the previous row's event
    return None


def _sai(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    ids = ','.join(map(str, sorted(entries)))
    rows = db.w("SELECT entryorguid, id, link, event_type, event_flags, event_param1, event_param2, event_param3, event_param4, "
                "action_type, action_param1, action_param2, action_param3, action_param4, action_param5, "
                f"action_param6 FROM smart_scripts WHERE source_type = 0 AND entryorguid IN ({ids}) "
                "ORDER BY entryorguid, id")
    by_entry = defaultdict(list)
    for r in rows:
        by_entry[r['entryorguid']].append(r)
    lists_of = defaultdict(dict)                    # entry -> list id -> when of the calling row
    for e, rs in by_entry.items():
        when_of = {}
        for r in rs:
            w = _sai_when(r)
            if r['event_type'] == 61:               # linked row: the event of the row that links to it
                w = next((when_of[x['id']] for x in rs if x['link'] == r['id'] and x['id'] in when_of), w)
            when_of[r['id']] = w
            a = r['action_type']
            ds = _diffs(r['event_flags'])
            if a in CAST_ACTIONS and r['action_param1']:
                _add(out[e], r['action_param1'], 'sai', w, ds)
            elif a == 80:
                lists_of[e][r['action_param1']] = (w, ds)
            elif a in (87, 88):
                ps = [r[f'action_param{k}'] for k in range(1, 7)]
                for x in (ps if a == 87 else range(ps[0], ps[1] + 1)):
                    if x:
                        lists_of[e][x] = (w, ds)
    want = {x for v in lists_of.values() for x in v}
    if not want:
        return
    for r in db.w("SELECT entryorguid, action_type, action_param1 FROM smart_scripts WHERE source_type = 9 AND "
                  f"entryorguid IN ({','.join(map(str, sorted(want)))}) ORDER BY entryorguid, id"):
        if r['action_type'] in CAST_ACTIONS and r['action_param1']:
            for e, ls in lists_of.items():
                if r['entryorguid'] in ls:
                    w, ds = ls[r['entryorguid']]
                    _add(out[e], r['action_param1'], 'sai', w, ds)


def _diffs(flags: int) -> Optional[Set[int]]:
    """SmartAI event_flags difficulty bits 0x02/0x04/0x08/0x10 = difficulty 0..3; none set = every difficulty."""
    ds = {d for d in range(4) if flags & (2 << d)}
    return ds or None


def _add(d: Dict[int, Ability], spell: int, source: str, when: Optional[str], diffs: Optional[Set[int]] = None):
    a = d.get(spell)
    if not a:
        a = d[spell] = Ability(spell, source, order=len(d), diffs=set(diffs) if diffs else None)
    elif a.diffs is not None:
        a.diffs = None if diffs is None else a.diffs | diffs
    if when and when not in a.when:
        a.when.append(when)


_FILES: Optional[List[Path]] = None


def _all_files() -> List[Path]:
    global _FILES
    if _FILES is None:
        _FILES = [f for root in SCRIPT_DIRS for f in root.rglob('*.cpp')
                  if 'script_loader' not in f.name and 'ScriptLoader' not in f.name]
    return _FILES


def _includes(f: Path, txt: str) -> List[Path]:
    out = []
    for inc in re.findall(r'#include\s+"([^"]+)"', txt):
        p = f.parent / inc
        if p.exists():
            out.append(p)
    return out


def _script_region(txt: str, name: str) -> Optional[str]:
    """The source of script `name`: its class/struct (name or nameAI, or the class whose constructor passes
    CreatureScript("name")) up to the next top-level class/struct; a nameAI struct right after it is included."""
    top = re.compile(r'^(?:class|struct)\s+(\w+)', re.M)
    m = re.search(r'^(?:class|struct)\s+' + re.escape(name) + r'(?:AI)?\b', txt, re.M)
    if m:
        start = m.start()
    else:
        m2 = re.search(r'CreatureScript\s*\(\s*"' + re.escape(name) + r'"\s*\)', txt)
        if not m2:
            return None
        heads = [h.start() for h in top.finditer(txt, 0, m2.start())]
        if not heads:
            return None
        start = heads[-1]
    nxt = top.search(txt, start + 1)
    end = nxt.start() if nxt else len(txt)
    if nxt and nxt.group(1) == name + 'AI':
        nxt2 = top.search(txt, nxt.end())
        end = nxt2.start() if nxt2 else len(txt)
    return txt[start:end]


DURATION = r'(\d+(?:\.\d+)?)\s*(ms|s|min)?\b(?:\s*\*\s*IN_MILLISECONDS)?'


def _ms(num: str, unit: Optional[str], tail: str) -> float:
    v = float(num)
    if unit == 's' or 'IN_MILLISECONDS' in tail:
        return v * 1000
    if unit == 'min':
        return v * 60000
    return v


def _cpp_when(region: str, pos: int) -> Optional[str]:
    """Timing of a cast inside an EventMap switch: the `case EVENT_X:` block holding it -> 'at N% health' from a
    HealthBelowPct(N) test there, 'every T sec' from ScheduleEvent / Repeat of the same event in the block."""
    head = region.rfind('case ', 0, pos)
    if head < 0 or region.rfind('switch', 0, pos) > head:
        return None
    m = re.match(r'case\s+(\w+)\s*:', region[head:])
    if not m:
        return None
    ev = m.group(1)
    nxt = re.compile(r'\bcase\s+\w+\s*:|\bdefault\s*:').search(region, head + m.end())
    block = region[head: nxt.start() if nxt else len(region)]
    parts = []
    hp = re.search(r'HealthBelowPct(?:Damaged)?\s*\(\s*(\d+)', block)
    rs = re.search(r'ScheduleEvent\s*\(\s*' + re.escape(ev) + r'\s*,\s*' + DURATION + r'(?:\s*,\s*' + DURATION + r')?', block)
    rp = re.search(r'\bRepeat\s*\(\s*' + DURATION + r'(?:\s*,\s*' + DURATION + r')?', block)
    for r in (rs, rp):
        if r:
            g = r.groups()
            lo = _ms(g[0], g[1], r.group(0))
            hi = _ms(g[2], g[3], r.group(0)) if g[2] else lo
            if lo >= 1000:
                parts.append(f"every {_secs(lo)} sec" if lo == hi else f"every {_secs(lo)}-{_secs(hi)} sec")
            break
    if hp:   # a health gate on a repeating event = below; on a one-off check = at
        parts.insert(0, f"{'below' if parts else 'at'} {hp.group(1)}% health")
    return ', '.join(parts) or None


def _cpp(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    ids = ','.join(map(str, sorted(entries)))
    names = {r['entry']: r['ScriptName'] for r in
             db.w(f"SELECT entry, ScriptName FROM creature_template WHERE entry IN ({ids}) AND ScriptName <> ''")}
    if not names:
        return
    pat = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, set(names.values())))) + r')\b')
    where = defaultdict(list)
    for f in _all_files():
        txt = f.read_text(errors='ignore')
        for n in set(pat.findall(txt)):
            where[n].append((f, txt))
    for e, n in names.items():
        for f, txt in where.get(n, []):
            region = _script_region(txt, n)
            if region is None:
                continue
            enums = {k: int(v) for k, v in ENUM_VALUE.findall(txt)}
            for h in _includes(f, txt):
                enums.update({k: int(v) for k, v in ENUM_VALUE.findall(h.read_text(errors='ignore'))})
            for call in CAST_CALL.finditer(region):
                args = call.group(1)
                when = _cpp_when(region, call.start())
                for ident in SPELL_IDENT.findall(args):
                    if ident in enums:
                        _add(out[e], enums[ident], 'cpp', when)
                for lit in LITERAL_ID.findall(args):
                    _add(out[e], int(lit), 'cpp', when)


def _auras(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    ids = ','.join(map(str, sorted(entries)))
    for r in db.w(f"SELECT entry, auras FROM creature_template_addon WHERE entry IN ({ids}) AND auras <> ''"):
        for x in (r['auras'] or '').split():
            if x.isdigit():
                _add(out[r['entry']], int(x), 'aura', 'passive')


def boss_abilities(db, entries) -> Dict[int, List[Ability]]:
    entries = {e for e in entries if e}
    out: Dict[int, Dict[int, Ability]] = defaultdict(dict)
    if entries:
        _sai(db, entries, out)
        _cpp(db, entries, out)
        _auras(db, entries, out)
    return {e: sorted(d.values(), key=lambda a: a.order) for e, d in out.items()}


def absent_difficulties(db, entries) -> Dict[int, Set[int]]:
    """Difficulties a creature despawns itself on at spawn (SmartAI AI_INIT / JUST_CREATED / RESPAWN ->
    FORCE_DESPAWN limited by event_flags): Miner Johnson exists on Heroic and Mythic only."""
    entries = {e for e in entries if e}
    out: Dict[int, Set[int]] = defaultdict(set)
    if entries:
        for r in db.w("SELECT entryorguid, event_flags FROM smart_scripts WHERE source_type = 0 AND event_type IN "
                      f"(11, 37, 63) AND action_type = 41 AND entryorguid IN ({','.join(map(str, sorted(entries)))})"):
            out[r['entryorguid']] |= _diffs(r['event_flags']) or {0, 1, 2, 3}
    return dict(out)
