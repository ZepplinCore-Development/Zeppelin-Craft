"""ACF-007: dungeon and raid loot the Encounter Journal does not show because a hand-kept list lacks it.

The generator finds a boss's own loot by itself. A chest a boss leaves, and the bosses of a group (a council, the Opera,
the Ring of Law), it only knows from cli/data/journal_chests.json and cli/lib/loot/data/encounter_chests.json. This looks
for them the other way round, from the live world database and the C++ scripts, and lists what no page shows:

  * chest = gameobject type 3 with at least GEAR_MIN items a page would show, one of them blue+ armour or weapon, that
    belongs to an instance: spawned on its map, named in the scripts of its folder (instance_template.script says which
    map that is), summoned there by SmartAI, or with the name of such a chest (Thorim's hard-mode chest is "id + 1" in
    the script). Ore, herbs, quest objects and supply crates fall out by the item rule.
  * boss without loot = a journal boss whose page is empty on every difficulty.
  * creature of a group = one the scripts of the instance name, with gear of its own that no boss page shows.

A chest counts as shown when journal.build() really used it (encounter['gos']), not when a list names it: an entry whose
encounter_label fits no journal boss shows nothing, and is reported as such.
Which boss a chest belongs to is read from, in this order: a chest of the same name on a page, the chest's name, the
script around its use, the one empty page of the instance, the nearest boss. The line says which.
"""
from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from lib import boss_spells

GEAR_MIN = 2
NEAR = 80                        # yards from a chest to the boss it may belong to
COMMON = {'lord', 'king', 'queen', 'high', 'dark', 'black', 'grand', 'great', 'champion', 'champions', 'event', 'chest',
          'cache', 'boss', 'commander', 'captain', 'keeper', 'master', 'general', 'baron', 'prince', 'the', 'from',
          'overlord', 'warlord', 'ancient', 'council', 'encounter', 'data', 'spawn', 'normal', 'heroic', 'hero'}
_NUM = re.compile(r'(?<![\w.])(\d{4,7})(?![\w.])')
_DEF = re.compile(r'^\s*(?:#define\s+)?([A-Z]\w+)\s*(?:=\s*|\s)[^\n]*$', re.M)
_CREATURE = re.compile(r'(?:NPC|BOSS|MOB|CREATURE)_')
_OTHER = re.compile(r'(?:SOUND|SAY|EMOTE|TEXT|GOSSIP|QUEST|ITEM|AREA|MUSIC|ACHIEV\w*|CRITERIA)_')
_CREATED = re.compile(r'void\s+(?:\w+::)?(\w+)\s*\([^;{}]*\)[^;{}]*\{')
_IDENT = re.compile(r'\b(?:DATA|BOSS|NPC|TYPE|ENCOUNTER|EVENT|GO)_\w+|\b[A-Z][A-Z_0-9]{3,}\b')


def _norm(s: str) -> str:
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def _words(name: str) -> List[str]:
    """The telling words of a boss name: Ley-Guardian Eregos -> guardian, eregos; Ring of Law -> ringoflaw."""
    w = [_norm(x) for x in re.split(r'[\s\-,&]+', name)] + [_norm(name)]
    return [x for x in w if len(x) >= 4 and x not in COMMON]


class _Scripts:
    """The C++ of each instance: map -> {file: text}, comments kept (they often name the boss)."""

    def __init__(self, db, maps: Set[int]):
        by_script = {r['script']: r['map'] for r in db.w("SELECT map, script FROM instance_template WHERE script <> ''")}
        text = {f: f.read_text(encoding='utf-8', errors='replace') for root in boss_spells.SCRIPT_DIRS if root.exists()
                for f in root.rglob('*') if f.suffix in ('.cpp', '.h')}
        home: Dict[Path, Set[int]] = defaultdict(set)
        self.files: Dict[int, Dict[Path, str]] = defaultdict(dict)
        for f, t in text.items():                      # an instance script is instance_x.cpp, script instance_x
            m = by_script.get(f.stem) if f.suffix == '.cpp' else None
            if m not in maps:
                continue
            if boss_spells.CORE / 'modules' in f.parents:       # a module keeps many instances in one folder
                for g in [f, *boss_spells._includes(f, t)]:
                    if g in text:
                        self.files[m][g] = text[g]
            else:
                home[f.parent].add(m)
        for f, t in text.items():
            for p in f.parents:
                if p in home:
                    if len(home[p]) == 1:              # a folder of several instances names no one map
                        self.files[next(iter(home[p]))][f] = t
                    break

    def numbers(self, m: int) -> Tuple[Set[int], Set[int]]:
        """(numbers that can be an object or a spell, numbers that are a creature) in the scripts of a map."""
        things, creatures = set(), set()
        for t in self.files.get(m, {}).values():
            for line in t.split('\n'):
                found = {int(n) for n in _NUM.findall(line)}
                if not found:
                    continue
                d = _DEF.match(line)
                if (d and _CREATURE.match(d.group(1))) or 'SummonCreature(' in line:
                    creatures |= found
                elif not d or not _OTHER.match(d.group(1)):
                    things |= found
        return things, creatures

    def uses(self, m: int, number: int) -> List[Tuple[Path, str, int]]:
        """(file, text, position) where the number, or the constant that holds it, stands; the definition itself last."""
        num = re.compile(rf'(?<![\w.]){number}(?![\w.])')
        code, defs, names = [], [], set()
        for f, t in self.files.get(m, {}).items():
            for x in num.finditer(t):
                a, b = t.rfind('\n', 0, x.start()) + 1, t.find('\n', x.end())
                d = _DEF.match(t[a:b if b >= 0 else len(t)])
                (defs if d else code).append((f, t, x.start()))
                if d:
                    names.add(d.group(1))
        for f, t in self.files.get(m, {}).items():
            for n in names:
                for x in re.finditer(rf'\b{n}\b', t):
                    if not any(f == g and abs(p - x.start()) < 200 and '\n' not in t[min(p, x.start()):max(p, x.start())]
                               for g, _, p in defs):
                        code.append((f, t, x.start()))
        return code + defs


def _spell_summons(db) -> Dict[int, int]:
    """spell -> the gameobject it summons (effects 50, 76, 104-107)."""
    cols = [r['Field'] for r in db.d('SHOW COLUMNS FROM spell')]
    out = {}
    for k in (1, 2, 3):
        misc = next((c for c in (f'effect_misc_value_a_{k}', f'effect_misc_value_{k}', f'effect_misc_{k}') if c in cols), None)
        if misc is None:
            raise ValueError('spell table: no misc value column for effect ' + str(k))
        for r in db.d(f'SELECT id, {misc} g FROM spell WHERE effect_{k} IN (50, 76, 104, 105, 106, 107) AND {misc} > 0'):
            out[r['id']] = r['g']
    return out


def report(db, collected: dict, only: str = '') -> List[Tuple[str, str, str]]:
    """(instance, boss or '', line) rows. collected: from journal.build(collect=...). only = part of an instance name."""
    from lib import journal
    loot = journal._Loot(db)
    encs = collected['encounters']
    insts = [i for i in collected['instances'] if not i.get('zone')]
    on_map = defaultdict(list)                         # map -> [(instance name, encounter)], bosses only
    for i in insts:
        for k in i['enc']:
            if not encs[k - 1].get('trash'):
                on_map[i['map']].append((i['name'], encs[k - 1]))
    maps = set(on_map)
    fmt = ','.join(map(str, sorted(maps)))
    inst_name = {i['map']: i['name'] for i in reversed(insts)}
    labels = {(i['name'], d): lab for i in insts for d, lab, _ in i['diffs']}
    scripts = _Scripts(db, maps)
    objects, creatures = {}, {}
    for m in maps:
        objects[m], creatures[m] = scripts.numbers(m)
    skip = {(x['map'], x.get('gameobject') or x.get('creature')) for x in
            json.loads(journal.EXTRA_CHESTS_FILE.read_text(encoding='utf-8')).get('not_missing', [])}

    def gear(drops: Dict[int, float]) -> Tuple[Set[int], bool]:
        """The items a page would show, and whether they are boss loot."""
        journal._load_items(db, loot.items, set(drops) - set(loot.items))
        got = {i for i, p in drops.items() if i in loot.items and journal._notable(loot.items[i], p)}
        return got, len(got) >= GEAR_MIN and any(loot.items[i]['Quality'] >= 3 and loot.items[i]['class'] in (2, 4) for i in got)

    # -- which creature and object belongs to which instance
    spawned = defaultdict(set)                         # creature -> maps
    where = defaultdict(list)                          # (map, creature) -> positions
    for r in db.w(f'SELECT id, map, position_x x, position_y y, position_z z FROM creature WHERE map IN ({fmt})'):
        spawned[r['id']].add(r['map'])
        where[r['map'], r['id']].append((r['x'], r['y'], r['z']))
    chests = {r['entry']: r['name'] for r in db.w('SELECT entry, name FROM gameobject_template WHERE type = 3 AND data1 > 0')}
    at = defaultdict(list)                             # (map, chest) -> positions
    belongs = defaultdict(set)                         # chest -> maps
    for r in db.w(f'SELECT id, map, position_x x, position_y y, position_z z FROM gameobject WHERE map IN ({fmt})'):
        if r['id'] in chests:
            belongs[r['id']].add(r['map'])
            at[r['map'], r['id']].append((r['x'], r['y'], r['z']))
    by_spell = _spell_summons(db)
    for m in maps:
        for n in objects[m]:
            for go in (n, by_spell.get(n)):
                if go in chests:
                    belongs[go].add(m)
    # SmartAI: 12 = summon creature, 50 = summon object, 11 / 85 = cast; a creature's map = its spawns or its instance's scripts
    sai = db.w('SELECT entryorguid e, source_type t, action_type a, action_param1 p FROM smart_scripts '
               'WHERE action_type IN (11, 12, 50, 85) AND source_type IN (0, 9) AND entryorguid > 0')
    home = defaultdict(set, {e: set(ms) for e, ms in spawned.items()})
    for m in maps:
        for n in creatures[m]:
            home[n].add(m)
    for _ in range(3):                                 # summoned by a summoned creature
        for r in sai:
            if r['a'] == 12:
                home[r['p']] |= home.get(r['e'] // 100 if r['t'] == 9 else r['e'], set())
    summoner = defaultdict(set)
    for r in sai:
        go = r['p'] if r['a'] == 50 else by_spell.get(r['p']) if r['a'] in (11, 85) else None
        who = r['e'] // 100 if r['t'] == 9 else r['e']
        if go in chests and home.get(who):
            belongs[go] |= home[who]
            summoner[go].add(who)

    # -- the chests with boss loot, and their nameless variants
    good = {}
    listed: Dict[int, List[str]] = defaultdict(list)
    for c in journal._load_chests():
        gos = [c.get('gameobject_id')] + [g for v in (c.get('gameobject_by_difficulty') or {}).values()
                                          for g in (v if isinstance(v, list) else [v])]
        for g in {g for g in gos if g}:
            if c.get('encounter_label') not in listed[g]:
                listed[g].append(c.get('encounter_label'))
    for g in chests:
        got, boss_loot = gear(loot.gameobject(g))
        if boss_loot:
            good[g] = got
    maps_of_name = defaultdict(set)
    for g in good:
        if belongs.get(g):
            maps_of_name[_norm(chests[g])] |= belongs[g]
    for g in good:
        if not belongs.get(g):
            belongs[g] = set(maps_of_name.get(_norm(chests[g]), ()))

    shown = defaultdict(set)                           # map -> chests on a page
    name_on = {}                                       # (map, chest name) -> (instance, encounter)
    for m, rows in on_map.items():
        for iname, e in rows:
            for g in {g for v in (e.get('gos') or {}).values() for g in v}:
                shown[m].add(g)
                name_on.setdefault((m, _norm(chests.get(g, ''))), (iname, e))
    empty = defaultdict(list)
    for m, rows in on_map.items():
        for iname, e in rows:
            if not e.get('optional') and not any(e['loot'].values()):
                empty[m].append((iname, e))

    ids = {id(e): {x for x in [e['creature'], *(e.get('cres') or {}).values(), *(e.get('group') or [])] if x}
           for rows in on_map.values() for _, e in rows}
    script_of = {}
    every = sorted({x for v in ids.values() for x in v})
    for part in journal._chunks(every, 2000):
        script_of.update({r['entry']: r['ScriptName'] for r in db.w(
            f"SELECT entry, ScriptName FROM creature_template WHERE entry IN ({','.join(map(str, part))}) AND ScriptName <> ''")})

    def by_word(m: int, txt: str):
        """The boss a piece of text names: the longest of his words in it."""
        t, best = _norm(txt), None
        for iname, e in on_map[m]:
            for w in _words(e['name']):
                if w in t and (best is None or len(w) > best[0]):
                    best = (len(w), iname, e)
        return best and best[1:]

    def by_script(m: int, number: int):
        uses = scripts.uses(m, number)
        for f, t, p in uses:                           # the line itself, comment included
            a, b = t.rfind('\n', 0, p) + 1, t.find('\n', p)
            hit = by_word(m, t[a:b if b >= 0 else len(t)])
            if hit:
                return hit + (f.name,)
        for f, t, p in uses:                           # the boss whose script this file is
            if f.name.startswith('boss'):
                for iname, e in on_map[m]:
                    if any(re.search(rf'\b{re.escape(script_of[x])}\b', t) for x in ids[id(e)] if x in script_of):
                        return iname, e, f.name
                hit = by_word(m, f.stem)
                if hit:
                    return hit + (f.name,)
        for f, t, p in uses:                           # the nearest name above it in the same function
            a, b = t.rfind('\n', 0, p) + 1, t.find('\n', p)
            if f.suffix != '.cpp' or _DEF.match(t[a:b if b >= 0 else len(t)]):
                continue
            head = None
            for head in _CREATED.finditer(t, max(0, p - 6000), p):
                pass
            if head and head.group(1) in ('OnGameObjectCreate', 'OnCreatureCreate', 'OnGameObjectRemove', 'OnCreatureRemove'):
                continue                               # only keeps its guid: the names above it are other objects
            top = max(head.end() if head else 0, p - 1500)
            for x in reversed(_IDENT.findall(t[top:p])):
                hit = by_word(m, x)
                if hit:
                    return hit + (f'{f.name}, a guess: he is named just before it',)
        return None

    def nearest(m: int, spots):
        best = None
        for iname, e in on_map[m]:
            for x in ids[id(e)]:
                for q in where.get((m, x), []):
                    for s in spots:
                        d = math.dist(s, q)
                        if d <= NEAR and (best is None or d < best[0]):
                            best = (d, iname, e)
        return best

    def owner(m: int, g: int):
        """(instance, encounter or None, how it is known)"""
        hit = name_on.get((m, _norm(chests[g])))
        if hit:
            return hit + ('another chest of this name is on the page',)
        hit = by_word(m, chests[g])
        if hit:
            return hit + ('by the name of the chest',)
        for lab in listed.get(g, []):
            hit = by_word(m, lab)
            if hit:
                return hit + ('by its label in the list',)
        for w in summoner.get(g, ()):
            for iname, e in on_map[m]:
                if w in ids[id(e)]:
                    return iname, e, 'the boss summons it'
        hit = by_script(m, g)
        if hit:
            return hit[0], hit[1], f'by {hit[2]}'
        if len(empty[m]) == 1:
            return empty[m][0] + ('a guess: the only page without loot there',)
        hit = nearest(m, at.get((m, g), []))
        if hit:
            return hit[1], hit[2], f'a guess: the nearest boss, {hit[0]:.0f} yd away'
        return inst_name[m], None, ''

    out, explained = [], set()
    encounter_of = {(m, _norm(e['name'])): iname for m, rows in on_map.items() for iname, e in rows}
    no_mode = defaultdict(int)                         # listed for a boss of the journal, on a difficulty the journal lacks there
    for g in sorted(good):
        for m in sorted(belongs[g] & maps):
            if g in shown[m] or (m, g) in skip:
                continue
            page = next((encounter_of[m, _norm(x)] for x in listed.get(g, []) if (m, _norm(x)) in encounter_of), None)
            if page:
                no_mode[page] += 1
                continue
            iname, e, how = owner(m, g)
            why = f"; listed as {', '.join(map(repr, listed[g]))}, which fits no boss of the journal" if listed.get(g) else ''
            if e is None:
                files = sorted({f.name for f, _, _ in scripts.uses(m, g) if f.suffix == '.cpp'})
                how = 'boss not clear' + (f", see {', '.join(files)}" if files else '')
            else:
                explained.add((m, _norm(e['name'])))
            out.append((iname, e['name'] if e else '', f'chest not shown: {chests[g]} ({g}), {len(good[g])} items [{how}]{why}'))

    for iname, n in no_mode.items():
        out.append((iname, '', f'{n} listed chests are for a difficulty the journal does not have here'))

    # -- creatures of a group: named in the instance's scripts, own gear, on no boss page. Gear on the Trash page only
    #    counts as missing when the creature has a script of its own in a boss_*.cpp (Lord Kri, not a Blackwing Warlock)
    trash_items = defaultdict(set)
    for i in insts:
        for k in i['enc']:
            if encs[k - 1].get('trash'):
                trash_items[i['map']].update(x for keep in encs[k - 1]['loot'].values() for x, _, _ in keep)
    page_items = defaultdict(set)
    for m, rows in on_map.items():
        for _, e in rows:
            for keep in e['loot'].values():
                page_items[m].update(i for i, _, _ in keep)
    known = {x for v in ids.values() for x in v}
    clones = set()
    for r in db.w('SELECT difficulty_entry_1 a, difficulty_entry_2 b, difficulty_entry_3 c FROM creature_template '
                  'WHERE difficulty_entry_1 + difficulty_entry_2 + difficulty_entry_3 > 0'):
        clones |= {r['a'], r['b'], r['c']}
    cand = sorted(e for e, ms in home.items() if ms & maps and e not in known | clones)
    for part in journal._chunks(cand, 2000):
        for r in db.w(f"SELECT entry, name, lootid, ScriptName FROM creature_template WHERE lootid > 0 AND `rank` > 0 AND entry IN ({','.join(map(str, part))})"):
            for m in sorted(home[r['entry']] & maps):
                boss_file = r['ScriptName'] and next((f for f, t in scripts.files.get(m, {}).items() if f.name.startswith('boss')
                                                      and re.search(rf"\b{re.escape(r['ScriptName'])}\b", t)), None)
                if (m, r['entry']) in skip or (r['entry'] not in creatures[m] and not boss_file):
                    continue
                got, boss_loot = gear(loot.creature(r['lootid']))
                new = {i for i in got if i not in page_items[m] and (boss_file or i not in trash_items[m])
                       and loot.items[i]['Quality'] >= 3
                       and loot.items[i]['class'] in (2, 4)}
                if not boss_loot or len(new) < GEAR_MIN:
                    continue
                hit = boss_file and by_word(m, boss_file.stem)
                hit = hit + (boss_file.name,) if hit else by_script(m, r['entry'])
                if not hit and len(empty[m]) == 1:
                    hit = empty[m][0] + ('a guess: the only page without loot there',)
                if hit:
                    explained.add((m, _norm(hit[1]['name'])))
                out.append((hit[0] if hit else inst_name[m], hit[1]['name'] if hit else '',
                            f"loot of a creature not shown: {r['name']} ({r['entry']}), {len(new)} pieces of gear "
                            f"[{(hit[2] if hit[2].startswith('a guess') else 'by ' + hit[2]) if hit else 'boss not clear'}]"))
    for m, rows in sorted(empty.items()):
        for iname, e in rows:
            if (m, _norm(e['name'])) not in explained:
                out.append((iname, e['name'], 'no loot on any difficulty, and no chest or creature found for it'))
            else:
                out.append((iname, e['name'], 'no loot on any difficulty'))
    order = {i['name']: n for n, i in enumerate(insts)}
    out.sort(key=lambda r: (order.get(r[0], 999), r[1], r[2]))
    return [r for r in out if only.lower() in r[0].lower()]
