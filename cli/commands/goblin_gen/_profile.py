"""Port profiles for `zep goblin gen` (ACF-011 goblin zones, ACF-242 Gilneas).

The generator was written for one port (Kezan + the Lost Isles). Everything that
differs between ports lives here: the donor map and the offset onto our map, the
zones and their pass suffixes, the zpak and fixtures it writes/reads, the file tag,
and every id block the port allocates from. Domains read `ctx.profile` (the port)
and `ctx.zcfg` (the zone of the current pass) instead of module constants.

Rules
  * A port's id blocks must not overlap another port's. Book every block in
    `Scripts/Item Scripts/Item Reservations.csv` (items, loot refs) or in the
    feature note (guids, npc_text, gossip menus, display ids) before using it.
  * Pass order matters: domains that need every zone collected run on the LAST
    pass (`ctx.is_last`), single-file emitters on the FIRST (`ctx.is_first`).
    Never test `ctx.sfx == "_K"` for that: it only meant "last pass" for goblins.
  * `domains` = None runs every discovered domain; a set limits the port to those.
    `exclude_domains` drops port-specific domains (kajamite, faceless, fallback646
    only exist for goblins).
"""
import os
from dataclasses import dataclass, field

_CLI_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CRAFT_DIR = os.path.dirname(_CLI_DIR)


@dataclass(frozen=True)
class ZoneCfg:
    key: str                 # --zone choice, e.g. "lost-isles"
    sfx: str                 # pass suffix used in fixture names ("" / "_K" / "_G" ...)
    zone_id: int             # donor (and target) zone id
    label: str               # human label for logs and spawn Comments
    guid_base: int           # creature spawn guid block start
    go_guid_base: int        # gameobject spawn guid block start
    trainer_base: int        # TrainerId block start


@dataclass(frozen=True)
class PortProfile:
    key: str                 # profile name (CLI --port)
    feature: str             # bare tracker tag, e.g. "F-011"
    zpak: str                # zpak directory name
    fixtures: str            # fixtures dir under cli/data/
    src_map: int             # donor map id
    dst_map: int             # target map id
    dx: float                # X offset donor -> target
    dy: float                # Y offset donor -> target
    poi_dx: float            # quest_poi uses a rounded offset historically
    zones: tuple             # ZoneCfg, in pass order
    extra_src_maps: tuple = ()   # further donor maps folded onto dst_map (same offset)
    spawn_maps: tuple = ()   # donor maps the zone spawn sweeps accept; () = any map (goblin)
    phase_tag: str = "AUTO,F-194"
    quest_sort_remap: dict = field(default_factory=dict)
    item_lo: int = 0         # own item id block
    item_hi: int = 0
    npc_text_base: int = 0
    gossip_menu_base: int = 0
    idi_icon_base: int = 0   # ItemDisplayInfo icon-only rows
    idi_worn_base: int = 0   # ItemDisplayInfo worn rows
    attach_block: tuple = (0, 0)   # SpellVisualKitModelAttach ids, owned wholesale
    immunity_base: int = 0   # creature_immunities ID block
    immunity_comment: str = ""     # % mask
    domains: frozenset = None        # None = every discovered domain ...
    exclude_domains: frozenset = frozenset()   # ... minus these (port-specific ones)
    # Treat EVERY stock AC gameobject_template entry as stock (keep its template,
    # port only spawns), not just gameobjects.STOCK_GO. False for goblin until its
    # three stock GOs (181886, 185319, 202361) are re-checked in game (ACF-242 note).
    protect_stock_gos: bool = True
    # Donor creatures `zep goblin scope` never takes into this port (stray donor
    # spawns: Gilneas 56002 = a level-85 Well of Eternity Felguard on map 655).
    exclude_creatures: frozenset = frozenset()
    # Excluded entries whose spawns had already shipped: their spawns keep their (positional)
    # guid slot, so excluding them does not renumber every later spawn of the zone (ACI-499).
    exclude_keep_slot: frozenset = frozenset()
    # NOISE-named donor entries (bunnies, triggers) this port DOES ship, on top of
    # creatures.NOISE_KEEP: Wondi's bunnies that run their own SmartAI are quest
    # logic, not decor (I-499: 24616's scout summoner, 24902's actor summoner).
    # Per port so an earlier port's output never changes.
    keep_creatures: frozenset = frozenset()
    # Keep Cata faction templates (and ship them via the factions domain) instead
    # of flattening every faction our client lacks to 35. Off for goblin: its
    # factions were fixed by hand (I-337) and its output must not change.
    port_factions: bool = True
    # Ship the donor spell_area rows for the port's areas (phase domain): quest
    # invisibility DETECTION lives there. Off for goblin: its rows are hand-written
    # per issue (I-242, I-254, I-257, I-262) and its output must not change.
    port_spell_area: bool = True
    # Ship the donor's SmartAI conditions (SourceType 22) for the SAI rows the port
    # ships. Without them a gated event fires for anyone: 75135's scout summon would
    # repeat every second for every player in range (I-499). Off for goblin: its
    # type-22 rows are hand-written per issue and its output must not change.
    port_sai_conditions: bool = True
    # Quest targets nobody spawns (script summons) get a FULL template + real display from
    # creatures.py instead of a quest_npcs proxy on ghoul placeholder 646 (I-499: the
    # Merchant Square citizens came out of their doors as ghouls). Off for goblin, whose
    # proxies are credit stand-ins and whose output must not change.
    quest_targets_full: bool = False
    # Creatures nobody spawns and no ported script/spell summons, but a hand file does (I-499:
    # the 14154 prison-roof worgen waves; the donor summoned them from its own dev-range
    # controller 3871204, which the e < 1000000 filter drops). Full template + display + SAI.
    extra_creatures: frozenset = frozenset()
    # Scope follows SmartAI summons transitively (ACI-499): a creature or GO that a ported
    # SAI row summons (SUMMON_CREATURE 12 / SUMMON_GO 50, actionlists included), or that a
    # spell those rows cast summons, joins the sweep with its own SAI walked in turn, to a
    # fixpoint (_summons.closure()). Off for goblin until its delta is reviewed: the
    # goblin port's output must not change without that.
    sai_summon_closure: bool = False
    # SMART_ACTION_CALL_TIMED_ACTIONLIST (80) param3 = allowOverride := 1 on every ported row.
    # The donor core (TC 4.3.4 SetScript9) ALWAYS replaces a running actionlist; AC refuses the
    # call while one runs unless param3 is 1, and the donor never sets it. So a SPELLHIT/DATA_SET
    # that calls a list during another list was silently dropped (ACI-499, 24616 Losing Your
    # Tail: Belysra's Talisman during the Dark Scout's 16 s intro list did nothing). On for
    # both ports (goblin since 2026-12-18: 42 rows).
    sai_actionlist_override: bool = False
    # Cata WorldMapArea id -> ours, for quest_poi (I-499: Gilneas 545 -> 539).
    poi_wma_remap: dict = field(default_factory=dict)
    # Keep the donor creature_template TRIGGER flag (flags_extra 0x80) so AC shows trigger
    # NPCs on the invisible model (I-499: Generic Trigger LAB rendered as an imp).
    keep_trigger_flag: bool = False
    # Cata-only NPC weapons -> stock Monster item of the same kind (I-499 guards' gun)
    equip_stand_ins: bool = False
    # Add stock grey/world-drop refs by level + cloth on humanoids to ported loot (I-499)
    loot_topup: bool = False
    # Weapons whose Cata display uses a stock model+texture get that stock display (or a
    # full copy of the Cata row) instead of the first stock row sharing the icon (I-499:
    # Mastiff Trainer's Wand drew as a cane with no wand bolt)
    weapon_model_match: bool = False
    # creature_model_info.Gender of a shipped display = its CreatureDisplayInfoExtra gender
    # (0/1) instead of 2 for all (I-499: gendered human NPCs had Gender 2 / none)
    model_info_gender: bool = False
    # Bake every race 1-8 CreatureDisplayInfoExtra from the row itself (HD CharSections + the
    # row's item texture components, F-198 compositor) into Textures/BakedNpcTextures/
    # ZepNpcBake-<id>.blp, instead of repointing it at an unrelated stock NPC's HD-pack bake
    # (ACI-499: that bake paints the other NPC's clothes over our row's geosets - a dress
    # skirt drawn as bare skin). Off for goblin: its output must not change.
    rebake_extras: bool = False
    # Port CONDITION_SOURCE_TYPE_QUEST_AVAILABLE (19) rows: Cata stages quests that have
    # PrevQuestID 0 with these (Royal Orders 14099 needs 14093+14094+14098 rewarded). Goblin's
    # are hand-ported in zz_[F-011]_quests_05_conditions.sql, so the goblin profile leaves it off.
    port_quest_conditions: bool = True
    # Gen-built trainer profiles (entries not mapped to a stock class profile) are profession
    # trainers: ship them as Type 2 (tradeskill, Requirement 0 = anyone). Type 0 is a CLASS
    # trainer and AC rejects Requirement 0 at boot (ACI-499: 6918-6921). Off for goblin: its
    # output must not change.
    gen_trainer_tradeskill: bool = False
    # Zero quest_template_addon.NextQuestID when it names a quest that exists nowhere (not
    # ported, not in the world DB); AC logs it every boot (ACI-499: 13984 -> 14000, 14434 ->
    # 28517). Off for goblin: its one case (25266 -> 25267) is zeroed by zz_[I-367] and its
    # output must not change.
    drop_dangling_next_quest: bool = False
    # ACI-560: town utility objects (mailbox, forge/anvil/cooking-fire spell focus 1/3/4) spawn at
    # phaseMask 65535, like the gathering nodes (Duskhaven forge/anvil/cookpot were donor
    # phase 1 and invisible for most of the 4714 chain). Off for goblin: its Lost Isles camp
    # bonfires are phase-staged scene props and its output must not change.
    utility_go_all_phases: bool = False
    # ACI-562: phase_definitions terrainswapmap overrides, {(zoneId, phaseMask): swap map id},
    # applied after the donor value. Gilneas: the donor shows dry Duskhaven again in the battle
    # phases 1024/2048; the flood cannot un-happen (656 = Cata's permanent coast), so hold 656.
    terrain_swap_overrides: dict = field(default_factory=dict)
    # ACI-562: extra terrain-only phase_definitions rows {(zoneId, phaseMask): swap} for masks
    # made of a swap phase plus an OR-added bit (Gilneas entry 6 ORs 2 for "14221 not rewarded").
    terrain_swap_extra_rules: dict = field(default_factory=dict)
    # ACI-562: spawns inside a terrain-swap tile lose the phase bits whose swap ground does not
    # hold them (critters over the new sea, herbs in the chasm, the sunk village's forge), measured
    # by _ground.swap_misfit_bits. Off for goblin: its output must not change.
    swap_phase_trim: bool = False
    # Port spell focus requirements (ACI-499, 24679 Patriarch's Blessing): Cata keeps
    # RequiresSpellFocus in SpellCastingRequirements.dbc, which the spell porter never read,
    # and gameobjects zeroed a type-8 GO's Data0 whenever our SpellFocusObject.dbc lacked the
    # Cata id - so 72853 worked anywhere and Aderic's Tomb 201964 focused nothing. On: the
    # Cata SpellFocusObject row of every ported type-8 GO ships (dbc spellfocusobject), the GO
    # keeps its Data0, and a ported spell keeps a focus that stock or one of those GOs gives.
    # Off for goblin: its focus rows are hand-written per issue (I-375) and its output must
    # not change.
    port_spell_focus: bool = True
    # Templates for GOs only a ported spell summons (effects 50 TRANS_DOOR, 76 SUMMON_OBJECT_
    # WILD, 104-107 SUMMON_OBJECT_SLOT): scope only holds spawned and quest-objective GOs, so
    # 72853's Blessed Offerings 202319 had no template and nothing appeared (ACI-499). Off for
    # goblin: its output must not change.
    port_spell_summoned_gos: bool = True
    # Port each wired on-use spell's charges / cooldown / category / category cooldown
    # from Item-sparse.db2 (item_spells.py). item_cols hardcodes charges 0 = never consumed
    # and cooldown -1 = none, so the Black Gunpowder Keg (14348) never left the bag and could
    # be spammed (ACI-527). On for both ports (goblin since 2026-12-16).
    port_item_spell_stats: bool = True
    # Effect names (missile models, model-attach props) whose asset this port's zpak or the
    # stock client ships, although no stock SpellVisualEffectName row names it: spellvisuals.py
    # ships the Cata row under an id from this block and points the slot at it, instead of
    # zeroing it (has_missile 1 + missile_model 0 = a flying placeholder cube; a dropped attach
    # = no keg on the abomination's head, ACI-527). (0, 0) = off. Goblin 93001-93999,
    # Gilneas 92001-92999; goblin's older hand rows (90xxx, I-323..I-362) still win by sort order.
    effectname_block: tuple = (0, 0)
    # Further zpaks whose packed assets count as "the client ships it" for effectname_block
    # (goblin: Kezan/Lost Isles doodads ship in PATCH-O patch-open-azeroth, not its own zpak;
    # without it 75775's spinning gear flew no model, ACI-527 goblin pass).
    asset_zpaks: tuple = ()
    # Kits whose props an [I-xxx] file already bolts on by hand (own effectname + tuned
    # offsets). effectname_block attaches for these kits are skipped, or the prop draws twice
    # at the Cata offsets next to the tuned one (goblin: I-328 periscope lights, I-335 pool
    # pony, I-336 banner, I-343 rope ladder, I-352 helmet, I-357 mine cart, I-362 cage).
    hand_attach_kits: frozenset = frozenset()
    # Port the donor's SourceType-17 spell cast conditions for ported spells (spells.py):
    # 69094 Toss Keg = target Horrid Abomination + quest 14348 (ACI-527). On for both ports.
    port_spell_cast_conditions: bool = True
    # ACI-564: fill each BLANK texture_variation slot of an owned display from the displays
    # the other (non-port) zpaks ship on the same model path (skin_slots.py; pristine stock is
    # blank there too - zep-hd-curated names them). The donor row is blank where Cata's mesh
    # embeds its textures, but zep-hd-curated ships meshes that read that slot (HD Ogre02's
    # type-13 loincloth, HD BatTaxi's three slots): blank = untextured white. Off for goblin:
    # its output must not change (its cases are hand rows in [F-011]_fallback_texfix.sql).
    fill_skin_slots: bool = False
    # ACI-567: Cata maps whose ADT tiles in the port's zones are scanned for placed WMOs; the
    # donor WMOAreaTable rows of every WMO no other zpak (or stock) describes are ported
    # (wmoareatable.py). Indoors the client takes music/ambience ONLY from WMOAreaTable, so a
    # WMO with no rows is silent inside (Stormglen houses). () = off. Off for goblin: its cave
    # rows are hand-written ([I-303]_wmoareatable.sql) and its output must not change.
    wmo_area_maps: tuple = ()
    # ACI-280: quests whose donor RewardSpellCast (the hidden "<quest>: Quest Complete" cast on
    # hand-in) is ported when 3.3.5a lacks the spell; _spellscope walks it and quests.py ships it
    # in RewardSpell, never on the reward panel. Opt-in per quest: most of these casts are bare
    # script effects, or repeat what a hand-written scene already does.
    reward_cast_quests: frozenset = frozenset()

    # ---- derived -------------------------------------------------------
    @property
    def auto_tag(self):
        return "AUTO," + self.feature

    @property
    def zpak_dir(self):
        return os.path.join(_CRAFT_DIR, "zpaks", self.zpak)

    @property
    def fixtures_dir(self):
        return os.path.join(_CLI_DIR, "data", self.fixtures)

    @property
    def zone_ids(self):
        return tuple(z.zone_id for z in self.zones)

    @property
    def src_maps(self):
        return (self.src_map,) + tuple(self.extra_src_maps)

    def zone(self, sfx):
        for z in self.zones:
            if z.sfx == sfx:
                return z
        raise KeyError("port %s has no zone pass %r" % (self.key, sfx))

    def xy(self, x, y):
        return x + self.dx, y + self.dy


GOBLIN = PortProfile(
    key="goblin", feature="F-011", zpak="zep-goblin-start", fixtures="goblin/fixtures",
    src_map=648, dst_map=1, dx=-533.3333, dy=-12800.0, poi_dx=-533.33,
    zones=(
        ZoneCfg("lost-isles", "", 4720, "Lost Isles", 11000000, 6000000, 6600),
        ZoneCfg("kezan", "_K", 4737, "Kezan", 12000000, 6500000, 6700),
    ),
    quest_sort_remap={4707: 4720},   # Cata map-1 copy of the Lost Isles sort
    item_lo=84300, item_hi=84799,
    npc_text_base=500000, gossip_menu_base=510000,
    idi_icon_base=200100, idi_worn_base=201000,
    attach_block=(90001, 90999),
    protect_stock_gos=False,
    port_factions=False,
    port_spell_area=False,
    port_sai_conditions=False,
    port_quest_conditions=False,
    port_spell_focus=False,
    port_spell_summoned_gos=False,
    # ACI-527 goblin pass (2026-12-16): item charges/cooldowns, type-17 cast conditions
    # and shipped-asset effect names (93001-93999; 90xxx = hand rows, 92xxx = Gilneas).
    effectname_block=(93001, 93999),
    asset_zpaks=("patch-open-azeroth",),
    # I-328 14016, I-335 14052, I-336 14089, I-343 14268, I-362 14379, I-352 16429, I-357 17829
    hand_attach_kits=frozenset({14016, 14052, 14089, 14268, 14379, 16429, 17829}),
    immunity_base=91100, immunity_comment="F-011 goblin boss immunities 0x%X",
    # npc_sounds (I-499) is new and not yet checked against the shipped goblin port
    exclude_domains=frozenset({"npc_sounds"}),
    # 42 CALL_TIMED_ACTIONLIST rows get allowOverride = 1 like the donor (user decision
    # 2026-12-18, ACI-499); re-verified by a full Kezan + Lost Isles headless run.
    sai_actionlist_override=True,
    # ACI-567: Kezan/Lost Isles Cata WMOs (bank, labs, mansion, mines...) had no
    # WMOAreaTable rows = silent interiors; ported from the donor tiles of these maps.
    wmo_area_maps=(648, 659, 661),
    # ACI-280: 14236 -> 68289 (two Orc Scouts 35918 run ahead), 24958 -> 74103 (bind in
    # Volcanoth's Lair; zz_[I-280]_volcanoth_bind.sql rebinds on 25023, the lair has no way out).
    # Left out on purpose: 14126 -> 91847 (movie: zz_[I-276]), 14021 -> 68063 and 14238 -> 68345
    # (despawns: zz_[I-285], zz_[I-309]), 14239 -> 69013 (script effect only; Doc's SAI does it),
    # 25251 -> 74916 (drops the seat aura before Sassy's 83594 can reach and despawn the shredder).
    reward_cast_quests=frozenset({14236, 24958}),
)

GILNEAS = PortProfile(
    key="gilneas", feature="F-242", zpak="zep-gilneas-start", fixtures="gilneas/fixtures",
    # OA's map-0 Gilneas tiles ARE the Gilneas2 (map 654) ADTs: offset 0 (ACF-242).
    src_map=654, dst_map=0, dx=0.0, dy=0.0, poi_dx=0.0,
    # 655 = Duskhaven flood terrain-swap map (phase spawns, same coordinates).
    # 638 (older Gilneas map, 141 creature / 204 GO rows in zones 4714/4755) is
    # left out until checked against 654 for duplicates.
    extra_src_maps=(655,),
    spawn_maps=(654, 655),
    zones=(
        ZoneCfg("gilneas-city", "", 4755, "Gilneas City", 13000000, 7000000, 6800),
        ZoneCfg("gilneas", "_G", 4714, "Gilneas", 14000000, 7500000, 6900),
    ),
    item_lo=85100, item_hi=85479,      # 85480-85499 hand items (ACI-504..506); refs 85500-85599 (Item Reservations.csv)
    npc_text_base=520000, gossip_menu_base=530000,
    idi_icon_base=202100, idi_worn_base=203000,
    attach_block=(92001, 92999),
    effectname_block=(92001, 92999),
    immunity_base=91110, immunity_comment="F-242 worgen boss immunities 0x%X",
    # spell_scripts = the goblin C++ ScriptName list (zeppelin_goblin_start.cpp).
    exclude_domains=frozenset({"kajamite", "faceless", "fallback646", "spell_scripts"}),
    # 129990 World Invisible Trigger: the donor's parked-coach summoner (every 3 s, 43336 when
    # none within 100 yd). Bunny 75133 + zz_[I-499]_exodus.sql own the parked coach; both
    # summoners together left two coaches at the stables (ACI-548).
    exclude_creatures=frozenset({56002, 129990}),
    exclude_keep_slot=frozenset({129990}),   # excluded 2026-12-18, after its spawn shipped
    # 75133 Summon Harness (43336), 75134 Introductions Are in Order reward event,
    # 75135 Losing Your Tail scout trigger (70794 -> 70795), 75137 The Hunt For
    # Sylvanas actor summoner (I-499). 75145 Evade - Exiting Tunnel (24678 Knee-Deep): every 2 s
    # SET_DATA 1 1 to Graveyard Rats / Underground Spiders within 10 yd, whose DATA_SET row
    # evades them; the donor has the template + SAI but no spawn, so fixture manual_spawns_G
    # places four at the tunnel stairs (without them the swarm chased players out, ACI-499).
    keep_creatures=frozenset({75133, 75134, 75135, 75137, 75145}),
    quest_targets_full=True,
    # 35230 = Lord Darius Crowley riding Crowley's Horse 35231 (14212 Sacrifices): the donor
    # C++ summoned him into seat 1; the horse's SmartAI does now (zz_[I-499]_sacrifices.sql).
    # 36405 Attack Mastiff (Dark Ranger Thyala 36312 SET_DATA target); 38507/38533/38537 the
    # 24902 Hunt For Sylvanas actors (Sylvanas' actionlist and 75137's conditions name them;
    # the scene that summons them is still to be built); 38779 King Genn Greymane = the
    # model of transform 86141. Without templates AC drops each reference at boot (ACI-499).
    # 38027 Tal'doren Tracker + 38029 Tobias Mistmantle = the 24646 Take Back What's Ours
    # distraction: the Horn of Tal'doren (71061) only sends event 23338, which donor C++ handled
    # (no SAI summons them); zz_[I-499]_take_back_whats_ours.sql event_scripts summons them.
    # 38218 Prince Liam Greymane (battle) = 24904 The Battle for Gilneas City leader: donor C++
    # (npc_prince_liam_greymane_gilneas, no code in the dump) summoned him; Krennan's gossip
    # does now (zz_[I-499]_battle_for_gilneas.sql, ACI-544).
    extra_creatures=frozenset({35167, 35170, 35188, 35230, 35456,
                               36292, 36405, 38027, 38029, 38218, 38507, 38533, 38537, 38779}),
    sai_summon_closure=True,
    sai_actionlist_override=True,
    poi_wma_remap={545: 539},
    keep_trigger_flag=True,
    equip_stand_ins=True,
    loot_topup=True,
    weapon_model_match=True,
    model_info_gender=True,
    # 36292 Forsaken Machinist = vehicle accessory of the 14382 Forsaken Catapult 36283
    # (TDB 4.3.4 vehicle_template_accessory; Neltharion has no accessory table and no
    # spawn, so scope never saw it; zz_[I-558]_two_by_sea.sql seats it).
    rebake_extras=True,
    gen_trainer_tradeskill=True,
    drop_dangling_next_quest=True,
    utility_go_all_phases=True,
    fill_skin_slots=True,
    # (4714, 2): 653 = ACI-558 server-only navmesh variant (the Two By Sea ships walkable for the
    # phase-2 crew); covers both mask-2 rows (6 and 7), the client stays on base terrain.
    terrain_swap_overrides={(4714, 1024): 656, (4714, 2048): 656, (4714, 2): 653},
    terrain_swap_extra_rules={(4714, 6): 655, (4714, 10): 656, (4714, 18): 656, (4714, 26): 656,
                              (4714, 1026): 656, (4714, 2050): 656},
    swap_phase_trim=True,
    # Gilneas2 + both flood swaps, plus Cata Azeroth/old Gilneas: OA's map-0 tiles mix them
    # (Greymane Wall "opened" 5648, repaired city wall 6321 exist only on 0/638).
    wmo_area_maps=(654, 655, 656, 0, 638),
)

# Order = precedence. An earlier port owns rows it shares with a later one (a Cata
# spell both zones use ships from the earlier port's zpak); a later port treats the
# earlier port's AUTO files as foreign, never the other way round, so adding a port
# can never change an earlier port's output.
PORT_ORDER = (GOBLIN, GILNEAS)
PROFILES = {p.key: p for p in PORT_ORDER}


def earlier_ports(profile):
    """Ports before `profile` in precedence order (their items may be reused)."""
    keys = [p.key for p in PORT_ORDER]
    return PORT_ORDER[:keys.index(profile.key)]


def later_ports(profile):
    """Ports after `profile` in precedence order (their output never counts as foreign)."""
    keys = [p.key for p in PORT_ORDER]
    return PORT_ORDER[keys.index(profile.key) + 1:]


def get(key):
    try:
        return PROFILES[key]
    except KeyError:
        raise KeyError("unknown port %r (have: %s)" % (key, ", ".join(sorted(PROFILES))))
