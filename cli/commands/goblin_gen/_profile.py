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
    # Keep Cata faction templates (and ship them via the factions domain) instead
    # of flattening every faction our client lacks to 35. Off for goblin: its
    # factions were fixed by hand (I-337) and its output must not change.
    port_factions: bool = True
    # Ship the donor spell_area rows for the port's areas (phase domain): quest
    # invisibility DETECTION lives there. Off for goblin: its rows are hand-written
    # per issue (I-242, I-254, I-257, I-262) and its output must not change.
    port_spell_area: bool = True
    # Port CONDITION_SOURCE_TYPE_QUEST_AVAILABLE (19) rows: Cata stages quests that have
    # PrevQuestID 0 with these (Royal Orders 14099 needs 14093+14094+14098 rewarded). Goblin's
    # are hand-ported in zz_[F-011]_quests_05_conditions.sql, so the goblin profile leaves it off.
    port_quest_conditions: bool = True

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
    port_quest_conditions=False,
    immunity_base=91100, immunity_comment="F-011 goblin boss immunities 0x%X",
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
    item_lo=85100, item_hi=85499,      # refs 85500-85599 (Item Reservations.csv)
    npc_text_base=520000, gossip_menu_base=530000,
    idi_icon_base=202100, idi_worn_base=203000,
    attach_block=(92001, 92999),
    immunity_base=91110, immunity_comment="F-242 worgen boss immunities 0x%X",
    # spell_scripts = the goblin C++ ScriptName list (zeppelin_goblin_start.cpp).
    exclude_domains=frozenset({"kajamite", "faceless", "fallback646", "spell_scripts"}),
    exclude_creatures=frozenset({56002}),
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
