-- ACF-259 Profession Racials: +15 skill (effect 1, aura 98) and 20% faster casts of the same profession
-- (effect 2, aura 108, misc value 10 = cast time, base points -21).
-- Family and masks are those of the profession tools (ACF-001). The racials are in no tool's spell group, so both count.
-- The effect 2 mask is effect_spell_class_mask_b_*.
-- Flayer and Better Living Through Chemistry are created in mod-worgoblin [BASE,F-030]_spell.sql, four are stock,
-- and 901206-901211 are our own. All are taught through the race's skill line ([F-259]_skilllineability.sql).

-- Prospecting: family 14, bit 33 (mask_2 = 1), a bit of its own so that the Jeweler's Kits do not change it.
UPDATE `spell` SET
    `spell_class_set` = 14,
    `spell_class_mask_2` = 1
WHERE `id` = 31252;

-- Smelting: family 14, bit 34 (mask_2 = 2), a bit of its own so that the Mining Picks do not change it.
-- All stock Mining recipes, Earth Shatter, Fire Sunder and Enchanted Thorium included. The Portable Forges
-- (91280-91283) carry the same bit in [F-001O]_spell.sql.
UPDATE `spell` SET
    `spell_class_set` = 14,
    `spell_class_mask_2` = 2
WHERE `id` IN (2657, 2658, 2659, 3304, 3307, 3308, 3569, 10097, 10098, 14891, 16153, 22967, 29356,
    29358, 29359, 29360, 29361, 29686, 35750, 35751, 46353, 49252, 49258, 55208, 55211, 70524);

-- Milling: family 14, bit 35 (mask_2 = 4), a bit of its own so that the Writing Tables do not change it.
UPDATE `spell` SET
    `spell_class_set` = 14,
    `spell_class_mask_2` = 4
WHERE `id` = 51005;

-- Flayer (Worgen, Skinning)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 8,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Skinning skill increased by $s1. Reduces skinning time by $s2%.'
WHERE `id` = 68978;

-- Better Living Through Chemistry (Goblin, Alchemy)
UPDATE `spell` SET
    `spell_class_set` = 13,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 2147483648,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Alchemy skill increased by $s1. Reduces craft time for Alchemy recipes by $s2%.'
WHERE `id` = 69045;

-- Cultivation (Tauren, Herbalism)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 2,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Herbalism skill increased by $s1. Reduces gathering time for herbs by $s2%.'
WHERE `id` = 20552;

-- Engineering Specialization (Gnome, Engineering)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 128,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Engineering skill increased by $s1. Reduces craft time for Engineering recipes by $s2%.'
WHERE `id` = 20593;

-- Arcane Affinity (Blood Elf, Enchanting)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 256,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Enchanting skill increased by $s1. Reduces craft time for Enchanting recipes and Disenchanting by $s2%.'
WHERE `id` = 28877;

-- Gemcutting (Draenei, Jewelcrafting)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 512,
    `effect_spell_class_mask_b_2` = 1,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Jewelcrafting skill increased by $s1. Reduces craft time for Jewelcrafting recipes and Prospecting by $s2%.'
WHERE `id` = 28875;

-- Deep Delving (Dwarf, Mining), icon INV_Pick_05
DELETE FROM `spell` WHERE `id` = 901206;
INSERT INTO `spell` SET
    `id` = 901206,
    `attributes` = 80,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 98,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 186,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 4,
    `effect_spell_class_mask_b_2` = 2,
    `spell_icon_id` = 2840,
    `spell_name_enus` = 'Deep Delving',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = 'Racial Passive',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Mining skill increased by $s1. Reduces mining and smelting time by $s2%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0,
    `effect_bonus_multiplier_2` = 1.0,
    `effect_bonus_multiplier_3` = 1.0;

-- Ironworking (Orc, Blacksmithing), icon INV_Hammer_09
DELETE FROM `spell` WHERE `id` = 901207;
INSERT INTO `spell` SET
    `id` = 901207,
    `attributes` = 80,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 98,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 164,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 1,
    `effect_spell_class_mask_b_2` = 0,
    `spell_icon_id` = 1544,
    `spell_name_enus` = 'Ironworking',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = 'Racial Passive',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Blacksmithing skill increased by $s1. Reduces craft time for Blacksmithing recipes by $s2%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0,
    `effect_bonus_multiplier_2` = 1.0,
    `effect_bonus_multiplier_3` = 1.0;

-- Hideworking (Troll, Leatherworking), icon INV_Misc_Pelt_Bear_03
DELETE FROM `spell` WHERE `id` = 901208;
INSERT INTO `spell` SET
    `id` = 901208,
    `attributes` = 80,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 98,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 165,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 16,
    `effect_spell_class_mask_b_2` = 0,
    `spell_icon_id` = 1558,
    `spell_name_enus` = 'Hideworking',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = 'Racial Passive',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Leatherworking skill increased by $s1. Reduces craft time for Leatherworking recipes by $s2%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0,
    `effect_bonus_multiplier_2` = 1.0,
    `effect_bonus_multiplier_3` = 1.0;

-- Gravestitching (Undead, Tailoring), icon INV_Misc_Thread_01
DELETE FROM `spell` WHERE `id` = 901209;
INSERT INTO `spell` SET
    `id` = 901209,
    `attributes` = 80,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 98,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 197,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 32,
    `effect_spell_class_mask_b_2` = 0,
    `spell_icon_id` = 3101,
    `spell_name_enus` = 'Gravestitching',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = 'Racial Passive',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Tailoring skill increased by $s1. Reduces craft time for Tailoring recipes by $s2%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0,
    `effect_bonus_multiplier_2` = 1.0,
    `effect_bonus_multiplier_3` = 1.0;

-- Elder Script (Night Elf, Inscription), icon INV_Scroll_05
DELETE FROM `spell` WHERE `id` = 901210;
INSERT INTO `spell` SET
    `id` = 901210,
    `attributes` = 80,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 98,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 773,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 1024,
    `effect_spell_class_mask_b_2` = 4,
    `spell_icon_id` = 357,
    `spell_name_enus` = 'Elder Script',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = 'Racial Passive',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Inscription skill increased by $s1. Reduces craft time for Inscription recipes and Milling by $s2%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0,
    `effect_bonus_multiplier_2` = 1.0,
    `effect_bonus_multiplier_3` = 1.0;

-- Home Cooking (Human, Cooking), icon INV_Misc_Food_84_RoastClefthoof
DELETE FROM `spell` WHERE `id` = 901211;
INSERT INTO `spell` SET
    `id` = 901211,
    `attributes` = 80,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 98,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 185,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 2048,
    `effect_spell_class_mask_b_2` = 0,
    `spell_icon_id` = 3162,
    `spell_name_enus` = 'Home Cooking',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = 'Racial Passive',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Cooking skill increased by $s1. Reduces craft time for Cooking recipes by $s2%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0,
    `effect_bonus_multiplier_2` = 1.0,
    `effect_bonus_multiplier_3` = 1.0;
