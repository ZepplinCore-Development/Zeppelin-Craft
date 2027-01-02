"""What a creature actually does in a fight, read from its live scripts (ACF-248 Encounter Journal, ACI-561).

boss_abilities(db, entries) -> {entry: [Ability]} for each creature entry, from three sources:

  SmartAI  smart_scripts source_type 0 rows of the entry, plus the action lists it runs (CALL_TIMED_ACTIONLIST,
           CALL_RANDOM_(RANGE_)TIMED_ACTIONLIST, and the entry*100+n lists): every CAST / SELF_CAST / CROSS_CAST /
           INVOKER_CAST action. The event that fires it becomes `when` ("every 15-21 sec", "at 50% health", "on death").
  C++      the file that registers the ScriptName; only the class/struct of that script (a file can hold several
           bosses), only SPELL_x identifiers or literal ids inside cast calls (CastSpell, DoCast*, AddAura,
           CastCustomSpell), resolved from the enums of that file and the headers it includes with quotes.
  auras    creature_template_addon.auras (passives such as Thrash, Nimble Reflexes): source 'aura'.

Difficulty entries (difficulty_entry_N) run the BASE entry's AI: boss_abilities resolves them itself.

NOT a source: creature_template_spell. It is the action bar a player gets when charming / riding the creature, not
what its AI casts (Mr. Smite lists Thrash + Nimble Reflexes there; his script casts Smite Stomp + Smite Slam).

journal_boss_spells.json can name the casters of an encounter (`casters`) and script variables that hold a partner
whose casts belong to the same fight (`partners`: Krick in boss_ick), casts a spell script makes on the boss (`extra`:
ScriptName -> spell -> when), a timing the reader cannot see (`timing`, same shape: a cast of one phase), and the words for a cast whose spell data says nothing (`texts`, see told()).

Limits: spells cast by the creature's summons are not followed; ALE (Lua) scripts are not read; C++ spells that
come only from a header outside the quoted includes are missed.
"""
import functools
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

CORE = Path('/workspace/project/Zeppelin-Core')
SCRIPT_DIRS = [CORE / 'src' / 'server' / 'scripts', CORE / 'modules']
CAST_ACTIONS = (11, 85, 86, 134)          # CAST, SELF_CAST, CROSS_CAST, INVOKER_CAST
CAST_CALL = re.compile(r'\b(?:CastSpell|CastCustomSpell|\w*DoCast\w*|DoSpellAttackIfReady|AddAura)\s*\(([^;]*?)\)\s*'
                       r'(?:;|[=!]=\s*SPELL_CAST_OK\s*\))', re.S)     # `if (CastSpell(..) == SPELL_CAST_OK) { n++;` (Loatheb's Doom)
SPELL_IDENT = re.compile(r'\b(SPELL_\w+)\b')
ENUM_VALUE = re.compile(r'\b(SPELL_\w+)\s*=\s*(\d+)\b')
LITERAL_ID = re.compile(r'(?:^|[,(]\s*)(\d{3,7})\s*(?:[,)]|$)')
SPELLVALUE = re.compile(r'\bSPELLVALUE_\w+\s*,\s*\d+\s*')     # CastCustomSpell(SPELL_X, SPELLVALUE_RADIUS_MOD, 20000, ..): no spell 20000 (Gluth)


CONFIG_FILE = Path(__file__).resolve().parent.parent / 'data' / 'journal_boss_spells.json'
_CONFIG = None


def _call_args(args: str) -> str:
    """The arguments of the cast call alone. CAST_CALL runs on to the next `);`: good for a second spell in the same
    statement, but the 5000 of `if (DoCastVictim(SPELL_A) == OK) me->AddSpellCooldown(SPELL_A, 0, 5000);` is no spell."""
    depth = 0
    for i, ch in enumerate(args):
        depth += (ch == '(') - (ch == ')')
        if depth < 0:
            return args[:i]
    return args


def _config() -> dict:
    global _CONFIG
    if _CONFIG is None:
        _CONFIG = {'casters': {}, 'partners': {}, 'extra': {}, 'timing': {}, 'texts': {}, 'page_texts': {}, **json.loads(CONFIG_FILE.read_text())}
    return _CONFIG


_PAGE = ''            # the instance whose pages are being written, see set_page()


def page_key(m: int, exp: int) -> Optional[str]:
    """The key an instance has in journal_boss_spells.json (`maps`, `own_words`, `casters`, `page_texts`): its map, or
    'map/expansion' where one map holds two raids (533/0 = Naxxramas for level 60; 533 alone would be both). None = its
    pages are not built from casts."""
    maps = {str(x) for x in _config().get('maps', [])}
    return next((k for k in (f'{m}/{exp}', str(m)) if k in maps), None)


def set_page(key: str):
    """told() prefers this instance's own words from now on."""
    global _PAGE
    _PAGE = key or ''


def own_words(m) -> bool:
    """None of the retail journal's rows on this map: they describe another version (Cataclysm's heroic Zul'Aman), or repeat our
    casts under every stage with timers that are not ours (Black Temple)."""
    return str(m) in {str(x) for x in _config().get('own_words', [])}


def casters(m, name: str) -> Dict[str, int]:
    """{header: creature} whose casts make the page of encounter `name` on map m, when that is not simply the creature
    the loot comes from (journal_boss_spells.json, `casters`); {} = no override."""
    return _config()['casters'].get(str(m), {}).get(name, {})


def told(spell: int) -> dict:
    """What the page says of a cast whose spell data does not tell (journal_boss_spells.json, `texts`: a server-side
    spell with a C++ spell script); {} = nothing, read it from the spell. `page_texts` (instance key -> spell -> text) is
    for an instance whose scripts give shared spells numbers of their own (Naxxramas for level 60)."""
    return _config()['page_texts'].get(_PAGE, {}).get(str(spell)) or _config()['texts'].get(str(spell), {})


@dataclass
class Ability:
    spell: int
    source: str                     # 'sai' | 'cpp' | 'aura'
    when: List[str] = field(default_factory=list)
    order: int = 0                  # first appearance in the script
    diffs: Optional[Set[int]] = None   # difficulties it is used on (None = all): SmartAI event_flags 0x02..0x10
    mode: Optional[str] = None      # C++: the modes it is cast in, a string of N(ormal) H(eroic) M(ythic): 'HM' = only under
                                    # IsHeroic() (a raid: the heroic modes), 'N' = only in its else, 'M' = only under
                                    # IsMythic() ..., None = always. See mode_diffs()
    timed: Dict[str, Set[Optional[str]]] = field(default_factory=dict)     # timing -> the modes it was read under


ALL_MODES = 'NHM'


def _mode(modes) -> Optional[str]:
    """Ability.mode of a set of modes: None when it is all of them."""
    out = ''.join(m for m in ALL_MODES if m in modes)
    return None if out == ALL_MODES else out


def mode_diffs(mode: str, have: Set[int], raid: bool) -> Set[int]:
    """The difficulties (of those the instance has) a mode stands for. Dungeon: 0 Normal, 1 Heroic, 2 Mythic; raid: 0 and 1
    the 10 and 25 player size, 2 and 3 their heroic modes."""
    of = {0: 'N', 1: 'N', 2: 'H', 3: 'H'} if raid else {0: 'N', 1: 'H', 2: 'M'}
    return {d for d in have if of.get(d, 'H') in mode}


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
        if max(p[2], p[3]) >= 1000:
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
    if ev == 101:                                   # NEAR_PLAYERS: count, radius, first, repeatMin, repeatMax
        rep = _rep(p[3], r['event_param5'])
        return (f"with {p[0]} or more players" if p[0] > 1 else 'near players') + (f", {rep}" if rep else '')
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
    rows = db.w("SELECT entryorguid, id, link, event_type, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, "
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
         mode: Optional[str] = None):
    a = d.get(spell)
    if not a:
        a = d[spell] = Ability(spell, source, order=len(d), diffs=set(diffs) if diffs else None, mode=mode)
    else:
        a.mode = _mode(set(a.mode or ALL_MODES) | set(mode or ALL_MODES))     # cast outside that block anywhere = every difficulty
        if a.diffs is not None:
            a.diffs = None if diffs is None else a.diffs | diffs
    if when:
        a.timed.setdefault(when, set()).add(mode)
        if when not in a.when:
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
    top = re.compile(r'^ ?(?:class|struct)\s+(\w+)', re.M)
    m = re.search(r'^ ?(?:class|struct)\s+' + re.escape(name) + r'(?:AI)?\b', txt, re.M)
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


FUNC_WHEN = {'JustDied': 'on death', 'JustEngagedWith': 'on pull', 'EnterCombat': 'on pull', 'ScheduleTasks': 'on pull',
             'KilledUnit': 'on killing a player', 'JustReachedHome': None, 'Reset': None}
RAND = r'(?:(?:urand|randtime|RAND)\s*\(\s*)?'
DURATION = r'(\d+(?:\.\d+)?)\s*(ms|s|min)?\b(?:\s*\*\s*IN_MILLISECONDS)?'


def _ms(num: str, unit: Optional[str], tail: str) -> float:
    v = float(num)
    if unit == 's' or 'IN_MILLISECONDS' in tail:
        return v * 1000
    if unit == 'min':
        return v * 60000
    return v


def _strip_comments(txt: str) -> str:
    """Comments blanked with spaces (positions kept): a commented-out cast is not a cast."""
    return re.sub(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/',
                  lambda m: m.group(0) if m.group(0)[0] == '"' else re.sub(r'[^\n]', ' ', m.group(0)), txt, flags=re.S)


@functools.lru_cache(maxsize=None)
def _source(f: Path) -> str:
    """A script file ready for reading: no comments, `7 * IN_MILLISECONDS` as 7000, a Heroic duration choice
    `IsHeroic() ? 15s : 25s` as DUNGEON_MODE(25s, 15s)."""
    txt = _strip_comments(f.read_text(errors='ignore'))
    txt = re.sub(r'\b(\d+)\s*\*\s*IN_MILLISECONDS\b', lambda m: str(int(m.group(1)) * 1000), txt)
    times = dict(re.findall(r'^\s*(?:static\s+)?(?:constexpr\s+)?(?:Milliseconds|Seconds)\s+(?:constexpr\s+)?(\w+)\s*=\s*(\d+(?:ms|s|min))\s*;',
                            txt, re.M))                 # Milliseconds constexpr TIME_BETWEEN_FANS = 20s;
    if times:
        txt = re.sub(r'\b(' + '|'.join(times) + r')\b(?!\s*=)', lambda m: times[m.group(1)], txt)
        # TIMER_MINDBLAST - 2s = 14s
        txt = re.sub(r'\b(\d+)(ms|s|min)\s*([-+])\s*(\d+)(ms|s|min)\b', lambda m: '%dms' % (
            _ms(m.group(1), m.group(2), '') + (-1 if m.group(3) == '-' else 1) * _ms(m.group(4), m.group(5), '')), txt)
    return re.sub(r'(?:\w+(?:\(\))?(?:->|\.))*\bIsHeroic\(\)\s*\?\s*(\d+(?:ms|s|min))\s*:\s*(\d+(?:ms|s|min))',
                  r'DUNGEON_MODE(\2, \1)', txt)


def _close(txt: str, i: int) -> int:
    """Index of the bracket that closes the one at i (len(txt) when none does)."""
    op, cl = txt[i], {'{': '}', '(': ')'}[txt[i]]
    depth = 0
    for j in range(i, len(txt)):
        depth += (txt[j] == op) - (txt[j] == cl)
        if depth == 0:
            return j
    return len(txt)


def _switch_of(region: str, head: int) -> Optional[Tuple[int, int]]:
    """(start, closing brace) of the innermost switch holding the case at head; None when none is found."""
    at = head
    while (at := region.rfind('switch', 0, at)) >= 0:
        o = region.find('{', at)
        if 0 <= o < head and (c := _close(region, o)) > head:
            return at, c
    return None


def _every(args: str) -> Optional[str]:
    """'every 9-14 sec' from the argument text of a Repeat: 9s, 14s | urand(9000, 14000) | randtime(9s, 14s) |
    DUNGEON_MODE(45s, 32s) (-> 'every 45 sec (Heroic 32)'). None when it is computed some other way."""
    m = re.fullmatch(r'\s*DUNGEON_MODE\(\s*' + DURATION + r'\s*,\s*' + DURATION + r'\s*\)\s*', args)
    if m:
        return _by_mode(_ms(m.group(1), m.group(2), ''), _ms(m.group(3), m.group(4), ''))
    m = re.fullmatch(r'\s*(?:(?:urand|randtime|RAND)\s*\(\s*)?' + DURATION + r'(?:\s*,\s*' + DURATION + r')?\s*\)?\s*', args)
    if not m:
        return None
    lo = _ms(m.group(1), m.group(2), '')
    hi = _ms(m.group(3), m.group(4), '') if m.group(3) else lo
    return _rep(lo, hi) if lo > 1000 else None       # every second = polling a condition, not a timer


def _by_mode(normal: float, heroic: float) -> Optional[str]:
    if normal <= 1000:                             # done at once on Normal, a real timer on Heroic only (Sarannis)
        return f"every {_secs(heroic)} sec (Heroic)" if heroic > 1000 else None
    return f"every {_secs(normal)} sec" + (f" (Heroic {_secs(heroic)})" if heroic != normal else '')


TIMER_LAMBDA = re.compile(r'\[[^\[\]]*\]\s*(?:\([^()]*\))?\s*(?:mutable\s*)?$')
TIMER_CALLS = ('Schedule', 'ScheduleTimedEvent', 'ScheduleUniqueTimedEvent', 'ScheduleHealthCheckEvent')


def _timer_lambdas(region: str) -> List[dict]:
    """Every lambda handed to a TaskScheduler / BossAI timer call: {call, args (before the lambda), after (behind
    it), start, end (its body)}."""
    out = []
    for m in re.finditer(r'\b(' + '|'.join(TIMER_CALLS) + r')\s*\(', region):
        o = m.end() - 1
        c = _close(region, o)
        b = region.find('{', o)
        while 0 <= b < c and not TIMER_LAMBDA.search(region, o, b):
            b = region.find('{', b + 1)              # the { 75, 50, 25 } list of a health check
        if not 0 <= b < c:
            continue
        lam = TIMER_LAMBDA.search(region, o, b)
        e = _close(region, b)
        out.append({'call': m.group(1), 'args': region[o + 1: lam.start()].strip().rstrip(','),
                    'after': region[e + 1: c], 'start': b, 'end': e})
    return out


def _lambda_when(region: str, pos: int):
    """(found, when, once) for a cast inside timer lambdas, innermost first: context.Repeat / the repeat arguments give
    the interval, a health check the health; `once` = a one-shot delay, so its function says when it starts."""
    all_l = _timer_lambdas(region)
    around = sorted((l for l in all_l if l['start'] < pos < l['end']), key=lambda l: -l['start'])
    every = health = delay = None
    for l in around:
        if l['call'] == 'ScheduleHealthCheckEvent':
            pct = re.findall(r'\d+', l['args'])
            health = health or pct
            mode = 'MODE' in l['args'] and len(pct) == 2
        elif every is None and not health:
            if l['call'] == 'ScheduleTimedEvent':
                every = _every(l['after'].strip().lstrip(','))
            elif l['call'] == 'Schedule':
                inner = [x for x in all_l if l['start'] < x['start'] and x['end'] < l['end']]
                reps = [m for m in re.finditer(r'\bRepeat\s*\(', region[:l['end']])
                        if m.start() > l['start'] and not any(x['start'] < m.start() < x['end'] for x in inner)]
                for r in sorted(reps, key=lambda r: (r.start() < pos, r.start())):    # the one after the cast first
                    args = region[r.end(): _close(region, r.end() - 1)]
                    # Repeat() = the delay it was scheduled with; its group id is not a time
                    every = _every(args if args.strip() else re.sub(r',\s*[A-Z_]\w*\s*$', '', l['args']))
                    if every:
                        break
                if reps:
                    # only a retry each second is left (Anastari's Possess, scheduled anew afterwards): its own delay
                    every = every or _every(re.sub(r',\s*[A-Z_]\w*\s*$', '', l['args'])) or ''
                else:
                    delay = delay or l['args']
    if health:
        if mode:
            return True, f"at {health[0]}% health (Heroic {health[1]}%)", False
        txt = ', '.join(h + '%' for h in health[:-1]) + (' and ' if health[:-1] else '') + health[-1] + '% health'
        return True, (f"below {txt}, {every}" if every else f"at {txt}"), False
    if delay and every is None:                    # a one-shot a minute or more into the fight: an enrage timer
        m = re.match(DURATION, delay)
        if m and _ms(m.group(1), m.group(2), '') >= 60000:
            return True, _after(_ms(m.group(1), m.group(2), '')), False
    return bool(around), every or None, bool(around) and every is None


def _after(ms: float) -> str:
    return f"after {ms / 60000:g} min" if ms >= 120000 else f"after {_secs(ms)} sec"


def _function_of(region: str, pos: int):
    """The match of the member function holding pos: group 1 = its name, group 2 = 'override' for a core hook."""
    fn = None
    for fm in re.finditer(r'\b(?:void|bool|uint32)\s+(\w+)\s*\([^;{]*\)\s*(override)?\s*\{', region[:pos]):
        fn = fm
    return fn


def _cpp_when(region: str, pos: int, depth: int = 0) -> Optional[str]:
    """Timing of the cast at pos; a cast in a helper function takes the timing of the calls of that helper (two at most)."""
    when = _when_here(region, pos)
    if when or depth > 1:
        return when
    fn = _function_of(region, pos)
    if not fn or fn.group(2) or fn.group(1) in FUNC_WHEN:
        return when
    calls = []
    for m in re.finditer(r'(?<![\w:])' + re.escape(fn.group(1)) + r'\s*\(', region):
        if m.start() != fn.start(1):
            w = _cpp_when(region, m.start(), depth + 1)
            if w and w not in calls:
                calls.append(w)
    return ', '.join([w for w in calls if w != 'once in combat'][:2] or calls[:1]) or None


def _health_gate(region: str, start: int, pos: int) -> Optional[str]:
    """'at 10% health' when the cast at pos sits in an `if (... HealthBelowPct(10) ...)` of the code from start on
    (Golemagg's DamageTaken); the innermost such test counts."""
    out = None
    for m in re.finditer(r'\bif\s*\(', region[start:pos]):
        o = start + m.end() - 1
        c = _close(region, o)
        a, b = _statement(region, c + 1)
        hp = re.search(r'(?<!!)\b(?:\w+(?:->|\.))?(?:HealthBelowPct(?:Damaged)?\s*\(\s*|GetHealthPct\s*\(\s*\)\s*<=?\s*)(\d+)', region[o:c])
        if hp and a <= pos < b:
            out = f"at {hp.group(1)}% health"
    return out


def _armed(region: str, countdown, period: int) -> str:
    """What starts an old-style countdown, as the words before its interval: 'below 10% health, ' when every place that
    sets it sits behind that health test (Golemagg's Earthquake), 'after 10 min, ' when it is first set to a minute or
    more (Garr's Massive Eruption); else ''."""
    a, b = _statement(region, countdown.end())
    sets = [(m.start(), int(m.group(1))) for m in
            re.finditer(r'\b' + re.escape(countdown.group(1)) + r'\s*=\s*(\d+)\s*;', region) if not a <= m.start() < b]
    sets = [(at, v) for at, v in sets if v]
    if not sets or re.search(r'\b' + re.escape(countdown.group(1)) + r'\s*=\s*[^\d\s=]', region):
        return ''
    gates = set()
    for at, _ in sets:
        fn = _function_of(region, at)
        gates.add(_health_gate(region, fn.end(), at) if fn else None)
    if len(gates) == 1 and None not in gates:
        return 'below ' + gates.pop()[3:] + ', '
    first = {v for _, v in sets}
    return _after(first.pop()) + ', ' if len(first) == 1 and min(first) >= 60000 and min(first) != period else ''


def _when_here(region: str, pos: int, past: int = 0) -> Optional[str]:
    """Timing of a cast from the code round it: timer lambdas (_lambda_when), else inside an EventMap switch the
    `case EVENT_X:` block holding it -> 'at N% health' from a HealthBelowPct(N) test there, 'every T sec' from
    ScheduleEvent / Repeat of the same event in the block, else the function it sits in. A cast in a switch inside
    such a block (Krick's one of three, Nefarian's class calls) takes the timing of the outer block: past = where that
    inner switch ends."""
    found, when, once = _lambda_when(region, pos)
    if when:
        return when
    if found:
        fn = _function_of(region, pos)
        return 'once in combat' if once and fn and FUNC_WHEN.get(fn.group(1)) == 'on pull' else None
    # old-style countdown: if (_xTimer <= diff) { ...cast...; _xTimer = 7000 | urand(a, b); }
    old = None
    for om in re.finditer(r'if\s*\(\s*(\w+)\s*<=\s*diff\s*\)', region[:pos]):
        old = om
    if old and region.count('{', old.end(), pos) - region.count('}', old.end(), pos) >= 1:
        t = re.compile(r'\b' + re.escape(old.group(1)) + r'\s*=\s*(?:urand\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)|(\d+))').search(region, pos)
        if t and t.start() < region.find('}', pos) + 400:
            lo, hi = (int(t.group(1)), int(t.group(2))) if t.group(1) else (int(t.group(3)), int(t.group(3)))
            if lo >= 1000:
                return _armed(region, old, lo) + _rep(lo, hi)
    head = region.rfind('case ', 0, pos)
    func = re.compile(r'\b(?:void|bool|uint32)\s+(\w+)\s*\([^;{]*\)\s*(?:override)?\s*\{')
    fn = None
    for fm in func.finditer(region, 0, pos):
        fn = fm
    if fn and fn.start() > head:                  # not inside a switch case of this function
        return FUNC_WHEN.get(fn.group(1)) or _health_gate(region, fn.end(), pos)
    if head < 0 or region.rfind('switch', 0, pos) > head:
        return None
    m = re.match(r'case\s+(\w+)\s*:', region[head:])
    if not m:
        return None
    ev = m.group(1)
    nxt = re.compile(r'\bcase\s+\w+\s*:|\bdefault\s*:').search(region, max(head + m.end(), past))
    end = nxt.start() if nxt else len(region)
    switch = _switch_of(region, head)             # the last case ends with its switch, not with the next one
    if switch:
        shut = switch[1]
        if pos > shut:                            # after the switch (Chromaggus' Frenzy below 20%)
            return (FUNC_WHEN.get(fn.group(1)) or _health_gate(region, fn.end(), pos)) if fn else None
        end = min(end, shut)
    block = region[head: end]
    parts = []
    hp = (re.search(r'HealthBelowPct(?:Damaged)?\s*\(\s*(\d+)', block) or
          re.search(r'GetHealthPct\s*\(\s*\)\s*<=?\s*(\d+)', block))
    # the LAST reschedule of this event in the block is the real timer; earlier ones are 'busy, retry in 3s'
    pats = [r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(?:' + re.escape(ev) + r'|eventId)\s*,[^;]*?\?\s*' + DURATION,   # ok ? 10s : 500ms
            r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(?:' + re.escape(ev) + r'|eventId)\s*,\s*' + RAND + DURATION
            + r'(?:\s*,\s*' + DURATION + r')?',
            r'\bRepeat\s*\(\s*' + RAND + DURATION + r'(?:\s*,\s*' + DURATION + r')?',
            r'(?:cheduleEvent\s*\(\s*(?:' + re.escape(ev) + r'|eventId)\s*,|\bRepeat\s*\()\s*DUNGEON_MODE\(\s*' + DURATION
            + r'\s*,\s*' + DURATION]
    # the reschedule that follows the cast is its timer (an earlier one is the 'busy, retry in 3s' path; a later
    # one in another if/else branch belongs to the other spell): first match ending after the cast
    at = pos - head
    hits = sorted((mm.end(), k, mm) for k, pt in enumerate(pats) for mm in re.finditer(pt, block))
    hits = [h for h in hits if h[0] > at] or hits[-1:]
    for _, k, r in hits:
        g = r.groups() + (None, None)
        lo = _ms(g[0], g[1], r.group(0))
        hi = _ms(g[2], g[3], r.group(0)) if (k > 0 and g[2]) else lo
        if hi > 1000:                             # a condition polled every second (health, z, a flag): no repeat
            parts.append(_by_mode(lo, hi) or '' if k == 3 else f"every {_secs(lo)} sec" if lo == hi else f"every {_secs(lo)}-{_secs(hi)} sec")
            break
    if hp:   # a health gate on a repeating event = below; on a one-off check = at
        parts.insert(0, f"{'below' if parts else 'at'} {hp.group(1)}% health")
    if not parts and switch:                      # a switch inside another case, or in JustDied
        return _when_here(region, switch[0], switch[1])
    return ', '.join(parts) or None


def _statement(txt: str, i: int):
    """(start, end) of the statement at i: a { block }, a nested if with its condition, or up to the next ';'."""
    i += len(txt[i:]) - len(txt[i:].lstrip())
    m = re.compile(r'if\s*\(').match(txt, i)
    if m:
        return i, _statement(txt, _close(txt, m.end() - 1) + 1)[1]
    if txt[i:i + 1] == '{':
        return i, _close(txt, i)
    end = txt.find(';', i)
    return i, len(txt) if end < 0 else end + 1


def _modes(region: str) -> Dict[str, tuple]:
    """{'HM': ..., 'N': ..., 'M': ..., 'NH': ...}: for casts of those modes only, (spans of the code, events started only
    from it). `if (IsHeroic()) A else B`: A is Heroic (and Mythic), B Normal, an `else if` chain included; `!IsHeroic()` is the
    reverse; IsMythic() likewise."""
    spans = {'HM': [], 'N': [], 'M': [], 'NH': []}
    for m in re.finditer(r'\bif\s*\(\s*(!?)\s*(?:\w+(?:\(\))?(?:->|\.))*(IsHeroic|IsMythic)\(\)\s*\)', region):
        first, other = ('HM', 'N') if m.group(2) == 'IsHeroic' else ('M', 'NH')
        if m.group(1):
            first, other = other, first
        s, e = _statement(region, m.end())
        spans[first].append((s, e))
        nxt = re.compile(r'\}?\s*else\b')
        while True:
            n = nxt.match(region, e)
            if not n:
                break
            s, e = _statement(region, n.end())
            spans[other].append((s, e))
    starts = defaultdict(list)                     # event -> [(position, function)] where it is started
    for m in re.finditer(r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(\w+)', region):
        # rescheduling inside its own case block only repeats it; after OnSpellFailed he tries again
        fn = _function_of(region, m.start())
        fn = fn.group(1) if fn else ''
        if _case_of(region, m.start()) != m.group(1) and fn != 'OnSpellFailed':
            starts[m.group(1)].append((m.start(), fn))
    out = {}
    for mode, sp in spans.items():
        inside = lambda pos: any(a <= pos < b for a, b in sp)
        # started on the pull in these modes only: what a helper function schedules later is the next round of it
        only = {ev for ev, at in starts.items() if sp and any(inside(p) for p, _ in at) and
                all(inside(p) for p, _ in ([x for x in at if x[1] in PULL_HOOKS] or at))}
        out[mode] = (sp, only)
    return out


def _case_of(region: str, pos: int) -> Optional[str]:
    head = region.rfind('case ', 0, pos)
    if head < 0 or region.rfind('switch', 0, pos) > head:
        return None
    switch = _switch_of(region, head)
    if switch and pos > switch[1]:
        return None                                # a function after the switch, not its last case
    m = re.match(r'case\s+(\w+)\s*:', region[head:])
    return m.group(1) if m else None


def _mode_at(region: str, pos: int, modes: Dict[str, tuple], depth: int = 0) -> Optional[str]:
    """The modes the code at pos runs in (None = all): the difficulty tests round it, the event whose block it is in, and, in
    a helper function, those of the calls of that helper (StartFan() in `case EVENT_FAN_OF_KNIVES:`)."""
    got = set(ALL_MODES)
    for mode, (spans, only) in modes.items():
        if any(a <= pos < b for a, b in spans) or _case_of(region, pos) in only:
            got &= set(mode)
    if got == set(ALL_MODES) and depth < 2 and any(sp for sp, _ in modes.values()):
        fn = _function_of(region, pos)
        if fn and not fn.group(2) and fn.group(1) not in FUNC_WHEN:
            calls = [m.start() for m in re.finditer(r'(?<![\w:])' + re.escape(fn.group(1)) + r'\s*\(', region)
                     if m.start() != fn.start(1)]
            if calls:
                got = set().union(*(set(_mode_at(region, c, modes, depth + 1) or ALL_MODES) for c in calls))
    return _mode(got)


def _chosen_modes(args: str) -> Dict[str, str]:
    """{SPELL_X: modes} of a cast that picks its spell by difficulty: `IsMythic() ? SPELL_A_M : IsHeroic() ? SPELL_A_H :
    SPELL_A_N`. A _H spell behind IsMythic() alone is Heroic's: that script has no Normal version of it."""
    out, left = {}, set(ALL_MODES)
    for m in re.finditer(r'(?<!!)\b[iI]s(Heroic|Mythic)(?:\(\))?\s*\?\s*(SPELL_\w+)\s*:\s*(SPELL_\w+)?', args):
        on = left & set('HM' if m.group(1) == 'Heroic' else 'M')
        left -= on
        out[m.group(2)] = _mode(on)
        if m.group(3):
            out[m.group(3)] = _mode(left - {'N'} if m.group(3).endswith('_H') and len(left) > 1 else left)
    return out


def _other_entries_events(region: str, entry: int, values: Dict[str, int]) -> Set[str]:
    """One script for several creatures (the Grand Champions): `case NPC_X: ... ScheduleEvent(EVENT_Y` blocks say
    whose event it is. Returns the events scheduled only for creatures other than `entry`."""
    whose = defaultdict(set)
    for m in re.finditer(r'((?:\bcase\s+NPC_\w+\s*:\s*)+)(.*?)(?=\bbreak\s*;|\bcase\b|\bdefault\b)', region, re.S):
        npcs = {values.get(x) for x in re.findall(r'NPC_\w+', m.group(1))}
        for ev in re.findall(r'cheduleEvent\s*\(\s*(\w+)', m.group(2)):
            whose[ev] |= npcs
    return {ev for ev, npcs in whose.items() if entry not in npcs}


def _regions(db, entries: Set[int]):
    """(entry, ScriptName, file, its text, the part that is this script) for each creature with a C++ script."""
    ids = ','.join(map(str, sorted(entries)))
    names = {r['entry']: r['ScriptName'] for r in
             db.w(f"SELECT entry, ScriptName FROM creature_template WHERE entry IN ({ids}) AND ScriptName <> ''")}
    if not names:
        return
    pat = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, set(names.values())))) + r')\b')
    where = defaultdict(list)
    for f in _all_files():
        txt = _source(f)
        for n in set(pat.findall(txt)):
            where[n].append((f, txt))
    for e, n in names.items():
        for f, txt in where.get(n, []):
            region = _script_region(txt, n)
            if region is not None:
                yield e, n, f, txt, region


def _cpp(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    for e, n, f, txt, region in _regions(db, entries):
        enums = {k: int(v) for k, v in ENUM_VALUE.findall(txt)}
        for h in _includes(f, txt):
            enums.update({k: int(v) for k, v in ENUM_VALUE.findall(_strip_comments(h.read_text(errors='ignore')))})
        values = dict(enums)
        for x in [txt] + [_strip_comments(h.read_text(errors='ignore')) for h in _includes(f, txt)]:
            values.update({k: int(v) for k, v in re.findall(r'\b(NPC_\w+)\s*=\s*(\d+)\b', x)})
        others = _other_entries_events(region, e, values)
        partners = ('me', 'this') + tuple(_config()['partners'].get(n, ()))
        chosen = {}                                 # uint32 id = RAND(SPELL_A, SPELL_B); ... DoCast(id)
        for v, rhs in re.findall(r'\b(\w+)\s*=\s*(RAND\([^;()]*\)|SPELL_\w+|[^;=(){}]*(?:\(\))?\s*\?\s*SPELL_\w+\s*:\s*SPELL_\w+)\s*;', region):
            chosen.setdefault(v, []).extend(SPELL_IDENT.findall(rhs))
        for v, ids in re.findall(r'\bfor\s*\([^;:()]*?(\w+)\s*:\s*\{([^{}]*)\}\s*\)', region):    # for (spell : { A, B })
            chosen.setdefault(v, []).extend(SPELL_IDENT.findall(ids))
        modes = _modes(region)
        for call in CAST_CALL.finditer(region):
            caster = re.search(r'(\w+)\s*->\s*$', region[max(0, call.start() - 40):call.start()])
            if caster and caster.group(1) not in partners:
                continue                        # another unit casts it (Annhylde's beam on Ingvar)
            if _case_of(region, call.start()) in others:
                continue                        # the event of another creature that shares the script
            args = call.group(1)
            args += ' ' + ' '.join(i for w in set(re.findall(r'\b[a-z]\w*', args)) for i in chosen.get(w, []))
            when = _cpp_when(region, call.start())
            mode = _mode_at(region, call.start(), modes)
            picked = _chosen_modes(args)
            for ident in SPELL_IDENT.findall(args):
                if ident in enums:
                    both = set(mode or ALL_MODES) & set(picked.get(ident) or ALL_MODES)
                    _add(out[e], enums[ident], 'cpp', when, mode=_mode(both or set(mode or ALL_MODES)))
            for lit in LITERAL_ID.findall(SPELLVALUE.sub('', _call_args(args))):
                _add(out[e], int(lit), 'cpp', when, mode=mode)
        for m in re.finditer(r'\bScheduleEnrageTimer\s*\(\s*(SPELL_\w+)\s*,\s*' + DURATION, region):
            if m.group(1) in enums:
                _add(out[e], enums[m.group(1)], 'cpp', _after(_ms(m.group(2), m.group(3), '')),
                     mode=_mode_at(region, m.start(), modes))
        # the spell id used as the event id (`case SPELL_HEAL:` + a helper call taking SPELL_HEAL): Moira's heals
        for cm in re.finditer(r'\bcase\s+(SPELL_\w+)\s*:', region):
            ident = cm.group(1)
            nxt = re.compile(r'\bcase\s+\w+\s*:|\bdefault\s*:').search(region, cm.end())
            block = region[cm.end(): nxt.start() if nxt else len(region)]
            if (ident in enums and enums[ident] not in out[e] and
                    re.search(r'\b(?!(?:Re[sS]|S)cheduleEvent\b)\w+\s*\([^;]*\b' + ident + r'\b', block)):
                _add(out[e], enums[ident], 'cpp', _cpp_when(region, cm.end()),
                     mode=_mode_at(region, cm.end(), modes))


def _extra(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    """Casts a spell script makes on the boss, which no script class of his shows (Garr's Frenzy, `extra`; keyed by
    ScriptName, or by creature entry where many creatures share the script: Karazhan's chess pieces)."""
    extra = _config()['extra']
    if not extra:
        return
    for r in db.w("SELECT entry, ScriptName n FROM creature_template "
                  f"WHERE entry IN ({','.join(map(str, sorted(entries)))})"):
        for spell, when in {**extra.get(r['n'] or '', {}), **extra.get(str(r['entry']), {})}.items():
            _add(out[r['entry']], int(spell), 'extra', when)


def _auras(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    ids = ','.join(map(str, sorted(entries)))
    for r in db.w(f"SELECT entry, auras FROM creature_template_addon WHERE entry IN ({ids}) AND auras <> ''"):
        for x in (r['auras'] or '').split():
            if x.isdigit():
                _add(out[r['entry']], int(x), 'aura', 'passive')


def _timing(db, entries: Set[int], out: Dict[int, Dict[int, Ability]]):
    """The timings we wrote down because the script hides them in a phase (Ayamiss' Lash on the ground, `timing`);
    null = this boss's page leaves the cast out, though another boss's page tells it (Aran's Attract Magic). Keyed like
    `extra`: by creature entry where one script serves several (the Four Horsemen)."""
    timing = _config()['timing']
    if not timing:
        return
    for r in db.w("SELECT entry, ScriptName n FROM creature_template "
                  f"WHERE entry IN ({','.join(map(str, sorted(entries)))})"):
        for spell, when in {**timing.get(r['n'] or '', {}), **timing.get(str(r['entry']), {})}.items():
            if int(spell) in out[r['entry']]:
                if when is None:
                    del out[r['entry']][int(spell)]
                else:
                    out[r['entry']][int(spell)].when = [when]


def base_entries(db, entries) -> Dict[int, int]:
    """Difficulty clone -> the creature whose AI it runs (difficulty_entry_N points at it), others -> themselves."""
    out = {e: e for e in entries}
    if entries:
        ids = ','.join(map(str, sorted(entries)))
        for k in (1, 2, 3):
            for r in db.w(f"SELECT entry, difficulty_entry_{k} d FROM creature_template WHERE difficulty_entry_{k} IN ({ids})"):
                out[r['d']] = r['entry']
    return out


def _tidy(when: List[str]) -> List[str]:
    """Drop a timing another one already says: 'at 20% health' next to 'below 20% health, every 30 sec'; 'once in
    combat' next to anything."""
    out = [w for w in when if not (w.startswith('at ') and any(x.startswith('below ' + w[3:]) for x in when))]
    return [w for w in out if w != 'once in combat' or len(out) == 1]


def boss_abilities(db, entries) -> Dict[int, List[Ability]]:
    entries = {e for e in entries if e}
    base = base_entries(db, entries)
    out: Dict[int, Dict[int, Ability]] = defaultdict(dict)
    if entries:
        ents = set(base.values())
        _sai(db, ents, out)
        _cpp(db, ents, out)
        _extra(db, ents, out)
        _auras(db, ents, out)
        _timing(db, ents, out)
    for d in out.values():
        for a in d.values():
            a.when = _tidy(a.when)
            a.when = _by_difficulty(a)
    return {e: sorted(out[b].values(), key=lambda a: a.order) for e, b in base.items() if b in out}


def _by_difficulty(a: Ability) -> List[str]:
    """The timings of an ability, each saying the difficulty it belongs to: 'every 20 sec (Heroic 11)' on a cast only
    Normal has is 'every 20 sec', on one only Heroic has 'every 11 sec'; with both, a timing read only in the
    IsHeroic() block or only in its else is marked."""
    out = []
    for w in a.when:
        m = re.fullmatch(r'every ([\d.]+) sec \(Heroic ([\d.]+)\)', w)
        if a.mode:
            w = f"every {m.group(1 if a.mode == 'N' else 2)} sec" if m else w.replace(' (Heroic)', '')
        elif len(a.when) > 1 and '(Heroic' not in w:
            modes = a.timed.get(w, {None})
            w += {'HM': ' (Heroic)', 'H': ' (Heroic)', 'M': ' (Mythic)', 'N': ' (Normal)'}.get(next(iter(modes)) or '', '') if len(modes) == 1 else ''
        if w not in out:
            out.append(w)
    return out


def absent_difficulties(db, entries) -> Dict[int, Set[int]]:
    """Difficulties a creature despawns itself on at spawn (SmartAI AI_INIT / JUST_CREATED / RESPAWN ->
    FORCE_DESPAWN limited by event_flags): Miner Johnson exists on Heroic and Mythic only.
    A row with event_chance < 100 is a rare's spawn roll, not an absence, with a difficulty flag too (Blind Hunter 70%
    everywhere, Bannok Grimaxe 85% on Normal): it still spawns there the rest of the time."""
    entries = {e for e in entries if e}
    out: Dict[int, Set[int]] = defaultdict(set)
    if entries:
        for r in db.w("SELECT entryorguid, event_flags, event_chance FROM smart_scripts WHERE source_type = 0 AND event_type IN "
                      f"(11, 37, 63) AND action_type = 41 AND entryorguid IN ({','.join(map(str, sorted(entries)))})"):
            if r['event_chance'] >= 100:
                out[r['entryorguid']] |= _diffs(r['event_flags']) or {0, 1, 2, 3}
    return dict(out)


# what a SmartAI action puts into the fight although it is no cast: label, and the parameter that says which one
MECHANIC_ACTIONS = {12: ('summon', 1), 50: ('summon object', 1), 107: ('summon group', 1), 131: ('spawn group', 1),
                    219: ('summon', 1), 221: ('summon', 1), 226: ('summon', 1), 228: ('summon', 1),
                    241: ('summon object group', 1), 75: ('aura', 1), 218: ('cast', 1), 97: ('jump', 0), 39: ('call for help', 0),
                    142: ('set health', 0), 208: ('immunity', 1)}
# events that prepare or clean up: JUST_CREATED, AI_INIT, RESPAWN, OOC, EVADE, REACHED_HOME, RESET
SETUP_EVENTS = {63, 37, 11, 1, 7, 21, 25}
PULL_HOOKS = {'JustEngagedWith', 'EnterCombat', 'ScheduleTasks'}


def _sai_mechanics(db, entries: Set[int], out: Dict[int, Dict[tuple, Set[int]]]):
    """The MECHANIC_ACTIONS of the rows and of the action lists they run, each with the difficulties it happens on. A
    linked row happens only where the row that links to it does too."""
    cols = ("entryorguid, id, link, event_type, event_flags, action_type, action_param1, action_param2, action_param3, "
            "action_param4, action_param5, action_param6")
    every = {0, 1, 2, 3}
    by_entry, calls = defaultdict(dict), []                 # calls = (entry, list id, difficulties)
    for r in db.w(f"SELECT {cols} FROM smart_scripts WHERE source_type = 0 AND entryorguid IN "
                  f"({','.join(map(str, sorted(entries)))}) ORDER BY entryorguid, id"):
        by_entry[r['entryorguid']][r['id']] = r

    def note(e, r, ds):
        if r['action_type'] in MECHANIC_ACTIONS and ds:
            label, k = MECHANIC_ACTIONS[r['action_type']]
            key = (label, r['action_param1'] if k else 0)
            out[e][key] = out[e].get(key, set()) | ds

    for e, rows in by_entry.items():
        parent = {r['link']: r for r in rows.values() if r['link']}
        for r in rows.values():
            ds, top, seen = _diffs(r['event_flags']) or every, r, {r['id']}
            while top['event_type'] == 61 and top['id'] in parent and parent[top['id']]['id'] not in seen:
                top = parent[top['id']]
                seen.add(top['id'])
                ds = ds & (_diffs(top['event_flags']) or every)
            if top['event_type'] in SETUP_EVENTS:
                continue
            note(e, r, ds)
            ps = [r[f'action_param{k}'] for k in range(1, 7)]
            lists = {80: ps[:1], 87: ps, 88: range(ps[0], ps[1] + 1)}.get(r['action_type'], ())
            calls += [(e, x, ds) for x in lists if x]
    if calls:
        steps = defaultdict(list)
        for r in db.w(f"SELECT {cols} FROM smart_scripts WHERE source_type = 9 AND entryorguid IN "
                      f"({','.join(map(str, sorted({x for _, x, _ in calls})))}) ORDER BY entryorguid, id"):
            steps[r['entryorguid']].append(r)
        for e, x, ds in calls:
            for r in steps[x]:
                note(e, r, ds & (_diffs(r['event_flags']) or every))


def _gates(region: str, raid: bool) -> List[Tuple[int, int, Set[int]]]:
    """(start, end, difficulties) of the code behind IsHeroic() / IsMythic() / Is25ManRaid(), and of its else.
    `if (IsHeroic() && x)` limits its own block only; a test with || limits nothing."""
    every = {0, 1, 2, 3}
    on = {'IsHeroic': {2, 3} if raid else {1, 2, 3}, 'IsMythic': {2}, 'Is25ManRaid': {1, 3}}
    out = []
    for m in re.finditer(r'\bif\s*\(', region):
        c = _close(region, m.end() - 1)
        cond = region[m.end():c]
        if '||' in cond:
            continue
        ds = every
        for no, fn in re.findall(r'(!?)\s*(?:\w+(?:\(\))?(?:->|\.))*\b(IsHeroic|IsMythic|Is25ManRaid)\(\)', cond):
            ds = ds & (every - on[fn] if no else on[fn])
        if ds == every or '?' in cond:
            continue
        s, e = _statement(region, c + 1)
        out.append((s, e, ds))
        other = re.compile(r'\s*else\b').match(region, e + 1 if region[e:e + 1] == '}' else e)
        if other and '&&' not in cond:
            s, e = _statement(region, other.end())
            out.append((s, e, every - ds))
    return out


def _cpp_mechanics(region: str, raid: bool) -> Dict[tuple, Set[int]]:
    """{('event', EVENT_X) or ('summon', NPC_X): difficulties} of a script class. An event counts where it is started: on
    the pull if it is started there, else anywhere but in its own case block (that only repeats it) and in OnSpellFailed
    (he tries again: Mr. Smite stunned at his keg)."""
    gates = _gates(region, raid)
    if not gates:
        return {}                                           # the same on every difficulty

    def at(pos):
        ds = {0, 1, 2, 3}
        for s, e, on in gates:
            if s <= pos < e:
                ds = ds & on
        return ds

    starts = defaultdict(list)
    for m in re.finditer(r'(?:Re[sS]|S)cheduleEvent\s*\(\s*(EVENT_\w+)', region):
        fn = _function_of(region, m.start())
        if _case_of(region, m.start()) != m.group(1) and not (fn and fn.group(1) == 'OnSpellFailed'):
            starts[m.group(1)].append(m.start())
    out = {}
    for ev, pos in starts.items():
        pull = [p for p in pos if (fn := _function_of(region, p)) and fn.group(1) in PULL_HOOKS]
        out['event', ev] = set().union(*map(at, pull or pos))
    for m in re.finditer(r'\b(?:\w*Summon\w*|DoSpawnCreature)\s*\(\s*((?:NPC|GO)_\w+)', region):
        key = ('summon', m.group(1))
        out[key] = out.get(key, set()) | at(m.start())
    return out


def other_mechanics(db, entries, raid: bool = False) -> Dict[int, Dict[str, Set[int]]]:
    """What a creature's script does besides casting: {entry: {name: difficulties it happens on}}, for the gap report (a
    Heroic that calls in adds is not the Normal fight, although he casts the same). SmartAI: MECHANIC_ACTIONS. C++: events and
    summons, only of scripts that ask for the difficulty. Difficulty clones run the base entry's AI, as in
    boss_abilities. Not seen: `if (!IsHeroic()) return;`, and the spawns and instance script around the boss."""
    entries = {e for e in entries if e}
    if not entries:
        return {}
    base = base_entries(db, entries)
    found: Dict[int, Dict[tuple, Set[int]]] = defaultdict(dict)
    _sai_mechanics(db, set(base.values()), found)
    for e, _, _, _, region in _regions(db, set(base.values())):
        found[e].update(_cpp_mechanics(region, raid))
    ids = {k[1] for d in found.values() for k in d if k[0] == 'summon' and isinstance(k[1], int)}
    names = {r['entry']: r['name'] for r in db.w(
        f"SELECT entry, name FROM creature_template WHERE entry IN ({','.join(map(str, ids))})")} if ids else {}
    out: Dict[int, Dict[str, Set[int]]] = defaultdict(dict)
    for e, d in found.items():
        for (kind, x), ds in d.items():
            # by name: another entry of the same creature on another difficulty is the same mechanic
            name = f"{kind} {names.get(x, x)}" if x else kind
            out[e][name] = out[e].get(name, set()) | ds
    return {e: out[b] for e, b in base.items() if b in out}


def spell_variants(db) -> Dict[int, List[int]]:
    """What the core casts per difficulty (SpellMgr::GetSpellIdForDifficulty, dungeons and raids only): every
    member spell of a spelldifficulty_dbc row -> [spell on difficulty 0, 1, 2, 3]. Rows without both a difficulty 0
    and 1 spell are ignored (DBCStores.cpp); an empty slot above 1 falls back two steps (5-man Mythic = Normal,
    25H with no entry = 25N). The core loads SpellDifficulty.dbc (stock: nearly every 10/25 player raid spell) and lays
    the world table spelldifficulty_dbc over it, row by row: both are read here."""
    out = {}
    rows = {r['id']: r for r in db.d("SELECT id, difficulty_1 a, difficulty_2 b, difficulty_3 c, difficulty_4 d FROM spelldifficulty")}
    rows.update({r['id']: r for r in db.w("SELECT ID id, DifficultySpellID_1 a, DifficultySpellID_2 b, "
                                          "DifficultySpellID_3 c, DifficultySpellID_4 d FROM spelldifficulty_dbc")})
    for _, r in sorted(rows.items()):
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
    scripts when a page looks wrong (`zep build journal --abilities -i NAME`).
    Line per cast: spell id, name, source (sai/cpp/aura), timing, SmartAI difficulty set, MODES=N/H/M (IsHeroic(), IsMythic() and their else)."""
    out, encs = [], collected['encounters']
    for inst in collected['instances']:
        if name.lower() not in inst['name'].lower():
            continue
        out.append(f"##### {inst['name']} map {inst['map']} {[d[1] for d in inst['diffs']]}")
        bosses = [encs[i - 1] for i in inst['enc'] if not encs[i - 1].get('trash')]
        base = {id(e): next((x for _, x in sorted((e.get('cres') or {}).items()) if x), e['creature']) for e in bosses}
        cast = {id(e): list(casters(page_key(inst['map'], inst['exp']) or inst['map'], e['name']).values()) or e.get('group') or [base[id(e)]] for e in bosses}
        ents = {x for v in cast.values() for x in v}
        ab = boss_abilities(db, ents)
        ids = {a.spell for v in ab.values() for a in v} or {0}
        nm = {r['id']: r['spell_name_enus'] for r in db.d(
            f"SELECT id, spell_name_enus FROM spell WHERE id IN ({','.join(map(str, ids))})")}
        ct = {r['entry']: r for r in db.w(
            "SELECT entry, name, AIName, ScriptName, difficulty_entry_1 FROM creature_template "
            f"WHERE entry IN ({','.join(map(str, ents or {0}))})")}
        for e in bosses:
            out.append(f"{e['name']}" + (' (optional)' if e.get('optional') else '') + f"  cres={e.get('cres')}")
            for c in cast[id(e)]:
                r = ct.get(c, {})
                out.append(f"  [{c} {r.get('name', '')}: {r.get('AIName') or ''}{r.get('ScriptName') or ''} "
                           f"heroic={r.get('difficulty_entry_1')}]")
                for a in ab.get(c, []):
                    out.append(f"    {a.spell} {nm.get(a.spell)} [{a.source}] {', '.join(a.when) or '-'}"
                               f"{' diffs=' + str(sorted(a.diffs)) if a.diffs else ''}"
                               + (f' MODES={a.mode}' if a.mode else ''))
    return out

