-- [F-090] zep-professions: level 60 drums
-- Spell block 901051-901059:
--   901051          Drums of Battle (party buff)
--   901052-901055   reserved: War, Speed, Restoration, Panic
-- Pattern: a copy of the stock TBC drum spell (35474-35478) with level 60 numbers. The 2 min shared cooldown
-- is on the item (spellcategory 24), and stock spell scripts are bound in the drum's world SQL file.

-- Drums of Battle, level 60 (from 35476): 50 haste rating = 5% at level 60
DELETE FROM `spell` WHERE `id` = 901051;
INSERT INTO `spell` SET
    `id` = 901051,
    `dispel` = 1,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `base_level` = 60,
    `duration_index` = 9,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_die_sides_1` = 1,
    `effect_base_points_1` = 49,
    `effect_implicit_target_a_1` = 22,
    `effect_implicit_target_a_2` = 18,
    `effect_implicit_target_b_1` = 33,
    `effect_radius_index_1` = 23,
    `effect_apply_aura_name_1` = 189,
    `effect_misc_value_a_1` = 917504,
    `spell_visual_1` = 8326,
    `spell_icon_id` = 5835,
    `spell_name_enus` = 'Drums of Battle',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712172,
    `spell_desc_enus` = 'Increases haste rating on nearby party members by $s1.  Lasts $d.  Cannot affect targets level 80 or higher.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Haste rating increased by $s1.',
    `spell_tooltip_flags` = 16712190,
    `start_recovery_category` = 133,
    `start_recovery_time` = 1500,
    `prevention_type` = 1,
    `effect_damage_multiplier_1` = 1,
    `effect_damage_multiplier_2` = 1,
    `effect_damage_multiplier_3` = 1,
    `school_mask` = 1,
    `effect_bonus_multiplier_1` = 1;

-- Craft: Drums of Battle (stock Drums of Forgotten Kings craft, reused)
UPDATE `spell` SET
    `spell_name_enus` = 'Drums of Battle',
    `reagent_1` = 57801, `reagent_count_1` = 8,  -- Ancient Dragonscale
    `reagent_2` = 8170,  `reagent_count_2` = 40, -- Rugged Leather
    `reagent_3` = 12810, `reagent_count_3` = 8,  -- Enchanted Leather
    `reagent_4` = 14341, `reagent_count_4` = 4,  -- Rune Thread
    `effect_item_type_1` = 57601,
    `spell_subtext_flags` = 16712190,
    `spell_desc_flags` = 16712190,
    `spell_tooltip_flags` = 16712190,
    `spell_class_set` = 14,
    `spell_class_mask_1` = 16
WHERE `id` = 69386;
