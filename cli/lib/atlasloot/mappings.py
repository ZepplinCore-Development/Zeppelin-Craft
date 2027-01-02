"""
AtlasLoot Code Mapping Tables
Maps WoW database values to AtlasLoot Lua format codes
"""

# Quality codes (item_template.Quality -> AtlasLoot code)
QUALITY_CODES = {
    0: "=q0=",  # Poor (Gray)
    1: "=q1=",  # Common (White)
    2: "=q2=",  # Uncommon (Green)
    3: "=q3=",  # Rare (Blue)
    4: "=q4=",  # Epic (Purple)
    5: "=q5=",  # Legendary (Orange)
    6: "=q6=",  # Artifact (Gold)
    7: "=q7=",  # Heirloom (Light Blue)
}

# Inventory slot codes (item_template.InventoryType -> AtlasLoot slot code)
# IMPORTANT: AtlasLoot codes are NOT the same as WoW InventoryType values!
# These mappings are based on AtlasLoot/Core/TextParsing.lua
SLOT_CODES = {
    0: "",       # Non-equipable
    1: "#s1#",   # Head (WoW=1, AL=1)
    2: "#s2#",   # Neck (WoW=2, AL=2)
    3: "#s3#",   # Shoulder (WoW=3, AL=3)
    4: "#s6#",   # Shirt (WoW=4, AL=6)
    5: "#s5#",   # Chest (WoW=5, AL=5)
    6: "#s10#",  # Waist (WoW=6, AL=10)
    7: "#s11#",  # Legs (WoW=7, AL=11)
    8: "#s12#",  # Feet (WoW=8, AL=12)
    9: "#s8#",   # Wrist (WoW=9, AL=8)
    10: "#s9#",  # Hands (WoW=10, AL=9)
    11: "#s13#", # Finger/Ring (WoW=11, AL=13)
    12: "#s14#", # Trinket (WoW=12, AL=14)
    13: "",      # One-Hand weapon (use weapon codes)
    14: "#w8#",  # Shield (WoW=14, AL=w8)
    15: "",      # Ranged bow/gun (use weapon codes)
    16: "#s4#",  # Back/Cloak (WoW=16, AL=4)
    17: "",      # Two-Hand weapon (use weapon codes)
    18: "#e1#",  # Bag (WoW=18, AL=e1)
    19: "#s7#",  # Tabard (WoW=19, AL=7)
    20: "#s5#",  # Robe/Chest (WoW=20, AL=5)
    21: "",      # Main-hand weapon (use weapon codes)
    22: "#s15#", # Off-hand held (WoW=22, AL=15)
    23: "#s15#", # Holdable off-hand (WoW=23, AL=15)
    24: "",      # Ammo
    25: "",      # Thrown (use weapon codes)
    26: "#s16#", # Ranged relic (WoW=26, AL=16)
    28: "#s16#", # Relic (WoW=28, AL=16)
}

# Armor type codes (item_template.subclass for class=4 Armor)
ARMOR_TYPE_CODES = {
    0: "",       # Miscellaneous (use slot codes based on inventory_type)
    1: "#a1#",   # Cloth
    2: "#a2#",   # Leather
    3: "#a3#",   # Mail
    4: "#a4#",   # Plate
    6: "#w8#",   # Shield (AL uses #w8# for shields, NOT #e16#)
    7: "#w16#",  # Libram
    8: "#w14#",  # Idol
    9: "#w15#",  # Totem
    10: "#w21#", # Sigil
}

# Weapon type codes (item_template.subclass for class=2 Weapon)
# Maps WoW subclass ID to AtlasLoot code (see TextParsing.lua)
# AtlasLoot codes: #w1#=Axe, #w2#=Bow, #w3#=Crossbow, #w4#=Dagger, #w5#=Gun,
#                  #w6#=Mace, #w7#=Polearm, #w8#=Shield, #w9#=Staff, #w10#=Sword,
#                  #w11#=Thrown, #w12#=Wand, #w13#=Fist Weapon
WEAPON_TYPE_CODES = {
    0: "#w1#",   # Axe (One-Hand) → Axe
    1: "#w1#",   # Axe (Two-Hand) → Axe
    2: "#w2#",   # Bow → Bow
    3: "#w5#",   # Gun → Gun
    4: "#w6#",   # Mace (One-Hand) → Mace
    5: "#w6#",   # Mace (Two-Hand) → Mace
    6: "#w7#",   # Polearm → Polearm
    7: "#w10#",  # Sword (One-Hand) → Sword
    8: "#w10#",  # Sword (Two-Hand) → Sword
    10: "#w9#",  # Staff → Staff
    13: "#w13#", # Fist Weapon → Fist Weapon
    14: "",      # Miscellaneous Weapon (no specific code)
    15: "#w4#",  # Dagger → Dagger
    16: "#w11#", # Thrown → Thrown
    18: "#w3#",  # Crossbow → Crossbow
    19: "#w12#", # Wand → Wand
    20: "#e20#", # Fishing Pole
}

# Codes named after what AtlasLoot/Core/TextParsing.lua prints for them (ACI-060: the old table
# took WoW class numbers for AtlasLoot codes, so caches showed "Book" and keys "Bandage").
BAG, POTION, FOOD, BANDAGE, TRADE_GOODS, GEM = '#e1#', '#e2#', '#e3#', '#e5#', '#e6#', '#e7#'
REAGENT, KEY, BOOK, MOUNT, PET, TOKEN = '#e8#', '#e9#', '#e10#', '#e12#', '#e13#', '#e15#'
CONTAINER = '#e25#'  # our addition to TextParsing.lua: lockboxes and caches that are opened
ARROW, BULLET, QUIVER, AMMO_POUCH = '#w17#', '#w18#', '#w19#', '#w20#'
QUEST_ITEM, CURRENCY, MISC = '#m3#', '#m17#', '#m20#'

# Item class -> code, or {subclass: code} with None = every other subclass.
# Weapons (2), armor (4), recipes (9) and miscellaneous (15) have their own rules in get_item_codes.
ITEM_CLASS_CODES = {
    0: {1: POTION, 2: POTION, 3: POTION, 5: FOOD, 7: BANDAGE, None: MISC},  # Consumable
    1: BAG,
    3: GEM,
    5: REAGENT,
    6: {2: ARROW, 3: BULLET, None: MISC},                                   # Projectile
    7: TRADE_GOODS,
    10: CURRENCY,
    11: {3: AMMO_POUCH, None: QUIVER},
    12: QUEST_ITEM,
    13: KEY,
    16: MISC,                                                               # Glyph: AtlasLoot has no word for it
}
MISC_SUBCLASS_CODES = {1: REAGENT, 2: PET, 5: MOUNT}

# Items whose database class does not tell what they are
ITEM_CODE_OVERRIDES = {
    23720: MOUNT,  # Riding Turtle (subclass 0)
    58100: MOUNT,  # Giant Murloc (subclass 0)
}

# Head and shoulder enchants are class 12 (Quest) in the database; spellid_1 tells them apart
# (spell.equipped_item_inventorytype_mask 2 = head, 8 = shoulder)
HEAD_ENCHANT, SHOULDER_ENCHANT = '#s1# #e17#', '#s3# #e17#'
ENCHANT_SPELL_CODES = {
    **dict.fromkeys((35443, 35445, 35447, 35452, 35453, 35454, 35455, 35456, 35457, 35458,
                     37889, 37891), HEAD_ENCHANT),                                  # Outland Arcanums
    **dict.fromkeys((29467, 29475, 29480, 29483, 35441), SHOULDER_ENCHANT),         # of the Scourge; Endurance
}

FLAG_HAS_LOOT = 0x4           # item_template.Flags: can be opened
BAG_FAMILY_KEYS = 0x100
ALL_CLASSES = 0x5FF           # every playable class bit
GENERIC_LEARN_SPELL = 483     # spellid_1 of every recipe; also of recipes saved with item class 0

ITEM_FACTS = ('required_skill', 'spell_1', 'bag_family', 'item_flags', 'allowable_class', 'quest_item')
# What get_item_codes reads besides class, subclass and slot; `it` = item_template
ITEM_FACTS_SQL = """it.RequiredSkill AS required_skill, it.spellid_1 AS spell_1, it.BagFamily AS bag_family,
                it.Flags AS item_flags, it.AllowableClass AS allowable_class,
                (it.startquest > 0 OR (it.class = 15 AND it.subclass = 0 AND EXISTS (SELECT 1 FROM quest_template q
                 WHERE it.entry IN (q.RequiredItemId1, q.RequiredItemId2, q.RequiredItemId3,
                                    q.RequiredItemId4, q.RequiredItemId5, q.RequiredItemId6)))) AS quest_item"""

# Profession codes for recipes (item_template.RequiredSkill -> AtlasLoot code).
# The skill decides, not the subclass: custom recipes sit in subclass 0 (Technique: ...) and
# a few stock ones in the wrong subclass (Pattern: Icy Scale Bracers).
RECIPE_SKILL_CODES = {
    129: "#p6#",   # First Aid
    164: "#p2#",   # Blacksmithing
    165: "#p7#",   # Leatherworking
    171: "#p1#",   # Alchemy
    185: "#p3#",   # Cooking
    186: "#p23#",  # Mining
    197: "#p8#",   # Tailoring
    202: "#p5#",   # Engineering
    333: "#p4#",   # Enchanting
    356: "#p24#",  # Fishing
    755: "#p12#",  # Jewelcrafting
    773: "#p25#",  # Inscription (our addition to TextParsing.lua)
}
RECIPE_BOOK_CODE = BOOK  # class tomes and codices need no profession


def _misc_code(item):
    """Class 15: the database calls mounts, pets, tier tokens, caches and quest heads all Miscellaneous."""
    if item['item_subclass'] in MISC_SUBCLASS_CODES:
        return MISC_SUBCLASS_CODES[item['item_subclass']]
    if item.get('bag_family', 0) & BAG_FAMILY_KEYS:
        return KEY
    if item.get('quest_item'):
        return QUEST_ITEM
    if item.get('item_flags', 0) & FLAG_HAS_LOOT:
        return CONTAINER
    classes = item.get('allowable_class', -1)
    if classes > 0 and classes & ALL_CLASSES != ALL_CLASSES and not item.get('spell_1'):
        return TOKEN  # armor token traded in by some classes
    return MISC


def get_item_codes(item):
    """
    AtlasLoot codes for an item row: item_id, item_class, item_subclass, inventory_type, quality and the
    ITEM_FACTS_SQL columns.

    Returns:
        tuple: (quality_code, type_code) for AtlasLoot Lua format
    """
    item_class, subclass = item['item_class'], item['item_subclass']
    slot_code = SLOT_CODES.get(item['inventory_type'], "")
    skill_code = RECIPE_SKILL_CODES.get(item.get('required_skill', 0))

    if item.get('item_id') in ITEM_CODE_OVERRIDES:
        type_code = ITEM_CODE_OVERRIDES[item['item_id']]
    elif item_class == 12 and item.get('spell_1') in ENCHANT_SPELL_CODES:
        type_code = ENCHANT_SPELL_CODES[item['spell_1']]
    elif item_class == 2:
        type_code = WEAPON_TYPE_CODES.get(subclass, "")
    elif item_class == 4:
        # Rings, trinkets, necks (subclass 0) have only a slot; one without a slot is a toy
        type_code = ARMOR_TYPE_CODES.get(subclass) or slot_code or MISC
    elif item_class == 9:
        type_code = skill_code or RECIPE_BOOK_CODE
    elif item_class == 0 and skill_code and item.get('spell_1') == GENERIC_LEARN_SPELL:
        type_code = skill_code
    elif item_class == 15:
        type_code = _misc_code(item)
    else:
        type_code = ITEM_CLASS_CODES.get(item_class, MISC)
        if isinstance(type_code, dict):
            type_code = type_code.get(subclass, type_code[None])

    return QUALITY_CODES.get(item['quality'], "=q0="), type_code


def format_drop_chance(chance):
    """
    Format drop chance percentage for AtlasLoot display.

    Args:
        chance: float or int from creature_loot_template.Chance

    Returns:
        str: Formatted percentage string (e.g., "100%", "10.5%", "0.62%")
    """
    if chance == 0:
        return ""  # Group loot (pick one from group)
    elif chance == 100:
        return "100%"
    elif chance >= 10:
        return f"{chance:.1f}%"
    elif chance >= 1:
        return f"{chance:.2f}%"
    else:
        return f"{chance:.2f}%"


def get_lua_item_line(line_num, item, item_name=None, icon=""):
    """
    Generate a complete AtlasLoot Lua table entry for an item.

    Args:
        line_num: Line number in the AtlasLoot table
        item: item row as in get_item_codes, with item_name and drop_chance
        item_name: Name as it goes into the Lua string, when it differs from the row's
        icon: Optional icon override (usually empty)

    Returns:
        str: Formatted Lua table entry
    """
    quality_code, type_code = get_item_codes(item)
    item_id, drop_chance = item['item_id'], item['drop_chance']
    item_name = item['item_name'] if item_name is None else item_name
    chance_str = format_drop_chance(drop_chance)

    # Build the Lua line
    # Format: { LineNum, ItemID, Icon, Name, Codes, "", DropChance }
    lua_line = f'    {{ {line_num}, {item_id}, "{icon}", "{quality_code}{item_name}"'

    if type_code:
        lua_line += f', "=ds={type_code}"'
    else:
        lua_line += ', ""'

    lua_line += ', ""'

    # Always include 7th parameter (drop chance), even if empty
    if chance_str:
        lua_line += f', "{chance_str}"'
    else:
        lua_line += ', ""'  # Empty drop chance for group loot items

    lua_line += ' };'

    return lua_line


def get_boss_header_line(line_num, boss_name):
    """
    Generate a boss header line for AtlasLoot table.

    Args:
        line_num: Line number in the AtlasLoot table
        boss_name: Boss name from database

    Returns:
        str: Formatted Lua boss header entry
    """
    return f'    {{ {line_num}, 0, "INV_Box_01", "=q6="..BabbleBoss["{boss_name}"], "" }};'
