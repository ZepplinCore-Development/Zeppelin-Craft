"""ACF-248 Encounter Journal gap report: where our bosses fall short of what the journal shows.

Per boss and difficulty (Trash entries are skipped):
  NO_CREATURE   no creature for that difficulty (no difficulty_entry_N, nothing spawned with that spawnMask bit).
  NO_LOOT       no notable loot on that difficulty.
  LOW_LOOT      fewer pieces than the bar: every boss 2 on its first difficulty (one guaranteed drop is not a table);
                Classic dungeon Heroic/Mythic 4 (heroicified/mythicified base tables stay as small as the base).
  SAME_LOOT     a harder difficulty drops exactly the items of an easier one (nothing new for the harder mode).
  (chest encounters - council fights, gunship, events - skip NO_CREATURE and NO_MECHANICS: no single boss)
  NO_MECHANICS  the boss casts nothing we can find (no script casts, SmartAI casts or template auras).
  SAME_MECHANICS  (instances built from casts) a harder difficulty adds no ability to those of the easier one
                (SmartAI event_flags 0x02-0x10 and C++ IsHeroic() are what differ); stronger spelldifficulty
                variants are named in the detail but are not a new mechanic, nor is a spell of its own called
                'Heroic X' next to X (Arugal's Heroic Void Bolt), nor an ability it loses. What its script does on that difficulty only
                without casting (summons, action lists, C++ events: boss_spells.other_mechanics) is one. Dungeons with a stock Heroic mode (every
                TBC and WotLK 5-man) are exempt: a stock Heroic that only swaps in stronger variants stays as is.
  NO_MECHANICS  per difficulty too (instances built from casts): the creature exists there but casts nothing
                (every SmartAI ability row flagged for other difficulties only) and its script adds nothing else.
  WEAK_VARIANT  a harder difficulty casts a weaker spell version than the one below it: spelldifficulty_dbc has no
                spell for 5-man Mythic, so the core falls back two steps to the Normal spell (Ingvar's Smash).
  NO_TEXT       no description and no ability sections.
  RETAIL_ONLY   an ability the journal shows (retail section whose spell is in our DBC) that our boss never casts.
  UNLISTED      a spell our boss casts that the journal does not show (candidates for our own ability rows).

What the boss casts = cli/lib/boss_spells.py (SmartAI casts and action lists, the cast calls inside its C++ script
class, creature_template_addon auras; NOT creature_template_spell, the charm bar), widened by spelldifficulty_dbc
variants and one level of triggered spells. Limits are boss_spells' (summons' casts, ALE Lua not followed).
"""
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set

CAST_ACTIONS = (11, 85, 86, 134)          # CAST, SELF_CAST, CROSS_CAST, INVOKER_CAST
_VARIANTS = None
# passives and plumbing a boss casts that are not encounter mechanics
IGNORE_UNLISTED = {'Dual Wield', 'Attack', 'Auto Shot', 'Shoot', 'Throw', 'Berserk', 'Enrage Timer', 'Kill Credit',
                   'Root Self', 'Stun Self', 'Invisibility', 'Stealth Detection', 'Spawn', 'Teleport', 'Despawn',
                   'Duel', 'Bonus Loot', 'Cosmetic', 'Dummy'}


def _norm(x: str) -> str:
    return re.sub(r'[^a-z0-9]', '', (x or '').lower())


def _mechanic(title: str, known: Set[str]) -> str:
    """Normalised title; 'Heroic Void Bolt' or 'Void Bolt (Mythic)' is the Void Bolt of a harder difficulty when the boss
    has a Void Bolt too (`known`: his titles, normalised), not another mechanic. Heroic Strike stays itself."""
    base = _norm(re.sub(r'^(?:Heroic|Mythic)\s+|\s*\((?:Heroic|Mythic)\)$', '', title or ''))
    return base if base in known else _norm(title)


def stock_heroic(inst: dict) -> bool:
    """A 5-man that shipped with a Heroic mode in 3.3.5a: every TBC (exp 1) and WotLK (exp 2) dungeon, no Classic one."""
    return not inst.get('raid') and (inst.get('exp') or 0) >= 1


DIFF_LABEL = {0: 'normal', 1: 'heroic', 2: 'd2', 3: 'd3'}


def boss_casts(db, entries: Set[int]) -> Dict[int, Set[int]]:
    """creature entry -> spell ids its AI casts (cli/lib/boss_spells.py: SmartAI, C++ script class, template auras)."""
    from lib import boss_spells
    return {e: {a.spell for a in ab} for e, ab in boss_spells.boss_abilities(db, entries).items()}


def _widen(db, spells: Set[int]) -> Set[int]:
    """Add spelldifficulty variants (both ways) and the spells they trigger."""
    if not spells:
        return set()
    out = set(spells)
    global _VARIANTS
    if _VARIANTS is None:
        _VARIANTS = db.w("SELECT ID, DifficultySpellID_1 a, DifficultySpellID_2 b, DifficultySpellID_3 c, "
                    "DifficultySpellID_4 d FROM spelldifficulty_dbc")
    for r in _VARIANTS:
        group = {r['a'], r['b'], r['c'], r['d']} - {0}
        if group & out:
            out |= group
    ids = ','.join(map(str, sorted(out)))
    for r in db.d(f"SELECT effect_trigger_spell_1 a, effect_trigger_spell_2 b, effect_trigger_spell_3 c "
                  f"FROM spell WHERE id IN ({ids})"):
        out |= {r['a'], r['b'], r['c']} - {0}
    return out


def report(db, collected: dict) -> List[dict]:
    """Rows {instance, boss, diff, kind, detail}."""
    insts, encs, ct = collected['instances'], collected['encounters'], collected['ct']
    want = set()
    for e in encs:
        for c in (e.get('cres') or {}).values():
            if c:
                want.add(c)
                want |= {ct.get(c, {}).get(f'difficulty_entry_{k}') or 0 for k in (1, 2, 3)} - {0}
    from lib import boss_spells
    whose = {}                            # id(encounter) -> the creatures its page is written from, as in journal.build
    for inst in insts:
        for e in [] if inst.get('zone') else [encs[i - 1] for i in inst['enc']]:
            by = boss_spells.casters(boss_spells.page_key(inst['map'], inst['exp']) or inst['map'], e['name'])
            whose[id(e)] = (inst.get('raid'), set(by.values()) or set(e.get('group') or []) or
                            {next((c for _, c in sorted((e.get('cres') or {}).items()) if c), e['creature'])} - {0, None})
    casts = boss_casts(db, want.union(*(v for _, v in whose.values())))
    others = {raid: boss_spells.other_mechanics(db, set().union(*(v for r, v in whose.values() if bool(r) == raid)), raid)
              for raid in (False, True)}
    spell_names = {}
    out = []
    for inst in insts:
        if inst.get('zone'):
            continue                      # open-world zones (rares) have no gap rules yet (ACF-252)
        labels = {d: lab for d, lab, _ in inst['diffs']}
        for idx in inst['enc']:
            e = encs[idx - 1]
            if e.get('trash'):
                continue
            row = lambda d, kind, detail='': out.append({'instance': inst['name'], 'boss': e['name'],
                                                         'diff': labels.get(d, DIFF_LABEL.get(d, str(d))) if d is not None else '',
                                                         'kind': kind, 'detail': detail})
            cres = e.get('cres') or {}
            mine = set()
            for c in cres.values():
                if c:
                    mine |= casts.get(c, set())
                    for k in (1, 2, 3):
                        mine |= casts.get(ct.get(c, {}).get(f'difficulty_entry_{k}') or 0, set())
            for c in whose[id(e)][1]:
                mine |= casts.get(c, set())           # Balnazzar: every cast is in Dathrohan's script
            mine.discard(0)
            wide = _widen(db, mine)
            for d in [x for x, _, _ in inst['diffs']]:
                if d in cres and not cres[d] and not e.get('optional') and not e.get('chest'):
                    row(d, 'NO_CREATURE')
                if e.get('only') and d not in e['only']:
                    continue                                  # not spawned on this difficulty (Panzor on Normal)
                if not e['loot'].get(d):
                    row(d, 'NO_LOOT')
            seen = []
            for d in sorted(e['loot']):
                cur = {i for i, _, _ in e['loot'][d]}
                for pd, prev in seen:
                    if cur and cur == prev:
                        row(d, 'SAME_LOOT', f"same items as {labels.get(pd, pd)}")
                        break
                seen.append((d, cur))
            first = min(e['loot'] or [0], default=0)
            for d in [x for x, _, _ in inst['diffs']]:
                n = len({i for i, _, _ in e['loot'].get(d, [])}) + len(e.get('picks', {}).get(d, []) or [])
                bar = 2 if d == first else 4 if (inst.get('exp') == 0 and not inst.get('raid')) else 0
                if 0 < n < bar and (d not in cres or cres[d]) and not (e.get('only') and d not in e['only']):
                    row(d, 'LOW_LOOT', f"{n} piece(s), want {bar}+")
            if mine and len(inst['diffs']) > 1 and 'retail_only' in e and not e.get('chest'):
                leaves = [x for x in e['sections'] if x[1] == 2 and (x[4] or x[5])]
                known = {_norm(x[2]) for x in leaves}
                on = lambda d: frozenset(_mechanic(x[2], known) for x in leaves if not (len(x) > 7 and x[7]) or d in x[7])
                order = [x for x, _, _ in inst['diffs'] if x in cres and cres[x] and (not e.get('only') or x in e['only'])]
                extra = [others[bool(inst.get('raid'))].get(c, {}) for c in whose[id(e)][1]]
                does = lambda d: {n for o in extra for n, ds in o.items() if d in ds}
                for a, b in zip(order, order[1:]):
                    if does(b) - does(a):
                        continue                              # its script adds something there that is no cast
                    if not on(b):
                        row(b, 'NO_MECHANICS', 'casts nothing on this difficulty (its ability rows are flagged '
                                               'for other difficulties only)')
                    elif on(b) <= on(a) and not stock_heroic(inst):
                        at = lambda x, d: (x[8] or {}).get(d, x[5]) if len(x) > 8 else x[5]
                        stronger = [x[2] for x in leaves if at(x, b) != at(x, a)]
                        names = {_mechanic(x[2], known): x[2] for x in leaves}
                        lost = sorted(names[x] for x in on(a) - on(b))
                        row(b, 'SAME_MECHANICS', (f"nothing new over {labels.get(a, a)}, and without {', '.join(lost)}" if lost
                                                  else f"same abilities as {labels.get(a, a)}")
                            + (f"; other spell version: {', '.join(stronger)}" if stronger else ''))
                if not inst.get('raid') and 2 in order and 1 in order:
                    at = lambda x, d: (x[8] or {}).get(d, x[5]) if len(x) > 8 else x[5]
                    weak = [x[2] for x in leaves if at(x, 2) == at(x, 0) != at(x, 1)
                            and (not (len(x) > 7 and x[7]) or 2 in x[7])]
                    if weak:
                        row(2, 'WEAK_VARIANT', 'Normal-strength spell on Mythic (no Mythic spelldifficulty slot): '
                            + ', '.join(weak))
            if not mine and not e.get('chest'):
                row(None, 'NO_MECHANICS', 'casts nothing (no script spells, SmartAI casts or template spells)')
            if not e['desc'] and not e['sections']:
                row(None, 'NO_TEXT')
            # retail sections mostly carry SpellID 0: compare by name (ours = names of every spell it can cast)
            need = [x for x in wide if x not in spell_names]
            for chunk in range(0, len(need), 1000):
                part = need[chunk:chunk + 1000]
                for r in db.d(f"SELECT id, spell_name_enus FROM spell WHERE id IN ({','.join(map(str, part))})"):
                    spell_names[r['id']] = r['spell_name_enus'] or ''
            our_names = {_norm(spell_names.get(x, '')) for x in wide} - {''}
            secs = e['sections']
            titles = set()
            for n, (depth, kind, title, body, icon, sid, *_) in enumerate(secs):
                titles.add(_norm(title))
                leaf = n + 1 >= len(secs) or secs[n + 1][0] <= depth
                if 'retail_only' not in e and kind == 2 and leaf and (icon or sid) and _norm(title) not in our_names:
                    row(None, 'RETAIL_ONLY', title)
            for title in [t for t in dict.fromkeys(e.get('retail_only', [])) if t not in IGNORE_UNLISTED]:
                row(None, 'RETAIL_ONLY', f"{title} (dropped from the journal)")
            unlisted = sorted({spell_names.get(x, '') for x in mine} - {''}, key=str.lower)
            unlisted = [x for x in unlisted if _norm(x) not in titles and x not in IGNORE_UNLISTED]
            if unlisted and 'retail_only' not in e:     # instances built from casts list every cast by construction
                row(None, 'UNLISTED', ', '.join(unlisted))
    return out


def summary(rows: List[dict], collected: dict) -> List[str]:
    """Per instance: bosses, and how many have each gap kind."""
    by = defaultdict(lambda: defaultdict(set))
    for r in rows:
        by[r['instance']][r['kind']].add(r['boss'])
    kinds = ['NO_MECHANICS', 'SAME_MECHANICS', 'WEAK_VARIANT', 'RETAIL_ONLY', 'UNLISTED', 'NO_TEXT', 'NO_LOOT', 'LOW_LOOT', 'SAME_LOOT',
             'NO_CREATURE']
    lines = ['instance\tbosses\t' + '\t'.join(kinds)]
    encs = collected['encounters']
    for inst in [i for i in collected['instances'] if not i.get('zone')]:
        bosses = [encs[i - 1] for i in inst['enc'] if not encs[i - 1].get('trash')]
        k = by.get(inst['name'], {})
        lines.append(f"{inst['name']}\t{len(bosses)}\t" + '\t'.join(str(len(k.get(x, ()))) for x in kinds))
    return lines
