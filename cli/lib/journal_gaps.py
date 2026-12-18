"""ACF-248 Encounter Journal gap report: where our bosses fall short of what the journal shows.

Per boss and difficulty (Trash entries are skipped):
  NO_CREATURE   no creature for that difficulty (no difficulty_entry_N, nothing spawned with that spawnMask bit).
  NO_LOOT       no notable loot on that difficulty.
  SAME_LOOT     a harder difficulty drops exactly the items of an easier one (nothing new for the harder mode).
  (chest encounters - council fights, gunship, events - skip NO_CREATURE and NO_MECHANICS: no single boss)
  NO_MECHANICS  the boss casts nothing we can find (no script casts, SmartAI casts or template auras).
  SAME_MECHANICS  (instances built from casts) the boss uses the same abilities on every difficulty: no SmartAI
                row is limited to a difficulty (event_flags 0x02-0x10).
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
    casts = boss_casts(db, want)
    spell_names = {}
    out = []
    for inst in insts:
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
            mine.discard(0)
            wide = _widen(db, mine)
            for d in [x for x, _, _ in inst['diffs']]:
                if d in cres and not cres[d] and not e.get('optional') and not e.get('chest'):
                    row(d, 'NO_CREATURE')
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
            per_diff = any(len(x) > 7 and x[7] for x in e['sections'])
            if mine and len(inst['diffs']) > 1 and 'retail_only' in e and not per_diff:
                row(None, 'SAME_MECHANICS', 'every difficulty uses the same abilities')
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
            for title in dict.fromkeys(e.get('retail_only', [])):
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
    kinds = ['NO_MECHANICS', 'SAME_MECHANICS', 'RETAIL_ONLY', 'UNLISTED', 'NO_TEXT', 'NO_LOOT', 'SAME_LOOT', 'NO_CREATURE']
    lines = ['instance\tbosses\t' + '\t'.join(kinds)]
    encs = collected['encounters']
    for inst in collected['instances']:
        bosses = [encs[i - 1] for i in inst['enc'] if not encs[i - 1].get('trash')]
        k = by.get(inst['name'], {})
        lines.append(f"{inst['name']}\t{len(bosses)}\t" + '\t'.join(str(len(k.get(x, ()))) for x in kinds))
    return lines
