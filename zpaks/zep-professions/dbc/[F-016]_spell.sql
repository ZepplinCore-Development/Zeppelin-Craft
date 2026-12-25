-- [F-016] zep-professions: Warbanners
-- Spell block 901020-901050:
--   901020          Rally Fatigue (shared by every banner)
--   901021-901025   level 60 banners (Haste, Might, Last Stand, Resilience, Versatility)
--   901026-901030   level 70 banners (same order)
--   901031-901035   level 80 banners (same order)
--   901036-901050   Tailoring crafts (same order as the banners)
-- Pattern: a banner is a 3 s raid-area aura (target 56, 100 yd, 30 s) that excludes caster and targets
-- with Rally Fatigue. zz_[F-016]_warbanners.sql links Rally Fatigue to every target it hits
-- (spell_linked_spell type 1), so a fatigued member is skipped and their debuff is not refreshed.

-- Rally Fatigue (from 57723 Exhaustion: survives death, cannot be cancelled or dispelled)
DELETE FROM `spell` WHERE `id` = 901020;
INSERT INTO `spell` SET
    `id` = 901020,
    `attributes` = 603979776,
    `attributes_ex_1` = 131208,
    `attributes_ex_2` = 4,
    `attributes_ex_3` = 1073741824,
    `attributes_ex_4` = 132,
    `attributes_ex_5` = 4,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 6,
    `range_index` = 13,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_implicit_target_a_1` = 25,
    `effect_apply_aura_name_1` = 4,
    `spell_icon_id` = 5834,
    `spell_priority` = 50,
    `spell_name_enus` = 'Rally Fatigue',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712172,
    `spell_desc_enus` = 'Cannot use or benefit from Warbanners.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Cannot use or benefit from Warbanners.',
    `spell_tooltip_flags` = 16712190,
    `effect_damage_multiplier_1` = 1,
    `effect_damage_multiplier_2` = 1,
    `effect_damage_multiplier_3` = 1,
    `school_mask` = 1;

-- Warbanner of Haste, level 80: melee + ranged (aura 192) and casting speed (aura 65)
DELETE FROM `spell` WHERE `id` = 901031;
INSERT INTO `spell` SET
    `id` = 901031,
    `attributes` = 262144,
    `excluded_caster_aura_spell` = 901020,
    `excluded_target_aura_spell` = 901020,
    `cast_time_index` = 14,
    `interrupt_flags` = 15,
    `proc_chance` = 101,
    `duration_index` = 9,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_2` = 6,
    `effect_die_sides_1` = 1,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 29,
    `effect_base_points_2` = 29,
    `effect_implicit_target_a_1` = 56,
    `effect_implicit_target_a_2` = 56,
    `effect_radius_index_1` = 12,
    `effect_radius_index_2` = 12,
    `effect_apply_aura_name_1` = 192,
    `effect_apply_aura_name_2` = 65,
    `spell_visual_1` = 90210,
    `spell_icon_id` = 5834,
    `spell_name_enus` = 'Warbanner of Haste',
    `spell_name_flags` = 16712190,
    `spell_subtext_flags` = 16712172,
    `spell_desc_enus` = 'Plant a warbanner that increases the melee, ranged, and spell casting speed of all party and raid members within $a1 yards by $s1% for $d.\r\n\r\nThose affected gain Rally Fatigue and cannot use or benefit from another Warbanner for $901020d.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Melee, ranged, and spell casting speed increased by $s1%.',
    `spell_tooltip_flags` = 16712190,
    `start_recovery_category` = 133,
    `start_recovery_time` = 1500,
    `effect_damage_multiplier_1` = 1,
    `effect_damage_multiplier_2` = 1,
    `effect_damage_multiplier_3` = 1,
    `school_mask` = 1;
