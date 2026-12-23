"""Shared helper: creatures summoned by the spells the F-011 port carries.

Leading underscore -> not a gen domain; loaded by creatures.py / creature_addon.py
/ spellclick.py via their sibling-module loader.

The zone creature sweep is spawn-driven (`creature` rows in zone 4720/4737), so
a creature that only ever exists as a SPELL SUMMON never enters the collected
set — its template, spellclick and vehicle data all silently drop (I-242: quest
14071 "Rolling with my Homies" key item casts 66393, which summons Hot Rod
34840; no template row -> no car). This helper closes that hole: the port's
spell set is scanned in the Whitemane SpellEffect.dbc for effect 28 (SUMMON),
and the summoned creature entries are returned so the sweeps can include them.

SCOPE IS DERIVED (I-285). This used to read the `missing_spells` fixture, which
stopped being the port's spell set when I-274 replaced it with the derived
`_spellscope` walk and left it as an ADDITIONS list — 67 hand-listed ids against
210 actually ported. Every summon reached only by the derived walk therefore lost
its creature template, and the spell then summoned an entry the world DB did not
have: 19 of the port's 34 summon effects, including 35813 Frightened Miner
(quest 14021 "Miner Troubles" — Foreman Dampwick's "I need another miner" gossip
option was a dead click, with no error anywhere because AC's EffectSummonType
only logs the missing SummonProperties, never the missing creature).

`_spellscope.presweep_required()` is the scope, NOT `ported()`: this runs before
any template is collected, so the collected-scope walk is unavailable (and would
be circular — the whole point is to decide what gets collected). It is a
superset of the ported set, which is the safe direction: an extra entry offered
to the sweep is dropped if the source lacks it, whereas a missing one is a dead
summon. Validation still happens in spells.py — a summon spell rejected there
just leaves an unused template behind.

Entries are filtered to rows that exist in the Neltharion creature_template and
to real content ids (< 1000000, the I-233 dev/leet filter). The NOISE name
filter is deliberately NOT applied: if a ported spell summons an invisible
trigger bunny, that bunny must exist for the spell to work.
"""

import importlib.util
import os

SPELLEFFECT_SPELLID = 24    # SpellEffect.dbc: SpellID field
SPELLEFFECT_EFFECT = 1      # Effect kind
SPELLEFFECT_MISC_A = 12     # EffectMiscValueA (creature entry for effect 28)
SPELLEFFECT_MISC_B = 13     # EffectMiscValueB (SummonProperties id for effect 28)
SPELLEFFECT_TRIGGER = 21    # EffectTriggerSpell
EFFECT_SUMMON = 28

# Creatures a donor C++ script summons with `me->SummonCreature(...)` instead of a
# spell. The effect-28 walk below cannot see them: there is no SUMMON effect to
# scan, so they never enter the sweep and arrive with NO creature_template at all
# — and unlike a missing SummonProperties, AC never logs the missing creature
# (I-285). Whenever a donor script is re-implemented (as SmartAI here or as C++ in
# creatures.SCRIPT_NAME_PORTS), grep its body for SummonCreature and list the
# entries here, or the re-implementation summons nothing.
#
# {entry: donor script that summons it}
CPP_SUMMONS = {
    # I-336, quest 24868 "Surrender or Else!" — npc_ace_surrender_escort
    # (lost_isles.cpp:1204). Ace 38455 summons four hatchlings on IsSummonedBy and
    # the Faceless + its void zone at waypoint 35.
    38457: "npc_ace_surrender_escort",   # Naga Hatchling (the four that follow Ace)
    38450: "npc_ace_surrender_escort",   # Faceless of the Deep Void Zone
    38448: "npc_ace_surrender_escort",   # Faceless of the Deep (wp 35); needs its 4 text groups
    # I-343, quest 25023 "Old Friends" — the escape from Volcanoth's Lair. The lair
    # has no walk-out, so with no bomber the player is sealed in after 24958.
    # npc_sassy_quest_giver_volcanoth (lost_isles.cpp:1749) summons the bomber on
    # quest accept; npc_flying_bomber_old_friends (:1604) summons the passenger
    # Sassy on IsSummonedBy and again at waypoint 31 after the seat swap.
    38918: "npc_flying_bomber_old_friends",   # Flying Bomber (VehicleId 657)
    38869: "npc_flying_bomber_old_friends",   # Sassy Hardwrench (2), the passenger
}


# SmartAI SUMMON_CREATURE (action 12) targets the spell sweep cannot see: no spell, no
# C++ — a donor SAI row summons them directly. Same treatment as CPP_SUMMONS (I-383).
SAI_SUMMONS = {
    36042: "35995 Strangle Vine row 3",   # Orc Scout, freed when the vine dies
}


def _sibling(modname):
    """Load a sibling gen module (domains are file-loaded, not a package)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), modname + ".py")
    spec = importlib.util.spec_from_file_location("goblin_gen_" + modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _scope(ctx):
    """Spell ids whose summons must exist, widest safe derivation (see module doc)."""
    scope = _sibling("_spellscope").presweep_required(ctx)
    return set(scope) | {int(s) for s in ctx.fixture("missing_spells")}


# --- SmartAI summon closure (ACI-499, profile flag sai_summon_closure) ---------------
# The scope used to follow spell SUMMON effects only; a creature that a donor SmartAI row
# summons directly (action 12) entered the port only if someone listed it by hand
# (SAI_SUMMONS here, the `sai_summons` fixture for later ports). Everything else was
# dropped by smartai.py as a "dead summon" - quest 24472's whole reward scene (13 Forsaken,
# a captain, a catapult and Koroth) vanished that way, and so did 24678's green-aura bunny
# 75136 that the three Wells 201950-201952 summon. With the flag on, the walk below also
# reads the SAI of every entry in scope (spawned, spell-summoned, fixture-listed, and
# each entry it adds), takes its SUMMON_CREATURE / SUMMON_GO targets and the spells it
# casts (whose SUMMON effects may name more entries), and repeats to a fixpoint.
SAI_SUMMON_CREATURE = 12
SAI_SUMMON_GO = 50
SAI_SUMMON_GROUP = 107      # AC SUMMON_CREATURE_GROUP; the donor dump has no such rows/table
SAI_CAST_ACTIONS = {11, 75, 85, 86, 134}    # cast / add aura / invoker / cross / invoker(AC)
CLOSURE_MAX_DEPTH = 8       # summon chains deeper than this are reported, not followed
CLOSURE_MAX_ADDED = 300     # runaway guard: a wider walk than this is a data bug, stop + WARN


def _closure_on(ctx):
    return bool(getattr(getattr(ctx, "profile", None), "sai_summon_closure", False))


def _fixture_seeds(ctx):
    """Creature entries a fixture/profile already names as summoned (walked like the rest)."""
    seeds = set()
    key = getattr(getattr(ctx, "profile", None), "key", "goblin")
    if key == "goblin":
        seeds |= set(CPP_SUMMONS) | set(SAI_SUMMONS)
    else:
        try:
            seeds |= {int(e) for e in ctx.fixture("sai_summons")}
        except FileNotFoundError:
            pass
    seeds |= {int(e) for e in getattr(ctx.profile, "extra_creatures", ())}
    return seeds


def _hand_owned_creatures(ctx):
    """{entry: file} creature_template rows a hand file (non-AUTO) in this port's zpak owns.
    The closure leaves those alone: the summon is not dead (the hand row exists) and a
    second, generated owner would fight the hand file (43336 Stagecoach Harness, owned by
    zz_[I-499]_exodus.sql)."""
    import re
    out = {}
    d = os.path.join(ctx.profile.zpak_dir, "sql")
    if not os.path.isdir(d):
        return out
    one = re.compile(r"DELETE FROM `?creature_template`? WHERE `?entry`?\s*=\s*(\d+)", re.I)
    many = re.compile(r"DELETE FROM `?creature_template`? WHERE `?entry`?\s+IN\s*\(([\d,\s]+)\)", re.I)
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".sql") or "[AUTO," in fn:
            continue
        body = open(os.path.join(d, fn), encoding="utf-8", errors="replace").read()
        for m in one.finditer(body):
            out.setdefault(int(m.group(1)), fn)
        for m in many.finditer(body):
            for x in m.group(1).split(","):
                if x.strip():
                    out.setdefault(int(x), fn)
    return out


def _walk(ctx):
    """The summon walk. Returns a dict:
      effects  [(spell_id, creature_entry, summonproperties_id)]  spell SUMMON effects
      sai_cre  {entry: (source_type, entryorguid, row id, depth)}  SAI-summoned creatures
      sai_go   {entry: (source_type, entryorguid, row id, depth)}  SAI-summoned GOs
      report   [str]  what the closure added and why, WARNs for what it refused
    Flag off: only the spell walk (byte-identical to the pre-closure behaviour).
    """
    cached = getattr(ctx.col, "_summon_walk_cache", None)
    if cached is not None:
        return cached
    scope = _scope(ctx)
    recs, _ = ctx.read_wdbc(ctx.whitemane_dbc("SpellEffect.dbc"))
    known = {int(r["entry"]) for r in
             ctx.q("SELECT entry FROM creature_template WHERE entry < 1000000")}
    # A summon's OWN spells summon too (I-499, quest 14293): Genn's accept summons King
    # Greymane's Horse 35905, whose bar spell 68219 Rescue Krennan triggers 68228, which
    # summons Krennan Aranas (saved) 35907. The horse enters the sweep only as a summon, so
    # its spell1-8 never reached the scope and 35907 had no template. Walk to a fixpoint:
    # summoned entries -> their donor spell1-8 -> trigger closure -> more summons.
    trig = {}
    for r in recs:
        t = r[SPELLEFFECT_TRIGGER]
        if t:
            trig.setdefault(r[SPELLEFFECT_SPELLID], set()).add(t)
    summon_recs = [r for r in recs if r[SPELLEFFECT_EFFECT] == EFFECT_SUMMON]

    def add_spells(sids):
        pending = [s for s in sids if s not in scope]
        while pending:
            s = pending.pop()
            if s in scope:
                continue
            scope.add(s)
            pending.extend(trig.get(s, ()))

    on = _closure_on(ctx)
    sai_cre, sai_go, report = {}, {}, []
    to_walk_go = set()
    if on:
        ss = _sibling("_spellscope")
        stock_cre = _sibling("creatures").stock_creature_entries(ctx)
        gom = _sibling("gameobjects")
        stock_go = set(gom.STOCK_GO) | ctx.earlier_owned("gameobject_template")
        if ctx.profile.protect_stock_gos:
            stock_go |= gom.stock_gameobject_entries()
        known_go = {int(r["entry"]) for r in
                    ctx.q("SELECT entry FROM gameobject_template WHERE entry < 1000000")}
        excl = ctx.fixture("smartai_exclude")
        excl_cre = {int(e) for e in excl.get("cre", [])}
        excl_go = {int(e) for e in excl.get("go", [])}
        never = set(ctx.profile.exclude_creatures)
        hand = _hand_owned_creatures(ctx)
        stock_spells = ss.stock_spell_ids(ctx) | ss.foreign_spell_ids(ctx)
        pre_cre, pre_go = ss.presweep_scope(ctx)
        walked_cre, walked_go, walked_tal = set(), set(), set()
        refused = set()

        def fetch(st, ids):
            if not ids:
                return []
            return ctx.q("SELECT * FROM smart_scripts WHERE source_type=%d AND entryorguid IN (%s) "
                         "ORDER BY entryorguid, id" % (st, ",".join(str(int(i)) for i in sorted(ids))))

        def sai_rows(cre, go):
            """SAI rows of creature/GO entries not walked yet, + their new actionlists."""
            cre = {e for e in cre if e not in walked_cre and e not in excl_cre}
            go = {e for e in go if e not in walked_go and e not in excl_go}
            walked_cre.update(cre)
            walked_go.update(go)
            rows = fetch(0, cre) + fetch(1, go)
            pend = ss.tal_refs(rows) - walked_tal
            while pend:
                walked_tal.update(pend)
                got = fetch(9, pend)
                rows += got
                pend = ss.tal_refs(got) - walked_tal
            return rows

        def usable(r):
            et, at = ss._num(r["event_type"]), ss._num(r["action_type"])
            return not (et > ss.MAX_EVENT or at > ss.MAX_ACTION
                        or at in ss.ACTION_DIVERGENT or et in ss.EVENT_DIVERGENT)

        # creature entries the scope already holds (spawned / fixture / spell summons);
        # anything here is not "added by the closure"
        held_cre = set(pre_cre) | _fixture_seeds(ctx)
        to_walk_cre = set(pre_cre) | _fixture_seeds(ctx)
        to_walk_go = set(pre_go)

    out, seen_entries, depth = [], set(), 0
    while True:
        new = []
        for r in summon_recs:
            if r[SPELLEFFECT_SPELLID] in scope:
                entry = r[SPELLEFFECT_MISC_A]
                key = (r[SPELLEFFECT_SPELLID], entry, r[SPELLEFFECT_MISC_B])
                if entry in known and key not in out:
                    out.append(key)
                    new.append(entry)
        fresh = set(new) - seen_entries
        sai_new = set()
        if on:
            to_walk_cre |= fresh
            held_cre |= fresh
            rows = sai_rows(to_walk_cre, to_walk_go)
            to_walk_cre, to_walk_go = set(), set()
            cast = set()
            for r in rows:
                if not usable(r):
                    continue
                at, tid = ss._num(r["action_type"]), ss._num(r["action_param1"])
                where = (ss._num(r["source_type"]), ss._num(r["entryorguid"]), ss._num(r["id"]), depth)
                if at in SAI_CAST_ACTIONS and tid:
                    if tid not in stock_spells:     # same rule as _spellscope._close()
                        cast.add(tid)
                elif at == SAI_SUMMON_GROUP:
                    report.append("    WARN %s %d row %d: SUMMON_CREATURE_GROUP %d - the donor has "
                                  "no creature_summon_groups, not followed" % (
                                      _KIND.get(where[0], where[0]), where[1], where[2], tid))
                elif at == SAI_SUMMON_CREATURE and tid:
                    if tid in held_cre or tid in sai_cre or tid in stock_cre:
                        continue
                    if tid in hand:
                        if (0, tid) not in refused:
                            refused.add((0, tid))
                            report.append("    hand-owned %d (%s), summoned by %s %d row %d - left to "
                                          "the hand file" % (tid, hand[tid], _KIND.get(where[0], where[0]),
                                                             where[1], where[2]))
                        continue
                    if tid not in known or tid in never:
                        if (0, tid) not in refused:
                            refused.add((0, tid))
                            report.append("    WARN %s %d row %d summons %d: %s - row stays dropped" % (
                                _KIND.get(where[0], where[0]), where[1], where[2], tid,
                                "profile exclude_creatures" if tid in never
                                else "no donor creature_template"))
                        continue
                    if depth >= CLOSURE_MAX_DEPTH or len(sai_cre) + len(sai_go) >= CLOSURE_MAX_ADDED:
                        if (0, tid) not in refused:
                            refused.add((0, tid))
                            report.append("    WARN closure guard (depth %d, added %d): %d not followed"
                                          % (depth, len(sai_cre) + len(sai_go), tid))
                        continue
                    sai_cre[tid] = where
                    held_cre.add(tid)
                    sai_new.add(tid)
                elif at == SAI_SUMMON_GO and tid:
                    if tid in sai_go or tid in stock_go or tid in pre_go:
                        continue
                    if tid not in known_go:
                        if (1, tid) not in refused:
                            refused.add((1, tid))
                            report.append("    WARN %s %d row %d summons GO %d: no donor "
                                          "gameobject_template - row stays dropped" % (
                                              _KIND.get(where[0], where[0]), where[1], where[2], tid))
                        continue
                    sai_go[tid] = where
                    to_walk_go.add(tid)
            before = len(scope)
            add_spells(cast)
            spells_grew = len(scope) > before
            to_walk_cre |= sai_new
        else:
            spells_grew = False
        if not fresh and not sai_new and not to_walk_go and not spells_grew:
            break
        depth += 1
        seen_entries |= fresh
        grow = fresh | sai_new
        if grow:
            cols = ",".join("spell%d" % i for i in range(1, 9))
            more = set()
            for r in ctx.q("SELECT %s FROM creature_template WHERE entry IN (%s)"
                           % (cols, ",".join(str(e) for e in sorted(grow)))):
                more |= {int(v) for v in r.values() if v and int(v) > 0}
            add_spells(more)
    out.sort()
    if on:
        for e, (st, src, rid, d) in sorted(sai_cre.items()):
            report.insert(0, "    + creature %d: SUMMON_CREATURE in %s %d row %d (depth %d)"
                          % (e, _KIND.get(st, st), src, rid, d))
        for e, (st, src, rid, d) in sorted(sai_go.items()):
            report.insert(0, "    + GO %d: SUMMON_GO in %s %d row %d (depth %d)"
                          % (e, _KIND.get(st, st), src, rid, d))
    val = {"effects": out, "sai_cre": sai_cre, "sai_go": sai_go, "report": report}
    ctx.col._summon_walk_cache = val
    return val


_KIND = {0: "creature", 1: "GO", 9: "actionlist"}


def _summon_effects(ctx):
    """[(spell_id, creature_entry, summonproperties_id)] for the port's summons."""
    return _walk(ctx)["effects"]


def closure(ctx):
    """SmartAI summon closure: {"cre": {entry: provenance}, "go": {...}, "report": [lines]}.
    Empty unless the profile sets sai_summon_closure."""
    w = _walk(ctx)
    return {"cre": w["sai_cre"], "go": w["sai_go"], "report": w["report"]}


def summoned_entries(ctx):
    """{creature_entry: summoning_spell_id} for summon effects of ported spells.

    Plus CPP_SUMMONS (spell id 0) — script-summoned entries with no SUMMON effect
    to derive them from. `summon_property_ids()` deliberately does not see these:
    a `SummonCreature()` call takes no SummonProperties row.
    """
    cached = getattr(ctx, "_summoned_entries_cache", None)
    if cached is not None:
        return cached
    out = {}
    for sid, entry, _props in _summon_effects(ctx):
        out.setdefault(entry, sid)
    # CPP_SUMMONS / SAI_SUMMONS name goblin C++/SmartAI summons (ACF-011 only).
    if (CPP_SUMMONS or SAI_SUMMONS) and getattr(getattr(ctx, "profile", None), "key", "goblin") == "goblin":
        ids = ",".join(str(int(e)) for e in sorted(set(CPP_SUMMONS) | set(SAI_SUMMONS)))
        for r in ctx.q("SELECT entry FROM creature_template WHERE entry IN (%s)" % ids):
            out.setdefault(int(r["entry"]), 0)
    # ACF-242: a later port names its SmartAI-only summons in its own `sai_summons` fixture
    # (entry -> the donor row that summons it), e.g. Gilneas' Lucius the Cruel 36461 from
    # Chance's actionlist 3645900 (I-499, quest 14401).
    if getattr(getattr(ctx, "profile", None), "key", "goblin") != "goblin":
        try:
            fx = ctx.fixture("sai_summons")
        except FileNotFoundError:
            fx = {}
        if fx:
            ids = ",".join(str(int(e)) for e in sorted(fx))
            for r in ctx.q("SELECT entry FROM creature_template WHERE entry IN (%s)" % ids):
                out.setdefault(int(r["entry"]), 0)
    # ACI-499: entries the SmartAI summon closure took in (profile sai_summon_closure).
    for e in sorted(closure(ctx)["cre"]):
        out.setdefault(e, 0)
    # ACF-242: creatures an earlier port already ships are not this port's to emit.
    earlier = ctx.earlier_owned("creature_template") if hasattr(ctx, "earlier_owned") else set()
    if earlier:
        out = {e: sid for e, sid in out.items() if e not in earlier}
    ctx._summoned_entries_cache = out
    return out


def summon_property_ids(ctx):
    """{summonproperties_id: [spell ids]} referenced by the port's summon effects.

    AC's `Spell::EffectSummonType` returns early when `SummonProperties` has no
    row for MiscValueB, so a Cata-only properties id is a summon that never
    happens (I-285). Consumed by the summonproperties domain.
    """
    out = {}
    for sid, _entry, props in _summon_effects(ctx):
        if props:
            out.setdefault(props, []).append(sid)
    return out
