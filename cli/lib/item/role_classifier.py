"""F-179 role classifier — maps stock items to (armor_type, role, mana) buckets
for the heroic/mythic scaler.

Bucket philosophy: instead of matching items to specific classes (as F-074
does with 9 class refs), F-179 routes items by armor type + role + optional
mana qualifier — the same axis players actually pick gear by. A Hunter and
an Enhancement Shaman both want MAIL-DPS; the item doesn't care which class
opens it. F-074 caches stay class-conditional; F-179 organic drops use
these role buckets.

Verified Phase 1 (2026-05-30): 423 in-scope BOP items from 19 azeroth
dungeons classify into 28 buckets with only 3 vanity-shirt fallbacks
(filtered by InventoryType in scaler_existing).
"""
import random
from typing import Dict, List, Tuple

# Stat IDs (mirror cli/lib/item/data/class_stats.json _stat_ids)
STR, AGI, INT, SPI, STA = 4, 3, 5, 6, 7
DEF, DODGE, PARRY, BLOCK_R = 12, 13, 14, 15
HIT, CRIT, RESIL, HASTE, EXP = 31, 32, 35, 36, 37
AP, RAP, MP5 = 38, 39, 43
ARMORPEN, SP, HP5, SPELLPEN, BLOCK_V = 44, 45, 46, 47, 48

# Armor subclass → armor-type token
ARMOR_SUBCLASS = {1: "cloth", 2: "leather", 3: "mail", 4: "plate"}

# InventoryType categories
INV_REAL_ARMOR = {1, 3, 5, 6, 7, 8, 9, 10, 20}   # head, shoulders, chest, waist, legs, feet, wrists, hands, robe
INV_ACCESSORY  = {2, 11, 12, 16}                  # neck, finger, trinket, back
INV_WEAPON     = {13, 17, 21, 22}                 # mh 1h, 2h, mh-only, oh-only
INV_RANGED     = {15, 25, 26}                     # bow/gun/xbow, thrown, gun/wand/xbow
INV_OFFHAND    = {23}                             # off-hand holdable (orb/tome)
INV_SHIELD     = {14}                             # shield
INV_RELIC      = {28}                             # relic
INV_VANITY     = {4, 18}                          # shirt slot, tabard — no stats, skipped

# Armor-type default role (for sta-only / no-role-signal items)
ARMOR_DEFAULT_ROLE = {
    "cloth":   "CASTER",
    "leather": "DPS",
    "mail":    "DPS",
    "plate":   "DPS-NO_MANA",
}

# Per-bucket stat allowlists used to extend the original stat profile up to
# the new ilvl's epic stat count. Same shape as F-013's class_stats.json:
# primary stats are always present, secondary fills extra slots.
#
# Derived from F-013's class_stats.json + WoTLK gem weights:
#   STAT_WEIGHT (scaler.py): str/agi/int/spi/def/dodge/parry/block_r/hit/
#     crit/resil/haste/exp/armorpen all = 1.0; stam=0.667; AP/RAP=0.5;
#     mp5/hp5/spellpen=2.0; SP=0.857; block_v=0.65
#
# Plate-tank-mana keeps Int+SP (Pally tank needs Consecration scaling);
# plate-tank-no-mana drops them entirely.
BUCKET_STAT_POOLS: Dict[str, Dict[str, List[int]]] = {
    # CLOTH
    "CLOTH-CASTER":  {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE, SPELLPEN]},
    "CLOTH-HEALER":  {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, HASTE, MP5]},
    "CLOTH-TANK":    {"primary": [STA, STR],     "secondary": [DEF, DODGE, PARRY, HIT, RESIL, AP]},
    "CLOTH-DPS":     {"primary": [STR, STA],     "secondary": [HIT, CRIT, AP, ARMORPEN, EXP]},
    # LEATHER
    "LEATHER-DPS":     {"primary": [AGI, STA],     "secondary": [STR, HIT, CRIT, AP, HASTE, ARMORPEN]},
    "LEATHER-CASTER":  {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE, SPELLPEN]},
    "LEATHER-HEALER":  {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, HASTE, MP5]},
    "LEATHER-TANK":    {"primary": [AGI, STA],     "secondary": [STR, DODGE, DEF, HIT, CRIT, RESIL, AP, ARMORPEN]},
    # MAIL
    "MAIL-DPS":     {"primary": [AGI, STA],     "secondary": [INT, AP, HIT, CRIT, HASTE, ARMORPEN]},
    "MAIL-CASTER":  {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE, MP5]},
    "MAIL-HEALER":  {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, HASTE, MP5]},
    # PLATE
    "PLATE-TANK-NO_MANA": {"primary": [STR, STA], "secondary": [DEF, DODGE, PARRY, BLOCK_R, HIT, CRIT, EXP, RESIL, AP, BLOCK_V]},
    "PLATE-TANK-MANA":    {"primary": [STR, STA, INT], "secondary": [DEF, DODGE, PARRY, BLOCK_R, HIT, CRIT, EXP, MP5, SP]},
    "PLATE-DPS-NO_MANA":  {"primary": [STR, STA], "secondary": [HIT, CRIT, HASTE, EXP, AP, ARMORPEN]},
    "PLATE-DPS-MANA":     {"primary": [STR, STA, INT], "secondary": [HIT, CRIT, MP5, AP]},
    "PLATE-HEALER":       {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, HASTE, MP5]},
    "PLATE-CASTER":       {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE, SPELLPEN]},
    # WEAPONS
    "WEAPON-MELEE-STR": {"primary": [STR, STA],     "secondary": [HIT, CRIT, EXP, AP, ARMORPEN]},
    "WEAPON-MELEE-AGI": {"primary": [AGI, STA],     "secondary": [HIT, CRIT, AP, ARMORPEN]},
    "WEAPON-CASTER":    {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE, SPELLPEN]},
    "WEAPON-HEALER":    {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, HASTE, MP5]},
    "WEAPON-TANK":      {"primary": [STR, STA],     "secondary": [DEF, DODGE, PARRY, HIT, CRIT, BLOCK_V]},
    "WEAPON-RANGED":    {"primary": [AGI, STA],     "secondary": [HIT, CRIT, AP, ARMORPEN, RAP]},
    # SHIELDS + OFFHANDS
    "SHIELD-TANK":   {"primary": [STA],          "secondary": [STR, DEF, DODGE, PARRY, BLOCK_R, BLOCK_V]},
    "SHIELD-CASTER": {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE]},
    "SHIELD-HEALER": {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, MP5]},
    "OFFHAND-CASTER": {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE]},
    "OFFHAND-HEALER": {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, MP5]},
    # ACCESSORIES
    "ACCESSORY-CASTER":   {"primary": [INT, SP, STA], "secondary": [SPI, HIT, CRIT, HASTE]},
    "ACCESSORY-HEALER":   {"primary": [INT, SP, STA], "secondary": [SPI, CRIT, MP5]},
    "ACCESSORY-TANK":     {"primary": [STA],          "secondary": [STR, DEF, DODGE, PARRY, HIT, RESIL, AP]},
    "ACCESSORY-DPS-STR":  {"primary": [STR, STA],     "secondary": [HIT, CRIT, EXP, AP, ARMORPEN]},
    "ACCESSORY-DPS-AGI":  {"primary": [AGI, STA],     "secondary": [HIT, CRIT, AP, ARMORPEN]},
    "ACCESSORY-ANY":      {"primary": [STA],          "secondary": [AGI, STR, INT, SPI, HIT, CRIT]},
    # RELICS — no stat distribution, scaling happens on the spell side
    "RELIC-LIBRAM": {"primary": [], "secondary": []},
    "RELIC-IDOL":   {"primary": [], "secondary": []},
    "RELIC-TOTEM":  {"primary": [], "secondary": []},
    "RELIC-SIGIL":  {"primary": [], "secondary": []},
    "RELIC-OTHER":  {"primary": [], "secondary": []},
}


def _role_signals(has: Dict[int, int]) -> Tuple[bool, bool, bool, bool]:
    """Return (is_tank, is_healer, is_caster, is_dps) from a stat-id→value map.

    Signal priority:
      - Spell Power alone is an unambiguous caster signal (vanilla rings
        like Flaming Band have only SP — clearly caster gear)
      - Int alone (no Str/Agi/SP) → caster (Int isn't useful to physical
        DPS without a mana-using spec)
      - Int + Str/Agi → physical DPS (ret paladin, enh shaman gear has
        utility Int alongside physical primary — these are DPS, not caster)
      - Mp5 / Spirit / Hp5 alongside Int or SP → healer
    """
    is_tank = any(has.get(s, 0) > 0 for s in (DEF, DODGE, PARRY, BLOCK_R, BLOCK_V))
    has_sp = has.get(SP, 0) > 0
    has_int = has.get(INT, 0) > 0
    has_str_or_agi = has.get(STR, 0) > 0 or has.get(AGI, 0) > 0
    has_healer_secondary = (has.get(MP5, 0) > 0 or has.get(SPI, 0) > 0
                            or has.get(HP5, 0) > 0)

    is_healer = (has_int or has_sp) and has_healer_secondary
    is_caster = (has_sp or (has_int and not has_str_or_agi)) and not is_healer
    is_dps = has_str_or_agi and not has_sp
    return is_tank, is_healer, is_caster, is_dps


def _seeded_choice(entry: int, candidates: List[str]) -> str:
    """Stable per-item random tie-break for multi-role / multi-bucket overlap."""
    r = random.Random(f"f179_bucket:{entry}")
    return r.choice(candidates)


def classify(entry: int, stats: List[Tuple[int, int]], item_class: int,
             subclass: int, inv_type: int) -> str:
    """Return the bucket name for this item. Vanity items (shirt/tabard) raise
    ValueError — caller should filter those before reaching here. Relic items
    return "SKIP-RELIC" (F-013 Phase 6 territory).

    Bucket-overlap items get a seeded random tie-break per (entry, bucket-set),
    so the classification is deterministic across runs.
    """
    if inv_type in INV_VANITY:
        raise ValueError(f"entry {entry}: vanity item (InventoryType {inv_type}) — filter at discovery")

    has = {s: v for s, v in stats if v > 0}
    is_tank, is_healer, is_caster, is_dps = _role_signals(has)
    has_str_or_agi = has.get(STR, 0) > 0 or has.get(AGI, 0) > 0

    # ----- RELIC — F-179 clones the stock spell with scaled effect base_points
    # and emits a new item pointing at the clone. Bucket names map to the
    # relic subclass (libram=paladin, idol=druid, totem=shaman, sigil=DK).
    # Subclass numbers only mean this for class 4: on weapons 7/8/10 are
    # 1H sword / 2H sword / staff, and 6 (shield below) is polearm (I-627).
    if inv_type in INV_RELIC or (item_class == 4 and subclass in (7, 8, 9, 10)):
        return {
            7:  "RELIC-LIBRAM",
            8:  "RELIC-IDOL",
            9:  "RELIC-TOTEM",
            10: "RELIC-SIGIL",
        }.get(subclass, "RELIC-OTHER")

    # ----- SHIELD -----
    if inv_type in INV_SHIELD or (item_class == 4 and subclass == 6):
        if is_caster: return "SHIELD-CASTER"
        if is_healer: return "SHIELD-HEALER"
        return "SHIELD-TANK"

    # ----- WEAPON (item_class == 2) -----
    if item_class == 2:
        if inv_type in INV_RANGED or subclass in (2, 3, 16, 18):
            return "WEAPON-RANGED"
        if subclass == 19:  # wand
            return "WEAPON-CASTER"
        if is_tank:   return "WEAPON-TANK"
        if is_healer: return "WEAPON-HEALER"
        if is_caster or (has.get(INT, 0) > 0 and has.get(SP, 0) > 0):
            return "WEAPON-CASTER"
        if has.get(STR, 0) > 0 and not has.get(AGI, 0):
            return "WEAPON-MELEE-STR"
        if has.get(AGI, 0) > 0 and not has.get(STR, 0):
            return "WEAPON-MELEE-AGI"
        if has.get(STR, 0) > 0 and has.get(AGI, 0) > 0:
            return _seeded_choice(entry, ["WEAPON-MELEE-STR", "WEAPON-MELEE-AGI"])
        # Spirit / Mp5 with no physical stat is mana gear (Odo's Ley Staff)
        if (has.get(SPI, 0) > 0 or has.get(MP5, 0) > 0) and not has.get(AP, 0):
            return "WEAPON-HEALER"
        # No primary stat → fall back by weapon subclass
        if subclass in (15, 13):  # dagger, fist
            return "WEAPON-MELEE-AGI"
        return "WEAPON-MELEE-STR"

    # ----- OFF-HAND HOLDABLE -----
    if inv_type in INV_OFFHAND:
        if is_healer: return "OFFHAND-HEALER"
        return "OFFHAND-CASTER"

    # ----- ACCESSORY -----
    if inv_type in INV_ACCESSORY:
        candidates = []
        if is_tank:   candidates.append("ACCESSORY-TANK")
        if is_healer: candidates.append("ACCESSORY-HEALER")
        if is_caster: candidates.append("ACCESSORY-CASTER")
        if is_dps:
            if has.get(STR, 0) > 0 and not has.get(AGI, 0):
                candidates.append("ACCESSORY-DPS-STR")
            elif has.get(AGI, 0) > 0 and not has.get(STR, 0):
                candidates.append("ACCESSORY-DPS-AGI")
            elif has.get(STR, 0) > 0 and has.get(AGI, 0) > 0:
                candidates.append(_seeded_choice(entry, ["ACCESSORY-DPS-STR", "ACCESSORY-DPS-AGI"]))
            else:
                candidates.append("ACCESSORY-DPS-STR")
        if not candidates:
            return "ACCESSORY-ANY"
        return candidates[0] if len(candidates) == 1 else _seeded_choice(entry, candidates)

    # ----- REAL ARMOR (cloth/leather/mail/plate body slots) -----
    if item_class == 4 and inv_type in INV_REAL_ARMOR and subclass in ARMOR_SUBCLASS:
        atype = ARMOR_SUBCLASS[subclass]
        candidates = []
        if is_tank:   candidates.append("TANK")
        if is_healer: candidates.append("HEALER")
        if is_caster: candidates.append("CASTER")
        if is_dps:    candidates.append("DPS")
        if not candidates:
            candidates.append(ARMOR_DEFAULT_ROLE[atype])
        role = candidates[0] if len(candidates) == 1 else _seeded_choice(entry, candidates)

        # Plate mana qualifier on tank/dps
        if atype == "plate" and role in ("TANK", "DPS"):
            if "-" in role:  # default already mana-qualified
                return f"PLATE-{role}"
            mana_q = "MANA" if has.get(INT, 0) > 0 else "NO_MANA"
            return f"PLATE-{role}-{mana_q}"

        return f"{atype.upper()}-{role}"

    # ----- Fallback for misclassified edge cases -----
    return f"FALLBACK:cls{item_class}/sub{subclass}/inv{inv_type}"


# ---------------------------------------------------------------------------
# Class fit (ACF-008): which classes an item is relevant to, off-spec included.
# classify() above puts an item in ONE bucket (random on a tie) for restatting;
# class loot tables need EVERY class that has a role for it.
# ---------------------------------------------------------------------------
# TBC-era stat ids that still sit on stock items; they only help spells.
SPELL_HIT, SPELL_CRIT, SPELL_HASTE = 18, 21, 30

_PHYSICAL = {STR, AGI, AP, RAP, EXP, ARMORPEN}
_SPELL = {SP, SPI, SPELLPEN, SPELL_HIT, SPELL_CRIT, SPELL_HASTE}
_TANK = {DEF, DODGE, PARRY, BLOCK_R, BLOCK_V}
_RATINGS = {HIT, CRIT, HASTE}

_RELIC_CLASS = {7: "paladin", 8: "druid", 9: "shaman", 10: "deathknight"}

# Gear a role uses on top of class_loadout.json, which lists what the F-013
# generator MAKES per role, not everything the role wears.
_EXTRA_WEAPONS = {
    ("warrior", "tank"):   {"bow", "gun", "crossbow", "thrown"},
    ("paladin", "healer"): {"shield"},
    ("druid", "caster"):   {"held"},
    ("druid", "healer"):   {"held"},
}


def _tank_fits(cls: str, has: set, is_body_armor: bool) -> bool:
    if has & _PHYSICAL - {STR, AGI, AP, EXP}:
        return False
    if has & (_SPELL | {INT, MP5}) and not (cls == "paladin" and has & _TANK):
        return False
    if not has & _TANK:
        return has == {STA}          # stamina and armor only
    if cls == "druid":               # no parry or block; defense alone does nothing
        return DODGE in has
    if cls == "deathknight":
        return not has & {BLOCK_R, BLOCK_V}
    return True


def _melee_fits(cls: str, has: set, is_body_armor: bool, is_ranged: bool) -> bool:
    if has & _SPELL or not has & (_PHYSICAL | _RATINGS):
        return False
    if has & _TANK and not (is_body_armor and cls in ("rogue", "druid")):
        return False
    if has & {INT, MP5} and cls in ("warrior", "deathknight", "rogue"):
        return False
    if is_ranged:                    # a stat stick for warrior and rogue
        return True
    if cls == "hunter":
        return not has & {STR, EXP}
    if STR in has and AGI not in has:
        return cls in ("warrior", "paladin", "deathknight", "druid")
    if AGI in has and STR not in has:
        return cls in ("rogue", "shaman", "druid")
    return True


def _spell_fits(cls: str, role: str, has: set, is_body_armor: bool) -> bool:
    if has & (_PHYSICAL | _TANK) or not has & (_SPELL | {INT, MP5}):
        return False
    if SPI in has and cls in ("paladin", "shaman"):
        return False
    if role == "caster":
        return MP5 not in has or SPELL_HIT in has   # mana regeneration alone = healer gear
    # Healers cannot miss; plate with spell hit has no other taker than paladins.
    return SPELL_HIT not in has or (cls == "paladin" and is_body_armor)


def suitable_classes(stats: List[Tuple[int, int]], item_class: int, subclass: int,
                     inv_type: int) -> Dict[str, List[str]]:
    """Every class that has a role for this item: {class name: [roles]}.

    Uses the armor type and weapon types per role from class_loadout.json and
    the item's stats. Items whose value sits in a spell (trinkets, feral
    weapons, fire/frost/shadow gear) need the caller to say who wants them.
    """
    from .matrix import WEAPON_TOKEN_CONFIG, _load_loadout

    has = {s for s, v in stats if v > 0 and s > 0}
    if item_class == 4 and inv_type in INV_RELIC:
        return {_RELIC_CLASS[subclass]: ["relic"]}

    is_body = item_class == 4 and inv_type in INV_REAL_ARMOR
    is_accessory = item_class == 4 and inv_type in INV_ACCESSORY
    token = None
    if not (is_body or is_accessory):
        token = next((t for t, (_, ic, sc) in WEAPON_TOKEN_CONFIG.items()
                      if (ic, sc) == (item_class, subclass)), None)
        if token is None:
            return {}
    is_ranged = token in ("bow", "gun", "crossbow", "thrown")
    if item_class == 2 and not has:  # only a chance-on-hit effect
        has = {AP}
    everyone = is_accessory and RESIL in has and has <= {STA, RESIL}
    if item_class == 2 and has <= {STA, RESIL}:
        has = has | {AP}

    out: Dict[str, List[str]] = {}
    for cls, roles in _load_loadout()[1].items():
        for role, spec in roles.items():
            if is_body and ARMOR_SUBCLASS.get(subclass) != spec["armor_type"]:
                continue
            if token and token not in set(spec["weapons"]) | _EXTRA_WEAPONS.get((cls, role), set()):
                continue
            if everyone:
                fits = True
            elif role == "tank":
                fits = _tank_fits(cls, has, is_body)
            elif role == "melee":
                fits = _melee_fits(cls, has, is_body, is_ranged)
            else:
                fits = _spell_fits(cls, role, has, is_body)
            if fits:
                out.setdefault(cls, []).append(role)
        # Druid leather carrying melee and spell stats at once (Moonglade)
        if cls == "druid" and is_body and ARMOR_SUBCLASS.get(subclass) == "leather" \
                and has & _PHYSICAL and has & _SPELL:
            out.setdefault(cls, []).append("hybrid")
    return out


def stat_pool_for(bucket: str) -> Dict[str, List[int]]:
    """Return the primary + secondary stat allowlist for a bucket. Missing
    buckets (e.g. PLATE-CASTER had no Phase 1 hits but is wired for forward
    compat) raise KeyError — caller should ensure bucket is valid first."""
    return BUCKET_STAT_POOLS[bucket]
