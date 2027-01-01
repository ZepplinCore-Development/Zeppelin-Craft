-- F-001K: Writing Tables (Inscription) - spells

-- Inscription Tool buff spells
DELETE FROM `spell` WHERE `id` = 91248;

INSERT INTO `spell` SET
    `id` = 91248,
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
    `effect_die_sides_1` = 1,
    `effect_base_points_1` = -16,
    `effect_implicit_target_a_1` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_spell_class_mask_a_1` = 1024,
    `spell_icon_id` = 4664,
    `spell_name_enus` = 'Journeyman Writing Table',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for Inscription recipes by $s1%. Grants a 10% chance to yield bonus pigments when milling.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 1024,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

DELETE FROM `spell` WHERE `id` = 91249;

INSERT INTO `spell` SET
    `id` = 91249,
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
    `effect_die_sides_1` = 1,
    `effect_base_points_1` = -31,
    `effect_implicit_target_a_1` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_spell_class_mask_a_1` = 1024,
    `spell_icon_id` = 4664,
    `spell_name_enus` = 'Artisan Writing Table',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for Inscription recipes by $s1%. Grants a 20% chance to yield bonus pigments when milling.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 1024,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

DELETE FROM `spell` WHERE `id` = 91250;

INSERT INTO `spell` SET
    `id` = 91250,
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
    `effect_die_sides_1` = 1,
    `effect_base_points_1` = -46,
    `effect_implicit_target_a_1` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_spell_class_mask_a_1` = 1024,
    `spell_icon_id` = 4664,
    `spell_name_enus` = 'Master Writing Table',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for Inscription recipes by $s1%. Grants a 30% chance to yield bonus pigments when milling.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 1024,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

DELETE FROM `spell` WHERE `id` = 91251;

INSERT INTO `spell` SET
    `id` = 91251,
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
    `effect_die_sides_1` = 1,
    `effect_base_points_1` = -61,
    `effect_implicit_target_a_1` = 1,
    `effect_apply_aura_name_1` = 108,
    `effect_misc_value_a_1` = 10,
    `effect_spell_class_mask_a_1` = 1024,
    `spell_icon_id` = 4664,
    `spell_name_enus` = 'Grand Master Writing Table',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'Reduces craft time for Inscription recipes by $s1%. Grants a 40% chance to yield bonus pigments when milling.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 1024,
    `effect_damage_multiplier_1` = 1.0,
    `effect_damage_multiplier_2` = 1.0,
    `effect_damage_multiplier_3` = 1.0,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1.0;

-- Recipe tag: stock recipes of the skill line get the spell family, or the tool has nothing to act on.
-- Custom recipes (80000+) set family and mask in their own INSERT.
-- Inscription crafting spells (skill_line 773) -> spell_class_set=14, spell_class_mask_1 bit 11
-- effect_1 = 157 (Create Item 2): tarots, Darkmoon cards, Rituals of the New Moon, and both
-- Inscription Research spells (61177, 61288)
UPDATE spell s JOIN skilllineability sla ON s.ID = sla.spell_id
  SET s.spell_class_set = 14, s.spell_class_mask_1 = s.spell_class_mask_1 | 1024
  WHERE sla.skill_line = 773 AND s.effect_1 IN (24, 157) AND s.spell_class_set = 0;
