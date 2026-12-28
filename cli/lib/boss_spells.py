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
    heroic: bool = False            # C++: only under IsHeroic() (dungeon: Heroic + Mythic; raid: the heroic modes)


def _secs(ms: int) -> str:
    s = ms / 1000
    return f"{s:g}"


def _rep(lo: int, hi: int) -> Optional[str]:
    """'every 9-14 sec' from a repeat min/max in ms (None when it does not repeat)."""
    if not (lo or hi):
        return None
    return f"every {_secs(lo)} sec" if lo == hi or not hi else f"every {_secs(lo)}-{_secs(hi)} sec"


def _sai_when(r: dict) -> Optional[str]:
    """Human text for a SmartAI event row (None = say nothing)."""
    ev, p = r['event_type'], [r[f'event_param{k}'] for k in range(1, 5)]
    if ev == 0:                                     # UPDATE_IC: initial min/max, repeat min/max
        return _rep(p[2], p[3]) or 'once in combat'
    if ev == 1:
        return 'out of combat'
    if ev in (2, 12):                               # HEALTH_PCT / TARGET_HEALTH_PCT min max
        who = '' if ev == 2 else "target's "
        txt = (f"below {p[1]}% {who}health" if p[0] == 0 else
               f"at {p[0]}-{p[1]}% {who}health" if p[0] != p[1] else f"at {p[0]}% {who}health")
        if p[2] or p[3]:
            txt += f", every {_secs(p[2]) if p[2] == p[3] else _secs(p[2]) + '-' + _secs(p[3])} sec"
        return txt
    if ev in (3, 18):                               # MANA_PCT / TARGET_MANA_PCT min max, repeat min max
        who = '' if ev == 3 else "target's "
        txt = f"below {p[1]}% {who}mana" if p[0] == 0 else f"at {p[0]}-{p[1]}% {who}mana"
        rep = None if r['event_flags'] & 1 else _rep(p[2], p[3])      # flag 1 = fires once per fight
        return txt + (f", {rep}" if rep else '')
    if ev == 4:
        return 'on pull'
    if ev == 6:
        return 'on death'
    if ev in (9, 106):                              # RANGE / AREA_RANGE: min, max, repeatMin, repeatMax
        return _rep(p[2], p[3]) or 'when in range'
    if ev in (13, 105):                             # VICTIM_CASTING (repeat in 1-2) / AREA_CASTING (3-4)
        r = _rep(p[0], p[1]) if ev == 13 else _rep(p[2], p[3])
        return 'interrupts casters' + (f", {r}" if r else '')
    if ev in (23, 16):                              # HAS_AURA (missing) / FRIENDLY_MISSING_BUFF: keeps a buff up
        return 'keeps it up'
    if ev == 74:
        return 'heals hurt allies' + (f", {_rep(p[2], p[3])}" if _rep(p[2], p[3]) else '')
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


def _add(d: Dict[int, Ability], spell: int, source: str, when: Optional[str], diffs: Optional[Set[int]] = None,
         heroic: bool = False):
    a = d.get(spell)
    if not a:
        a = d[spell] = Ability(spell, source, order=len(d), diffs=set(diffs) if diffs else None, heroic=heroic)
    else:
        a.heroic = a.heroic and heroic          # cast outside a heroic block anywhere = every difficulty
        if a.diffs is not None:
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


FUNC_WHEN = {'JustDied': 'on death', 'JustEngagedWith': 'on pull', 'EnterCombat': 'on pull',
             'KilledUnit': 'on killing a player', 'JustReachedHome': None, 'Reset': None}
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
    # BossAI lambda timer: ScheduleTimedEvent(first, [&] { ...cast... }, repeatMin[, repeatMax])
    lam = region.rfind('ScheduleTimedEvent(', 0, pos)
    if lam >= 0 and region.rfind('case ', lam, pos) < 0:
        t = re.compile(r'\}\s*,\s*' + DURATION + r'(?:\s*,\s*' + DURATION + r')?\s*\)').search(region, pos)
        if t and region.find('ScheduleTimedEvent(', lam + 1, t.start()) < 0:
            g = t.groups()
            lo = _ms(g[0], g[1], t.group(0))
            hi = _ms(g[2], g[3], t.group(0)) if g[2] else lo
            return f"every {_secs(lo)} sec" if lo == hi else f"every {_secs(lo)}-{_secs(hi)} sec"
    # old-style countdown: if (_xTimer <= diff) { ...cast...; _xTimer = 7000 | urand(a, b); }
    old = None
    for om in re.finditer(r'if\s*\(\s*(\w+)\s*<=\s*diff\s*\)', region[:pos]):
        old = om
    if old and region.count('{', old.end(), pos) - region.count('}', old.end(), pos) >= 1:
        t = re.compile(r'\b' + re.escape(old.group(1)) + r'\s*=\s*(?:urand\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)|(\d+))').search(region, pos)
        if t and t.start() < region.find('}', pos) + 400:
            lo, hi = (int(t.group(1)), int(t.group(2))) if t.group(1) else (int(t.group(3)), int(t.group(3)))
            if lo >= 1000:
                return f"every {_secs(lo)} sec" if lo == hi else f"every {_secs(lo)}-{_secs(hi)} sec"
    head = region.rfind('case ', 0, pos)
    func = re.compile(r'\b(?:void|bool|uint32)\s+(\w+)\s*\([^;{]*\)\s*(?:override)?\s*\{')
    fn = None
    for fm in func.finditer(region, 0, pos):
        fn = fm
    if fn and fn.start() > head:                  # not inside a switch case of this function
        return FUNC_WHEN.get(fn.group(1))
    if head < 0 or region.rfind('switch', 0, pos) > head:
        return None
    m = re.match(r'case\s+(\w+)\s*:', region[head:])
    if not m:
        return None
    ev = m.group(1)
    nxt = re.compile(r'\bcase\s+\w+\s*:|\bdefault\s*:').search(region, head + m.end())
    block = region[head: nxt.start() if nxt else len(region)]
    parts = []
    hp = (re.search(r'HealthBelowPct(?:Damaged)?\s*\(\s*(\d+)', block) or
          re.search(r'GetHealthPct\s*\(\s*\)\s*<=?\s*(\d+)', block))
    # the LAST reschedule of this event in the block is the real timer; earlier ones are 'busy, retry in 3s'
    pats = [r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(?:' + re.escape(ev) + r'|eventId)\s*,[^;]*?\?\s*' + DURATION,   # ok ? 10s : 500ms
            r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(?:' + re.escape(ev) + r'|eventId)\s*,\s*' + DURATION
            + r'(?:\s*,\s*' + DURATION + r')?',
            r'\bRepeat\s*\(\s*' + DURATION + r'(?:\s*,\s*' + DURATION + r')?']
    # the reschedule that follows the cast is its timer (an earlier one is the 'busy, retry in 3s' path; a later
    # one in another if/else branch belongs to the other spell): first match ending after the cast
    at = pos - head
    hits = sorted((mm.end(), k, mm) for k, pt in enumerate(pats) for mm in re.finditer(pt, block))
    hits = [h for h in hits if h[0] > at] or hits[-1:]
    for _, k, r in hits:
        g = r.groups() + (None, None)
        lo = _ms(g[0], g[1], r.group(0))
        hi = _ms(g[2], g[3], r.group(0)) if (k > 0 and g[2]) else lo
        if lo >= (2000 if hp else 1000):          # a health gate polled every 1 s fires once: no repeat
            parts.append(f"every {_secs(lo)} sec" if lo == hi else f"every {_secs(lo)}-{_secs(hi)} sec")
            break
    if hp:   # a health gate on a repeating event = below; on a one-off check = at
        parts.insert(0, f"{'below' if parts else 'at'} {hp.group(1)}% health")
    return ', '.join(parts) or None


def _heroic(region: str):
    """(spans of `if (IsHeroic())` bodies, events scheduled only inside them)."""
    spans = []
    for m in re.finditer(r'\bif\s*\(\s*(?:me->GetMap\(\)->|instance->)?IsHeroic\(\)\s*\)\s*', region):
        i = m.end()
        if i < len(region) and region[i] == '{':
            depth, j = 0, i
            while j < len(region):
                depth += {'{': 1, '}': -1}.get(region[j], 0)
                if depth == 0:
                    break
                j += 1
            spans.append((i, j))
        else:
            spans.append((i, region.find(';', i) + 1))
    inside = lambda pos: any(a <= pos < b for a, b in spans)
    sched = defaultdict(set)
    for m in re.finditer(r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(\w+)', region):
        sched[m.group(1)].add(inside(m.start()))
    # scheduled only from heroic blocks (rescheduling inside its own case block does not count as 'normal')
    only = set()
    for ev, where in sched.items():
        if True in where:
            normal = [m for m in re.finditer(r'(?:Re[sS]|S)cheduleEvent\s*\(\s*' + re.escape(ev) + r'\b', region)
                      if not inside(m.start()) and _case_of(region, m.start()) != ev]
            if not normal:
                only.add(ev)
    return spans, only


def _case_of(region: str, pos: int) -> Optional[str]:
    head = region.rfind('case ', 0, pos)
    if head < 0 or region.rfind('switch', 0, pos) > head:
        return None
    m = re.match(r'case\s+(\w+)\s*:', region[head:])
    return m.group(1) if m else None


def _in_heroic(region: str, pos: int, spans, only) -> bool:
    return any(a <= pos < b for a, b in spans) or _case_of(region, pos) in only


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
            heroic_spans, heroic_only = _heroic(region)
            for call in CAST_CALL.finditer(region):
                caster = re.search(r'(\w+)\s*->\s*$', region[max(0, call.start() - 40):call.start()])
                if caster and caster.group(1) not in ('me', 'this'):
                    continue                        # another unit casts it (Annhylde's beam on Ingvar)
                args = call.group(1)
                when = _cpp_when(region, call.start())
                hero = _in_heroic(region, call.start(), heroic_spans, heroic_only)
                for ident in SPELL_IDENT.findall(args):
                    if ident in enums:
                        _add(out[e], enums[ident], 'cpp', when, heroic=hero)
                for lit in LITERAL_ID.findall(args):
                    _add(out[e], int(lit), 'cpp', when, heroic=hero)
            # the spell id used as the event id (`case SPELL_HEAL:` + a helper call taking SPELL_HEAL): Moira's heals
            for cm in re.finditer(r'\bcase\s+(SPELL_\w+)\s*:', region):
                ident = cm.group(1)
                nxt = re.compile(r'\bcase\s+\w+\s*:|\bdefault\s*:').search(region, cm.end())
                block = region[cm.end(): nxt.start() if nxt else len(region)]
                if (ident in enums and enums[ident] not in out[e] and
                        re.search(r'\b(?!(?:Re[sS]|S)cheduleEvent\b)\w+\s*\([^;]*\b' + ident + r'\b', block)):
                    _add(out[e], enums[ident], 'cpp', _cpp_when(region, cm.end()),
                         heroic=_in_heroic(region, cm.end(), heroic_spans, heroic_only))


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
    FORCE_DESPAWN limited by event_flags): Miner Johnson exists on Heroic and Mythic only.
    A row with no difficulty flag and event_chance < 100 is a rare's spawn roll (Blind Hunter, 70%), not an absence."""
    entries = {e for e in entries if e}
    out: Dict[int, Set[int]] = defaultdict(set)
    if entries:
        for r in db.w("SELECT entryorguid, event_flags, event_chance FROM smart_scripts WHERE source_type = 0 AND event_type IN "
                      f"(11, 37, 63) AND action_type = 41 AND entryorguid IN ({','.join(map(str, sorted(entries)))})"):
            ds = _diffs(r['event_flags'])
            if ds or r['event_chance'] >= 100:
                out[r['entryorguid']] |= ds or {0, 1, 2, 3}
    return dict(out)


def spell_variants(db) -> Dict[int, List[int]]:
    """What the core casts per difficulty (SpellMgr::GetSpellIdForDifficulty, dungeons and raids only): every
    member spell of a spelldifficulty_dbc row -> [spell on difficulty 0, 1, 2, 3]. Rows without both a difficulty 0
    and 1 spell are ignored (DBCStores.cpp); an empty slot above 1 falls back two steps (5-man Mythic = Normal,
    25H with no entry = 25N)."""
    out = {}
    for r in db.w("SELECT DifficultySpellID_1 a, DifficultySpellID_2 b, DifficultySpellID_3 c, DifficultySpellID_4 d "
                  "FROM spelldifficulty_dbc"):
        v = [r['a'], r['b'], r['c'], r['d']]
        if not (v[0] > 0 and v[1] > 0):
            continue
        eff = [v[0], v[1], v[2] if v[2] > 0 else v[0], v[3] if v[3] > 0 else v[1]]
        for x in v:
            if x > 0:
                out[x] = eff
    return out


def dump(db, collected: dict, name: str) -> List[str]:
    """The raw read of every boss of instances whose name contains `name`, for checking against a hand read of the
    scripts before the map goes into journal_boss_spells.json (`zep build journal --abilities -i NAME`).
    Line per cast: spell id, name, source (sai/cpp/aura), timing, SmartAI difficulty set, HEROIC (IsHeroic())."""
    out, encs = [], collected['encounters']
    for inst in collected['instances']:
        if name.lower() not in inst['name'].lower():
            continue
        out.append(f"##### {inst['name']} map {inst['map']} {[d[1] for d in inst['diffs']]}")
        bosses = [encs[i - 1] for i in inst['enc'] if not encs[i - 1].get('trash')]
        base = {id(e): next((x for _, x in sorted((e.get('cres') or {}).items()) if x), e['creature']) for e in bosses}
        ents = set(base.values()) | {x for e in bosses for x in e.get('group') or []}
        ab = boss_abilities(db, ents)
        ids = {a.spell for v in ab.values() for a in v} or {0}
        nm = {r['id']: r['spell_name_enus'] for r in db.d(
            f"SELECT id, spell_name_enus FROM spell WHERE id IN ({','.join(map(str, ids))})")}
        ct = {r['entry']: r for r in db.w(
            "SELECT entry, name, AIName, ScriptName, difficulty_entry_1 FROM creature_template "
            f"WHERE entry IN ({','.join(map(str, ents or {0}))})")}
        for e in bosses:
            out.append(f"{e['name']}" + (' (optional)' if e.get('optional') else '') + f"  cres={e.get('cres')}")
            for c in (e.get('group') or [base[id(e)]]):
                r = ct.get(c, {})
                out.append(f"  [{c} {r.get('name', '')}: {r.get('AIName') or ''}{r.get('ScriptName') or ''} "
                           f"heroic={r.get('difficulty_entry_1')}]")
                for a in ab.get(c, []):
                    out.append(f"    {a.spell} {nm.get(a.spell)} [{a.source}] {', '.join(a.when) or '-'}"
                               f"{' diffs=' + str(sorted(a.diffs)) if a.diffs else ''}{' HEROIC' if a.heroic else ''}")
    return out

