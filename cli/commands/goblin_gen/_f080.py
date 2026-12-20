"""Shared helper: ACF-080 Solo World pass for ported Cata creature templates.

Leading underscore -> not a gen domain; loaded by creatures.py / quest_npcs.py via
their sibling-module loader.

Zeppelin has no open-world elites: mod-autobalance does group difficulty, and the
de-L33TER convertor (cli/lib/creature/normal.py, ACF-080 inside the Creature
Scaling feature) turns every stock open-world elite into rank 0 with a capped
HealthModifier/DamageModifier. The Cata ports copied the donor rank as-is, so
Gilneas shipped Horrid Abomination 36231 as a 5x-health elite (ACI-554). This pass
applies the same rule at the source, to every creature_template the port emits:

  rank 1 (elite)       -> 0. If the creature is HOSTILE to the port's players
                          (Gilneas = Alliance, Lost Isles/Kezan = Horde), its
                          HealthModifier / DamageModifier are capped by the
                          de-L33TER category, same per-entry roll as normal.py:
                            named_solo_fight  <= 2 donor spawns in the port (a
                                              unique named target: Koroth, Thyala,
                                              Volcanoth, The Hammer, Gallywix)
                            normal            >= 3 spawns or script-summoned only
                                              (packs: abominations, banshees,
                                              war machines, stealth fighters)
                          The cap is min(donor, roll): a donor value already
                          below the category (Cata elites mostly carry dmg 0.75)
                          stays, so the pass never makes anything harder -
                          except FULL_ROLL entries (user-named bosses that
                          were too easy), which take the roll outright.
                          Friendly elites (Crowley, Liam, trainers, vehicles the
                          player rides) only lose the dragon; their HP is what
                          lets them survive the staged battles and is kept.
  rank 5 (Cata "minus") -> 0. Invalid in 3.3.5a (AC treats it as elite: double XP,
                          the elite dragon). Their low donor HP is the point of
                          the rank (swarm trash) and is kept.
  rank 2 / 4 (rares)   -> kept.
  rank 3 (boss)        -> kept: actors and scripted bosses the player never fights
                          solo (Thrall, Sylvanas 38469/38530, Liam 35551).

School immunities: the ports already ship CreatureImmunitiesId only from the donor
MECHANIC mask (immunities_movement.py, SchoolMask 0), so there is nothing to reset
(ACI-123 / F-187 own school immunities).

Exemptions (EXEMPT below): elites a quest kills with a quest item or a vehicle,
not in melee, may stay elite with donor health. Hostile vehicles the player rides
(KEEP_HEALTH) lose the rank but keep their hull HP.

Scripted encounters stay intact because none of the de-elited ones key on absolute
health: Koroth/Genn/Sylvanas run on SET_DATA/timers, Thyala on her whistle summons.
Lowering HP only ever shortens a fight.
"""
import random

# The de-L33TER table itself (single source of truth: the stock convertor).
from cli.lib.creature.normal import CHALLENGE_TYPES as _L33TER

CATEGORIES = {k: (_L33TER[k].health_min, _L33TER[k].health_max,
                  _L33TER[k].damage_min, _L33TER[k].damage_max)
              for k in ("named_solo_fight", "normal")}
NAMED_MAX_SPAWNS = 2

# EXEMPT: elites a quest kills with a QUEST ITEM or a VEHICLE, not in melee, may stay
# elite with their donor health (Justin, 2026-12-16, ACI-554): the player never trades
# blows with them, so F-080's solo-melee reasoning does not apply and the donor HP is
# tuned to the item/vehicle damage. Donor rank, HealthModifier and DamageModifier kept.
EXEMPT = {
    36231: "Horrid Abomination - 14348 You Can't Take 'Em Alone, killed with gunpowder barrels",
    36233: "Horrid Abomination Credit - 14348 credit dummy of 36231",
    38287: "Forsaken Catapult - 24920 Slowing the Inevitable, bombed from the Captured Riding Bat",
    36682: "The Hammer - 24817 A Goblin in Shark's Clothing, killed from the Mechashark X-Steam",
    38855: "Volcanoth - 24958 Volcanoth!, killed with the Bootzooka (item 84324)",
    39039: "Gnomeregan Stealth Fighter - 25066 The Pride of Kezan, shot down from the bomber",
    39582: "Trade Prince Gallywix - 25251 Final Confrontation, fought in the Ultimate Footbomb Uniform",
}

# KEEP_HEALTH: hostile elites the PLAYER RIDES (spellclick vehicles). They lose the
# dragon like any elite, but their HP is the vehicle's hull, not a fight: kept.
KEEP_HEALTH = {
    36283: "Forsaken Catapult - spellclick vehicle (ride aura 69434, own spell bar)",
}

# FULL_ROLL: hostile named targets the user found too easy at min(donor, roll). They get
# the de-L33TER category roll outright (it may RAISE a donor value): Cata quest bosses
# carry DamageModifier 0.75, far under named_solo_fight's 2.0-2.3, so the min() rule left
# them hitting like trash. Justin 2026-12-20 (ACI-578): "Thyala is way too easy, use solo
# F80 tuning on her at least". Track A at 2.2/2.2: heirloom level 7 warrior and mage win solo
# (lowest 33-68 % HP), a level 7 in quest greens loses solo and wins with the mastiff whistle.
FULL_ROLL = {
    36312: "Dark Ranger Thyala - 14386 Leader of the Pack, the mastiff whistle is optional help",
}

# FactionTemplate masks of the port's PLAYER templates: (ourMask, enemyMask).
# Alliance player = 3 / 12 (player|alliance vs horde|monster), Horde = 5 / 10.
PLAYER_MASKS = {"gilneas": (3, 12), "goblin": (5, 10)}


def _ft_rows(ctx):
    """id -> (faction_group, friend_group, enemy_group, enemies, friends) from stock
    3.3.5a FactionTemplate, topped up with the 4.3.4 rows a port ships (cached)."""
    cache = ctx.__dict__.get("_f080_ft")
    if cache is not None:
        return cache
    ft = {}
    try:
        from importlib import util as _u
        import os
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "factions.py")
        spec = _u.spec_from_file_location("goblin_gen_factions_f080", path)
        mod = _u.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for i, r in mod.cata_templates(ctx).items():
            ft[int(i)] = (int(r[3]), int(r[4]), int(r[5]),
                          {int(x) for x in r[6:10] if x}, {int(x) for x in r[10:14] if x})
    except Exception:
        pass
    for r in ctx.stock_dbc_query(
            "SELECT id, faction_group, friend_group, enemy_group, enemies_1, enemies_2, "
            "enemies_3, enemies_4, friends_1, friends_2, friends_3, friends_4 FROM factiontemplate"):
        ft[int(r["id"])] = (int(r["faction_group"]), int(r["friend_group"]), int(r["enemy_group"]),
                            {int(r["enemies_%d" % k]) for k in range(1, 5) if r["enemies_%d" % k]},
                            {int(r["friends_%d" % k]) for k in range(1, 5) if r["friends_%d" % k]})
    ctx.__dict__["_f080_ft"] = ft
    return ft


def hostile(ctx, faction):
    """True when the template is hostile to the port's players (AC
    FactionTemplateEntry::IsHostileTo both ways, masks only)."""
    row = _ft_rows(ctx).get(int(faction or 0))
    if row is None:
        return False
    fg, _friend, eg, _enemies, _friends = row
    our, enemy = PLAYER_MASKS.get(ctx.profile.key, (7, 14))
    return bool(eg & our) or bool(fg & enemy)


def spawn_counts(ctx):
    """Donor spawn count per entry over the whole port (cached)."""
    cache = ctx.__dict__.get("_f080_spawns")
    if cache is None:
        cache = {int(r["id"]): int(r["n"]) for r in ctx.q(
            "SELECT CAST(TRIM(id) AS SIGNED) AS id, COUNT(*) AS n FROM creature WHERE "
            + ctx.zone_where() + " GROUP BY CAST(TRIM(id) AS SIGNED)")}
        ctx.__dict__["_f080_spawns"] = cache
    return cache


def category(ctx, entry):
    n = spawn_counts(ctx).get(int(entry), 0)
    return "named_solo_fight" if 0 < n <= NAMED_MAX_SPAWNS else "normal"


def apply(ctx, cols):
    """Rewrite rank / HealthModifier / DamageModifier of one creature_template col
    dict in place (ACF-080). Returns the category applied, or None."""
    rank = int(cols.get("rank") or 0)
    if rank not in (1, 5) or int(cols["entry"]) in EXEMPT:
        return None
    cols["rank"] = 0
    if rank == 5 or int(cols["entry"]) in KEEP_HEALTH or not hostile(ctx, cols.get("faction")):
        return "rank-only"
    cat = category(ctx, cols["entry"])
    hmin, hmax, dmin, dmax = CATEGORIES[cat]
    rng = random.Random("0:%d" % int(cols["entry"]))   # normal.py: per-entry roll, seed 0
    dmg = round(rng.uniform(dmin, dmax), 2)
    hp = round(rng.uniform(hmin, hmax), 2)
    if int(cols["entry"]) in FULL_ROLL:
        cols["DamageModifier"], cols["HealthModifier"] = dmg, hp
        return cat
    cols["DamageModifier"] = min(float(cols.get("DamageModifier", 1)), dmg)
    cols["HealthModifier"] = min(float(cols.get("HealthModifier", 1)), hp)
    return cat
