-- F-001D: Skinning Knives - spells

-- =====================================================
-- SKINNING KNIVES (91240-91243)
-- Extra yield (loot conditions) + cast time reduction (aura 108) + Skinning skill (aura 30, skill 393)
-- SpellFamilyName: 14, SpellFamilyFlags: 0x00000008 (8) = Skinning
-- =====================================================
-- Journeyman Skinning Knife buff (15% reduction, 10% yield, +5 skill)
DELETE FROM `spell` WHERE `id` = 91240;

INSERT INTO `spell` SET
    `id` = 91240,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -16,
    `effect_base_points_2` = 4,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 30,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 393,
    `effect_spell_class_mask_a_1` = 8,
    `spell_icon_id` = 1524,
    `spell_name_enus` = 'Journeyman Skinning Knife',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = '',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Increases Skinning by $s2. Gives a 10% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Increases Skinning by $s2. Gives a 10% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 8,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

-- Artisan Skinning Knife buff (30% reduction, 20% yield, +15 skill)
DELETE FROM `spell` WHERE `id` = 91241;

INSERT INTO `spell` SET
    `id` = 91241,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -31,
    `effect_base_points_2` = 14,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 30,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 393,
    `effect_spell_class_mask_a_1` = 8,
    `spell_icon_id` = 1524,
    `spell_name_enus` = 'Artisan Skinning Knife',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = '',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Increases Skinning by $s2. Gives a 20% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Increases Skinning by $s2. Gives a 20% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 8,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

-- Master Skinning Knife buff (45% reduction, 30% yield, +20 skill)
DELETE FROM `spell` WHERE `id` = 91242;

INSERT INTO `spell` SET
    `id` = 91242,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -46,
    `effect_base_points_2` = 19,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 30,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 393,
    `effect_spell_class_mask_a_1` = 8,
    `spell_icon_id` = 1524,
    `spell_name_enus` = 'Master Skinning Knife',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = '',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Increases Skinning by $s2. Gives a 30% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Increases Skinning by $s2. Gives a 30% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 8,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

-- Grand Master Skinning Knife buff (60% reduction, 40% yield, +25 skill)
DELETE FROM `spell` WHERE `id` = 91243;

INSERT INTO `spell` SET
    `id` = 91243,
    `attributes` = 128,
    `attributes_ex_1` = 268437504,
    `cast_time_index` = 1,
    `proc_flags` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = -61,
    `effect_base_points_2` = 24,
    `effect_implicit_target_a_1` = 1,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_apply_aura_name_2` = 30,
    `effect_misc_value_a_1` = 10,
    `effect_misc_value_a_2` = 393,
    `effect_spell_class_mask_a_1` = 8,
    `spell_icon_id` = 1524,
    `spell_name_enus` = 'Grand Master Skinning Knife',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = '',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Increases Skinning by $s2. Gives a 40% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Increases Skinning by $s2. Gives a 40% chance to find extra hides when skinning. Reduces skinning time by $s1%. Does not stack with other Skinning Knife effects.',
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 8,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

-- Skinning ranks: SpellFamily 14, mask 8 (so the knives' and Flayer's cast time mods hit them)
-- and a flat 2.0 s base cast (index 5). Flayer is a flat -1.0 s, so a 1.0 s base made it instant (ACI-649).
-- Not index 11: it loses 0.1 s per level down to 1.0 s. The server ignores that part, but the client counts
-- skill / 5 as the level, so from skill 50 a Worgen's own client got 0 s and skipped the cast animation.
UPDATE spell SET spell_class_set = 14, spell_class_mask_1 = 8, cast_time_index = 5 WHERE ID IN (8613, 8617, 8618, 10768, 32678, 50305);

-- The Worgen racial Flayer (68978) is retargeted onto this family in [F-259]_spell.sql.
