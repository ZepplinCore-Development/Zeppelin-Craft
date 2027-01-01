-- F-001N: First Aid - bandage craft times, family masks and the four Bandage Shears buffs (91284-91287)
-- Family 14 masks: 64 (0x40) = bandage recipes, 16384 (0x4000) = bandage heals.
-- Two masks, so the cast time effect never touches the channel and the heal effect never touches the recipe.

-- Bandage crafts take 5 to 10 seconds, rising with the cloth
-- Stock is cast_time_index 16 (1.5 sec) on all of them.
-- SpellCastTimes: 6 = 5 sec, 171 = 6, 32 = 7, 170 = 8, 204 = 9, 7 = 10 (all flat, no per-level change)

-- 5 sec: Linen, Heavy Linen
UPDATE `spell` SET `cast_time_index` = 6, `spell_class_set` = 14, `spell_class_mask_1` = 64 WHERE `id` IN (3275, 3276);

-- 6 sec: Wool, Heavy Wool
UPDATE `spell` SET `cast_time_index` = 171, `spell_class_set` = 14, `spell_class_mask_1` = 64 WHERE `id` IN (3277, 3278);

-- 7 sec: Silk, Heavy Silk, Mageweave
UPDATE `spell` SET `cast_time_index` = 32, `spell_class_set` = 14, `spell_class_mask_1` = 64 WHERE `id` IN (7928, 7929, 10840);

-- 8 sec: Heavy Mageweave, Runecloth, Heavy Runecloth
UPDATE `spell` SET `cast_time_index` = 170, `spell_class_set` = 14, `spell_class_mask_1` = 64 WHERE `id` IN (10841, 18629, 18630);

-- 9 sec: Netherweave, Heavy Netherweave
UPDATE `spell` SET `cast_time_index` = 204, `spell_class_set` = 14, `spell_class_mask_1` = 64 WHERE `id` IN (27032, 27033);

-- 10 sec: Frostweave, Heavy Frostweave
UPDATE `spell` SET `cast_time_index` = 7, `spell_class_set` = 14, `spell_class_mask_1` = 64 WHERE `id` IN (45545, 45546);

-- Bandage heals, one tick per second: every bandage item, battleground ones included
UPDATE `spell` SET `spell_class_set` = 14, `spell_class_mask_1` = 16384 WHERE `id` IN (
    746, 1159,            -- Linen, Heavy Linen
    3267, 3268,           -- Wool, Heavy Wool
    7926, 7927,           -- Silk, Heavy Silk
    10838, 10839,         -- Mageweave, Heavy Mageweave
    18608, 18610,         -- Runecloth, Heavy Runecloth
    23567, 23568, 23569,  -- Warsong Gulch
    23696,                -- Alterac Valley
    24412, 24413, 24414,  -- Arathi Basin
    27030, 27031,         -- Netherweave, Heavy Netherweave
    45543, 45544,         -- Frostweave, Heavy Frostweave
    51803, 51827          -- Dense, Thick Frostweave
);

-- Bandage Shears buffs
-- Effect 1: aura 108, misc 10 (cast time) on the recipes. Effect 2: aura 108, misc 3 (effect 1 value) on the heals.

DELETE FROM `spell` WHERE `id` = 91284;
INSERT INTO `spell` SET
    `id` = 91284,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `stack_amount` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -16,
    `effect_base_points_2` = 9,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 3,
    `effect_spell_class_mask_a_1` = 64,
    `effect_spell_class_mask_b_1` = 16384,
    `spell_icon_id` = 104,
    `spell_name_enus` = 'Journeyman Bandage Shears',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for bandages by $s1%. Increases the healing of your bandages by $s2%. Does not stack with other Bandage Shears effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

DELETE FROM `spell` WHERE `id` = 91285;
INSERT INTO `spell` SET
    `id` = 91285,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `stack_amount` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -31,
    `effect_base_points_2` = 19,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 3,
    `effect_spell_class_mask_a_1` = 64,
    `effect_spell_class_mask_b_1` = 16384,
    `spell_icon_id` = 104,
    `spell_name_enus` = 'Artisan Bandage Shears',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for bandages by $s1%. Increases the healing of your bandages by $s2%. Does not stack with other Bandage Shears effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

DELETE FROM `spell` WHERE `id` = 91286;
INSERT INTO `spell` SET
    `id` = 91286,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `stack_amount` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -46,
    `effect_base_points_2` = 29,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 3,
    `effect_spell_class_mask_a_1` = 64,
    `effect_spell_class_mask_b_1` = 16384,
    `spell_icon_id` = 104,
    `spell_name_enus` = 'Master Bandage Shears',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for bandages by $s1%. Increases the healing of your bandages by $s2%. Does not stack with other Bandage Shears effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

DELETE FROM `spell` WHERE `id` = 91287;
INSERT INTO `spell` SET
    `id` = 91287,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `stack_amount` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -61,
    `effect_base_points_2` = 39,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 3,
    `effect_spell_class_mask_a_1` = 64,
    `effect_spell_class_mask_b_1` = 16384,
    `spell_icon_id` = 104,
    `spell_name_enus` = 'Grand Master Bandage Shears',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for bandages by $s1%. Increases the healing of your bandages by $s2%. Does not stack with other Bandage Shears effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;
