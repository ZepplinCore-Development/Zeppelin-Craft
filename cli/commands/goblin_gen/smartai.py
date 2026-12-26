"""gen domain: smartai.

F-011 SmartAI import with DERIVED scope: every creature/GO template the port
ships (collector owned base rows — the spawn-driven zone sweep + summon closure,
dev/NOISE-filtered by creatures.py/gameobjects.py) gets its source smart_scripts
imported, minus the smartai_exclude fixture (blacklist for entries whose source
AI we deliberately do not want). Timed action-lists (source_type 9) are not
enumerated either: they are derived as the recursive closure of actionlist calls
(actions 80/87/88) in the imported rows. Replaced the old hand-curated
smartai_scope whitelist, whose questgiver-derived heuristic silently missed
gossip-item vendors (I-245) and summon-only creatures (I-242) — a blacklist
fails loud (extra rows you notice), a whitelist fails silent (dead NPCs).

Filters to 3.3.5a-valid event/action types, and drops cast/aura actions whose
spell is absent from the 3.3.5a DBC (I-230: NULL SpellInfo deref -> worldserver
SIGSEGV on fire). Creature/spell/quest refs are unchanged by the port so pass
through as-is; gossip menu ids (event 62) and item ids (actions 56/57) WERE
renumbered by the port, so those params are remapped via gossip.py's menu remap
+ the item_remap fixture (I-245: "The New You" vendor gossip).

Repairs castFlags (SMART_ACTION_CAST param2) for the rows listed in the
smartai_castflags fixture — donor rows whose flags are wrong in the Neltharion
source itself, which a verbatim import would otherwise reproduce (I-316: Sister
Goldskimmer re-casting Power Word: Fortitude at every passer-by every 2s because
SMARTCAST_AURA_NOT_PRESENT was never set). Un-fixtured rows with that same shape
are reported as WARN rather than silently shipped.

Also translates Cata-native "cast spell N on creature RequiredNpcOrGoN" quest
objectives (quest_template.RequiredSpellCastN — a mechanic 3.3.5a AC dropped)
into "on spellhit -> CALL_KILLEDMONSTER" rows, since without them those
objectives can never complete (I-247: the Kezan class quests).

Emitted as a SINGLE file on the LAST (_K) pass — the derived scope needs both
zones' templates collected first, so a partial --zone run raises instead of
emitting half coverage.
"""
import os
import re
import importlib.util

# conditions columns, as spellclick.py / spells.py port them
_COND_COLS = ("SourceTypeOrReferenceId", "SourceGroup", "SourceEntry", "SourceId",
              "ElseGroup", "ConditionTypeOrReference", "ConditionTarget",
              "ConditionValue1", "ConditionValue2", "ConditionValue3",
              "NegativeCondition", "ErrorType", "ErrorTextId", "ScriptName", "Comment")

NAME = "smartai"
TABLES = ["smart_scripts", "creature_template", "gameobject_template"]
TIER = "overlay"   # AIName overlays need the template base rows collected first


def _scope():
    """Load the shared derived-spell-scope helper (single source of truth)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_spellscope.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__spellscope", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Scope constants live in _spellscope so this emitter and the spell port cannot
# disagree about which actions carry a spellId or where the 3.3.5a ceilings are
# (I-274 — they disagreed silently before, and quests paid for it).
_SCOPE = _scope()
MAX_EVENT, MAX_ACTION = _SCOPE.MAX_EVENT, _SCOPE.MAX_ACTION
SPELL_ACTION_TYPES = _SCOPE.SPELL_ACTION_TYPES
PLAY_MOVIE = 68                    # SMART_ACTION_PLAY_MOVIE (both cores)
MOVIE_CAST_ACTIONS = {11, 134}     # CAST / INVOKER_CAST, post ACTION_REMAP (ACI-551)
# Opcode numbering differs between the 4.3.4 source core and AC 3.3.5a — see the
# audit in _spellscope. Rows are imported verbatim apart from these.
ACTION_REMAP = _SCOPE.ACTION_REMAP
ACTION_DIVERGENT = _SCOPE.ACTION_DIVERGENT
EVENT_DIVERGENT = _SCOPE.EVENT_DIVERGENT

COLS = ["entryorguid", "source_type", "id", "link", "event_type", "event_phase_mask", "event_chance",
        "event_flags", "event_param1", "event_param2", "event_param3", "event_param4", "action_type",
        "action_param1", "action_param2", "action_param3", "action_param4", "action_param5", "action_param6",
        "target_type", "target_param1", "target_param2", "target_param3", "target_param4",
        "target_x", "target_y", "target_z", "target_o", "comment"]


def _val(v):
    # Neltharion is loaded into MySQL with inferred types, so coordinate columns
    # (target_x/y/z/o) come back as Python floats; the original script read them as
    # dump-literal strings from sqlite. Render integer-valued floats without a
    # trailing ".0" so "0.0" -> "0" etc., matching the source-string form.
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    v = (str(v).strip() if v is not None else "")
    if v == "" or v.lower() == "none":
        return "0"
    return v


def _esc(v):
    v = _val(v)
    try:
        float(v)
        return v if v not in ("",) else "0"
    except ValueError:
        return "'" + v.replace("\\", "\\\\").replace("'", "''") + "'"


# SMART_ACTION types that call timed action-lists; their referenced source_type-9
# blocks are pulled in recursively rather than enumerated in a fixture.
# Defined in _spellscope so the spell-reference walk follows the same closure.
TAL_CALL, TAL_RANDOM, TAL_RANGE = _SCOPE.TAL_CALL, _SCOPE.TAL_RANDOM, _SCOPE.TAL_RANGE
_tal_refs = _SCOPE.tal_refs


def emit(ctx):
    if not ctx.is_last:
        return "deferred (derived scope needs both zones' templates; emitted on the _K pass)"
    if not getattr(ctx.col, "gossip_menu_remap", None):
        raise RuntimeError("gossip menu remap not collected — smartai needs a full "
                           "--zone both run (gossip emits on the Lost Isles pass)")
    scope = _SCOPE
    excl = ctx.fixture("smartai_exclude")
    excl_cre, excl_go = set(excl.get("cre", [])), set(excl.get("go", []))
    # single donor rows a zz_[I-xxx] override replaces: [source_type, entry, id]. Dropping
    # the row here (not deleting it in the override) keeps one owner per row while the
    # entry's other donor rows still flow through (I-499: Crowley 35077 id 1, a dummy cast).
    excl_rows = {tuple(int(v) for v in k) for k in excl.get("rows", [])}
    cre_scope, go_scope = scope.sai_scope(ctx)
    # I-274: the spells the port emits count as present. Previously this was the
    # live DBC alone, so every Cata-only spell reached from SmartAI failed the
    # check and its row was dropped — including the head rows of quest credit
    # chains (quest 14125 "447" lost all four objectives this way).
    valid_spells = ctx.dbc_spell_ids() | scope.ported(ctx)
    iremap = {int(k): v for k, v in ctx.fixture("item_remap").items()}
    # gossip.py (base tier, same gen run via contributor closure) stashes its
    # source->510xxx menu renumbering here for event 62 params.
    menu_remap = getattr(ctx.col, "gossip_menu_remap", {})
    # I-316: castFlags repairs for donor rows that are wrong in the SOURCE (the
    # SmartCastFlags enum is identical in both cores, so this is a data defect we
    # would otherwise import faithfully). Keyed (source_type, entryorguid, id).
    cf_fix = {(int(f["source_type"]), int(f["entryorguid"]), int(f["id"])): int(f["flags"])
              for f in ctx.fixture("smartai_castflags")["rows"]}

    # ACI-551: 4.3.4 spells that play a movie (effect 45 PLAY_MOVIE, which is
    # ADD_HONOR in AC and is dropped from the spell by _spellscope.EFFECT_DIVERGENT).
    movie_spells = scope.movie_spells(ctx)
    movie_converted = []  # (source_type, entry, id, spell, movie): unported cast -> PLAY_MOVIE
    movie_spliced = []    # (source_type, entry, cast row id, new row id, spell, movie)

    rows_by_key = {}
    excl_tal = set()      # actionlists called by excluded rows (still shipped, ACI-551)
    skipped = 0
    spell_skipped = 0
    spell_drops = {}      # spellId -> [(source_type, entryorguid, row id)] (I-274)
    opcode_drops = []     # rows refused for a divergent source opcode (I-274)
    remapped = {}         # source action id -> count rewritten to AC's number
    cf_applied = []       # (source_type, entryorguid, id, from, to) castFlags repairs
    cf_suspect = []       # ungated repeating buff-casts at players, not in the fixture
    escort_fixed = []     # (donor run, AC forcedMovement) escort remaps (I-318)

    def fetch(source_type, entry):
        return ctx.q("SELECT * FROM smart_scripts WHERE source_type=%s AND entryorguid=%s ORDER BY id",
                     (source_type, entry))

    # I-343: a donor spell id that EXISTS in 3.3.5a as something COMPLETELY DIFFERENT.
    # The `valid_spells` gate in collect() only asks "is this id in our DBC" — it cannot
    # see a COLLISION, so the row ships and fires the wrong spell with nothing logged.
    # Cata 80808 is the Old Friends bomber's ride-seat-3 (the C++ twin of these very
    # rows, lost_isles.cpp:1596, spells it SPELL_RIDE_SEAT_3 = 98707); 3.3.5a 80808 is
    # "Reagent Banker", whose effect_1 is 28 SUMMON — so the seat swap at the end of the
    # flight would have summoned a banker instead of moving the player.
    #
    # Only add an id here after checking BOTH sides: the donor's meaning (grep the
    # script that casts it) and ours (`zep dbc info query`). An id absent from our DBC
    # needs no entry — collect() already drops those rows.
    SPELL_ID_COLLISIONS = _SCOPE.SPELL_ID_COLLISIONS   # (moved to _spellscope, ACI-499)

    spell_collisions = []

    # I-349: the third shape — a donor id that exists in NEITHER client. Neltharion
    # fabricates spells in its own `spell_dbc` (the 151xxx block) and ships the effects
    # in a custom client patch we do not have, so there is nothing for spells.py to port
    # and the `valid_spells` gate below correctly refuses the row. Refusing it silently
    # is the problem: where the row is the tail of a link the head keeps a link id that
    # now resolves to nothing, and AC neither validates that at load nor logs it at fire
    # time, so the chain just stops (quest 25100 "Let's Ride": Kilag Gorefang talked and
    # cast Sanctuary, then never summoned the mount).
    #
    # Retail usually has a real spell doing the same job — Neltharion re-invented it to
    # feed its own C++ script. Substituting BEFORE the gate (this map is applied first)
    # lets the row ship against the spell 3.3.5a can actually represent.
    #
    # Both sides must be checked before adding an id: the donor's meaning (grep the C++
    # that consumes it — the summon target names the twin) and the substitute's effects
    # (`zep dbc info query`). The substitute also belongs in the `missing_spells` fixture
    # or nothing puts it in `valid_spells`, and its summon never enters the sweep.
    #
    # {donor custom id: retail equivalent}
    DONOR_CUSTOM_SPELL_SUBSTITUTES = {
        # 151152 = Kilag Gorefang's ride summon for quest 25100 (npc_bastia_second_trip_
        # vehicle, lost_isles.cpp:1871). Retail twin 73532 "Let's Ride: Quest Accept"
        # summons Bastia 39152 through vehicle SummonProperties 827 and seats the caster
        # with 73531 "Riding Bastia" — the same shape as 68973, the quest-14240 ride that
        # already ships and works.
        151152: 73532,
    }

    spell_substitutes = []

    def substitute_donor_custom(r, at):
        """Rewrite a donor-only spell id to its retail twin BEFORE the valid_spells gate."""
        if at not in SPELL_ACTION_TYPES:
            return
        sp = int(float(_val(r["action_param1"])))
        if sp in DONOR_CUSTOM_SPELL_SUBSTITUTES:
            r["action_param1"] = DONOR_CUSTOM_SPELL_SUBSTITUTES[sp]
            spell_substitutes.append((sp, DONOR_CUSTOM_SPELL_SUBSTITUTES[sp]))

    def remap_refs(r, et, at):
        # I-245: gossip menus + items were renumbered by the port; SmartAI params
        # referencing them must follow ("The New You" vendors: event 62 on the
        # remapped 510xxx menu, action 56 adds the remapped 84xxx quest item).
        if et == 62:   # SMART_EVENT_GOSSIP_SELECT: param1 = gossip menu id
            m = int(float(_val(r["event_param1"])))
            if m in menu_remap:
                r["event_param1"] = menu_remap[m]
        if at in (56, 57):   # ADD_ITEM / REMOVE_ITEM: param1 = item id
            it = int(float(_val(r["action_param1"])))
            if it in iremap:
                r["action_param1"] = iremap[it]
        if at in SPELL_ACTION_TYPES:   # param1 = spell id for all of them
            sp = int(float(_val(r["action_param1"])))
            if sp in SPELL_ID_COLLISIONS:
                r["action_param1"] = SPELL_ID_COLLISIONS[sp]
                spell_collisions.append((sp, SPELL_ID_COLLISIONS[sp]))

    # I-316: SMART_ACTION_CAST param2 is castFlags. 0x20 = SMARTCAST_AURA_NOT_PRESENT
    # ("only cast if the target does not already have this spell's aura") and means the
    # same thing in both cores. A repeating out-of-combat cast aimed at players with
    # that bit clear re-buffs every cooldown tick forever — Sister Goldskimmer
    # (34692/38516) machine-gunned Power Word: Fortitude at passers-by every 2s, and the
    # donor's own row comment ("on Player Missing Buff") shows the gate was intended.
    # 11 CAST and 134 INVOKER_CAST both read the same `e.action.cast` union member
    # (SmartScript.cpp:821), so param2 is castFlags for both. 134 is what source
    # action 85 becomes after ACTION_REMAP, hence the post-remap type is passed in.
    CAST_ACTIONS = {11, 134}
    OOC_LOS, UPDATE_OOC = 10, 1        # SMART_EVENT_OOC_LOS / SMART_EVENT_UPDATE_OOC
    PLAYERISH_TARGETS = {7, 17, 18, 21}   # invoker, player range/distance, closest player
    SMARTCAST_AURA_NOT_PRESENT = 0x20

    def repair_cast_flags(r, source_type, entry, et, at):
        if at not in CAST_ACTIONS:
            return
        rid = int(float(_val(r["id"])))
        flags = int(float(_val(r["action_param2"])))
        want = cf_fix.get((source_type, entry, rid))
        if want is not None:
            if want != flags:
                r["action_param2"] = want
                cf_applied.append((source_type, entry, rid, flags, want))
            return
        # Not fixtured — surface anything with the same shape so the next instance of
        # this donor defect fails loud instead of shipping as a buff-spam bug report.
        if (et in (OOC_LOS, UPDATE_OOC)
                and int(float(_val(r["target_type"]))) in PLAYERISH_TARGETS
                and not (flags & SMARTCAST_AURA_NOT_PRESENT)):
            cf_suspect.append((source_type, entry, rid,
                               int(float(_val(r["action_param1"]))), flags))

    # I-318: SMART_ACTION_ESCORT_START (53) keeps its opcode NUMBER across the two
    # cores but its first parameter changes MEANING, which ACTION_REMAP cannot express.
    #
    #   donor 4.3.4  struct { uint32 run; uint32 pathID; ... } wpStart;   -> 1 = RUN
    #   AC 3.3.5a    struct { uint32 forcedMovement; ... } wpStart;
    #                enum { FORCED_MOVEMENT_NONE=0, _WALK=1, _RUN=2 }     -> 1 = WALK
    #
    # So a verbatim import inverts every escort: the donor's 486 "run" rows become
    # forced WALK, and forced walk uses MOVE_WALK speed. Found on the Cluster Cluck
    # cluckers (24671), whose rocket-propelled flight to the coop crawled at
    # speed_walk while two separate attempts to raise MOVE_RUN did nothing, because
    # the escort was never using MOVE_RUN at all. The donor only ever emits 0 or 1.
    #
    # Both values are legitimate in AC, so this is invisible to any validator — it is
    # only detectable by reading both cores' structs. See the SAI-divergence note:
    # opcode NUMBERS were audited in I-274, parameter SEMANTICS were not.
    ESCORT_START = 53
    DONOR_RUN_TO_FORCED_MOVEMENT = {0: 1, 1: 2}     # walk -> WALK, run -> RUN

    def repair_escort_forced_movement(r, at):
        if at != ESCORT_START:
            return
        donor = int(float(_val(r["action_param1"])))
        want = DONOR_RUN_TO_FORCED_MOVEMENT.get(donor)
        if want is None or want == donor:
            return
        r["action_param1"] = want
        escort_fixed.append((donor, want))

    # ACI-499 (24616 Losing Your Tail): SMART_ACTION_CALL_TIMED_ACTIONLIST (80) keeps its
    # number but not its semantics. Donor SetScript9 clears and replaces a running list
    # unconditionally; AC's refuses while mTimedActionList is non-empty unless action_param3
    # (allowOverride) is 1, which the donor never writes. The Dark Scout's SPELLHIT 70797 list
    # (free the player, attack) was dropped because her 16 s JUST_SUMMONED list was still
    # running, so Belysra's Talisman did nothing. Profile flag sai_actionlist_override.
    # (87/88 RANDOM[_RANGE]_TIMED_ACTIONLIST read the same union slot as a list id: no fix.)
    TIMED_ACTIONLIST = 80
    override_set = []

    def repair_actionlist_override(r, source_type, entry, at):
        if at != TIMED_ACTIONLIST or not getattr(ctx.profile, "sai_actionlist_override", False):
            return
        if not int(float(_val(r["action_param3"]))):
            r["action_param3"] = 1
            override_set.append((source_type, entry, int(float(_val(r["id"])))))

    # I-383: AC's SmartAIMgr refuses (skips, with an Errors.log line) any row carrying a
    # value in a parameter its event/action does not use (CheckUnused*Params), and a
    # TEXT_OVER whose creature entry is 0. The donor core never checked either, so rows
    # that ran there were silently dead here: Geargrinder Gizmo's quest-accept aura (75
    # with a donor "targets" param), Bilgewater's quest-end link (61 carrying 14125), the
    # training dummies' 99 rows (donor data bug, GO loot state on a creature: a no-op).
    ACTION_PARAMS_USED = {75: 1, 99: 1}    # ADD_AURA {spell}, GO_SET_LOOT_STATE {state}
    EVENT_PARAMS_USED = {61: 0}            # LINK takes no params
    TEXT_OVER = 52
    INVOKER_EVENTS = {4, 5, 6, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 24, 26, 27,
                      28, 31, 32, 33, 35, 38, 42, 45, 46, 53, 54, 62, 64, 65, 67, 70, 72, 73,
                      74, 75, 82, 101, 105, 106, 107, 110, 111, 112, 113}   # EventHasInvoker
    params_zeroed = []
    P = ctx.profile

    def normalize_params(r, source_type, entry, et, at):
        rid = int(float(_val(r["id"])))
        n = ACTION_PARAMS_USED.get(at)
        if n is not None:
            for k in range(n + 1, 7):
                if int(float(_val(r["action_param%d" % k]))):
                    r["action_param%d" % k] = 0
                    params_zeroed.append((source_type, entry, rid, "action_param%d" % k))
        n = EVENT_PARAMS_USED.get(et)
        if n is not None:
            for k in range(n + 1, 5):
                if int(float(_val(r["event_param%d" % k]))):
                    r["event_param%d" % k] = 0
                    params_zeroed.append((source_type, entry, rid, "event_param%d" % k))
        # AC refuses an invoker target on an event that provides none (SmartAIMgr
        # EventHasInvoker; timed actionlists and LINK rows are exempt) — 35769's
        # respawn react-state. The action was meant for the script owner itself.
        if (source_type != 9 and et != 61 and et not in INVOKER_EVENTS
                and int(float(_val(r["target_type"]))) == 7):
            r["target_type"] = 1
            params_zeroed.append((source_type, entry, rid, "target 7->1 (event has no invoker)"))
        # ACI-280: a DATA_SET (38) event's invoker is the creature that sent the data. AC's
        # TALK makes a creature target the talker, so TALK at the invoker is spoken by the
        # SENDER with its own text group (Kilag 35893 repeated his accept line instead of
        # the Orc Scout 35918 on 14236). Aim at the closest player: self talks, $n = player.
        if et == 38 and at == 1 and int(float(_val(r["target_type"]))) == 7:
            r["target_type"], r["target_param1"] = 21, 20
            params_zeroed.append((source_type, entry, rid, "talk target 7->21 (data sender)"))
        # ACI-499: a donor CREATURE_GUID (10) / GAMEOBJECT_GUID (14) target names the
        # DONOR's spawn guid; ours are allocated fresh, so it hit nothing (or another
        # creature that happens to own the number - AC then fails the entry check).
        # The row's param2 carries the entry: aim at the closest spawn of it instead
        # (CLOSEST_CREATURE 19 / CLOSEST_GAMEOBJECT 20: entry, max distance). Cost:
        # 14348 - the Abomination's keg actionlist told Prince Liam (donor guid 176164)
        # to shoot the keg, and he never did.
        tt = int(float(_val(r["target_type"])))
        if tt in (10, 14) and int(float(_val(r["target_param2"]))):
            r["target_type"] = 19 if tt == 10 else 20
            r["target_param1"] = int(float(_val(r["target_param2"])))
            r["target_param2"] = 200
            r["target_param3"] = 0
            params_zeroed.append((source_type, entry, rid, "target %d->%d (donor guid)" % (tt, r["target_type"])))
        # ACI-499: a CAST (11) / INVOKER_CAST (134) with target NONE (0) casts nothing in AC
        # (GetTargets returns no unit and the action breaks); the donor core aimed it at the
        # invoker. 75135 "Summon Scout Trigger" (24616) never cast 70794 on the player in LOS,
        # so the Dark Scout never came. Aim it at the invoker when the event has one, else self.
        # ACI-499: JUMP_TO_POS (97) with target POSITION (8) does nothing in AC: the action
        # jumps each target UNIT to e.target.x/y/z and POSITION yields no unit. The donor
        # meant "jump self to x,y,z" - target SELF keeps the coordinates (14154 roof worgen).
        # The jump point is a donor coordinate: fold it with the pass offset like TELEPORT
        # (Kezan 38448's dock jump; Gilneas and the Lost Isles have offset 0).
        if at == 97 and int(float(_val(r["target_type"]))) == 8:
            r["target_type"] = 1
            r["target_x"] = round(float(_val(r["target_x"])) + P.dx, 4)
            r["target_y"] = round(float(_val(r["target_y"])) + P.dy, 4)
            params_zeroed.append((source_type, entry, rid, "jump target 8->1"))
        if at in (11, 134) and int(float(_val(r["target_type"]))) == 0:
            r["target_type"] = 7 if (source_type == 9 or et in INVOKER_EVENTS) else 1
            params_zeroed.append((source_type, entry, rid, "cast target 0->%d" % r["target_type"]))
        # ACI-499: TELEPORT (62) names the DONOR map in param1 and donor coordinates in
        # target_x/y. Left as-is it sends the player to map 654/648, which this server
        # does not have (24902 Summon Actors, the Kezan 38448 actionlist): fold it onto
        # the target map with the port's offset, like every spawn.
        if at == 62 and int(float(_val(r["action_param1"]))) in (P.src_map,) + tuple(P.extra_src_maps):
            r["action_param1"] = P.dst_map
            r["target_x"] = round(float(_val(r["target_x"])) + P.dx, 4)
            r["target_y"] = round(float(_val(r["target_y"])) + P.dy, 4)
            params_zeroed.append((source_type, entry, rid, "teleport map -> %d" % P.dst_map))
        if et == TEXT_OVER and source_type == 0 and not int(float(_val(r["event_param2"]))):
            r["event_param2"] = entry      # "creature entry who talks": the script owner
            params_zeroed.append((source_type, entry, rid, "event_param2=entry"))

    dead_gates = []       # (st, entry, row id, spell) SPELLHIT on a spell nothing has
    # ACI-499: every row collect() refuses, and WHY, so a refused chain HEAD can be
    # resolved below instead of leaving its LINK followers as dead orphans.
    # (st, entry, row id) -> (kind, why, donor row). kind: "event" = the row's event
    # can never fire here (the whole chain is dead); "action" = only the action is
    # gone (the event is fine, a follower can carry it); "hand" = a zz_[I-xxx]
    # override owns the row (smartai_exclude rows) and keeps the link itself.
    dropped_rows = {}
    dead_summons = []     # (st, entry, row id, action, target entry) summon of nothing

    def collect(source_type, entry):
        nonlocal skipped, spell_skipped
        out = []
        for r in fetch(source_type, entry):
            if (source_type, entry, int(float(_val(r["id"])))) in excl_rows:
                # ACI-551: the override that replaces this row usually still calls the
                # donor's actionlist (Krennan 36331 row 0 -> 3633100), so keep following it.
                excl_tal.update(_tal_refs([r]))
                dropped_rows[(source_type, entry, int(float(_val(r["id"]))))] = (
                    "hand", "owned by a zz_ override (smartai_exclude rows)", dict(r))
                continue
            et = int(float(_val(r["event_type"]))); at = int(float(_val(r["action_type"])))
            if et > MAX_EVENT or at > MAX_ACTION:
                dropped_rows[(source_type, entry, int(float(_val(r["id"]))))] = (
                    ("event", "event type %d has no 3.3.5a equivalent" % et) if et > MAX_EVENT
                    else ("action", "action type %d has no 3.3.5a equivalent" % at)) + (dict(r),)
                skipped += 1; continue
            substitute_donor_custom(r, at)
            sp0 = int(float(_val(r["action_param1"])))
            if ACTION_REMAP.get(at, at) in MOVIE_CAST_ACTIONS and sp0 in movie_spells \
                    and sp0 not in valid_spells:
                # ACI-551: a movie-only spell (nothing else portable) -> the row itself
                # becomes SMART_ACTION_PLAY_MOVIE on the same targets.
                r["action_type"] = PLAY_MOVIE
                r["action_param1"] = movie_spells[sp0]
                for n in (2, 3, 4, 5, 6):
                    r["action_param%d" % n] = 0
                movie_converted.append((source_type, entry, int(float(_val(r["id"]))),
                                        sp0, movie_spells[sp0]))
                at = PLAY_MOVIE
            if at in SPELL_ACTION_TYPES and int(float(_val(r["action_param1"]))) not in valid_spells:
                # I-230: unported spell -> NULL SpellInfo crash on fire. This
                # emit-time filter is the ONLY guard now; the hand-authored
                # zz_[I-230]_smartai_strip_missing_cast_spells.sql override was
                # retired in I-274 — it was a frozen snapshot that had started
                # deleting 91 rows whose spells the derived port now ships.
                # I-274: record WHAT was dropped, not just how many. A dropped
                # row is often the head of a quest credit chain, and a bare
                # counter made that invisible for the whole life of the port.
                spell_skipped += 1
                spell_drops.setdefault(int(float(_val(r["action_param1"]))), []).append(
                    (source_type, entry, int(float(_val(r["id"])))))
                dropped_rows[(source_type, entry, int(float(_val(r["id"]))))] = (
                    "action", "action %d spell %d unported" % (at, int(float(_val(r["action_param1"])))),
                    dict(r))
                continue
            # I-383: a SPELLHIT gate on a spell no client has (Neltharion 151145/151146/
            # 151150) can never fire; AC refuses it at load. Drop it like the cast rows.
            if et == 8 and int(float(_val(r["event_param1"]))) and \
                    int(float(_val(r["event_param1"]))) not in valid_spells:
                dead_gates.append((source_type, entry, int(float(_val(r["id"]))),
                                   int(float(_val(r["event_param1"])))))
                dropped_rows[(source_type, entry, int(float(_val(r["id"]))))] = (
                    "event", "SPELLHIT gate on spell %d, which exists nowhere"
                    % int(float(_val(r["event_param1"]))), dict(r))
                skipped += 1
                continue
            # I-274: opcode numbers are NOT identical across the two cores. An id
            # that means something else in AC must never be trusted through; one
            # that only moved gets rewritten to AC's number.
            if at in ACTION_DIVERGENT or et in EVENT_DIVERGENT:
                opcode_drops.append((source_type, entry, int(float(_val(r["id"]))),
                                     ACTION_DIVERGENT.get(at) or EVENT_DIVERGENT.get(et)))
                dropped_rows[(source_type, entry, int(float(_val(r["id"]))))] = (
                    ("event", "divergent event %d" % et) if et in EVENT_DIVERGENT
                    else ("action", "divergent action %d" % at)) + (dict(r),)
                skipped += 1
                continue
            remap_refs(r, et, at)
            if at in ACTION_REMAP:
                r["action_type"] = ACTION_REMAP[at]
                remapped[at] = remapped.get(at, 0) + 1
            repair_cast_flags(r, source_type, entry, et, ACTION_REMAP.get(at, at))
            repair_escort_forced_movement(r, ACTION_REMAP.get(at, at))
            repair_actionlist_override(r, source_type, entry, ACTION_REMAP.get(at, at))
            normalize_params(r, source_type, entry, et, ACTION_REMAP.get(at, at))
            out.append(r)
        if out:
            rows_by_key[(source_type, entry)] = out

    for e in cre_scope:
        collect(0, e)
    for e in go_scope:
        collect(1, e)

    # timed action-list closure: follow actionlist calls out of the imported rows
    # (and out of the actionlists themselves) to a fixpoint.
    pending = set(excl_tal)
    for rws in rows_by_key.values():
        pending |= _tal_refs(rws)
    done = set()
    while pending:
        tid = pending.pop()
        if tid in done:
            continue
        done.add(tid)
        collect(9, tid)
        pending |= _tal_refs(rows_by_key.get((9, tid), ())) - done

    # --- RequiredSpellCast objectives -> spellhit credit rows (I-247) ---------
    # Cata quests carry native "cast spell N on creature RequiredNpcOrGoN"
    # objectives (RequiredSpellCastN); 3.3.5a AC has no such mechanic, so each
    # ported objective must be satisfied by an SAI credit row. Most source dummy
    # rows credit a bunny the quest does not require (all six Kezan class-quest
    # rows credit 44175, but only the mage quest requires it), so coverage is
    # checked per (spell, credit) pair:
    #   * covered — one row does both (mage), or the spellhit calls a timed
    #     actionlist that grants the credit (Cluster Cluck 24671);
    #   * spellhit exists but credits the wrong entry — append a credit row on
    #     each creature already granting credit for that spell (the five broken
    #     Kezan class quests);
    #   * no spellhit anywhere — emit one on the credit creature itself (cast
    #     target == credit entry, the common retail shape).
    def _num(v):
        return int(float(_val(v)))

    direct = set()        # (spell, credit) satisfied by a single imported row
    credit_hosts = {}     # spellId -> entries whose spellhit row grants SOME credit
    spellhit_tal = set()  # spellIds whose spellhit row calls a timed actionlist
    tal_credits = set()   # credits granted inside imported timed actionlists
    for (st, e), rws in rows_by_key.items():
        for r in rws:
            at = _num(r["action_type"])
            if st == 9 and at == 33:
                tal_credits.add(_num(r["action_param1"]))
            if st == 0 and _num(r["event_type"]) == 8:
                sp = _num(r["event_param1"])
                if at == 33:
                    credit_hosts.setdefault(sp, set()).add(e)
                    direct.add((sp, _num(r["action_param1"])))
                elif at in (TAL_CALL, TAL_RANDOM, TAL_RANGE):
                    spellhit_tal.add(sp)

    qids = sorted({q for zc in ctx.profile.zones
                   for q in ctx.fixture("item_scope" + zc.sfx).get("quests", [])})
    sc_cols = ", ".join("RequiredNpcOrGo%d, RequiredSpellCast%d" % (n, n) for n in (1, 2, 3, 4))
    sc_quests = ctx.q(
        "SELECT Id, Title, " + sc_cols + " FROM quest_template"
        " WHERE Id IN (%s)" % ",".join(str(int(q)) for q in qids) +
        " AND (RequiredSpellCast1<>0 OR RequiredSpellCast2<>0"
        " OR RequiredSpellCast3<>0 OR RequiredSpellCast4<>0)") if qids else []

    sc_covered, sc_added, sc_warns = 0, 0, []
    for q in sorted(sc_quests, key=lambda r: _num(r["Id"])):
        qid, qtitle = _num(q["Id"]), str(q["Title"] or "").strip()
        for n in (1, 2, 3, 4):
            spell = _num(q["RequiredSpellCast%d" % n])
            if not spell:
                continue
            cred = _num(q["RequiredNpcOrGo%d" % n])
            if cred <= 0:
                sc_warns.append("quest %d '%s': RequiredSpellCast%d=%d without a creature "
                                "credit (RequiredNpcOrGo%d=%d) — not translatable"
                                % (qid, qtitle, n, spell, n, cred))
                continue
            if (spell, cred) in direct or (spell in spellhit_tal and cred in tal_credits):
                sc_covered += 1
                continue
            if spell not in valid_spells:
                sc_warns.append("quest %d '%s': RequiredSpellCast%d spell %d not in the "
                                "3.3.5a DBC — objective stays broken" % (qid, qtitle, n, spell))
                continue
            for host in sorted(credit_hosts.get(spell, set())) or [cred]:
                if (0, host) not in rows_by_key and host not in cre_scope:
                    sc_warns.append("quest %d '%s': credit creature %d not in SAI scope"
                                    % (qid, qtitle, host))
                    continue
                rws = rows_by_key.setdefault((0, host), [])
                row = {c2: 0 for c2 in COLS}
                row.update({
                    "entryorguid": host, "source_type": 0,
                    "id": max((_num(r["id"]) for r in rws), default=-1) + 1,
                    "event_type": 8, "event_chance": 100, "event_param1": spell,
                    "action_type": 33, "action_param1": cred, "target_type": 7,
                    "comment": ctx.profile.feature + " - On Spell Hit %d - Quest %d Credit %d "
                               "(RequiredSpellCast port, I-247)" % (spell, qid, cred),
                })
                rws.append(row)
                direct.add((spell, cred))
                sc_added += 1

    # I-383: SUMMON_CREATURE (12) / SUMMON_GO (50) of an entry neither the port ships
    # nor the world has (75115 Wondi's bunny, GO 202104 "Biggest Egg Ever" flavor) is
    # refused by AC at load. Drop the row; checked against the collector, then live.
    SUMMON_ACTIONS = {12: ("creature_template", "entry"), 50: ("gameobject_template", "entry")}
    cand = {12: set(), 50: set()}
    for rws in rows_by_key.values():
        for r in rws:
            at = _num(r["action_type"])
            if at in SUMMON_ACTIONS:
                tid = _num(r["action_param1"])
                if tid and tid not in set(ctx.col.pks(SUMMON_ACTIONS[at][0])):
                    cand[at].add(tid)
    missing = {12: set(), 50: set()}
    for at, ids in cand.items():
        if not ids:
            continue
        import subprocess, sys
        res = subprocess.run(
            [sys.executable, "-m", "cli.zep", "world", "sql", "query",
             "SELECT entry FROM %s WHERE entry IN (%s)"
             % (SUMMON_ACTIONS[at][0], ",".join(map(str, sorted(ids))))],
            capture_output=True, text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
        missing[at] = ids - {int(x) for x in res.stdout.split() if x.strip().isdigit()}
    for key in list(rows_by_key):
        keep = []
        for r in rows_by_key[key]:
            at = _num(r["action_type"])
            if at in missing and _num(r["action_param1"]) in missing[at]:
                dead_summons.append((key[0], key[1], _num(r["id"]), at, _num(r["action_param1"])))
                dropped_rows[(key[0], key[1], _num(r["id"]))] = (
                    "action", "summon of nonexistent %d" % _num(r["action_param1"]), dict(r))
                continue
            keep.append(r)
        if keep:
            rows_by_key[key] = keep
        else:
            del rows_by_key[key]

    # I-383: relink past dropped tails. A head whose `link` row was dropped (the
    # 151xxx remove-aura tails on 34668 row 6 and GO 201736 row 1) logs
    # "Link Event N not found, skipped" to Errors.log every time it fires. Follow the
    # DONOR chain through the dropped ids to the next surviving row, else unlink.
    relinked = []
    for (st, e), rws in rows_by_key.items():
        ids = {_num(r["id"]) for r in rws}
        dangling = [r for r in rws if _num(r["link"]) and _num(r["link"]) not in ids]
        if not dangling:
            continue
        donor = {_num(x["id"]): _num(x["link"]) for x in fetch(st, e)}
        for r in dangling:
            nxt, seen = _num(r["link"]), set()
            while nxt and nxt not in ids and nxt not in seen:
                seen.add(nxt)
                nxt = donor.get(nxt, 0)
            relinked.append((st, e, _num(r["id"]), _num(r["link"]), nxt))
            r["link"] = nxt

    # ACI-499: resolve LINK (61) rows left without a head. AC fires a 61 row only when
    # the row that links to it runs, so when collect() refused a chain's HEAD every
    # surviving follower became dead code with no error anywhere (Gwen Armstead 36452:
    # head 151235 unported, so quest 14465 summoned no horse and both gates stayed shut).
    # Per orphan, walk the DONOR links up to the chain's head (the first non-61 row):
    #   * head refused for its ACTION (unported spell, divergent/unknown action, dead
    #     summon): the event is still good, so the orphan is PROMOTED - it takes the
    #     head's event (type/phase/chance/flags/params) and keeps its own action and
    #     link, so the rest of the chain runs behind it. Reported as WARN: the head's
    #     action is gone, and a follower that depended on it may need a stand-in (or a
    #     smartai_exclude `orphans` entry, below).
    #   * head refused for its EVENT (SPELLHIT on a spell no client has, divergent or
    #     unknown event): the chain can never start, so the orphan and its followers are
    #     dropped rather than shipped as dead rows.
    #   * head owned by a zz_ override (smartai_exclude `rows`): the override keeps the
    #     donor link, nothing to do.
    #   * the orphan's own `link` names a surviving non-61 row with no link of its own
    #     and nothing else links to the orphan: the donor wrote the link backwards
    #     (Oomlot Warrior 38531: row 3 LINK -> row 2 SPELLHIT). Turned the right way round.
    # smartai_exclude `orphans` [source_type, entry, id]: orphans NOT to promote because
    # the follower only made sense after the lost head action - dropped instead.
    no_promote = {tuple(int(v) for v in k) for k in excl.get("orphans", [])}
    EVENT_FIELDS = ("event_type", "event_phase_mask", "event_chance", "event_flags",
                    "event_param1", "event_param2", "event_param3", "event_param4")
    promoted, dead_chains, reversed_links, unresolved_orphans = [], [], [], []
    cond_redirect = {}    # (st, entry, dropped head id) -> promoted row id (type-22 conds)

    def _chain_from(by_id, start):
        out, cur = [], start
        while cur is not None and cur not in out:
            out.append(cur)
            nxt = _num(cur["link"])
            cur = by_id.get(nxt) if nxt and _num(by_id.get(nxt, {}).get("event_type", 0)) == 61 \
                else None
        return out

    for (st, e) in list(rows_by_key):
        if st == 9:
            continue                      # actionlists have no links
        rws = rows_by_key[(st, e)]
        by_id = {_num(r["id"]): r for r in rws}
        linked_to = {_num(r["link"]) for r in rws if _num(r["link"])}
        orphans = [r for r in rws if _num(r["event_type"]) == 61 and _num(r["id"]) not in linked_to]
        if not orphans:
            continue
        donor = None
        drop_ids = set()
        for o in orphans:
            oid = _num(o["id"])
            if donor is None:
                donor = {_num(x["id"]): x for x in fetch(st, e)}
            # donor parents: walk up through dropped rows to the chain head
            path, cur = [], oid
            while True:
                par = next((x for x in donor.values() if _num(x["link"]) == cur
                            and _num(x["id"]) != cur), None)
                if par is None or _num(par["id"]) in by_id or _num(par["id"]) in path:
                    break
                path.append(_num(par["id"]))
                if _num(par["event_type"]) != 61:
                    break
                cur = _num(par["id"])
            head = path[-1] if path else None
            info = dropped_rows.get((st, e, head)) if head is not None else None
            if head is None or info is None:
                lk = _num(o["link"])
                tgt = by_id.get(lk)
                if (tgt is not None and _num(tgt["event_type"]) != 61 and not _num(tgt["link"])
                        and not any(_num(x["link"]) == lk for x in rws if x is not tgt and x is not o)):
                    tgt["link"] = oid
                    o["link"] = 0
                    reversed_links.append((st, e, _num(tgt["id"]), oid))
                else:
                    unresolved_orphans.append((st, e, oid, "no donor head"))
                continue
            kind, why, hrow = info
            if kind == "hand":
                continue
            if kind == "event" or (st, e, oid) in no_promote:
                chain = _chain_from(by_id, o)
                drop_ids |= {_num(c["id"]) for c in chain}
                dead_chains.append((st, e, head, [_num(c["id"]) for c in chain],
                                    why if kind == "event" else
                                    why + "; follower needs it (smartai_exclude orphans)"))
                continue
            for f in EVENT_FIELDS:
                o[f] = hrow[f]
            et = _num(o["event_type"])
            if et == 62 and _num(o["event_param1"]) in menu_remap:
                o["event_param1"] = menu_remap[_num(o["event_param1"])]
            if et == TEXT_OVER and not _num(o["event_param2"]):
                o["event_param2"] = e
            if et not in INVOKER_EVENTS and _num(o["target_type"]) == 7:
                o["target_type"] = 1
            note = "%s - LINK promoted to head (donor head row %d dropped: %s)" % (
                ctx.profile.feature, head, why)
            c0 = str(_val(o.get("comment"))).strip()
            o["comment"] = (note if c0 in ("", "0") else c0 + " | " + note)[:174]
            promoted.append((st, e, oid, head, et, why))
            cond_redirect[(st, e, head)] = oid
        if drop_ids:
            keep = [r for r in rws if _num(r["id"]) not in drop_ids]
            if keep:
                rows_by_key[(st, e)] = keep
            else:
                del rows_by_key[(st, e)]

    # ACI-551: a cast of a spell that also plays a movie (93477 "Play Movie" = learn
    # 94293 + movie 21, cast by Crowley 35566 on the 14222 reward) keeps its portable
    # effects, and a SMART_ACTION_PLAY_MOVIE row on the same targets is spliced into
    # the link chain right after it, so the movie starts with the cast (before the
    # teleport that follows in the chain). Actionlists (source 9) have no links; a
    # movie cast there is reported, not spliced.
    for (st, e), rws in rows_by_key.items():
        for r in list(rws):
            sp = _num(r["action_param1"])
            if _num(r["action_type"]) not in MOVIE_CAST_ACTIONS or sp not in movie_spells:
                continue
            if st == 9:
                movie_spliced.append((st, e, _num(r["id"]), None, sp, movie_spells[sp]))
                continue
            nid = max(_num(x["id"]) for x in rws) + 1
            row = {c2: 0 for c2 in COLS}
            row.update({
                "entryorguid": e, "source_type": st, "id": nid, "link": _num(r["link"]),
                "event_type": 61, "event_chance": 100,
                "action_type": PLAY_MOVIE, "action_param1": movie_spells[sp],
                "target_type": r["target_type"],
                "target_param1": r["target_param1"], "target_param2": r["target_param2"],
                "target_param3": r["target_param3"],
                "comment": ctx.profile.feature + " - Play movie %d (4.3.4 spell %d effect "
                           "PLAY_MOVIE, ACI-551)" % (movie_spells[sp], sp),
            })
            if "target_param4" in COLS:
                row["target_param4"] = r.get("target_param4", 0)
            r["link"] = nid
            rws.append(row)
            movie_spliced.append((st, e, _num(r["id"]), nid, sp, movie_spells[sp]))

    # I-383: SMART_EVENT_OOC_LOS / IC_LOS fire for ANY unit that comes into view. When
    # the chain TALKs at the invoker (target 7), a creature invoker becomes the talker
    # (SmartScript.cpp SMART_ACTION_TALK) and has no such text group — Gallywix 36403
    # and Evol Fingers 36519 tried to speak through shore crabs and pterrordaxes, Sister
    # Goldskimmer 34692 through Kezan Partygoers. AC has event_param5 playerOnly for
    # exactly this; the donor core lacks the field, so every such row needs it set.
    # ACI-584 (24616 Losing Your Tail): a LOS row gated by a quest condition is a player
    # trigger too. AC's quest conditions resolve a pet to its owner
    # (GetCharmerOrOwnerPlayerOrPlayerItself), so a hunter's pet walking in with the
    # player passed bunny 75135's QUESTTAKEN + no-aura gate and cast 70794 (trap + Summon
    # Dark Scout) on itself: two scouts, the pet frozen. Quest-type conditions on the
    # row (SourceGroup id+1) also set playerOnly.
    LOS_EVENTS, TALK, INVOKER = {10, 26}, 1, 7

    def los_quest_gated(st, e, rid):
        return bool(ctx.q("SELECT 1 FROM conditions WHERE SourceTypeOrReferenceId=22 "
                          "AND SourceEntry=%s AND SourceId=%s AND SourceGroup=%s "
                          "AND ConditionTypeOrReference IN (8, 9, 14, 28, 47) LIMIT 1",  # quest rewarded/taken/none/complete/state
                          (e, st, rid + 1)))

    los_player_only = []
    for (st, e), rws in rows_by_key.items():
        by_id = {_num(r["id"]): r for r in rws}
        for r in rws:
            if _num(r["event_type"]) not in LOS_EVENTS:
                continue
            chain, cur = [r], r
            while _num(cur["link"]) in by_id and by_id[_num(cur["link"])] not in chain:
                cur = by_id[_num(cur["link"])]
                chain.append(cur)
            if any(_num(c["action_type"]) == TALK and _num(c["target_type"]) == INVOKER
                   for c in chain) or los_quest_gated(st, _num(e), _num(r["id"])):
                r["event_param5"] = 1
                los_player_only.append((st, e, _num(r["id"])))

    # ACI-499: the donor scripts only ONE of an NPC's per-phase copies. Sister Almyra
    # (Gilneas priest trainer) exists as 35870 / 36632 / 38795 / 44468 - one entry per
    # phase/town - and only 44468 (Tal'doren) carries the Power Word: Fortitude buff
    # row, so the buff stopped in Gilneas City, Duskhaven, Stormglen and Greymane
    # Court. smartai_clone copies the finished (repaired) rows of a source entry onto
    # sibling entries. A target that already ships its own rows is refused (WARN):
    # merging two blocks' ids/links is not something to do silently.
    try:
        clone_rules = ctx.fixture("smartai_clone").get("rows", [])
    except FileNotFoundError:
        clone_rules = []
    cloned, clone_warns = [], []
    for rule in clone_rules:
        st, src = int(rule.get("source_type", 0)), int(rule["from"])
        if (st, src) not in rows_by_key:
            clone_warns.append("    WARN smartai_clone: source %d %d ships no rows - "
                                  "nothing cloned" % (st, src))
            continue
        for dst in rule["to"]:
            dst = int(dst)
            if (st, dst) in rows_by_key:
                clone_warns.append("    WARN smartai_clone: %d %d already ships its own "
                                      "rows - clone from %d refused" % (st, dst, src))
                continue
            # "ids": copy only these row ids of the source (e.g. just the buff row,
            # not the source's combat block). Every id must exist and none may link
            # to a row outside the set, or the copy would carry a dangling link.
            src_rows = rows_by_key[(st, src)]
            ids = rule.get("ids")
            if ids is not None:
                ids = {int(i) for i in ids}
                src_rows = [r for r in src_rows if int(float(_val(r["id"]))) in ids]
                got = {int(float(_val(r["id"]))) for r in src_rows}
                bad_link = [r for r in src_rows
                            if int(float(_val(r.get("link", 0)) or 0)) not in (0, *ids)]
                if got != ids or bad_link:
                    clone_warns.append("    WARN smartai_clone: %d %d rows %s missing or "
                                       "linking outside the set - clone to %d refused"
                                       % (st, src, sorted(ids - got) or "link", dst))
                    continue
            rows_by_key[(st, dst)] = [
                dict(r, entryorguid=dst,
                     comment="%s (cloned from %d, %s)"
                             % (str(r.get("comment") or "").strip(), src,
                                rule.get("issue", "ACI-499")))
                for r in src_rows]
            cloned.append((st, src, dst))

    onepoint_lines = _rewrite_one_point_paths(ctx, rows_by_key)

    cre = sorted(set(e for (st, e) in rows_by_key if st == 0))
    go = sorted(set(e for (st, e) in rows_by_key if st == 1))

    # AIName so the scripts run — overlay onto our template INSERTs; entries we do
    # not own (stock rows) render as a consolidated UPDATE by the collector.
    for e in cre:
        ctx.col.put("creature_template", e, {"AIName": "SmartAI"}, tier="overlay")
    for e in go:
        ctx.col.put("gameobject_template", e, {"AIName": "SmartGameObjectAI"}, tier="overlay")

    # I-383: creatures.py keeps the donor AIName, but many donor SmartAI blocks never
    # ship (out of scope, every row dropped, or the behaviour was C++). AC logs
    # "has SmartAI enabled but no SmartAI entries" for each at startup — 117 of them.
    # Blank AIName where this emitter ships no rows; an [I-xxx] override that authors
    # rows for such an entry registers it in creatures.AI_NAME_PORTS.
    spec = importlib.util.spec_from_file_location(
        "goblin_gen_creatures", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             "creatures.py"))
    _cr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(_cr)
    cre_set = set(cre)
    ai_blanked = []
    for e in ctx.col.pks("creature_template", owned=True):
        if not isinstance(e, int) or e in cre_set or e in _cr.AI_NAME_PORTS or e in excl_cre:
            continue
        row = ctx.col.get("creature_template", e) or {}
        if str(row.get("AIName") or "").strip() == "SmartAI":
            ctx.col.put("creature_template", e, {"AIName": ""}, tier="overlay")
            ai_blanked.append(e)

    for (st, e), rws in sorted(rows_by_key.items()):
        ctx.col.delete("smart_scripts", "source_type=%d AND entryorguid=%d" % (st, e))
        for r in rws:
            # values pass through as source-string literals (Raw) to match the
            # original dump rendering exactly (ints/floats/quoted strings)
            cols = COLS[:12] + ["event_param5"] + COLS[12:] if "event_param5" in r else COLS
            ctx.col.add("smart_scripts",
                        {c2: ctx.col.Raw(_esc(r[c2])) for c2 in cols})
    tal = sorted(set(e for (st, e) in rows_by_key if st == 9))

    # --- SmartAI conditions (SourceType 22, I-499) ------------------------------
    # SourceGroup = row id + 1, SourceEntry = entryorguid, SourceId = source_type.
    # Only rows whose SAI row ships; an aura condition on a spell the port lacks is
    # dropped and reported (AC would refuse it at load anyway). zz_[I-xxx] overrides
    # of the same key sort after this file and replace it.
    sai_conds, sai_cond_drops = [], []
    if getattr(ctx.profile, "port_sai_conditions", False) and rows_by_key:
        shipped = {(st, e, int(float(_val(r["id"])))) for (st, e), rws in rows_by_key.items()
                   for r in rws}
        ents = sorted({e for (st, e) in rows_by_key if st in (0, 1)})
        crow = ctx.q("SELECT * FROM conditions WHERE SourceTypeOrReferenceId=22 AND SourceEntry IN (%s) "
                     # full key: rows tied on the first four came back in any order (ACI-499)
                     "ORDER BY SourceEntry,SourceId,SourceGroup,ElseGroup,ConditionTypeOrReference,"
                     "ConditionTarget,ConditionValue1,ConditionValue2,ConditionValue3,NegativeCondition"
                     % ",".join(map(str, ents)))
        own_cond = {(int(r["SourceId"] or 0), int(r["SourceEntry"] or 0), int(r["SourceGroup"] or 0) - 1)
                    for r in crow}
        for r in crow:
            row = {}
            for col in _COND_COLS:
                v = r[col]
                row[col] = (v or "").strip() if col in ("ScriptName", "Comment") else int(v or 0)
            key = (row["SourceId"], row["SourceEntry"], row["SourceGroup"] - 1)
            # ACI-499: a promoted LINK row inherits its dropped head's event gate, so it
            # inherits the head's conditions too (unless it carries its own).
            to = cond_redirect.get(key)
            if to is not None and (key[0], key[1], to) not in own_cond:
                row["SourceGroup"] = to + 1
                key = (key[0], key[1], to)
            if key not in shipped:
                continue
            if row["ConditionTypeOrReference"] == 1 and row["ConditionValue1"] not in valid_spells:
                sai_cond_drops.append((key, row["ConditionValue1"]))
                continue
            sai_conds.append(row)
        for st, e in sorted({(c["SourceId"], c["SourceEntry"]) for c in sai_conds}):
            ctx.col.delete("conditions", "SourceTypeOrReferenceId=22 AND SourceEntry=%d AND SourceId=%d"
                           % (e, st))
        for c in sai_conds:
            ctx.col.add("conditions", c)

    # --- dropped-row report (I-274) ------------------------------------------
    # Two failure shapes a bare skip counter used to hide:
    #   * an entry that lost EVERY row -> an inert creature/GO (the three quest
    #     447 goobers);
    #   * a surviving SMART_EVENT_LINK (61) whose head row was dropped -> a
    #     chain that can never start, which is how the Gasbot control panel's
    #     gossip option became a no-op. Since ACI-499 these are resolved (promoted,
    #     dropped as dead, or un-reversed) after the relink step and reported there.
    drop_lines = []
    for (st, src, dst) in cloned:
        drop_lines.append("  smartai_clone (ACI-499): %s %d <- rows of %d"
                          % ({0: "creature", 1: "GO"}.get(st, st), dst, src))
    drop_lines.extend(clone_warns)
    if remapped:
        drop_lines.append("  opcode remap (source -> AC): "
                          + ", ".join("%d->%d x%d" % (a, ACTION_REMAP[a], n)
                                      for a, n in sorted(remapped.items())))
    for (st, e, rid, sp, mv) in movie_converted:
        drop_lines.append("  movie (ACI-551): %s %d row %d cast %d -> PLAY_MOVIE %d"
                          % ("GO" if st == 1 else "creature" if st == 0 else "actionlist",
                             e, rid, sp, mv))
    for (st, e, rid, nid, sp, mv) in movie_spliced:
        if nid is None:
            drop_lines.append("    WARN actionlist %d row %d casts %d, which plays movie %d: "
                              "not spliced (no links in actionlists), the movie is lost"
                              % (e, rid, sp, mv))
        else:
            drop_lines.append("  movie (ACI-551): %s %d row %d cast %d + row %d PLAY_MOVIE %d"
                              % ("GO" if st == 1 else "creature", e, rid, sp, nid, mv))
    for (st, e, rid, was, now) in cf_applied:
        drop_lines.append("  castFlags repair (I-316): %s %d row %d %d -> %d"
                          % ("GO" if st == 1 else "creature" if st == 0 else "actionlist",
                             e, rid, was, now))
    for (st, e, rid, sp, flags) in cf_suspect:
        drop_lines.append("    WARN %s %d row %d re-casts spell %d at players every "
                          "cooldown with castFlags=%d (no SMARTCAST_AURA_NOT_PRESENT) — "
                          "buff spam if that spell leaves a lasting aura; add to the "
                          "smartai_castflags fixture if so"
                          % ("GO" if st == 1 else "creature" if st == 0 else "actionlist",
                             e, rid, sp, flags))
    if override_set:
        drop_lines.append("  actionlist allowOverride (ACI-499): %d CALL_TIMED_ACTIONLIST rows -> 1"
                          % len(override_set))
    for (st, e, rid, why) in opcode_drops:
        drop_lines.append("    WARN %s %d row %d refused: divergent opcode — %s"
                          % ("GO" if st == 1 else "creature" if st == 0 else "actionlist",
                             e, rid, why))
    if spell_drops:
        dropped_entries = {}
        for sid, sites in spell_drops.items():
            for (st, e, _rid) in sites:
                dropped_entries.setdefault((st, e), set()).add(sid)
        lost_all = sorted(k for k in dropped_entries if k not in rows_by_key)
        drop_lines.append("  %d row(s) dropped for %d unportable spell(s): %s"
                          % (spell_skipped, len(spell_drops),
                             ", ".join(str(s) for s in sorted(spell_drops))))
        for (st, e) in lost_all:
            drop_lines.append("    WARN %s %d lost ALL SmartAI (spell%s %s) — inert"
                              % ("GO" if st == 1 else "creature" if st == 0 else "actionlist",
                                 e, "s" if len(dropped_entries[(st, e)]) > 1 else "",
                                 ", ".join(str(s) for s in sorted(dropped_entries[(st, e)]))))

    # I-349: the other half of the same defect. The ACI-499 orphan resolution (after the
    # relink step) handles a link row whose HEAD was dropped; this finds a surviving head whose TAIL was dropped, i.e.
    # a `link` pointing at an id that is no longer in the block. AC validates neither —
    # SmartScriptMgr only refuses a link to SELF, and at fire time a link that resolves
    # to nothing is simply not executed — so the chain silently runs short. Reported for
    # every cause, not just spell drops.
    for (st, e), rws in sorted(rows_by_key.items()):
        ids = {int(float(_val(r["id"]))) for r in rws}
        for r in rws:
            link = int(float(_val(r["link"])))
            if link and link not in ids:
                drop_lines.append(
                    "    WARN %s %d row %d links to %d which does not exist — chain "
                    "stops here" % ("GO" if st == 1 else "creature" if st == 0
                                    else "actionlist", e, int(float(_val(r["id"]))), link))

    for (st, e, rid, sp) in dead_gates:
        drop_lines.append("    dead SPELLHIT gate %s %d row %d: spell %d exists nowhere"
                          % ({0: "creature", 1: "GO", 9: "actionlist"}.get(st, st), e, rid, sp))
    for (st, e, rid, at, tid) in dead_summons:
        drop_lines.append("    dead summon %s %d row %d: action %d of nonexistent %d"
                          % ({0: "creature", 1: "GO", 9: "actionlist"}.get(st, st), e, rid, at, tid))
    for (st, e, rid, what) in params_zeroed:
        drop_lines.append("    param fix %s %d row %d: %s"
                          % ({0: "creature", 1: "GO", 9: "actionlist"}.get(st, st), e, rid, what))
    if sai_conds or sai_cond_drops:
        drop_lines.append("  SmartAI conditions (type 22): %d row(s) on %d entr(ies)"
                          % (len(sai_conds), len({(c["SourceId"], c["SourceEntry"]) for c in sai_conds})))
        for (st, e, rid), sp in sai_cond_drops:
            drop_lines.append("    WARN %s %d row %d: aura condition on unported spell %d dropped "
                              "- the event now fires without it"
                              % ({0: "creature", 1: "GO"}.get(st, st), e, rid, sp))
    if ai_blanked:
        drop_lines.append("  AIName blanked on %d creature(s) with no shipped SmartAI: %s"
                          % (len(ai_blanked), ",".join(map(str, sorted(ai_blanked)))))
    kind = {0: "creature", 1: "GO", 9: "actionlist"}
    for (st, e, rid, was, now) in relinked:
        drop_lines.append("    relinked %s %d row %d: link %d (dropped) -> %d"
                          % (kind.get(st, st), e, rid, was, now))
    for (st, e, rid, head, et, why) in promoted:
        drop_lines.append("    WARN %s %d row %d: LINK promoted to chain head (event %d of dropped "
                          "head row %d: %s) - check the follower does not need the lost action"
                          % (kind.get(st, st), e, rid, et, head, why))
    for (st, e, head, ids, why) in dead_chains:
        drop_lines.append("    dead chain %s %d: head row %d dropped (%s) -> follower row(s) %s dropped"
                          % (kind.get(st, st), e, head, why, ",".join(map(str, ids))))
    for (st, e, rid, oid) in reversed_links:
        drop_lines.append("    reversed donor link %s %d: row %d now links to LINK row %d"
                          % (kind.get(st, st), e, rid, oid))
    for (st, e, oid, why) in unresolved_orphans:
        drop_lines.append("    WARN %s %d row %d is a LINK with no head (%s) - chain cannot start"
                          % (kind.get(st, st), e, oid, why))
    for (st, e, rid) in los_player_only:
        drop_lines.append("    LOS talk-at-invoker/quest-gated %s %d row %d -> playerOnly"
                          % (kind.get(st, st), e, rid))
    drop_lines.extend(onepoint_lines)

    return ("scope cre=%d go=%d (excluded cre=%d go=%d) -> blocks=%d rows=%d "
            "[cre=%d go=%d tal=%d] skipped(type)=%d skipped(spell)=%d "
            "castflags: fixed=%d suspect=%d spellcast: covered=%d added=%d "
            "escort forcedMovement remapped=%d spell-id collisions remapped=%d "
            "donor-custom spells substituted=%d%s%s" % (
                len(cre_scope), len(go_scope), len(excl_cre), len(excl_go),
                len(rows_by_key), sum(len(v) for v in rows_by_key.values()),
                len(cre), len(go), len(tal), skipped, spell_skipped,
                len(cf_applied), len(cf_suspect), sc_covered, sc_added,
                len(escort_fixed), len(spell_collisions), len(spell_substitutes),
                "".join("\n" + line for line in drop_lines),
                "".join("\n  WARN " + w for w in sc_warns)))


# --- one-point escort paths (ACI-531) ------------------------------------------
# AC (stock, upstream identical) ends a one-point SmartAI escort early. ESCORT_START
# (53) sends the escort spline as [own position, point]; EscortMovementGenerator turns
# a 2-node array into a PATHFOUND MoveTo, whose smooth path has a node every ~4 yd
# (PathGenerator SMOOTH_PATH_STEP_SIZE), and SplineHandler (Unit.cpp) informs
# ESCORT_MOTION_TYPE on EVERY Result_NextSegment. SmartAI::MovepointReached ignores
# the node index, so point 1 is "reached" ~4 yd into the run: ESCORT_REACHED (40)
# and ESCORT_ENDED (58), and their links, fire mid-run (and a pause there stops the
# unit short). Arrays of 3+ nodes go through MovebyPath (no pathfinding, one segment
# per waypoint) and inform at the points. The core is not changed (Justin, so stock
# scripts keep their behaviour); the port rewrites the affected escorts to
# MOVE_TO_POS (69) + MOVEMENTINFORM (34, type 8 POINT_MOTION_TYPE, point id), which
# PointMovementGenerator informs once, on arrival.
#
# Rewritten: an ESCORT_START on a path with exactly one point whose owner reacts to
# reaching/ending it (40/58 matching the point and path) or which despawns at the end.
# The escort's side effects become plain actions: SET_REACT_STATE (param6, which
# ESCORT_START always applies), SET_RUN (param1 1 WALK -> 0, 2 RUN -> 1), then the
# MOVE_TO_POS (point id = path id, no final facing), and FORCE_DESPAWN (param5) on
# arrival. The 40/58 rows become MOVEMENTINFORM 8/<path> in place (id, phase, link and
# conditions kept); a row with path 0 on an owner that runs other escorts is copied.
#   * creature/GO row: the start row keeps id/event/phase and becomes SET_REACT_STATE,
#     LINKing to new rows (ids from 100 up, clear of hand-file ids) ending in the move,
#     which carries the old link on.
#   * actionlist row: becomes SET_REACT_STATE in place (keeps its delay), the run and
#     move rows follow at delay 0 and later rows move up. A list a hand file names (it
#     may address rows by id) or with type-22 conditions is not renumbered: the move
#     replaces the row in place and the react/run rows go on the calling row's link
#     chain, which is only equivalent when no list row before it waits or sets
#     react/run - else WARN.
# Not rewritten (WARN): repeat/quest escorts, owners that pause/stop/resume an escort
# or react to ESCORT_START/PAUSED/RESUMED/STOPPED, a FLY escort, and owners with a
# MOVEMENTINFORM row that the move would change (type 0/8/17 with point 0/path id).
# Lost with the escort state (acceptable for these scene moves): escort return-to-path
# after combat, the escort-invoker range despawn, the player-invoker npcflag clear.
# The `waypoints` rows stay (the waypoints domain derives its scope from donor rows).
#
# Multi-point paths: the final leg is only affected when the escort is relaunched
# with one point left (resume after a pause at point N-1, after combat/evade, or a
# speed change on the last leg). The deterministic shape - a pause on reaching N-1 -
# is reported as WARN "last-leg" unless that leg is <= 4 yd (the smooth path then has
# no node in between). No data fix: neither port has an affected one (goblin 38111's
# last leg is 3 yd).
def _rewrite_one_point_paths(ctx, rows_by_key):
    def n(v):
        return int(float(_val(v)))

    ESCORT_START, ESCORT_PAUSE, ESCORT_STOP, ESCORT_RESUME = 53, 54, 55, 65
    EV_REACHED, EV_ENDED, EV_MOVEINFORM, EV_LINK = 40, 58, 34, 61
    ESCORT_ONLY_EVENTS = {39, 55, 56, 57}
    MOVE_TO_POS, SET_RUN, SET_REACT, FORCE_DESPAWN = 69, 59, 8, 41
    POINT_MOTION, ESCORT_MOTION = 8, 17
    feat = ctx.profile.feature
    kind = {0: "creature", 1: "GO", 9: "actionlist"}
    out = []

    starts = [(key, r) for key, rws in rows_by_key.items() for r in rws
              if n(r["action_type"]) == ESCORT_START and n(r["action_param2"])]
    if not starts:
        return out
    pids = sorted({n(r["action_param2"]) for _k, r in starts})
    pts = {}
    for w in ctx.q("SELECT entry, pointid, position_x, position_y, position_z FROM waypoints "
                   "WHERE entry IN (%s) ORDER BY entry, pointid" % ",".join(map(str, pids))):
        pts.setdefault(int(w["entry"]), []).append(w)

    # who runs each actionlist: (st, entry, row) of the calling rows
    callers = {}
    for key, rws in rows_by_key.items():
        if key[0] == 9:
            continue
        for r in rws:
            at = n(r["action_type"])
            if at == 80:
                lists = [n(r["action_param1"])]
            elif at == 87:
                lists = [n(r["action_param%d" % i]) for i in range(1, 7)]
            elif at == 88:
                lists = list(range(n(r["action_param1"]), n(r["action_param2"]) + 1))
            else:
                continue
            for lid in lists:
                if lid:
                    callers.setdefault(lid, []).append((key, r))

    def paths_of(owner):
        """Every escort path the owner can run (own rows + the lists it calls)."""
        ps = {n(r["action_param2"]) for r in rows_by_key.get(owner, ()) if n(r["action_type"]) == ESCORT_START}
        for (lid, cl) in callers.items():
            if any(k == owner for k, _r in cl):
                ps |= {n(r["action_param2"]) for r in rows_by_key.get((9, lid), ())
                       if n(r["action_type"]) == ESCORT_START}
        return ps

    def next_id(rws):
        # rows added to an owner start at 100: hand files (zz_[I-xxx]) append their own
        # rows to the same entries at the next ids after the donor's (38470 rows 31/32)
        return max([n(x["id"]) + 1 for x in rws] + [100])

    sql_dir = os.path.join(ctx.zpak_dir, "sql")
    hand_txt = []
    if os.path.isdir(sql_dir):
        for fn in sorted(os.listdir(sql_dir)):
            if fn.endswith(".sql") and not fn.startswith("zz_[AUTO"):
                with open(os.path.join(sql_dir, fn), errors="ignore") as fh:
                    hand_txt.append(fh.read())
    hand_txt = "\n".join(hand_txt)

    def hand_mentions(entry):
        """A hand file names this actionlist: it may address its rows by id."""
        return re.search(r"(?<![\d.])%d(?![\d.])" % entry, hand_txt) is not None

    hand_sql = re.sub(r"--[^\n]*", "", hand_txt)        # comments name paths too
    hand_wp = [st_ for st_ in hand_sql.split(";") if re.search(r"\bwaypoints\b", st_)]

    def hand_owns_path(pid):
        """A hand file rewrites this path's `waypoints` rows (ACI-547 gave the cathedral
        exits a second point): its point count is not the donor's, leave it alone."""
        pat = re.compile(r"(?<![\d.])%d(?![\d.])" % pid)
        return any(pat.search(st_) for st_ in hand_wp)

    def list_has_conditions(entry):
        return bool(ctx.q("SELECT 1 FROM conditions WHERE SourceTypeOrReferenceId=22 AND SourceId=9 "
                          "AND SourceEntry=%s LIMIT 1", (entry,)))

    def new_row(owner, rid, action, p1, comment, link=0, ev=None):
        row = {c: 0 for c in COLS}
        row.update({"entryorguid": owner[1], "source_type": owner[0], "id": rid, "link": link,
                    "event_type": EV_LINK, "event_chance": 100, "action_type": action,
                    "action_param1": p1, "target_type": 1, "comment": comment})
        if ev:
            row.update(ev)
        return row

    def note(r, text):
        c0 = str(_val(r.get("comment"))).strip()
        r["comment"] = (text if c0 in ("", "0") else c0 + " | " + text)[:255]

    done_paths = set()
    for (st, e), r in starts:
        pid = n(r["action_param2"])
        nodes = pts.get(pid, [])
        rid = n(r["id"])
        where = "%s %d row %d" % (kind.get(st, st), e, rid)
        if st == 9:
            owners = sorted({k for k, _c in callers.get(e, ())})
        else:
            owners = [(st, e)]

        # multi-point: a pause on reaching point N-1 relaunches the last leg as a MoveTo
        if len(nodes) >= 2:
            last = len(nodes)
            for ow in owners:
                rws = rows_by_key.get(ow, ())
                by_id = {n(x["id"]): x for x in rws}
                for ev in rws:
                    if n(ev["event_type"]) != EV_REACHED or n(ev["event_param1"]) not in (0, last - 1) \
                            or n(ev["event_param2"]) not in (0, pid):
                        continue
                    chain, cur = [ev], ev
                    while n(cur["link"]) in by_id and by_id[n(cur["link"])] not in chain:
                        cur = by_id[n(cur["link"])]
                        chain.append(cur)
                    if any(n(c["action_type"]) == ESCORT_PAUSE for c in chain) and \
                            (ow, pid) not in done_paths:
                        done_paths.add((ow, pid))
                        a_, b_ = nodes[-2], nodes[-1]
                        leg = sum((float(a_[c]) - float(b_[c])) ** 2
                                  for c in ("position_x", "position_y", "position_z")) ** 0.5
                        if leg <= 4.0:
                            # PathGenerator steps 4 yd (SMOOTH_PATH_STEP_SIZE): no node in between
                            out.append("  smartai: last-leg path %d %s %d pauses at point %d, last leg "
                                       "%.1f yd <= 4 yd step - unaffected" % (pid, kind.get(ow[0], ow[0]),
                                                                            ow[1], last - 1, leg))
                            continue
                        out.append("    WARN smartai: last-leg path %d (%d points) %s %d row %d pauses "
                                   "on reaching point %d: the resumed last leg is a pathfound MoveTo, so "
                                   "point %d's REACHED/ENDED fire ~4 yd early (ACI-531)"
                                   % (pid, last, kind.get(ow[0], ow[0]), ow[1], n(ev["id"]), last - 1, last))
            continue
        if len(nodes) != 1:
            continue
        if hand_owns_path(pid):
            out.append("  smartai: one-point path %d %s - a hand file rewrites its waypoints, kept"
                       % (pid, where))
            continue

        fm, rep, quest, desp, react = (n(r["action_param%d" % i]) for i in (1, 3, 4, 5, 6))
        x = round(float(nodes[0]["position_x"]) + ctx.profile.dx, 4)
        y = round(float(nodes[0]["position_y"]) + ctx.profile.dy, 4)
        z = round(float(nodes[0]["position_z"]), 4)

        def ev_match(ev, types):
            return (n(ev["event_type"]) in types and n(ev["event_param1"]) in (0, 1)
                    and n(ev["event_param2"]) in (0, pid))

        hits = {ow: [ev for ev in rows_by_key.get(ow, ()) if ev_match(ev, (EV_REACHED, EV_ENDED))]
                for ow in owners}
        if not any(hits.values()) and not desp:
            out.append("  smartai: one-point path %d %s - nothing waits for the end, kept" % (pid, where))
            continue

        why = []
        if not owners:
            why.append("no calling row ships")
        if rep or quest:
            why.append("repeat/quest escort")
        if fm == 3:
            why.append("FLY escort")
        for ow in owners:
            rws = rows_by_key.get(ow, ())
            if any(n(x["action_type"]) in (ESCORT_PAUSE, ESCORT_STOP, ESCORT_RESUME) for x in rws) or \
                    any(n(x["action_type"]) in (ESCORT_PAUSE, ESCORT_STOP, ESCORT_RESUME)
                        for (lid, cl) in callers.items() if any(k == ow for k, _c in cl)
                        for x in rows_by_key.get((9, lid), ())):
                why.append("%d %d pauses/stops/resumes an escort" % ow)
            if any(ev_match(x, ESCORT_ONLY_EVENTS) for x in rws):
                why.append("%d %d reacts to escort start/pause/resume/stop" % ow)
            if any(n(x["event_type"]) == EV_MOVEINFORM and n(x["event_param1"]) in (0, POINT_MOTION, ESCORT_MOTION)
                   and n(x["event_param2"]) in (0, pid) for x in rws):
                why.append("%d %d has a MOVEMENTINFORM row the move would change" % ow)
        in_list = hoist = False
        if st == 9:
            lst = sorted(rows_by_key[(st, e)], key=lambda x: n(x["id"]))
            lead = [x for x in lst if n(x["id"]) < rid]
            if not hand_mentions(e) and not list_has_conditions(e):
                in_list = True
            elif all(not n(x["event_param1"]) and not n(x["event_param2"])
                     and n(x["action_type"]) not in (SET_REACT, SET_RUN) for x in lead):
                hoist = True
            else:
                why.append("actionlist %d is addressed by a hand file or has conditions, and rows before "
                           "it have delays or set react/run" % e)
        if why:
            out.append("    WARN smartai: one-point path %d %s NOT rewritten (%s) - its REACHED/ENDED "
                       "fire ~4 yd into the run (ACI-531)" % (pid, where, "; ".join(sorted(set(why)))))
            continue

        tag = "%s - ACI-531 one-point path %d" % (feat, pid)
        prefix = [(SET_REACT, react, "%s: react state %d (ESCORT_START param6)" % (tag, react))]
        if fm in (1, 2):
            prefix.append((SET_RUN, 1 if fm == 2 else 0,
                           "%s: %s (ESCORT_START param1 %d)" % (tag, "run" if fm == 2 else "walk", fm)))
        move_com = "%s: MOVE_TO_POS point %d (MOVEMENTINFORM 8/%d on arrival)" % (tag, pid, pid)

        def as_move(row):
            row["action_type"] = MOVE_TO_POS
            row["action_param1"] = pid
            for i in (2, 3, 4, 5, 6):
                row["action_param%d" % i] = 0
            row["target_type"] = 8
            for c in ("target_param1", "target_param2", "target_param3", "target_param4"):
                if c in row:
                    row[c] = 0
            row["target_x"], row["target_y"], row["target_z"], row["target_o"] = x, y, z, 0

        def as_action(row, act, p1):
            row["action_type"], row["action_param1"] = act, p1
            for i in (2, 3, 4, 5, 6):
                row["action_param%d" % i] = 0
            row["target_type"] = 1
            for c in ("target_param1", "target_param2", "target_param3", "target_param4",
                      "target_x", "target_y", "target_z", "target_o"):
                if c in row:
                    row[c] = 0

        hoisted = []
        if in_list:
            # the start row keeps its delay and becomes the first prefix action; the rest
            # follow at once (delay 0) and later rows move up by the rows added
            k = len(prefix)
            for x2 in lst:
                if n(x2["id"]) > rid:
                    x2["id"] = n(x2["id"]) + k
            as_action(r, prefix[0][0], prefix[0][1])
            note(r, prefix[0][2] + " (was ESCORT_START)")
            nid = rid + 1
            for act, p1, com in prefix[1:]:
                rows_by_key[(st, e)].append(dict(new_row((st, e), nid, act, p1, com), event_type=0))
                nid += 1
            mv = dict(new_row((st, e), nid, MOVE_TO_POS, pid, move_com), event_type=0)
            as_move(mv)
            rows_by_key[(st, e)].append(mv)
            rows_by_key[(st, e)].sort(key=lambda x: n(x["id"]))
        elif hoist:
            as_move(r)
            note(r, "%s: MOVE_TO_POS point %d (was ESCORT_START; MOVEMENTINFORM 8/%d on arrival)" % (tag, pid, pid))
            for ow in owners:
                rws = rows_by_key[ow]
                for (ck, cr) in callers[e]:
                    if ck != ow:
                        continue
                    tail = n(cr["link"])
                    nid = next_id(rws)
                    first = nid
                    for i, (act, p1, com) in enumerate(prefix):
                        nxt = nid + 1 if i + 1 < len(prefix) else tail
                        rws.append(new_row(ow, nid, act, p1, com, link=nxt))
                        nid += 1
                    cr["link"] = first
                    hoisted.append("%s %d row %d" % (kind.get(ow[0], ow[0]), ow[1], n(cr["id"])))
        else:
            rws = rows_by_key[(st, e)]
            tail = n(r["link"])
            as_action(r, prefix[0][0], prefix[0][1])
            note(r, prefix[0][2] + " (was ESCORT_START)")
            nid = next_id(rws)
            r["link"] = nid
            for act, p1, com in prefix[1:]:
                rws.append(new_row((st, e), nid, act, p1, com, link=nid + 1))
                nid += 1
            mv = new_row((st, e), nid, MOVE_TO_POS, pid, move_com, link=tail)
            as_move(mv)
            rws.append(mv)

        moved = []
        for ow in owners:
            rws = rows_by_key[ow]
            others = paths_of(ow) - {pid}
            for ev in list(hits[ow]):
                was = n(ev["event_type"])
                if n(ev["event_param2"]) == 0 and others:
                    # the row also serves the owner's other escorts: keep it, add a copy
                    cp = dict(ev)
                    cp["id"] = next_id(rws)
                    tgt = cp
                    rws.append(cp)
                    moved.append("%d->%d (copy of %d)" % (was, n(cp["id"]), n(ev["id"])))
                else:
                    tgt = ev
                    moved.append("%d (row %d)" % (was, n(ev["id"])))
                tgt["event_type"] = EV_MOVEINFORM
                tgt["event_param1"], tgt["event_param2"] = POINT_MOTION, pid
                tgt["event_param3"] = tgt["event_param4"] = 0
                note(tgt, "%s: MOVEMENTINFORM 8/%d (was event %d)" % (tag, pid, was))
            if desp:
                rws.append(new_row(ow, next_id(rws), FORCE_DESPAWN, desp,
                                   "%s: despawn %d ms after arrival (ESCORT_START param5)" % (tag, desp),
                                   ev={"event_type": EV_MOVEINFORM, "event_param1": POINT_MOTION,
                                       "event_param2": pid}))
                moved.append("despawn %d" % desp)
        out.append("  smartai: one-point path %d %s -> MOVE_TO_POS (%.1f, %.1f, %.1f) + MOVEMENTINFORM 8/%d; "
                   "%s; events: %s%s"
                   % (pid, where, x, y, z, pid,
                      ", ".join("%s %s" % ({SET_REACT: "react", SET_RUN: "run"}[a], p) for a, p, _c in prefix),
                      ", ".join(moved) or "-",
                      ("; react/run hoisted onto " + ", ".join(hoisted)) if hoisted else ""))
    return out
