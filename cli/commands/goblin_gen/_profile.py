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
  * `domains` = None runs every discovered domain; a set limits the port to those
    (port-specific domains such as kajamite/faceless only exist for goblins).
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
    domains: frozenset = None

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
    immunity_base=91100, immunity_comment="F-011 goblin boss immunities 0x%X",
)

# Order = precedence. An earlier port owns rows it shares with a later one (a Cata
# spell both zones use ships from the earlier port's zpak); a later port treats the
# earlier port's AUTO files as foreign, never the other way round, so adding a port
# can never change an earlier port's output.
PORT_ORDER = (GOBLIN,)
PROFILES = {p.key: p for p in PORT_ORDER}


def later_ports(profile):
    """Ports after `profile` in precedence order (their output never counts as foreign)."""
    keys = [p.key for p in PORT_ORDER]
    return PORT_ORDER[keys.index(profile.key) + 1:]


def get(key):
    try:
        return PROFILES[key]
    except KeyError:
        raise KeyError("unknown port %r (have: %s)" % (key, ", ".join(sorted(PROFILES))))
