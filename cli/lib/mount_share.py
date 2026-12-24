"""Is every learnable mount in mod-accountbound's share list, with the right gates? (ACI-373)

The module only shares spells listed in auth.account_bound_mount_template, so a new mount is
silently unshared until it gets a row there. See `zep world mount-check` for the rules.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

ALLIANCE, HORDE = 1101, 690          # exact constants the module matches on
ALLIANCE_RACES = ALLIANCE | 2048     # + worgen
HORDE_RACES = HORDE | 256            # + goblin
INTERNAL_ITEM = 0x2000               # item_template.FlagsExtra: never given to players
SKILL_RIDING = 762
CLASS_TRAINER = 0                    # trainer.Type; Requirement = class id

# Mount spells that are deliberately not shared, with the reason.
EXCLUDED = {
    24576: "Foror's Fabled Steed: item 20221 has no source",
    87840: 'Running Wild: worgen racial',
}
# Faction mounts that have no counterpart to give the other side.
NO_TWIN = {
    16055: 'Nightsaber: item has no source, no Horde counterpart',
    16056: 'Ancient Frostsaber: item has no source, no Horde counterpart',
}


@dataclass
class MountCheck:
    listed: int = 0
    learnable: int = 0
    problems: list = field(default_factory=list)


def _item_faction(race: int, flags_extra: int):
    """1101 / 690 when only one faction can use the item, else None."""
    if flags_extra & 1:
        return HORDE
    if flags_extra & 2:
        return ALLIANCE
    ally, horde = race & ALLIANCE_RACES, race & HORDE_RACES
    if race < 0 or bool(ally) == bool(horde):
        return None
    return ALLIANCE if ally else HORDE


def check_mounts(world, auth, dbc) -> MountCheck:
    """world / auth / dbc: callables taking SQL and returning rows as lists of strings."""
    res = MountCheck()
    mounts = {int(i): n for i, n in dbc(
        "SELECT id, spell_name_enus FROM spell WHERE 78 IN "
        "(effect_apply_aura_name_1, effect_apply_aura_name_2, effect_apply_aura_name_3)")}
    # Learn spells (effect 36), for quests and trainers that cast one instead of naming the mount
    teaches = defaultdict(set)
    for row in dbc("SELECT id, effect_1, effect_2, effect_3, effect_trigger_spell_1, "
                   "effect_trigger_spell_2, effect_trigger_spell_3 FROM spell "
                   "WHERE 36 IN (effect_1, effect_2, effect_3)"):
        v = [int(x) for x in row]
        for n in range(3):
            if v[1 + n] == 36 and v[4 + n] in mounts:
                teaches[v[0]].add(v[4 + n])

    def taught(spell):
        return ({spell} if spell in mounts else set()) | teaches.get(spell, set())

    sources = defaultdict(list)      # mount -> where it is learned
    sides = defaultdict(set)         # mount -> factions of its items (None = both)
    profession = {}                  # mount -> (skill, rank) of the item
    class_mask = {}                  # mount -> class mask of its trainer
    for row in world("SELECT entry, FlagsExtra, AllowableRace, RequiredSkill, RequiredSkillRank, "
                     "spellid_1, spellid_2 FROM item_template "
                     "WHERE spellid_1 IN (483, 55884) AND spelltrigger_2 = 6"):
        entry, extra, race, skill, rank, _, spell = (int(x) for x in row)
        if spell not in mounts or extra & INTERNAL_ITEM:
            continue
        sources[spell].append(f'item {entry}')
        sides[spell].add(_item_faction(race, extra))
        if skill not in (0, SKILL_RIDING):
            profession[spell] = (skill, rank)
    for qid, spell in world("SELECT ID, RewardSpell FROM quest_template WHERE RewardSpell <> 0"):
        for m in taught(int(spell)):
            sources[m].append(f'quest {qid}')
    for tid, ttype, req, spell in world(
            "SELECT t.Id, t.Type, t.Requirement, s.SpellId FROM trainer t "
            "JOIN trainer_spell s ON s.TrainerId = t.Id"):
        for m in taught(int(spell)):
            sources[m].append(f'trainer {tid}')
            if int(ttype) == CLASS_TRAINER and int(req):
                class_mask[m] = 1 << (int(req) - 1)

    # Two items, one per faction, may teach the same spell (Kurenai / Mag'har talbuks): neutral
    faction = {m: next(iter(s)) for m, s in sides.items() if len(s) == 1 and None not in s}

    template = {int(r[0]): tuple(int(x) for x in r[1:]) for r in auth(
        "SELECT spell_id, allowable_race, allowable_class, required_skill, required_skill_rank "
        "FROM account_bound_mount_template")}
    pairs = [(int(a), int(h)) for a, h in auth(
        "SELECT alliance_id, horde_id FROM account_bound_factionchange_spells")]
    res.listed, res.learnable = len(template), len(sources)

    def bad(spell, text):
        res.problems.append(f"{spell} {mounts.get(spell, '?')}: {text}")

    for m in sorted(sources):
        if m not in template and m not in EXCLUDED:
            bad(m, f"learnable ({', '.join(sources[m][:3])}) but not in the template or EXCLUDED")
    twins = defaultdict(list)
    for a, h in pairs:
        twins[a].append(h)
        twins[h].append(a)
    for m, (race, cls, skill, rank) in sorted(template.items()):
        if m in EXCLUDED:
            bad(m, 'in the template and in EXCLUDED')
        if m not in mounts:
            bad(m, 'in the template but not a mount spell')
        if m in faction and race != faction[m]:
            bad(m, f'item is for one faction ({faction[m]}) but the template mask is {race}')
        if m in profession and (skill, rank) != profession[m]:
            bad(m, f'item needs skill {profession[m]} but the template has {(skill, rank)}')
        if m in class_mask and cls != class_mask[m]:
            bad(m, f'class trainer mount ({class_mask[m]}) but the template class mask is {cls}')
        if race in (ALLIANCE, HORDE):
            if len(twins[m]) > 1:
                bad(m, f'has {len(twins[m])} twins {twins[m]}; the module uses only one')
            elif not twins[m] and m not in NO_TWIN:
                bad(m, 'faction mount without a twin in account_bound_factionchange_spells')
            for t in twins[m]:
                want = HORDE if race == ALLIANCE else ALLIANCE
                if t not in template or template[t][0] != want:
                    bad(m, f'twin {t} is not in the template with mask {want}')
        elif twins[m]:
            bad(m, f'has a twin {twins[m]} but its mask {race} is not {ALLIANCE} or {HORDE}, '
                   'so the twin is never given')
    return res
