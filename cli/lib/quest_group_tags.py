"""Quests still tagged Group although nothing in them needs one (zep world quest group-tags, ACI-623).

Zeppelin has no open-world elites (ACF-080 Solo World), but converting an elite does not touch the
quests that send you to it. For every quest with QuestInfoID 1 or SuggestedGroupNum > 0 this collects
what the player has to face, from the live DB, the spell DBC and the core's C++ scripts:

  target    RequiredNpcOrGo creatures, creatures giving their kill credit, item droppers
  guard     hostile elites round the spawns of a quest object, a target or the quest ender
  summon    creatures summoned by the SmartAI, event scripts, spells or C++ of anything involved
            (giver, ender, targets, objects, quest items)

Verdicts:
  KEEP     a kill target, or every dropper of a needed item, is a hostile elite
  CLEAR    everything was found and all of it is non-elite
  DEAD     no creature, object, item or event starts the quest: nobody sees the tag, left alone
  UNCLEAR  the scan cannot decide; every reason is listed. A human decides: clear it in SQL, or
           write the quest and the reason into REVIEWED so the next run reports it as KEEP.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ELITE = {1, 2, 3}               # creature_template.rank: elite, rare elite, boss (4 = plain rare)
TOUGH = 3.0                     # Health- or DamageModifier above this on a rank 0 mob: not a normal solo fight
GUARD_YD = 30.0
# other content types that own their tag: raid, dungeon, pvp, heroic, 10/25 man, world event, legendary
OUT_OF_SCOPE = {21, 41, 62, 81, 82, 83, 84, 85, 88, 89}
UNATTACKABLE = 0x2 | 0x100 | 0x2000000      # NON_ATTACKABLE, IMMUNE_TO_PC, NOT_SELECTABLE
ALLIANCE, HORDE = 3149, 946

# quest -> why it keeps its tag; decided by hand after reading the quest (ACI-623)
REVIEWED: dict[int, str] = {
    10349: 'handing the shard in starts the Earthbinder event, which brings the elite Lured Colossus 20599',
}

_CPP_ROOTS = ('src/server/scripts', 'modules')


def _q(sql):
    from lib.quest_render import _q as q
    return q(sql)


def _dicts(sql):
    from lib.quest_render import _dicts as d
    return d(sql)


@dataclass
class Result:
    id: int
    title: str
    level: int
    sort: int
    info: int
    suggested: int
    verdict: str = ''
    keep: list = field(default_factory=list)
    unclear: list = field(default_factory=list)
    facts: list = field(default_factory=list)


# --------------------------------------------------------------------------- C++ scripts
class Cpp:
    """Which creature, spell and quest ids each C++ script class names (enum constants resolved per file)."""
    ENUM = re.compile(r'^\s*([A-Z][A-Z0-9_]+)\s*=\s*(\d+)\s*[,/}\n]', re.M)
    HEAD = re.compile(r'\b(?:class|struct)\s+(\w+)[^;{()]*\{')
    WORD = re.compile(r'\b[A-Z][A-Z0-9_]{3,}\b')

    def __init__(self, core: Path):
        self.cls = {}
        for root in _CPP_ROOTS:
            for p in (core / root).rglob('*.cpp'):
                self._file(p)

    def _file(self, p):
        src = p.read_text(errors='replace')
        src = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
        src = re.sub(r'//[^\n]*', '', src)
        enum = {}
        for h in [p.with_suffix('.h')]:
            if h.exists():
                enum.update((a, int(b)) for a, b in self.ENUM.findall(h.read_text(errors='replace')))
        enum.update((a, int(b)) for a, b in self.ENUM.findall(src))
        for m in self.HEAD.finditer(src):
            depth, i = 1, m.end()
            while i < len(src) and depth:
                depth += {'{': 1, '}': -1}.get(src[i], 0)
                i += 1
            ids = defaultdict(set)
            for w in set(self.WORD.findall(src[m.end():i])):
                if w in enum:
                    kind = ('quest' if 'QUEST' in w or w.startswith('Q_') else 'spell' if w.startswith('SPELL') else
                            'npc' if re.match(r'(NPC|MOB|BOSS|CREATURE|ENTRY|SUMMON)', w) else None)
                    if kind:
                        ids[kind].add(enum[w])
            for n in re.findall(r'(?:SummonCreature|SummonCreatureNearPlayer|SpawnCreature)\(\s*(\w+)', src[m.end():i]):
                if n.isdigit() or n in enum:
                    ids['npc'].add(int(n) if n.isdigit() else enum[n])
                else:
                    ids['blind'].add(n)         # a variable or an array: its value is not known here
            old = self.cls.setdefault(m.group(1), defaultdict(set))
            for k, v in ids.items():
                old[k] |= v


# --------------------------------------------------------------------------- the world
class World:
    def __init__(self, core: Path, echo=lambda *_: None):
        echo('loading creatures, objects, loot ...')
        I = int
        self.ct = {I(r[0]): dict(name=r[1], rank=I(r[2]), hp=float(r[3]), lo=I(r[4]), hi=I(r[5]), fac=I(r[6]),
                                 uf=I(r[7]), loot=I(r[8]), script=r[9], ai=r[10], credit=(I(r[11]), I(r[12])),
                                 npcflag=I(r[13]), pick=I(r[14]), skin=I(r[15]),
                                 dmg=float(r[16]))
                   for r in _q('SELECT entry, name, `rank`, HealthModifier, minlevel, maxlevel, faction, unit_flags, lootid, '
                               'ScriptName, AIName, KillCredit1, KillCredit2, npcflag, pickpocketloot, skinloot, DamageModifier '
                               'FROM creature_template')}
        self.gt = {I(r[0]): dict(name=r[1], type=I(r[2]), data=[I(x) for x in r[4:15]], script=r[3])
                   for r in _q('SELECT entry, name, type, ScriptName, Data0, Data1, Data2, Data3, Data4, Data5, Data6, Data7, Data8, Data9, '
                               'Data10 FROM gameobject_template')}
        self.spawn, self.guid2id = defaultdict(list), {}
        for r in _q('SELECT guid, id, map, position_x, position_y, position_z, phaseMask, ScriptName FROM creature'):
            self.spawn[I(r[1])].append((I(r[2]), float(r[3]), float(r[4]), float(r[5]), I(r[6])))
            self.guid2id[I(r[0])] = I(r[1])
        self.gspawn, self.gguid2id = defaultdict(list), {}
        for r in _q('SELECT guid, id, map, position_x, position_y, position_z, phaseMask FROM gameobject'):
            self.gspawn[I(r[1])].append((I(r[2]), float(r[3]), float(r[4]), float(r[5]), I(r[6])))
            self.gguid2id[I(r[0])] = I(r[1])

        def loot(table):
            d = defaultdict(set)
            for e, i, ref in _q(f'SELECT Entry, Item, Reference FROM {table} WHERE Chance <> 0 OR GroupId > 0 OR QuestRequired = 1'):
                d[I(e)].add((I(i), I(ref)))
            return d
        refs = loot('reference_loot_template')

        def flat(rows, depth=0):
            out = set()
            for i, ref in rows:
                if ref and depth < 3:
                    out |= flat(refs.get(ref, ()), depth + 1)
                elif not ref:
                    out.add(i)
            return out

        def by_item(table):
            d = defaultdict(set)
            for e, rows in loot(table).items():
                for i in flat(rows):
                    d[i].add(e)
            return d
        cl, gl = by_item('creature_loot_template'), by_item('gameobject_loot_template')
        pl, sl = by_item('pickpocketing_loot_template'), by_item('skinning_loot_template')
        u = {k: defaultdict(set) for k in ('loot', 'pick', 'skin')}
        for e, c in self.ct.items():
            for k in u:
                if c[k]:
                    u[k][c[k]].add(e)
        self.item_cre, self.item_go = defaultdict(set), defaultdict(set)
        for d, k in ((cl, 'loot'), (pl, 'pick'), (sl, 'skin')):
            for i, ls in d.items():
                for l in ls:
                    self.item_cre[i] |= u[k].get(l, set())
        gu = defaultdict(set)
        for e, g in self.gt.items():
            if g['type'] in (3, 25) and g['data'][1]:
                gu[g['data'][1]].add(e)
        for i, ls in gl.items():
            for l in ls:
                self.item_go[i] |= gu.get(l, set())
        self.item_other = defaultdict(set)
        for i, in _q('SELECT DISTINCT item FROM npc_vendor'):
            self.item_other[I(i)].add('vendor')
        for t, n in (('item_loot_template', 'container'), ('fishing_loot_template', 'fishing'), ('mail_loot_template', 'mail'),
                     ('disenchant_loot_template', 'disenchant'), ('prospecting_loot_template', 'prospecting'),
                     ('milling_loot_template', 'milling'), ('spell_loot_template', 'spell loot')):
            for i in by_item(t):
                self.item_other[i].add(n)
        self.inside = defaultdict(set)          # item -> containers holding it
        for e, rows in loot('item_loot_template').items():
            for i in flat(rows):
                self.inside[i].add(e)
        self.item = {I(r[0]): dict(name=r[1], cls=I(r[2]), spells=[I(x) for x in r[3:8]])
                     for r in _q('SELECT entry, name, class, spellid_1, spellid_2, spellid_3, spellid_4, spellid_5 '
                                 'FROM item_template')}

        echo('loading scripts and spells ...')
        self.sai = defaultdict(list)            # (source_type, entry) -> rows
        for r in _q('SELECT entryorguid, source_type, event_type, event_param1, event_param2, action_type, action_param1, '
                    'action_param2, action_param3, action_param4, action_param5, action_param6 FROM smart_scripts'):
            r = [I(x) for x in r]
            e, st = r[0], r[1]
            if e < 0:
                e = (self.guid2id if st == 0 else self.gguid2id).get(-e, 0)
            self.sai[(st, e)].append(r[2:])
        self.groups = defaultdict(set)
        for s, t, g, e in _q('SELECT summonerId, summonerType, groupId, entry FROM creature_summon_groups'):
            self.groups[(I(t), I(s), I(g))].add(I(e))
        self.events = defaultdict(set)
        for i, e in _q('SELECT id, datalong FROM event_scripts WHERE command = 10'):
            self.events[I(i)].add(I(e))
        self.spell = {}
        from lib.quest_render import _dbc
        self.item_spell = defaultdict(set)
        cols = [f'{c}_{k}' for c in ('effect', 'effect_misc_value_a', 'effect_trigger_spell', 'effect_item_type') for k in (1, 2, 3)]
        for r in _dbc(f"SELECT id, {', '.join(cols)} FROM spell"):
            v = [I(r[c]) for c in cols]
            self.spell[I(r['id'])] = (v[0:3], v[3:6], v[6:9])
            for k in range(3):
                if v[k] in (24, 157) and v[9 + k]:
                    self.item_spell[v[9 + k]].add(I(r['id']))
        for x in _q('SELECT ID, Effect_1, Effect_2, Effect_3, EffectMiscValue_1, EffectMiscValue_2, EffectMiscValue_3, '
                    'EffectTriggerSpell_1, EffectTriggerSpell_2, EffectTriggerSpell_3 FROM spell_dbc'):
            v = [I(y) for y in x]
            self.spell[v[0]] = (v[1:4], v[4:7], v[7:10])
        self.spell_script = defaultdict(set)
        for s, n in _q('SELECT spell_id, ScriptName FROM spell_script_names'):
            self.spell_script[abs(I(s))].add(n)
        self.cpp = Cpp(core).cls
        self.script_npcs = defaultdict(set)
        for e, c in self.ct.items():
            if c['script'] not in ('', 'NULL'):
                self.script_npcs[c['script']].add(e)
        # who gives a kill credit / area-explored credit from a script
        self.credit_by, self.quest_by = defaultdict(set), defaultdict(set)
        for (st, e), rows in self.sai.items():
            for r in rows:
                owner = (st, e) if st != 9 else (0, e // 100)
                if r[3] == 33:
                    self.credit_by[r[4]].add(owner)
                elif r[3] in (15, 26):
                    self.quest_by[r[4]].add(owner)
                elif r[3] == 53 and r[7]:       # WP_START pays its quest at the end of the path
                    self.quest_by[r[7]].add(owner)
        for n, ids in self.cpp.items():
            for e in self.script_npcs.get(n, ()):
                for x in ids['quest']:
                    self.quest_by[x].add((0, e))
                for x in ids['npc']:
                    self.credit_by[x].add((0, e))

        self.fac = {I(r['id']): (I(r['faction_group']), I(r['friend_group']), I(r['enemy_group'])) for r in
                    _dbc('SELECT id, faction_group, friend_group, enemy_group FROM factiontemplate')}
        self.instance = {I(r['id']) for r in _dbc('SELECT id, instance_type FROM map') if I(r['instance_type'])}
        self.trigger = defaultdict(list)        # quest -> area triggers that complete it
        for qu, m, x, y, z in _q('SELECT i.quest, a.map, a.x, a.y, a.z FROM areatrigger_involvedrelation i '
                                 'JOIN areatrigger a ON a.entry = i.id'):
            self.trigger[I(qu)].append((I(m), float(x), float(y), float(z), 0xFFFFFFFF))
        self.walk = defaultdict(list)           # escort routes of scripted creatures
        for e, x, y, z in _q('SELECT entry, location_x, location_y, location_z FROM script_waypoint UNION ALL '
                             'SELECT entry, position_x, position_y, position_z FROM waypoints'):
            self.walk[I(e)].append((float(x), float(y), float(z)))
        self.grid = defaultdict(list)           # hostile elites by 50 yd cell, patrols included
        path = defaultdict(list)
        for e, x, y, z in _q('SELECT c.guid, w.position_x, w.position_y, w.position_z FROM creature c JOIN creature_addon a '
                             'ON a.guid = c.guid JOIN waypoint_data w ON w.id = a.path_id JOIN creature_template t '
                             'ON t.entry = c.id WHERE a.path_id > 0 AND t.`rank` IN (1, 2, 3)'):
            path[self.guid2id[I(e)]].append((float(x), float(y), float(z)))
        for e, c in self.ct.items():
            if c['rank'] not in ELITE or c['uf'] & UNATTACKABLE or c['npcflag'] & ~3 or c['script'].startswith('guard'):
                continue
            for m, x, y, z, ph in self.spawn.get(e, ()):
                self.grid[(m, int(x // 50), int(y // 50))].append((x, y, z, ph, e))
            sp = self.spawn.get(e)
            for x, y, z in path.get(e, ()):
                self.grid[(sp[0][0], int(x // 50), int(y // 50))].append((x, y, z, sp[0][4], e))

    # ---- questions
    def hostile(self, entry, races):
        g, fr, en = self.fac.get(self.ct[entry]['fac'], (0, 0, 0))
        sides = [2 | 1] if races and not races & HORDE else [4 | 1] if races and not races & ALLIANCE else [3, 5]
        return any(en & s for s in sides)

    def friendly(self, entry, races):
        """Green to the quest's side: nobody has to fight it."""
        g, fr, en = self.fac.get(self.ct[entry]['fac'], (0, 0, 0))
        side = 2 if races and not races & HORDE else 4 if races and not races & ALLIANCE else 0
        if en & 1 or (side and en & side):
            return False
        return bool(fr & 1 or (side and (fr | g) & side) or (not side and (fr | g) & 6))

    def elites_near(self, spawns, races):
        """(share of spawns with a hostile elite within GUARD_YD, those elites)."""
        hit, who = 0, defaultdict(int)
        for m, x, y, z, ph in spawns:
            found = set()
            for cx in range(int(x // 50) - 1, int(x // 50) + 2):
                for cy in range(int(y // 50) - 1, int(y // 50) + 2):
                    for ex, ey, ez, eph, e in self.grid.get((m, cx, cy), ()):
                        if eph & ph and math.dist((x, y, z), (ex, ey, ez)) <= GUARD_YD and self.hostile(e, races):
                            found.add(e)
            hit += bool(found)
            for e in found:
                who[e] += 1
        return (hit / len(spawns) if spawns else 0.0), sorted(who, key=who.get, reverse=True)

    def spell_summons(self, spell, seen=None):
        seen = seen if seen is not None else set()
        if spell in seen or spell not in self.spell:
            return set()
        seen.add(spell)
        eff, misc, trig = self.spell[spell]
        out = set()
        for e, m, t in zip(eff, misc, trig):
            if e == 28 and m in self.ct:
                out.add(m)
            elif e == 61:
                out |= self.events.get(m, set())
            if t:
                out |= self.spell_summons(t, seen)
        for n in self.spell_script.get(spell, ()):
            out |= self.cpp_summons(n)
        return out

    def cpp_summons(self, script):
        ids = self.cpp.get(script)
        if not ids:
            return set()
        out = {x for x in ids['npc'] if x in self.ct}
        for s in ids['spell']:
            if s in self.spell:
                for e, m in zip(self.spell[s][0], self.spell[s][1]):
                    if e == 28 and m in self.ct:
                        out.add(m)
        return out

    def sai_summons(self, st, entry, quest=None):
        """Creatures the SmartAI of an entry summons. With `quest`, a script that names other quests only is skipped."""
        rows = self.sai.get((st, entry), [])
        if quest:
            named = {r[1] for r in rows if r[0] in (19, 20) and r[1]}
            if named and quest not in named:
                return set()
        out, todo, seen = set(), list(rows), set()
        while todo:
            r = todo.pop()
            a, p = r[3], r[4:]
            lists = []
            if a == 12:
                out.add(p[0])
            elif a == 107:
                out |= self.groups.get((st, entry, p[0]), set())
            elif a in (11, 85, 86, 134):
                out |= self.spell_summons(p[0])
            elif a == 80:
                lists = [p[0]]
            elif a == 87:
                lists = [x for x in p if x]
            elif a == 88:
                lists = range(p[0], min(p[1], p[0] + 20) + 1)
            for l in lists:
                if l not in seen:
                    seen.add(l)
                    todo += self.sai.get((9, l), [])
        return {e for e in out if e in self.ct}

    def summons(self, kind, entry, quest=None):
        """(summoned creatures, script name the scan could not read or '')."""
        t = (self.ct if kind == 'c' else self.gt).get(entry)
        if not t:
            return set(), ''
        out, bad = self.sai_summons(0 if kind == 'c' else 1, entry, quest), ''
        if kind == 'g':
            ev = {3: 6, 10: 2}.get(t['type'])
            if ev:
                out |= self.events.get(t['data'][ev], set())
            if t['type'] == 10:
                out |= self.spell_summons(t['data'][10])
        s = t['script']
        if s not in ('', 'NULL'):
            if s in self.cpp:
                named = self.cpp[s]['quest']
                if not (quest and named and quest not in named):
                    out |= self.cpp_summons(s)
                    if self.cpp[s]['blind']:
                        bad = s + ' (summons ' + ', '.join(sorted(self.cpp[s]['blind'])) + ')'
            else:
                bad = s
        return out - {entry}, bad


# --------------------------------------------------------------------------- the scan
def judge(w: World, q: dict) -> Result:
    I = int
    qid, races = I(q['ID']), I(q['AllowableRaces'])
    r = Result(qid, q['LogTitle'], I(q['QuestLevel']), I(q['QuestSortID']), I(q['QuestInfoID']), I(q['SuggestedGroupNum']))
    involved, objects, seen = [], set(), set()

    def show(e):
        c = w.ct[e]
        return f"{c['name']} {e}" + (f" (rank {c['rank']})" if c['rank'] in ELITE else '')

    def fight(e, how):
        """One creature the player has to beat. False when it is an elite (or no plain solo fight)."""
        c = w.ct[e]
        if c['rank'] in ELITE:
            return False
        if max(c['hp'], c['dmg']) > TOUGH:
            r.unclear.append(f"{how} {show(e)}: rank {c['rank']} but health x{c['hp']:g}, damage x{c['dmg']:g}")
        if r.level > 0 and c['lo'] > r.level + 4:
            r.unclear.append(f"{how} {show(e)}: level {c['lo']} for a level {r.level} quest")
        return True

    def live(entries):
        return [e for e in entries if e in w.spawn]

    def place(spawns, what):
        out = [s for s in spawns if s[0] not in w.instance]
        if spawns and not out:
            r.unclear.append(f'{what}: only inside an instance (map {spawns[0][0]})')
            return
        share, who = w.elites_near(out, races)
        if share >= 0.5:
            r.unclear.append(f'{what}: hostile elites round {share:.0%} of the spawns: ' + ', '.join(map(show, who[:4])))
        elif share:
            r.facts.append(f'{what}: hostile elites round {share:.0%} of the spawns: ' + ', '.join(map(show, who[:4])))

    # kill / use objectives
    n_obj = 0
    for i in range(1, 5):
        e = I(q[f'RequiredNpcOrGo{i}'])
        if not e:
            continue
        n_obj += 1
        if e < 0:
            objects.add(-e)
            place(w.gspawn.get(-e, []), f"object {w.gt.get(-e, {}).get('name')} {-e}")
            involved.append(('g', -e))
            continue
        if e not in w.ct:
            r.unclear.append(f'target {e} does not exist')
            continue
        src = [e] + [x for x, c in w.ct.items() if e in c['credit']]
        real = live(src) or ([e] if w.ct[e]['rank'] in ELITE and not w.friendly(e, races) else [])
        actors = {a for a in w.credit_by.get(e, ()) if a != (0, e)}
        for st, a in actors:
            if st in (0, 1):
                involved.append(('c' if st == 0 else 'g', a))
        fine = []
        for x in real:
            if fight(x, 'target'):
                fine.append(x)
            elif not w.friendly(x, races):
                pass
            else:
                r.unclear.append(f'target {show(x)}: elite, but friendly to the player')
                fine.append(x)
        if real and not fine:
            r.keep.append('target ' + ', '.join(map(show, real)))
        elif not real:
            r.facts.append(f'target {show(e)} never spawned')
            if not actors:
                r.unclear.append(f'target {show(e)}: never spawned, no script found that credits it')
            for st, a in actors:
                if st == 0 and a in w.ct and w.ct[a]['rank'] in ELITE:
                    r.unclear.append(f'credit for {e} comes from {show(a)}')
        else:
            r.facts.append('target ' + ', '.join(map(show, fine)))
        for x in fine:
            involved.append(('c', x))
        place([s for x in fine for s in w.spawn.get(x, ())], f'target {w.ct[e]["name"]}')

    # item objectives
    items = {I(q[f'RequiredItemId{i}']) for i in range(1, 7)} | {I(q[f'ItemDrop{i}']) for i in range(1, 5)}
    start = I(q['StartItem'])
    items -= {0}
    for it in sorted(items):
        n_obj += it != start
        t = w.item.get(it)
        nm = f"item {t['name'] if t else '?'} {it}"
        if t:
            involved.append(('i', it))
        if it == start:
            continue
        cre, gos, box, todo = set(), set(), set(), [it]
        while todo:                             # the item itself, or the container it comes in
            x = todo.pop()
            cre |= w.item_cre.get(x, set())
            gos |= w.item_go.get(x, set())
            new = w.inside.get(x, set()) - box if len(box) < 50 else set()
            box |= new
            todo += new
        cre = sorted(cre)
        cl, gl = live(cre), [g for g in gos if g in w.gspawn]
        other = set(w.item_other.get(it, ()))
        if box and (cre or gos):
            other.discard('container')
        if t and t['cls'] != 12 and not (cre or gl):
            other.add('not a quest item')
        if w.item_spell.get(it):
            other.add('made by a spell')
            for s in w.item_spell[it]:
                involved.append(('s', s))
            if t and t['cls'] == 12 and not (cl or gl):
                r.unclear.append(f'{nm}: made by a spell, the scan cannot see what it is used on')
        easy = [e for e in cl if w.ct[e]['rank'] not in ELITE]
        hard = [e for e in cl if e not in easy]
        if easy and hard and t['cls'] == 12:
            r.unclear.append(f'{nm}: also drops from elites: ' + ', '.join(map(show, hard[:4])))
        if len(easy) > 12:
            r.facts.append(f'{nm}: dropped by {len(easy)} non-elite creatures')
        else:
            for e in easy:
                fight(e, f'{nm} from')
                involved.append(('c', e))
            place([s for e in easy for s in w.spawn[e]], f'{nm} droppers')
        for g in gl:
            objects.add(g)
            involved.append(('g', g))
        if gl and not easy:
            place([s for g in gl for s in w.gspawn[g]], f"{nm} object {w.gt[gl[0]]['name']}")
        if easy or gl or other:
            r.facts.append(f"{nm}: " + ', '.join([show(e) for e in easy[:5]] + [f"object {w.gt[g]['name']} {g}" for g in gl[:4]]
                                                 + sorted(other)))
        elif cl:
            r.keep.append(f'{nm} drops only from ' + ', '.join(map(show, cl[:5])))
        elif cre:
            bosses = [e for e in cre if w.ct[e]['rank'] in ELITE]
            (r.keep if len(bosses) == len(cre) else r.unclear).append(
                f'{nm} drops only from summoned ' + ', '.join(map(show, cre[:5])))
            for e in cre:
                if e not in bosses:
                    fight(e, f'{nm} from summoned')
                    if not any(w.credit_by.get(e, ())):
                        r.facts.append(f'summoned dropper {show(e)}')
        else:
            r.unclear.append(f'{nm}: no source found')
    if start and start in w.item:
        involved.append(('i', start))

    # giver, ender, scripted credit, what all of them summon
    givers = [('c', e) for e in q['_start_c']] + [('g', e) for e in q['_start_g']]
    enders = [('c', e) for e in q['_end_c']] + [('g', e) for e in q['_end_g']]
    credit = [('c' if st == 0 else 'g', e) for st, e in w.quest_by.get(qid, ()) if st in (0, 1)]
    trig = w.trigger.get(qid, [])
    scripted = I(q['SpecialFlags'] if q['SpecialFlags'] != 'NULL' else 0) & 2 or q['AreaDescription'] not in ('', 'NULL')
    if not scripted and not n_obj:
        r.facts.append('no objective: go and talk')
        enders_act = False
    else:
        enders_act = True
    if trig:
        r.facts.append('explore ' + ', '.join(f'{x:.0f} {y:.0f}' for _, x, y, _, _ in trig))
        place(trig, 'area to explore')
    if scripted:
        if not trig:
            r.facts.append('credit from a script (escort or event)')
            if not credit:
                r.unclear.append('credit comes from a script the scan did not find')
            for kind, e in credit:
                sp = w.spawn.get(e) if kind == 'c' else None
                if sp and w.walk.get(e):
                    n = len(w.walk[e])
                    share, who = w.elites_near([(sp[0][0], x, y, z, sp[0][4]) for x, y, z in w.walk[e]], races)
                    r.facts.append(f'{show(e)} walks {n} points')
                    if share:
                        r.unclear.append(f'escort route of {show(e)}: hostile elites at {share:.0%} of its points: '
                                         + ', '.join(map(show, who[:4])))
        else:
            r.facts.append('no objective: go and talk')
    for kind, e in enders:
        sp = (w.spawn if kind == 'c' else w.gspawn).get(e, [])
        if not sp:
            r.unclear.append(f"ender {(w.ct if kind == 'c' else w.gt).get(e, {}).get('name')} {e} is not spawned: what brings it?")
        place(sp, f"ender {(w.ct if kind == 'c' else w.gt).get(e, {}).get('name')} {e}")
    for kind, e in credit:
        if scripted and kind == 'c' and e in w.ct and w.ct[e]['rank'] in ELITE:
            r.unclear.append(f'scripted credit from {show(e)}')
    for kind, e in dict.fromkeys(givers + (enders if enders_act else []) + credit + involved):
        if (kind, e) in seen:
            continue
        seen.add((kind, e))
        if kind == 's':
            got, bad = w.spell_summons(e), ''
        elif kind == 'i':
            got, bad = set(), ''
            for s in w.item[e]['spells']:
                got |= w.spell_summons(s)
        else:
            got, bad = w.summons(kind, e, qid)
        nm = {'c': w.ct, 'g': w.gt, 'i': w.item}.get(kind, {}).get(e, {}).get('name', f'spell {e}')
        if bad:
            r.unclear.append(f'{nm} {e}: C++ script not readable: {bad}')
        for s in sorted(got):
            if w.ct[s]['rank'] in ELITE and w.hostile(s, races):
                r.unclear.append(f'{nm} {e} brings in elite {show(s)}')
            elif w.hostile(s, races):
                fight(s, f'{nm} {e} brings in')
                r.facts.append(f'{nm} {e} brings in {show(s)}')
    r.unclear = list(dict.fromkeys(r.unclear))
    r.verdict = 'DEAD' if not (givers or q['_other']) else 'KEEP' if r.keep or qid in REVIEWED else 'UNCLEAR' if r.unclear else 'CLEAR'
    if qid in REVIEWED:
        r.keep.append('reviewed: ' + REVIEWED[qid])
    return r


def scan(quests=(), echo=lambda *_: None):
    """[Result] for every tagged quest (or only `quests`, tagged or not)."""
    from lib.quest_render import PROJECT
    w = World(PROJECT / 'Zeppelin-Core', echo)
    where = (f"q.ID IN ({','.join(str(int(x)) for x in quests)})" if quests else
             f"(q.QuestInfoID = 1 OR (q.SuggestedGroupNum > 0 AND q.QuestInfoID NOT IN ({','.join(map(str, OUT_OF_SCOPE))})))")
    cols = ['ID', 'LogTitle', 'QuestLevel', 'QuestSortID', 'QuestInfoID', 'SuggestedGroupNum', 'AllowableRaces', 'StartItem', 'AreaDescription']
    cols += [f'RequiredNpcOrGo{i}' for i in range(1, 5)] + [f'RequiredItemId{i}' for i in range(1, 7)]
    cols += [f'ItemDrop{i}' for i in range(1, 5)]
    rows = _dicts(f"SELECT {', '.join('q.' + c for c in cols)}, IFNULL(a.SpecialFlags, 0) SpecialFlags FROM quest_template q "
                  f'LEFT JOIN quest_template_addon a ON a.ID = q.ID WHERE {where} ORDER BY q.ID')
    rel = {}
    for key, t in (('_start_c', 'creature_queststarter'), ('_end_c', 'creature_questender'),
                   ('_start_g', 'gameobject_queststarter'), ('_end_g', 'gameobject_questender')):
        d = rel[key] = defaultdict(list)
        for i, x in _q(f'SELECT id, quest FROM {t}'):
            d[int(x)].append(int(i))
    other = {int(x) for x, in _q('SELECT startquest FROM item_template WHERE startquest > 0 UNION SELECT quest FROM '
                                 'game_event_creature_quest UNION SELECT quest FROM game_event_gameobject_quest')}
    echo(f'judging {len(rows)} quests ...')
    out = []
    for q in rows:
        for key, d in rel.items():
            q[key] = d.get(int(q['ID']), [])
        q['_other'] = int(q['ID']) in other
        out.append(judge(w, q))
    return out


def sql(results, header: str) -> str:
    """Idempotent UPDATEs that make every quest in `results` a plain solo quest, grouped by zone."""
    from lib.quest_render import _dbc
    zone = {int(r['id']): r['name_enus'] for r in _dbc('SELECT id, name_enus FROM areatable')}
    sort = {-int(r['id']): r['name_enus'] for r in _dbc('SELECT id, name_enus FROM questsort')}
    by = defaultdict(list)
    for r in results:
        by[(zone.get(r.sort) if r.sort > 0 else sort.get(r.sort)) or f'sort {r.sort}'].append(r)
    out = [header.rstrip(), '']
    for z in sorted(by):
        out.append(f'-- {z}')
        for r in sorted(by[z], key=lambda r: r.id):
            was = 'Group' + (f', {r.suggested} players' if r.suggested else '')
            out.append(f'-- {r.title.strip()} (level {r.level}): was {was}')
            out.append(f'UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = {r.id};')
        out.append('')
    return '\n'.join(out)
