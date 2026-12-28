"""gen domain: gameobjects.

gameobject_template / gameobject (spawns) / gameobject_loot_template (Cata,
neltharion) -> AC 3.3.5a, plus GameObjectDisplayInfo DBC additions for models
missing from the 3.3.5a client. Ported from
Scripts/Goblin Zone Port/migrate_gameobjects.py.

Per zone it emits four world-SQL files + one DBC file:
    gameobjects_01_template  — gameobject_template for every spawned GO
                               (Cata Data0-23 kept; faction/flags/questItem dropped;
                               stock herb/mining nodes left to AC, not re-emitted).
    gameobjects_02_spawns    — gameobject rows (map648->map1 coord offset applied,
                               source phaseMask preserved for F-194 phasing).
    gameobjects_03_loot      — gameobject_loot_template for chest/node GOs
                               (custom items remapped via item_remap fixture).
    gameobjects_04_quest_go  — templates for GOs referenced by in-scope quest
                               objectives but never fixed-spawned (keeps the quest
                               objective refs valid). Only written when non-empty.
    dbc gameobjectdisplayinfo — model_name rows for display IDs absent from 3.3.5a.

Fixtures: go_scope[/ _K] (spawned GO entries), go_disp_paths[/ _K] (missing
display -> client model path), item_remap (Cata item -> custom AC item),
item_scope[/ _K] (quest scope, for the quest-summoned GO templates).

The source script also copies GO M2 models into the zpak MPQ folder; that asset
step is out of scope here (this module only emits SQL/DBC).
"""
import importlib.util
import math
import re
import os

NAME = "gameobjects"
TABLES = ["gameobject_template", "gameobject_template_addon", "gameobjectdisplayinfo",
          "gameobject", "gameobject_loot_template", "lock", "spellfocusobject"]
TIER = "base"


def _sibling_module(modname):
    """Load a sibling helper module (domains are file-loaded, not a package)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), modname + ".py")
    spec = importlib.util.spec_from_file_location("goblin_gen_" + modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sibling_const(modname, attr):
    """Read a constant from a sibling gen-domain module (single source of truth)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), modname + ".py")
    spec = importlib.util.spec_from_file_location("goblin_gen_" + modname, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, attr)


# I-234/I-261: a Cata cursor IconName the 3.3.5a client doesn't know blanks the
# mouseover cursor (vault 195525 shipped 'openhandglow'). Same map as creatures.
ICONNAME_MAP = _sibling_const("creatures", "ICONNAME_MAP")

# Stock herb/mining nodes that already exist in AC — spawn them, but reuse AC's
# template + loot rather than overwriting them.
STOCK_GO = {1617, 1618, 1619, 1731}
_STOCK_GO_CACHE = None


def stock_gameobject_entries():
    """Entries in stock AzerothCore's base gameobject_template (ACF-242, the GO
    counterpart of creatures.stock_creature_entries / I-383)."""
    global _STOCK_GO_CACHE
    if _STOCK_GO_CACHE is None:
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..",
                            "Zeppelin-Core", "data", "sql", "base", "db_world",
                            "gameobject_template.sql")
        with open(base, encoding="utf-8", errors="ignore") as f:
            _STOCK_GO_CACHE = {int(m) for m in re.findall(r"^\((\d+),", f.read(), re.M)}
    return _STOCK_GO_CACHE

# Kezan PoolElevator GOs are type 11 (TRANSPORT) in the Cata source, but the
# WotLK model (9135) has no TransportAnimation -> StaticTransport::Create fails
# at grid load and they never spawn. Emit as type 5 (GENERIC static prop) so
# they render as scenery.
#
# 310000 (I-320): the Raptor Rise traps of quest 24741 become an ANIMATED trap —
# type 8 SPELL_FOCUS has no state animation at all. See TEMPLATE_OVERRIDE below.
TYPE_OVERRIDE = {196837: 5, 196838: 5, 310000: 1}

# I-320: per-entry corrections to the scalar template columns (displayId / name /
# AIName), for source rows that are wrong AT SOURCE rather than mis-ported.
# Applied LAST in _template_cols — after the AIName/ScriptName defaults — so an
# entry here can set AIName, which those defaults would otherwise blank.
#
# 310000 "TEMP Raptor Trap" — quest 24741 "Trading Up".
# Neltharion hand-made this entry (310000 is outside the retail GO id space) as a
# placeholder for retail's 201972 and shipped it with displayId 0, i.e. invisible:
# the quest tells you the traps are already laid and there is nothing on the ground
# to find. The donor DB carries the same broken row, so this is not a port defect.
#
# Rebuilt on Blizzard's own precedent for exactly this mechanic — "Mammoth Trap"
# 188022 (Borean Tundra): type 1 BUTTON, size 3, Data0 1 (startOpen), Data1 0
# (no autoClose), AIName SmartGameObjectAI, spawned at state 0. GO_STATE_ACTIVE (0)
# renders the jaws OPEN (armed) and GO_STATE_READY (1) renders them SHUT, so
# SMART_ACTION_GO_SET_GO_STATE (118) drives the snap and the re-open.
#
# displayId 7529 is `World\Goober\G_BearTrap.mdx`, stock 3.3.5a, so no DBC row ships.
# It is the PLAIN trap: one texture (SPELLS\TRAP.BLP), 7 bones, and the four sequences
# this needs — Spawn / Stand / Closed / Open. It is also the display both the Mammoth
# and Caribou traps use, so it is the precedented choice as well as the right-looking
# one.
#
# NOT 8068 `G_BearTrap_Hunter.mdx` (== `Spells\BearTrap.m2`, same mesh byte-for-byte):
# that is the Freezing Trap variant and drags in RIBBONBLUR1BEA_BLUE + SNOWFLAKE2/3 +
# DUST1_A emitters. Frost on a tropical island — rejected.
#
# The entry stays 310000 because the 24 spawn rows are keyed to it.
TEMPLATE_OVERRIDE = {
    310000: {"displayId": 7529, "name": "Raptor Trap",
             "AIName": "SmartGameObjectAI"},
    # 201791 Rope Ladder (Life Savings): its type-22 spell 70390 cannot be ported
    # (see DATA_OVERRIDE), and AC rejects a SPELLCASTER with Data0 0 at load, so the
    # inert ladder ships as GENERIC scenery (I-383).
    201791: {"type": 5},
    # 201914 Moonleaf (quest 24628 Preparations, ACI-499). Cata 4.3.4 itself uses
    # display 270 = TradeskillNodes\Bush_Silverleaf01 (Neltharion, TDB 4.3.4 and the
    # 15595 GameObjectDisplayInfo agree), so players read it as a Silverleaf herb node.
    # 419 = Ashenvale "Stardust Covered Bush" (stock quest GO 19016, no gathering node
    # uses it): silver-blue leaves with drifting star motes - reads as a moon-touched
    # quest plant. Stock display, so no DBC row ships.
    201914: {"displayId": 419},
    # 195327 Merchant Square Door (quest 14098, ACI-529): its SmartAI rows and conditions
    # are in zep-gilneas-start zz_[I-499]_evacuate_merchant_square.sql and only run with
    # this AIName. Kept here so re-applying the generated file cannot blank it.
    195327: {"AIName": "SmartGameObjectAI"},
}

# I-277: per-entry corrections to the raw Cata Data0-23 block, applied last so
# they beat both the verbatim copy and the type-based zeroing below.
#
# The Neltharion dump carries GO data-field spell ids from a build LATER than
# the 4.3.4 client DBCs the port validates against (a 1511xx band; same shape as
# the unportable 1511xx phase spells in I-274). _spellscope walks these fields
# (GO_SPELL_FIELDS, I-275) and correctly rejects them — "absent from the 4.3.4
# client Spell.dbc" — but nothing rewrote the field, so the emitted GO cast a
# spell that exists nowhere. AC never reports it for a type-10 goober:
# ObjectMgr::CheckGOSpellId (ObjectMgr.cpp:8040) has one call site and it only
# covers type-22 SPELLCASTER. Silent no-op.
#
# Values below are real 4.3.4 client spells, resolved by name out of the
# Whitemane Spell.dbc. Correcting the field here (rather than in an override
# SQL file) is what lets _spellscope reach the right spell and port it, since
# the walk reads the collector, not the source DB.
DATA_OVERRIDE = {
    # 195188 Goblin Escape Pod — quest 14474 "Goblin Escape Pods".
    #
    # Data10 (goober.spellId) 151140 -> 66137 "Goblin Escape Pods: Summon Live
    # Goblin Survivor" (effect 28 SUMMON, MiscValue 34748, SummonProperties 64).
    # Retail points this at 66136, a bare DUMMY whose C++ script rolls live
    # (66137) against dead (66138) — 66138 summons 34736, which the port does
    # not carry, and we have no script for the controller, so the live branch is
    # wired directly. Summoning 34748 from the player is the whole credit path:
    # SmartAI 34748 event 54 JUST_SUMMONED -> actionlist 3474800 -> action 33
    # KILL_CREDIT 34748 on target_type 7 ACTION_INVOKER, which is the summoner.
    # TDB 4.3.4's answer here (67474 "Goblin Escape Pods: Force Cast") is a
    # server-side spell_dbc stub with ZERO spelleffect_dbc rows — TC never
    # implemented the pod either, so it is no use to us.
    #
    # Data3 (goober.autoCloseTime) 0 -> 1000ms. AC gates the entire goober state
    # change on it (GameObject.cpp:1615, `if (info->GetAutoCloseTime())`) where
    # TC does not; at 0 the pod reaches neither SetGoState(GO_STATE_ACTIVE) nor
    # SetLootState(GO_ACTIVATED), so it never opens and Data5 (consumable=1)
    # never processes. Both source dumps carry 0 — this is an AC-specific
    # adaptation, not a correction of the source.
    #
    # Data4 (goober.customAnim) 0 -> 1 SUPPRESSES THE SECOND EXPLOSION.
    # A consumable goober bursts TWICE: once on use via SetGoState(GO_STATE_ACTIVE),
    # and again when autoCloseTime expires, where AC runs in one tick
    # SetGoState(GO_STATE_READY) -> SendObjectDeSpawnAnim -> DestroyForVisiblePlayers
    # (GameObject.cpp:830-878). The tail pair is not suppressible from data:
    # the state reset is unconditional for goobers, and SendObjectDeSpawnAnim is
    # gated on IsDespawnAtAction() == goober.consumable (GameObjectData.h:398),
    # which we must keep or the pod stays standing and re-clickable and one pod
    # farms all six credits. Shortening Data3 does NOT merge them — tested at
    # 1000ms and the two bursts were still ~1s apart.
    #
    # So kill the FIRST one instead. customAnim makes Use() skip
    # SetGoState(GO_STATE_ACTIVE) entirely and call SendCustomAnim(GetGoAnimProgress())
    # instead — and animprogress is 255 on every pod spawn, which is not a valid
    # animation index, so nothing plays. The pod then never leaves GO_STATE_READY,
    # so the tail SetGoState(GO_STATE_READY) is a no-op that sends no update at all
    # (Object::SetByteValue:749 only dirties on an actual change). What survives is
    # exactly one SendObjectDeSpawnAnim, fired as the pod is destroyed.
    #
    # Net: click -> Data3 -> ONE burst, and the pod is gone with it. Data3 is now
    # just the delay between the click and that burst; 500ms keeps it snappy.
    195188: {"Data10": 66137, "Data3": 500, "Data4": 1},

    # 310000 Raptor Trap (I-320). Re-typed to 1 BUTTON in TYPE_OVERRIDE above, so
    # the Cata spell-focus payload has to go: Data0 1644 was the SpellFocus type and
    # Data1 5 its radius, and on a BUTTON those slots are startOpen / autoCloseTime.
    # startOpen 1 = the trap is laid ARMED (jaws apart); autoCloseTime 0 so it never
    # springs itself — SmartAI owns every state change.
    # Nothing reads the old focus values: spell 56576 has spell_focus_object 0 and
    # anchors on creature 75113 through its type-13 condition, not on this GO.
    310000: {"Data0": 1, "Data1": 0},

    # 201791 Rope Ladder (Life Savings). Type 22 SPELLCASTER on 70390 "Life Savings: Rope
    # Ladder", a TARGET_DEST_DB teleport with no spell_target_position in any held source,
    # so _spellscope cannot port it and AC logged the dead spell at every start (I-383).
    # The quest's finale already runs through its own movie + teleport; the ladder is inert
    # and ships as type 5 GENERIC (TEMPLATE_OVERRIDE), whose Data0 0 is valid.
    201791: {"Data0": 0},

    # 201938 Town-In-A-Box Plunger — quest 14245 "It's a Town-In-A-Box" (I-315).
    # Same 1511xx dead-spell band as the pod above, and the same silent failure:
    # the click reached GameObject::Use, set spellId = 151144, and the tail
    # logged `WORLD: unknown spell id 151144 at use action for gameobject`
    # (Server.log) — the ONE place AC reports a type-10 goober's dead spell, and
    # only at runtime, only after a player tries it.
    #
    # Data10 (goober.spellId) 151144 -> 68938 "It's A Town-In-A-Box:
    # Town-In-A-Box Plunger - Cover", the whole quest in one spell:
    #   effect 0  140 FORCE_CAST      -> 68935 (the launch cinematic, below)
    #   effect 1   90 KILL_CREDIT     MiscValue 38024, target 25
    # 38024 is exactly quest 14245's RequiredNpcOrGo1, and AC's effect 90 is
    # EffectKillCreditPersonal -> KilledMonsterCredit(MiscValue)
    # (SpellEffects.cpp:5753). Target 25 TARGET_UNIT_TARGET_ANY resolves to the
    # explicit target, and the goober tail casts `spellCaster->CastSpell(user,
    # spellId)` with spellCaster = user, so caster and target are both the
    # clicking player. Confirmed against the 4.3.4 CLIENT Spell.dbc by name, per
    # I-277 — Neltharion's own spell_dbc is a nameless server stub and cannot
    # answer this. TDB 4.3.4 agrees on the spell (68938) but models the GO as a
    # type 22 SPELLCASTER; no TYPE_OVERRIDE is needed, because a type-22 casts
    # GO->user and a type-10 casts user->user and target 25 lands on the player
    # either way. Keeping type 10 is the smaller delta and matches the source.
    #
    # Data3 (goober.autoCloseTime) 0 -> 3000ms. Same AC-only gate as the pod
    # (GameObject.cpp:1716): at 0 the plunger reaches neither GO_STATE_ACTIVE nor
    # GO_ACTIVATED, so the handle never visibly depresses. This is the OTHER half
    # of "hitting the plunger does nothing" — even with a live spell the click
    # would have stayed silent on screen. Data4 customAnim stays 0 (unlike the
    # pod): this goober is NOT consumable, so there is no despawn burst to
    # suppress and we want the real press animation. At 3000ms it presses, then
    # GO_JUST_DEACTIVATED resets it to READY (GameObject.cpp:754) — re-clickable,
    # but not farmable, because the goober's own quest gate breaks out before
    # spellId is assigned once 14245 is no longer QUEST_STATUS_INCOMPLETE.
    #
    # NOT overridden: the town itself. 68935's chain force-casts 68750 "Quest
    # Phase 05" (aura 261 SPELL_AURA_PHASE, MiscValue 2048) — suppressed in
    # spells.EFFECT_OVERRIDE, see there. F-194's phase_definitions already owns
    # that flip (zone 4720 entry 5, phaseMask 2048, condition 28 QUEST_COMPLETE
    # on 14245), so the town appears the instant the credit lands.
    201938: {"Data10": 68938, "Data3": 3000},

    # 202133 Naga Banner — quest 24858 "Bilgewater Cartel Represent" (I-331).
    #
    # Data3 (goober.autoCloseTime) 0 -> 1000ms. Third instance of the AC-only
    # gate documented on the pod and the plunger above (GameObject.cpp:1716,
    # `if (info->GetAutoCloseTime())`), and the only one where the gate also
    # defeats Data5. At 0 the banner never enters GO_ACTIVATED, so the
    # GO_ACTIVATED -> GO_JUST_DEACTIVATED transition in Update()
    # (GameObject.cpp:754) never runs and the consumable despawn keyed on
    # IsDespawnAtAction() == goober.consumable (GameObject.cpp:846) is
    # unreachable. The naga banner therefore stays standing after it is
    # replaced, which is the reported symptom.
    #
    # Everything else in Use() runs before that gate and already worked, which
    # is why the quest looked healthy: KillCreditGO fires at GameObject.cpp:1702
    # and the tail casts Data10 71855 FORCE_CAST -> 71857, which plants
    # Bilgewater banner 202134 (effect 50 TRANS_DOOR, MiscValue 202134).
    #
    # The same gate is why one banner could pay the whole quest: GO_FLAG_IN_USE
    # is set inside the same `if`, so without it the early-out at
    # GameObject.cpp:1656 never triggers and KillCreditGO has no per-guid dedup
    # (PlayerQuest.cpp:2117, addCastCount = 1 per call) — ten clicks on one
    # banner closed a ten-banner objective. In-use flag + despawn both land with
    # this one field.
    #
    # Data4 customAnim stays 0, unlike the pod: a banner has no burst to double
    # up, and the 'Detonating' lock-43 cast bar already covers the click. 1000ms
    # is just the beat between the cast completing and the banner vanishing;
    # spell 71855 is instant (cast_time_index 1), so the pre-cast commit noted
    # in the pod entry cannot eat this object. Spawns respawn at 120s.
    202133: {"Data3": 1000},

    # 196808 Barrel of Coal Tar / 196809 Planks of Wood / 196810 Shipwright's Tools: quest
    # 14404 "Not Quite Shipshape" (ACI-638). One spawn each, so a consumable chest (Data3 1)
    # took the object away from the rest of the group for its 90 s respawn. Data3 0 keeps it
    # standing. Data8 (questId) must go too: GameObject::ActivateToQuest answers yes for the
    # whole time that quest is incomplete, so the object stayed usable for a player who
    # already holds the item. With Data8 0 the quest loot row (LOOT_QUEST_REQUIRED below)
    # decides per player. Same shape as the donor's own 196473 Linen-Wrapped Book.
    196808: {"Data3": 0, "Data8": 0},
    196809: {"Data3": 0, "Data8": 0},
    196810: {"Data3": 0, "Data8": 0},

    # 201775 Ball and Chain - quest 24575 Liberation Day (ACI-542). Same defect as the Naga
    # Banner: consumable (Data5 1) with Data3 0 never enters the in-use state nor despawns,
    # so one ball paid the whole quest with no villager beside it. 1000 ms: in use at once,
    # gone a second later. RESPAWN_OVERRIDE brings it back after its villager.
    201775: {"Data3": 1000},

    # 195327 Merchant Square Door - quest 14098 (ACI-529). Data10 151171 is an empty custom
    # Neltharion spell that no client has; SmartAI does the summon and the credit instead
    # (AIName in TEMPLATE_OVERRIDE).
    195327: {"Data10": 0},

    # Still open (I-277), deliberately NOT fixed here: 205061 Big Red Button
    # (Data10 151157) has the same dead-spell defect. TDB 4.3.4 offers Data0
    # 73892, but its quest (25207) is untested and the spell is unverified
    # against the client DBC. Left alone rather than reworked on inference.
}

# GO entry -> spawntimesecs for all its spawns, over the donor value.
# 201775 Ball and Chain (ACI-542): villager 37694 leaves ~4 s after the key is used and
# respawns 300 s later (plus the respawn check), the ball leaves after 1 s. 315 s puts the
# ball back a few seconds after its villager, never before (donor: 100 s).
RESPAWN_OVERRIDE = {201775: 315}

# gameobject_loot_template Entry -> every row becomes QuestRequired 1. The donor ships these
# as plain loot, which leaves the chest open to anyone, any number of times, once it is not
# consumable (see the 14404 note in DATA_OVERRIDE, ACI-638).
LOOT_QUEST_REQUIRED = {196808, 196809, 196810}

# Donor->target offset, zone ids and per-zone GO guid blocks come from the port
# profile (ctx.profile / ctx.zcfg, goblin_gen/_profile.py).
# Ownership stamp written into `gameobject`.`Comment`; the wipe keys on it rather than
# on the guid block alone, so hand [I-xxx] GO files in the same zone survive a gen run.
# See creatures.py for why zone/area/bbox cannot serve as the discriminator.
_GEN_TAG = "[gen %s %s]"      # % (feature, zone label)
# The generator allocates base..base+449999; base+450000..+499999 is the hand band
# (F-199 / F-202 / I-286 nodes at 6950000+). That split is a guid ALLOCATION
# convention only — the wipe keys on the ownership stamp, not on the band.
_GEN_SPAN = 449999


def _esc(v):
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("\\", "\\\\").replace("'", "''") + "'"
    if isinstance(v, float):
        return ("%.4f" % v).rstrip("0").rstrip(".") or "0"
    return str(v)


# ACI-560 Duskhaven forge/anvil/cookpot: town utility objects are seen in EVERY phase, like
# the gathering nodes (I-557). The donor spawns profession spell-focus objects and
# mailboxes at phaseMask 1, and PhaseMgr OVERWRITEs the Duskhaven player's mask per
# quest stage (2/4/8/1024/2048), so a phase-1 forge was invisible for most of the
# 4714 chain. User decision 2026-12-17: utility GOs go in all phases (65535), no
# per-town phase matching. Quest spell-focus objects (Moonkin Stone, Summoning
# Circle, focus ids other than 1/3/4) keep the donor mask. Profile flag
# utility_go_all_phases (gilneas on, goblin off: its camp bonfires are phase-staged props).
UTILITY_FOCUS = {1, 3, 4}            # SpellFocusObject 1 Anvil, 3 Forge, 4 Cooking Fire


def _is_utility_go(t):
    ty = _gi(t, "type")
    return ty == 19 or (ty == 8 and _gi(t, "data0") in UTILITY_FOCUS)


def _gi(r, k, d=0):
    try:
        return int(float(r[k])) if r[k] not in (None, "") else d
    except Exception:
        return d


def _addon_cols(e, t):
    """gameobject_template_addon row for one entry, or None when there is nothing to say.

    I-346: AC keeps GO `faction` and `flags` in this table, not in gameobject_template,
    and this emitter never wrote it — so every ported GO shipped flags 0 no matter what
    the donor said. 29 of our 304 shipped templates have non-zero donor flags/faction;
    the one that surfaced was 202472 Land Mine (quest 25058), which retail marks
    un-clickable and which was therefore handing out quest credit on a right-click.

    GO_FLAG_NOT_SELECTABLE (16) is translated to GO_FLAG_INTERACT_COND (4). AC's
    `GameObject::Use()` opens with a xinef guard that hard-returns on NOT_SELECTABLE,
    which kills the spell/SAI activation path too, so shipping 16 verbatim breaks exactly
    the GOs it is meant to protect. Flag 4 keeps the client-side refusal without the
    server-side kill. This is the same call kajamite.py already makes by hand for the two
    Kaja'mite deposits (I-256 round 3); only 2 of our GOs carry donor flag 16, and that is
    the other one.

    Flag 4 does not stop a click on a GO that is a quest objective (`RequiredNpcOrGo`):
    players on the quest get the ACTIVATE dynamic flag, which lifts it. Land Mine 202472
    ships flag 16 from its [I-346] override, with a MakeActive effect in the grenade spell.
    """
    faction = _gi(t, "faction")
    flags = _gi(t, "flags")
    if flags & 16:
        flags = (flags & ~16) | 4
    if not faction and not flags:
        return None
    return {"entry": e, "faction": faction, "flags": flags}


_FOCUS = None


def _focus_ids(ctx):
    """SpellFocusObject ids in our 3.3.5a DBC (cached per run)."""
    global _FOCUS
    if _FOCUS is None:
        _FOCUS = {int(r["id"]) for r in ctx.dbc_query("SELECT id FROM spellfocusobject")}
    return _FOCUS


_PFOCUS = None
SPELLFOCUS_TYPE = 8
# Spell effects whose MiscValueA is a gameobject entry the spell places: 50 TRANS_DOOR,
# 76 SUMMON_OBJECT_WILD, 104-107 SUMMON_OBJECT_SLOT1-4.
GO_SUMMON_EFFECTS = {50, 76, 104, 105, 106, 107}


def ported_focus(ctx):
    """ACI-499 (profile port_spell_focus): {Cata SpellFocusObject id: name} for every type-8
    GO the port ships (all zones' go_scope) whose focus stock 3.3.5a (or an earlier port)
    lacks. These rows ship in dbc spellfocusobject under the Cata id, the GO keeps its Data0,
    and spells.py keeps a ported spell's RequiresSpellFocus when it is stock or in here.
    A Cata id that the live DBC already holds under ANOTHER name (goblin's hand row 1651
    'Lost Isles Summoning Circle' vs Cata 1651 "Lycanthoth's Altar") is reported and left
    out, never overwritten. {} when the profile flag is off."""
    global _PFOCUS
    if _PFOCUS is not None:
        return _PFOCUS
    _PFOCUS = {}
    if not getattr(ctx.profile, "port_spell_focus", False):
        return _PFOCUS
    recs, gs = ctx.read_wdbc(ctx.whitemane_dbc("SpellFocusObject.dbc"))
    cata = {r[0]: gs(r[1]) for r in recs}
    stock = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM spellfocusobject")}
    live = {int(r["id"]): (r["name_enus"] or "") for r in
            ctx.dbc_query("SELECT id, name_enus FROM spellfocusobject")}
    skip = set(STOCK_GO) | ctx.earlier_owned("gameobject_template")
    if ctx.profile.protect_stock_gos:
        skip |= stock_gameobject_entries()
    ents = sorted({int(e) for z in ctx.profile.zones for e in ctx.fixture("go_scope" + z.sfx)["ents"]}
                  - skip)
    if not ents:
        return _PFOCUS
    for r in ctx.q("SELECT entry, type, data0 FROM gameobject_template WHERE entry IN (%s)"
                   % ",".join(str(e) for e in ents)):
        e = int(r["entry"])
        fid = _gi(r, "data0")
        if TYPE_OVERRIDE.get(e, _gi(r, "type")) != SPELLFOCUS_TYPE or "Data0" in DATA_OVERRIDE.get(e, {}):
            continue
        if not fid or fid in stock or fid not in cata:
            continue
        if fid in live and live[fid] != cata[fid]:
            print("  ! GO %d: Cata spell focus %d %r is taken in our DBC by %r - focus not ported"
                  % (e, fid, cata[fid], live[fid]))
            continue
        _PFOCUS[fid] = cata[fid]
    return _PFOCUS


def _summoned_gos(ctx):
    """ACI-499 (profile port_spell_summoned_gos): {GO entry: spell id} for every GO a ported
    spell places (GO_SUMMON_EFFECTS, on an effect the spell actually ships)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_spellscope.py")
    spec = importlib.util.spec_from_file_location("goblin_gen__spellscope", path)
    sc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sc)
    port_map = sc.analyse(ctx)[0]
    _have, eff = sc.whitemane_spells(ctx)
    out = {}
    for sid in sorted(port_map):
        for i in sorted(port_map[sid]):
            e = eff.get(sid, {}).get(i)
            if e and e[1] in GO_SUMMON_EFFECTS and e[12] > 0:
                out.setdefault(int(e[12]), sid)
    return out


# Lock field per GO type (AC GameObjectTemplate union): door/button Data1, fishing hole
# Data4, the rest Data0.
LOCK_FIELD = {0: 1, 1: 1, 2: 0, 3: 0, 6: 0, 9: 0, 10: 0, 13: 0, 24: 0, 25: 4, 26: 0}
_LOCKMAP = None


def _lock_map(ctx):
    """ACI-499: Cata Lock ids our 3.3.5a Lock.dbc lacks -> a live lock with the same 32
    fields (Gilneas' Old Journal Page 201607 uses Cata lock 1852 = stock 1691 field for
    field; unmapped, AC logs 'lock not found' and every open fails with cast result 12).
    A Cata lock with no identical live row maps to None and is reported, not guessed."""
    global _LOCKMAP
    if _LOCKMAP is None:
        cols = ["type_%d" % i for i in range(1, 9)] + ["index_%d" % i for i in range(1, 9)] + \
               ["skill_%d" % i for i in range(1, 9)] + ["action_%d" % i for i in range(1, 9)]
        live = {}
        for r in ctx.dbc_query("SELECT id,%s FROM `lock`" % ",".join(cols)):
            live.setdefault(tuple(int(r[c]) for c in cols), int(r["id"]))
        live_ids = set(live.values()) | {int(r["id"]) for r in ctx.dbc_query("SELECT id FROM `lock`")}
        recs, _ = ctx.read_wdbc(ctx.whitemane_dbc("Lock.dbc"))
        _LOCKMAP = {}
        for r in recs:
            if r[0] not in live_ids:
                _LOCKMAP[r[0]] = live.get(tuple(r[1:33]))
        _LOCKMAP["_live"] = live_ids
    return _LOCKMAP


_LOCK_COLS = (["type_%d" % i for i in range(1, 9)] + ["index_%d" % i for i in range(1, 9)]
              + ["skill_%d" % i for i in range(1, 9)] + ["action_%d" % i for i in range(1, 9)])
_KEYLOCKS = None


def _key_locks(ctx, remap):
    """ACI-499: Cata key locks (every used slot LOCK_KEY_ITEM = type 1) that stock 3.3.5a
    Lock.dbc lacks and _lock_map could not match, with each Cata key item translated
    through item_remap -> {lock id: dbc row}. The row ships under the Cata id (free in
    3.3.5a). Gilneas 201775 Ball and Chain (24575 Liberation Day) uses Cata lock 1851 =
    key 49881 Slaver's Key (ours 85115); without it AC logs 'lock not found' each boot and
    the chain opens with no key. Membership is decided against STOCK (plus earlier ports'
    rows), never live, so the row does not vanish once it is applied (I-274)."""
    global _KEYLOCKS
    if _KEYLOCKS is None:
        stock = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM `lock`")}
        stock |= set(ctx.earlier_owned("lock"))
        recs, _ = ctx.read_wdbc(ctx.whitemane_dbc("Lock.dbc"))
        _KEYLOCKS = {}
        for r in recs:
            if r[0] in stock:
                continue
            f = dict(zip(_LOCK_COLS, (int(v) for v in r[1:33])))
            used = [i for i in range(1, 9) if f["type_%d" % i]]
            if not used or any(f["type_%d" % i] != 1 for i in used):
                continue          # skill / spell locks: _lock_map's identical-row match only
            # every key must be a ported item; a key we never ship leaves the lock unusable
            ok = all(f["index_%d" % i] in remap for i in used)
            for i in used:
                f["index_%d" % i] = remap.get(f["index_%d" % i], f["index_%d" % i])
            if ok:
                _KEYLOCKS[r[0]] = dict({"id": r[0]}, **f)
    return _KEYLOCKS


def _template_cols(e, t, focus_ids=None, lock_map=None):
    """Build the ordered gameobject_template column dict for one GO entry."""
    typ = TYPE_OVERRIDE.get(e, _gi(t, "type"))
    icon = (t["IconName"] or "").strip()
    col = {"entry": e, "type": typ, "displayId": _gi(t, "displayId"),
           "name": (t["name"] or "").strip(), "IconName": ICONNAME_MAP.get(icon, icon),
           "castBarCaption": (t["castBarCaption"] or "").strip(), "unk1": (t["unk1"] or "").strip(),
           "size": float(t["size"] or 1)}
    for n in range(24):
        col["Data%d" % n] = _gi(t, "data%d" % n)
    # Gossip menu refs live in the data fields (type 2 questgiver -> Data3,
    # type 10 goober -> Data19) and are raw Cata menu ids that collide with the
    # stock 3.3.5 menu space (I-261: vault 195525 Data19=11013 = the stock ICC
    # Scourge Transporter menu). Zero them here; gossip.py overlays the
    # remapped 510xxx id for menus it ports.
    if typ == 2:
        col["Data3"] = 0
    elif typ == 10:
        col["Data19"] = 0
    elif typ == 8 and focus_ids is not None and col["Data0"] not in focus_ids:
        # I-383: a Cata SpellFocusObject id (412000 "Entra": 1648) that our DBC lacks —
        # AC logs it at load; no ported spell needs the focus.
        col["Data0"] = 0
    lf = LOCK_FIELD.get(typ)
    if lock_map is not None and lf is not None:
        lk = col["Data%d" % lf]
        if lk and lk not in lock_map["_live"]:
            if lock_map.get(lk):
                col["Data%d" % lf] = lock_map[lk]
            else:
                print("  ! GO %d: Cata lock %d has no identical 3.3.5 lock - left as is" % (e, lk))
    # I-277 corrections last, so they win over both the verbatim copy and the
    # gossip zeroing above.
    col.update(DATA_OVERRIDE.get(e, {}))
    col.update({"AIName": "", "ScriptName": "", "VerifiedBuild": 0})
    # I-320 scalar corrections last of all — an entry may need to set AIName, which
    # the defaults on the line above would otherwise blank.
    col.update(TEMPLATE_OVERRIDE.get(e, {}))
    return col


def emit(ctx):
    sfx = ctx.sfx
    P = ctx.profile
    DX, DY = P.dx, P.dy
    zone = str(ctx.zcfg.zone_id)
    zone_name = ctx.zcfg.label
    guid_base = ctx.zcfg.go_guid_base
    gen_tag = _GEN_TAG % (P.feature, zone_name)
    # Stock (and earlier-port) GOs keep their template + loot; only spawns are ported.
    STOCK_GO_SET = set(STOCK_GO) | ctx.earlier_owned("gameobject_template")
    if P.protect_stock_gos:
        STOCK_GO_SET |= stock_gameobject_entries()
    disp_paths = {int(k): v for k, v in ctx.fixture("go_disp_paths" + sfx).items()}
    remap = {int(k): v for k, v in ctx.fixture("item_remap").items()}
    scope = ctx.fixture("go_scope" + sfx)

    gt = {int(r["entry"]): r for r in ctx.q("SELECT * FROM gameobject_template")}
    ents = [e for e in scope["ents"] if e in gt]

    # ---- 01 gameobject_template (skip stock collisions) -> collector ----
    key_locks = _key_locks(ctx, remap)
    pfocus = ported_focus(ctx)
    focus_ok = _focus_ids(ctx) | set(pfocus)
    for e in sorted(ents):
        if e in STOCK_GO_SET:
            continue
        tcols = _template_cols(e, gt[e], focus_ok, _lock_map(ctx))
        ctx.col.put("gameobject_template", e, tcols,
                    tier="base", zone=sfx, owner="gameobjects")
        if tcols["type"] == SPELLFOCUS_TYPE and tcols["Data0"] in pfocus:
            fid = tcols["Data0"]
            ctx.col.put("spellfocusobject", fid,
                        {"id": fid, "name_enus": pfocus[fid], "name_flags": 16712190},
                        tier="base", owner="gameobjects",
                        note="%d <- GO %d %s (Cata spell focus)" % (fid, e, tcols["name"]))
        lf = LOCK_FIELD.get(tcols["type"])
        lk = tcols.get("Data%d" % lf) if lf is not None else 0
        if lk in key_locks:
            ctx.col.put("lock", lk, key_locks[lk], tier="base", owner="gameobjects",
                        note="%d <- GO %d %s (Cata key lock, item remapped)" % (lk, e, tcols["name"]))
        addon = _addon_cols(e, gt[e])
        if addon:
            ctx.col.put("gameobject_template_addon", e, addon,
                        tier="base", zone=sfx, owner="gameobjects")

    # ---- 02 gameobject spawns (scope-curated: keeps dev props like the I-233
    # Gnomey crate/aura column out even though their templates exist in source).
    # Ownership-scoped DELETE per zone (count-independent) so stale spawns beyond the
    # current count are always cleared; kajamite's chunk guids live inside the Kezan
    # block and re-insert from the same collected file. The guid clause is the
    # migration path for rows written before the stamp existed. ----
    spawns = ctx.q("SELECT * FROM gameobject WHERE TRIM(zone)=%s" + ctx.map_clause()
                   + " ORDER BY CAST(guid AS UNSIGNED)", (zone,))

    # ---- rotation overlay (I-359) -------------------------------------------
    # Neltharion ships `rotation0..3` = 0,0,0,1 for 9420 of its gameobject rows.
    # That is the IDENTITY quaternion and a perfectly valid UNIT quaternion, so
    # ObjectMgr::LoadGameObjects (ObjectMgr.cpp:3064) does NOT rebuild it from
    # `orientation` — its fallback only fires for a NON-unit quaternion. The object
    # renders at 0 rad while the row claims some other facing, and nothing logs.
    # Copying the donor verbatim put 710 of our 1289 shipped GO spawns on screen
    # facing the wrong way (I-359: the Release the Valves valves, one of them
    # buried in the machine it is bolted to).
    #
    # tdb434 has correct quaternions for the same spawns, so prefer those, matched
    # on entry + position through the standard F-011 transform. Deriving from
    # `orientation` is the fallback for spawns tdb434 does not carry: correct for a
    # yaw-only prop, but it would FLATTEN the genuinely tilted ones (tdb434 map 648
    # has 46 rows with a real X/Y tilt — bonfires, cauldrons, 203422 at rot0 0.958,
    # 207759 at rot1 -0.9998), which is why the sniff wins where it exists.
    #
    # Writing 0,0,0,0 instead and letting the core's non-unit fallback do the work
    # would also render correctly, but logs an sql.sql error per row per startup.
    tdb_rot = {}
    for r in ctx.tdb_q("SELECT id, position_x, position_y, rotation0, rotation1, "
                       "rotation2, rotation3 FROM gameobject WHERE map IN (%s)"
                       % ",".join(str(m) for m in P.src_maps)):
        tdb_rot.setdefault(int(r["id"]), []).append(r)

    def _rotation(src):
        """(rot0, rot1, rot2, rot3) for one donor spawn."""
        r0, r1 = float(src["rotation0"] or 0), float(src["rotation1"] or 0)
        r2, r3 = float(src["rotation2"] or 0), float(src["rotation3"] or 0)
        o = float(src["orientation"] or 0)

        # A donor quaternion that is not the identity is real data: keep it.
        if (r0, r1, r2, r3) != (0.0, 0.0, 0.0, 1.0):
            return r0, r1, r2, r3
        # Identity + no facing is genuinely "unrotated".
        if abs(o) < 1e-6:
            return r0, r1, r2, r3

        best, bestd = None, 1.0
        for c in tdb_rot.get(int(src["id"]), ()):
            d = math.hypot(float(c["position_x"]) - float(src["position_x"]),
                           float(c["position_y"]) - float(src["position_y"]))
            if d < bestd:
                best, bestd = c, d
        if best is not None:
            return (float(best["rotation0"] or 0), float(best["rotation1"] or 0),
                    float(best["rotation2"] or 0), float(best["rotation3"] or 0))
        return 0.0, 0.0, math.sin(o / 2.0), math.cos(o / 2.0)

    scope_set = set(scope["ents"]) | set(STOCK_GO)
    spawns = [s for s in spawns if int(s["id"]) in gt and int(s["id"]) in scope_set]
    all_phase_utility = getattr(P, "utility_go_all_phases", False)
    ctx.col.delete("gameobject", "Comment LIKE '%s%%'" % gen_tag)
    g = guid_base
    # ACI-549: donor spots our terrain buries are moved or dropped by the go_spawn_moves
    # fixture (_ground.py), same as creature spawns. A drop keeps its guid slot.
    _ground = _sibling_module("_ground")
    moves = _ground.spawn_moves(ctx, "go_spawn_moves")
    n_moved = n_dropped = 0
    emitted = []            # final gameobject rows, for the buried-spawn WARN below
    # ACI-562: hide spawns in the terrain-swap phases whose ground drops away under them
    trim = _ground.SwapTrim() if getattr(P, "swap_phase_trim", False) else None
    for s in spawns:
        g += 1
        mv = moves.get(int(s["guid"]))
        if mv is not None and mv.get("drop"):
            n_dropped += 1
            continue
        x = float(s["position_x"]) + DX
        y = float(s["position_y"]) + DY
        z = float(s["position_z"])
        if mv is not None and "x" in mv:
            n_moved += 1
            x, y, z = float(mv["x"]), float(mv["y"]), float(mv["z"])
        pmask = _gi(s, "phaseMask", 1) or 1   # F-194 preserve Cata phaseMask
        if mv is not None and "phaseMask" in mv:
            pmask = int(mv["phaseMask"])      # ACI-562: a fixture entry may re-phase a spawn
        # I-557: gathering nodes are seen in EVERY phase. The donor ships the Gilneas
        # Copper Veins at phaseMask 1 (its herbs at 65535), and the Duskhaven player is
        # in phase 2/4/8/1024/2048 for the whole 4714 chain (phase_definitions OVERWRITE),
        # so all 43 veins were invisible there. Goblin donor nodes are already 65535.
        if int(s["id"]) in STOCK_GO or (all_phase_utility and _is_utility_go(gt[int(s["id"])])):
            pmask = 65535
        if trim is not None:
            pmask = trim.apply(g, int(s["id"]), P.dst_map, x, y, z, pmask)
        rot = _rotation(s)                    # I-359
        ctx.col.add("gameobject", {
            "guid": g, "id": int(s["id"]), "map": P.dst_map, "zoneId": 0, "areaId": 0,
            "spawnMask": 1, "phaseMask": pmask,
            "position_x": x, "position_y": y, "position_z": z,
            "orientation": float(s["orientation"]),
            "rotation0": rot[0], "rotation1": rot[1],
            "rotation2": rot[2], "rotation3": rot[3],
            "spawntimesecs": RESPAWN_OVERRIDE.get(int(s["id"]), _gi(s, "spawntimesecs", 300)),
            "animprogress": _gi(s, "animprogress", 255), "state": _gi(s, "state"),
            "ScriptName": "", "VerifiedBuild": 0,
            "Comment": gen_tag,
        }, sort_key=g)
        emitted.append({"guid": g, "id": int(s["id"]), "map": P.dst_map, "donor": int(s["guid"]),
                        "phaseMask": pmask, "position_x": x, "position_y": y, "position_z": z})
    # ACI-549: spawns still under OUR ground (same probe as creatures.py; a GO's origin is its
    # base, so 2+ yd under the heightmap with no floor at it is out of sight)
    sunk = _ground.buried(emitted)
    warn = ""
    if moves:
        warn += " go_spawn_moves=%d go_spawn_drops=%d" % (n_moved, n_dropped)
    if trim is not None:
        warn += trim.summary("gameobject")
    if sunk:
        donor_of = {r["guid"]: r["donor"] for r in emitted}
        by_e = {}
        for sg, se, sd in sunk:
            by_e.setdefault(se, []).append((sg, sd))
        warn += ("\n    WARN %d gameobject spawn(s) under our terrain (fix with a go_spawn_moves%s "
                 "fixture entry, keyed by the donor guid in brackets, ACI-549):" % (len(sunk), sfx))
        for se, lst in sorted(by_e.items()):
            warn += "\n      %6d x%-3d deepest %5.1f  guid %s" % (
                se, len(lst), max(d for _g, d in lst),
                " ".join("%s[%s]" % (gg, donor_of[gg]) for gg, _d in lst))

    # ---- 03 gameobject_loot_template (chest GOs, remap custom items) ----
    gl_entries = set(int(r["entry"]) for r in
                     ctx.q("SELECT DISTINCT TRIM(entry) AS entry FROM gameobject_loot_template"))
    loot_rows, loot_tables = [], set()
    for e in ents:
        if e in STOCK_GO_SET:
            continue
        t = gt[e]
        if _gi(t, "type") == 3:
            lid = _gi(t, "data1")
            if lid in gl_entries:
                for r in ctx.q("SELECT * FROM gameobject_loot_template WHERE TRIM(entry)=%s", (str(lid),)):
                    mcr = int(r["mincountOrRef"] or 0)
                    if mcr < 0:
                        continue
                    it = int(r["item"] or 0)
                    if it <= 0:
                        continue
                    chance = float(r["ChanceOrQuestChance"] or 0)
                    loot_rows.append((lid, remap.get(it, it), abs(chance),
                                      1 if chance < 0 or lid in LOOT_QUEST_REQUIRED else 0,
                                      int(r["lootmode"] or 1), int(r["groupid"] or 0),
                                      max(mcr, 1), max(int(r["maxcount"] or 1), mcr, 1)))
                    loot_tables.add(lid)
    if loot_tables:
        ctx.col.delete("gameobject_loot_template",
                       "Entry IN (%s)" % ",".join(str(x) for x in sorted(loot_tables)))
        for (ent, it, ch, q2, lm, gid, mn, mx) in loot_rows:
            ctx.col.add("gameobject_loot_template", {
                "Entry": ent, "Item": it, "Reference": 0, "Chance": ch,
                "QuestRequired": q2, "LootMode": lm, "GroupId": gid,
                "MinCount": mn, "MaxCount": mx,
            })

    # ---- 04 quest-summoned GO templates (referenced by in-scope quests, not spawned) ----
    quests = ctx.fixture("item_scope" + sfx)["quests"]
    refgo = set()
    if quests:
        q_in = ",".join(str(int(q)) for q in quests)
        rows = ctx.q("SELECT RequiredNpcOrGo1,RequiredNpcOrGo2,RequiredNpcOrGo3,RequiredNpcOrGo4 "
                     "FROM quest_template WHERE TRIM(Id) IN (%s)" % q_in)
        for r in rows:
            for k in ("RequiredNpcOrGo1", "RequiredNpcOrGo2", "RequiredNpcOrGo3", "RequiredNpcOrGo4"):
                v = r[k]
                if v is not None and int(v) < 0:
                    refgo.add(-int(v))
    spawned = set(scope["ents"])
    quest_go = sorted(g for g in refgo if g not in spawned and g in gt)
    for e in quest_go:
        ctx.col.put("gameobject_template", e, _template_cols(e, gt[e], focus_ok, _lock_map(ctx)),
                    tier="base", zone=sfx, owner="gameobjects")

    # ---- 05 spell-placed GO templates (ACI-499: 72853 places Blessed Offerings 202319) ----
    # On the last pass: the spell scope needs both zones' templates collected first.
    spell_go = []
    if ctx.is_last and getattr(P, "port_spell_summoned_gos", False):
        owned = {int(x) for x in ctx.col.pks("gameobject_template", owned=True)}
        stock_disp = {int(r["id"]) for r in ctx.stock_dbc_query("SELECT id FROM gameobjectdisplayinfo")}
        placed = dict(_summoned_gos(ctx))
        # ACI-499: GOs a ported SmartAI row summons (SUMMON_GO 50), profile sai_summon_closure.
        for e in _sibling_module("_summons").closure(ctx)["go"]:
            placed.setdefault(int(e), 0)
        for e, sid in sorted(placed.items()):
            if e in STOCK_GO_SET or e in owned or e not in gt:
                continue
            tcols = _template_cols(e, gt[e], focus_ok, _lock_map(ctx))
            if tcols["displayId"] and tcols["displayId"] not in stock_disp \
                    and tcols["displayId"] not in disp_paths:
                print("  ! GO %d (placed by spell %d): display %d is not in 3.3.5a - template skipped"
                      % (e, sid, tcols["displayId"]))
                continue
            ctx.col.put("gameobject_template", e, tcols, tier="base", zone=sfx, owner="gameobjects")
            addon = _addon_cols(e, gt[e])
            if addon:
                ctx.col.put("gameobject_template_addon", e, addon,
                            tier="base", zone=sfx, owner="gameobjects")
            spell_go.append(e)

    # ---- DBC: GameObjectDisplayInfo additions (models absent from 3.3.5a) ----
    needed = sorted(set(_gi(gt[e], "displayId") for e in ents
                        if _gi(gt[e], "displayId") in disp_paths))
    for did in needed:
        ctx.col.put("gameobjectdisplayinfo", did,
                    {"id": did, "model_name": disp_paths[did]},
                    tier="base", zone=sfx, owner="gameobjects")

    return ("templates=%d spawns=%d loot=%d/%d(rows/tables) quest_go=%d spell_go=%d dbc_disp=%d"
            % (len([e for e in ents if e not in STOCK_GO_SET]), len(spawns),
               len(loot_rows), len(loot_tables), len(quest_go), len(spell_go), len(needed))
            + warn)
