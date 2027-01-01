-- [F-014] Mage Tuning: spell
-- Conjure Water per-level scaling (moved from [F-078]_spell.sql)

UPDATE `spell` SET `max_level` = 5, `base_level` = 1, `spell_level` = 1, `effect_real_points_per_level_1` = '4.0000000000000000', `effect_base_points_1` = 3, `spell_tooltip_flags` = 16712190 WHERE `id` = 5504;
UPDATE `spell` SET `max_level` = 9, `base_level` = 5, `spell_level` = 5, `effect_real_points_per_level_1` = '4.0000000000000000', `effect_base_points_1` = 3, `spell_tooltip_flags` = 16712190 WHERE `id` = 5505;
UPDATE `spell` SET `max_level` = 19, `base_level` = 15, `spell_level` = 15, `effect_real_points_per_level_1` = '4.0000000000000000', `effect_base_points_1` = 3, `spell_tooltip_flags` = 16712190 WHERE `id` = 5506;
UPDATE `spell` SET `max_level` = 29, `base_level` = 25, `spell_level` = 25, `effect_real_points_per_level_1` = '4.0000000000000000', `effect_base_points_1` = 3, `spell_tooltip_flags` = 16712190 WHERE `id` = 6127;

-- I-186 compliance: keep "Conjure Arcane Ward" spells (91058-91066) pointing at
-- the renumbered Arcane Ward items. The 9 items moved 902100-902108 → 58400-58408
-- in zpaks/zep-legacy/sql/zz_arcane_ward_[F-014].sql; the spells use
-- SPELL_EFFECT_CREATE_ITEM (effect_1 = 24) with effect_item_type_1 = item id.

-- Conjure Arcane Ward (91058-91066): full definitions relocated here from
-- zpaks/zep-legacy/dbc/[BASE,F-044]_spell.sql (base import) so this feature solely
-- owns them; effect_item_type_1 points at the I-186 renumbered items 58400-58408.
-- Kept as full-column INSERTs (verbatim from the import, item id patched).
DELETE FROM `spell` WHERE `id` = 91058;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91058, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 1, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58400, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 1', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91059;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91059, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 10, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58401, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 2', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91060;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91060, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 20, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58402, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 3', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91061;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91061, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 30, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58403, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 4', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91062;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91062, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 40, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58404, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 5', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91063;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91063, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 50, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58405, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 6', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91064;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91064, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 60, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58406, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 7', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91065;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91065, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 70, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58407, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 8', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);
DELETE FROM `spell` WHERE `id` = 91066;
INSERT INTO `spell` (`id`, `category`, `dispel`, `mechanic`, `attributes`, `attributes_ex_1`, `attributes_ex_2`, `attributes_ex_3`, `attributes_ex_4`, `attributes_ex_5`, `attributes_ex_6`, `attributes_ex_7`, `stances`, `unk_1`, `excluded_stances`, `unk_2`, `targets`, `target_creature_type`, `spell_focus_object`, `facing_caster_flags`, `caster_aura_state`, `target_aura_state`, `excluded_caster_aura_state`, `excluded_target_aura_state`, `caster_aura_spell`, `target_aura_spell`, `excluded_caster_aura_spell`, `excluded_target_aura_spell`, `cast_time_index`, `recovery_time`, `category_recovery_time`, `interrupt_flags`, `aura_interrupt_flags`, `channel_interrupt_flags`, `proc_flags`, `proc_chance`, `proc_charges`, `max_level`, `base_level`, `spell_level`, `duration_index`, `power_type`, `power_cost`, `power_cost_per_level`, `power_per_second`, `power_per_second_per_level`, `range_index`, `speed`, `modal_next_spell`, `stack_amount`, `totem_1`, `totem_2`, `reagent_1`, `reagent_2`, `reagent_3`, `reagent_4`, `reagent_5`, `reagent_6`, `reagent_7`, `reagent_8`, `reagent_count_1`, `reagent_count_2`, `reagent_count_3`, `reagent_count_4`, `reagent_count_5`, `reagent_count_6`, `reagent_count_7`, `reagent_count_8`, `equipped_item_class`, `equipped_item_subclass_mask`, `equipped_item_inventorytype_mask`, `effect_1`, `effect_2`, `effect_3`, `effect_die_sides_1`, `effect_die_sides_2`, `effect_die_sides_3`, `effect_real_points_per_level_1`, `effect_real_points_per_level_2`, `effect_real_points_per_level_3`, `effect_base_points_1`, `effect_base_points_2`, `effect_base_points_3`, `effect_mechanic_1`, `effect_mechanic_2`, `effect_mechanic_3`, `effect_implicit_target_a_1`, `effect_implicit_target_a_2`, `effect_implicit_target_a_3`, `effect_implicit_target_b_1`, `effect_implicit_target_b_2`, `effect_implicit_target_b_3`, `effect_radius_index_1`, `effect_radius_index_2`, `effect_radius_index_3`, `effect_apply_aura_name_1`, `effect_apply_aura_name_2`, `effect_apply_aura_name_3`, `effect_amplitude_1`, `effect_amplitude_2`, `effect_amplitude_3`, `effect_multiple_value_1`, `effect_multiple_value_2`, `effect_multiple_value_3`, `effect_chain_target_1`, `effect_chain_target_2`, `effect_chain_target_3`, `effect_item_type_1`, `effect_item_type_2`, `effect_item_type_3`, `effect_misc_value_a_1`, `effect_misc_value_a_2`, `effect_misc_value_a_3`, `effect_misc_value_b_1`, `effect_misc_value_b_2`, `effect_misc_value_b_3`, `effect_trigger_spell_1`, `effect_trigger_spell_2`, `effect_trigger_spell_3`, `effect_points_per_combo_point_1`, `effect_points_per_combo_point_2`, `effect_points_per_combo_point_3`, `effect_spell_class_mask_a_1`, `effect_spell_class_mask_a_2`, `effect_spell_class_mask_a_3`, `effect_spell_class_mask_b_1`, `effect_spell_class_mask_b_2`, `effect_spell_class_mask_b_3`, `effect_spell_class_mask_c_1`, `effect_spell_class_mask_c_2`, `effect_spell_class_mask_c_3`, `spell_visual_1`, `spell_visual_2`, `spell_icon_id`, `active_icon_id`, `spell_priority`, `spell_name_enus`, `spell_name_flags`, `spell_subtext_enus`, `spell_subtext_flags`, `spell_desc_enus`, `spell_desc_flags`, `spell_tooltip_enus`, `spell_tooltip_flags`, `power_cost_percentage`, `start_recovery_category`, `start_recovery_time`, `maximum_target_level`, `spell_class_set`, `spell_class_mask_1`, `spell_class_mask_2`, `spell_class_mask_3`, `max_affected_targets`, `damage_class`, `prevention_type`, `stance_bar_order`, `effect_damage_multiplier_1`, `effect_damage_multiplier_2`, `effect_damage_multiplier_3`, `min_faction_id`, `min_reputation`, `req_aura_vision`, `totem_category_1`, `totem_category_2`, `area_group_id`, `school_mask`, `rune_cost_id`, `spell_missile_id`, `power_display_id`, `effect_bonus_multiplier_1`, `effect_bonus_multiplier_2`, `effect_bonus_multiplier_3`, `spell_desc_variable_id`, `spell_difficulty_id`) VALUES (91066, 0, 0, 0, 65536, 131072, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 14, 0, 0, 15, 0, 0, 0, 101, 0, 80, 80, 1, 0, 0, 0, 0, 0, 0, 1, '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, 24, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 58408, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0, 0, 0, 0, 0, 0, 0, 0, 563, 0, 5461, 5461, 0, 'Conjure Arcane Ward', 16712190, 'Rank 9', 16712190, 'Conjures an Arcane Ward, you can only have one.', 16712190, '', 16712190, 40, 133, 1500, 0, 3, 0, 0, 0, 0, 1, 1, 0, '1.0000000000000000', '1.0000000000000000', '1.0000000000000000', 0, 0, 0, 0, 0, 0, 64, 0, 0, 0, '0E-16', '0E-16', '0E-16', 0, 0);

-- ============================================================
-- F-014 Mage Tuning: Frost Armor ranks 1-9 & Glyph of Mana Shield (relocated)
-- Relocated from zep-legacy/dbc/[BASE,F-044]_spell.sql (stock-spell UPDATEs, idempotent).
-- ============================================================
-- Frost Armor gives no threat of its own: effect 3 (MOD_THREAT) is 0 on every rank and only
-- exists for Glyph of Ice Armor (56384, effect 2) to raise. Ranks 1-3 relocated from zep-legacy.
UPDATE `spell` SET `effect_3` = 6, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 168;
UPDATE `spell` SET `effect_3` = 6, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 7300;
UPDATE `spell` SET `effect_3` = 6, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 7301;
UPDATE `spell` SET `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `effect_trigger_spell_2` = 6136, `spell_visual_1` = 124, `spell_name_enus` = 'Frost Armor', `spell_subtext_enus` = 'Rank 4', `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 7302;
UPDATE `spell` SET `base_level` = 20, `spell_level` = 20, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `effect_trigger_spell_2` = 6136, `spell_visual_1` = 124, `spell_name_enus` = 'Frost Armor', `spell_subtext_enus` = 'Rank 5', `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 7320;
UPDATE `spell` SET `base_level` = 20, `spell_level` = 20, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `effect_trigger_spell_2` = 6136, `spell_visual_1` = 124, `spell_name_enus` = 'Frost Armor', `spell_subtext_enus` = 'Rank 6', `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 10219;
UPDATE `spell` SET `base_level` = 20, `spell_level` = 20, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `effect_trigger_spell_2` = 6136, `spell_visual_1` = 124, `spell_name_enus` = 'Frost Armor', `spell_subtext_enus` = 'Rank 7', `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 10220;
UPDATE `spell` SET `base_level` = 20, `spell_level` = 20, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `effect_trigger_spell_2` = 6136, `spell_visual_1` = 124, `spell_name_enus` = 'Frost Armor', `spell_subtext_enus` = 'Rank 8', `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 27124;
UPDATE `spell` SET `base_level` = 20, `spell_level` = 20, `effect_die_sides_3` = 0, `effect_base_points_3` = 0, `effect_implicit_target_a_3` = 1, `effect_apply_aura_name_3` = 10, `effect_misc_value_a_3` = 127, `effect_trigger_spell_2` = 6136, `spell_visual_1` = 124, `spell_name_enus` = 'Frost Armor', `spell_subtext_enus` = 'Rank 9', `spell_desc_enus` = 'Increases Armor by $m1.  If an enemy strikes the caster, they may have their movement slowed by $6136s1% and the time between their attacks increased by $6136s2% for $6136d.  Only one type of Armor spell can be active on the Mage at any time.  Lasts $d.', `spell_tooltip_enus` = 'Increases Armor by $s1 and may slow attackers.' WHERE `id` = 43008;
UPDATE `spell` SET `effect_2` = 6, `effect_die_sides_2` = 1, `effect_base_points_1` = 99, `effect_base_points_2` = -6, `effect_implicit_target_a_2` = 1, `effect_apply_aura_name_1` = 108, `effect_apply_aura_name_2` = 107, `effect_misc_value_a_1` = 3, `effect_misc_value_a_2` = 23, `effect_spell_class_mask_a_1` = 32768, `effect_spell_class_mask_a_2` = 0, `effect_spell_class_mask_a_3` = 0, `effect_spell_class_mask_b_1` = 32768, `spell_name_enus` = 'Glyph of Mana Shield', `spell_subtext_flags` = 16712190, `spell_desc_enus` = 'Increases damage absorbed by Mana Shield by $57925s1% but further reduces damage dealt by the Mage by $57925s2% while active.', `spell_tooltip_flags` = 16712190, `effect_bonus_multiplier_2` = '0E-16' WHERE `id` = 57925;
UPDATE `spell` SET `spell_name_enus` = 'Glyph of Mana Shield', `spell_subtext_flags` = 16712190, `spell_desc_enus` = 'Increases damage absorbed by Mana Shield by $57925s1% but further reduces damage dealt by the Mage by $57925s2% while active.', `spell_tooltip_flags` = 16712190 WHERE `id` = 58241;
UPDATE `spell` SET `spell_name_enus` = 'Glyph of Mana Shield', `spell_subtext_flags` = 16712190, `spell_desc_flags` = 16712190, `spell_tooltip_flags` = 16712190 WHERE `id` = 58308;

-- ============================================================
-- F-014 Mage Tuning: Foundation talent / glyph / Mana Shield edits
-- RECOVERED from Scripts/Patch Builder/Updates/update_spell.sql at git 90d5823a^
-- (file deleted by 90d5823a "remove redundant Scripts, F-074" without zpak
--  migration; edits were live-only and would revert on the next dbc rebuild).
-- Translated from the pre-migration schema to current columns; verified
-- already-applied in live DBC on 2026-06-18, so re-apply is idempotent.
-- ============================================================
-- Arcane Fortitude
UPDATE `spell` SET
  `effect_2` = 6,
  `effect_3` = 6,
  `effect_die_sides_2` = 1,
  `effect_die_sides_3` = 1,
  `effect_base_points_1` = 199,
  `effect_base_points_2` = 1,
  `effect_base_points_3` = -3,
  `effect_implicit_target_a_2` = 1,
  `effect_implicit_target_a_3` = 1,
  `effect_apply_aura_name_1` = 107,
  `effect_apply_aura_name_2` = 107,
  `effect_apply_aura_name_3` = 107,
  `effect_misc_value_a_1` = 3,
  `effect_misc_value_a_2` = 12,
  `effect_misc_value_a_3` = 23,
  `effect_misc_value_b_1` = 0,
  `effect_spell_class_mask_a_3` = 1073741824,
  `effect_spell_class_mask_b_3` = 1073741824,
  `effect_spell_class_mask_c_3` = 1073741824,
  `spell_icon_id` = 5461,
  `active_icon_id` = 5461,
  `spell_desc_enus` = 'Empowers your Arcane Ward, Increasing the armor gained by an additional $s1% of your Intellect. Increases dodge bonus by $s2% and further reduces damage dealt by $s3%.',
  `spell_tooltip_flags` = 16712190,
  `spell_class_set` = 3
WHERE `id` = 28574;
UPDATE `spell` SET
  `effect_2` = 6,
  `effect_3` = 6,
  `effect_die_sides_2` = 1,
  `effect_die_sides_3` = 1,
  `effect_base_points_1` = 399,
  `effect_base_points_2` = 3,
  `effect_base_points_3` = -5,
  `effect_implicit_target_a_2` = 1,
  `effect_implicit_target_a_3` = 1,
  `effect_apply_aura_name_1` = 107,
  `effect_apply_aura_name_2` = 107,
  `effect_apply_aura_name_3` = 107,
  `effect_misc_value_a_1` = 3,
  `effect_misc_value_a_2` = 12,
  `effect_misc_value_a_3` = 23,
  `effect_misc_value_b_1` = 0,
  `effect_spell_class_mask_a_3` = 1073741824,
  `effect_spell_class_mask_b_3` = 1073741824,
  `effect_spell_class_mask_c_3` = 1073741824,
  `spell_icon_id` = 5461,
  `active_icon_id` = 5461,
  `spell_desc_enus` = 'Empowers your Arcane Ward, Increasing the armor gained by an additional $s1% of your Intellect. Increases dodge bonus by $s2% and further reduces damage dealt by $s3%.',
  `spell_tooltip_flags` = 16712190,
  `spell_class_set` = 3
WHERE `id` = 54658;
UPDATE `spell` SET
  `effect_2` = 6,
  `effect_3` = 6,
  `effect_die_sides_2` = 1,
  `effect_die_sides_3` = 1,
  `effect_base_points_1` = 599,
  `effect_base_points_2` = 4,
  `effect_base_points_3` = -6,
  `effect_implicit_target_a_2` = 1,
  `effect_implicit_target_a_3` = 1,
  `effect_apply_aura_name_1` = 107,
  `effect_apply_aura_name_2` = 107,
  `effect_apply_aura_name_3` = 107,
  `effect_misc_value_a_1` = 3,
  `effect_misc_value_a_2` = 12,
  `effect_misc_value_a_3` = 23,
  `effect_misc_value_b_1` = 0,
  `effect_spell_class_mask_a_3` = 1073741824,
  `effect_spell_class_mask_b_3` = 1073741824,
  `effect_spell_class_mask_c_3` = 1073741824,
  `spell_icon_id` = 5461,
  `active_icon_id` = 5461,
  `spell_desc_enus` = 'Empowers your Arcane Ward, Increasing the armor gained by an additional $s1% of your Intellect. Increases dodge bonus by $s2% and further reduces damage dealt by $s3%.',
  `spell_tooltip_flags` = 16712190,
  `spell_class_set` = 3
WHERE `id` = 54659;

-- Frost Warding
UPDATE `spell` SET
  `effect_base_points_1` = 49,
  `spell_desc_enus` = 'Increases the armor and resistances given by your Frost Armor spell by $s1%.  In addition, gives your Frost Ward and Fire Ward a $s2% chance to negate the warded damage spell and restore mana equal to the damage caused.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 11189;
UPDATE `spell` SET
  `effect_base_points_1` = 99,
  `spell_desc_enus` = 'Increases the armor and resistances given by your Frost Armor spell by $s1%.  In addition, gives your Frost Ward and Fire Ward a $s2% chance to negate the warded damage spell and restore mana equal to the damage caused.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 28332;

-- Arcane Shielding
UPDATE `spell` SET
  `effect_base_points_1` = -31,
  `spell_tooltip_flags` = 16712190
WHERE `id` = 11252;
UPDATE `spell` SET
  `effect_base_points_1` = -61,
  `spell_tooltip_flags` = 16712190
WHERE `id` = 12605;

-- Student of the Mind
UPDATE `spell` SET
  `effect_2` = 6,
  `effect_die_sides_2` = 1,
  `effect_base_points_1` = 4,
  `effect_base_points_2` = -3,
  `effect_implicit_target_a_2` = 1,
  `effect_apply_aura_name_2` = 197,
  `effect_spell_class_mask_a_3` = 536870912,
  `spell_desc_enus` = 'Increases your total Spirit by $s1% and reduces your chance of being critically hit by $s2%',
  `spell_tooltip_flags` = 16712190,
  `spell_class_set` = 3
WHERE `id` = 44397;
UPDATE `spell` SET
  `effect_2` = 6,
  `effect_die_sides_2` = 1,
  `effect_base_points_2` = -5,
  `effect_implicit_target_a_2` = 1,
  `effect_apply_aura_name_2` = 197,
  `spell_desc_enus` = 'Increases your total Spirit by $s1% and reduces your chance of being critically hit by $s2%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 44398;
UPDATE `spell` SET
  `effect_2` = 6,
  `effect_die_sides_2` = 1,
  `effect_base_points_2` = -7,
  `effect_implicit_target_a_2` = 1,
  `effect_apply_aura_name_2` = 197,
  `spell_desc_enus` = 'Increases your total Spirit by $s1% and reduces your chance of being critically hit by $s2%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 44399;

-- Magic Attunement (talent)
UPDATE `spell` SET
  `effect_base_points_1` = 9,
  `effect_apply_aura_name_1` = 107,
  `effect_spell_class_mask_a_1` = 0,
  `effect_spell_class_mask_a_3` = 536870912,
  `spell_desc_enus` = 'Increases the range of your Arcane spells by $s2 yards and the mana restored by your Magical Attunement by $s1%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 11247;
UPDATE `spell` SET
  `effect_base_points_1` = 19,
  `effect_apply_aura_name_1` = 107,
  `effect_spell_class_mask_a_1` = 0,
  `effect_spell_class_mask_a_3` = 536870912,
  `spell_desc_enus` = 'Increases the range of your Arcane spells by $s2 yards and the mana restored by your Magical Attunement by $s1%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 12606;

-- Prismatic Cloak
UPDATE `spell` SET
  `effect_base_points_1` = -4,
  `effect_base_points_2` = 0,
  `effect_apply_aura_name_2` = 49,
  `effect_misc_value_a_2` = 95,
  `effect_spell_class_mask_a_1` = 0,
  `effect_spell_class_mask_b_2` = 0,
  `spell_desc_enus` = 'Reduces all damage taken by $s1% and increases dodge chance by $s2%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 31574;
UPDATE `spell` SET
  `effect_base_points_1` = -7,
  `effect_base_points_2` = 1,
  `effect_apply_aura_name_2` = 49,
  `effect_misc_value_a_2` = 95,
  `effect_spell_class_mask_a_1` = 0,
  `effect_spell_class_mask_b_2` = 0,
  `spell_desc_enus` = 'Reduces all damage taken by $s1% and increases dodge chance by $s2%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 31575;
UPDATE `spell` SET
  `effect_base_points_1` = -11,
  `effect_base_points_2` = 2,
  `effect_apply_aura_name_2` = 49,
  `effect_misc_value_a_2` = 95,
  `effect_spell_class_mask_b_2` = 0,
  `spell_desc_enus` = 'Reduces all damage taken by $s1% and increases dodge chance by $s2%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 54354;

-- Permafrost
UPDATE `spell` SET
  `effect_base_points_3` = -4,
  `spell_desc_enus` = 'Increases the duration of your Chill effects by $/1000;S1 $lsec:secs;, reduces the target''s speed by an additional $s2%, and reduces the target''s damage dealt by $s3%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 11175;
UPDATE `spell` SET
  `effect_base_points_3` = -7,
  `spell_desc_enus` = 'Increases the duration of your Chill effects by $/1000;S1 $lsec:secs;, reduces the target''s speed by an additional $s2%, and reduces the target''s damage dealt by $s3%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 12569;
UPDATE `spell` SET
  `effect_base_points_3` = -11,
  `spell_desc_enus` = 'Increases the duration of your Chill effects by $/1000;S1 $lsec:secs;, reduces the target''s speed by an additional $s2%, and reduces the target''s damage dealt by $s3%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 12571;

-- Frost Armor slow (91310): hidden aura that every Frost Armor rank applies and removes through
-- spell_linked_spell (sql/zz_[F-014]_frost_armor_slow.sql). Its amount is 0; Glyph of Ice Armor
-- (56384, effect 3) makes it -10%. Mage family word 3 bit 1024 belongs to this spell alone.
-- Not PASSIVE: a passive aura would stack with itself when Frost Armor is cast again.
DELETE FROM `spell` WHERE `id` = 91310;
INSERT INTO `spell` SET
  `id` = 91310,
  `attributes` = 2147484032, -- DO_NOT_DISPLAY | DO_NOT_LOG | NO_AURA_CANCEL
  `attributes_ex_4` = 32768, -- NOT_IN_SPELLBOOK
  `cast_time_index` = 1,
  `proc_chance` = 101,
  `duration_index` = 21,
  `range_index` = 1,
  `equipped_item_class` = -1,
  `effect_1` = 6,
  `effect_die_sides_1` = 0,
  `effect_base_points_1` = 0,
  `effect_implicit_target_a_1` = 1,
  `effect_apply_aura_name_1` = 33,
  `spell_icon_id` = 181,
  `spell_name_enus` = 'Frost Armor Slow',
  `spell_name_flags` = 16712190,
  `spell_subtext_flags` = 16712190,
  `spell_desc_flags` = 16712190,
  `spell_tooltip_flags` = 16712190,
  `spell_class_set` = 3,
  `spell_class_mask_3` = 1024,
  `effect_damage_multiplier_1` = 1.0,
  `effect_damage_multiplier_2` = 1.0,
  `effect_damage_multiplier_3` = 1.0,
  `school_mask` = 16;

-- Glyph of Ice Armor
UPDATE `spell` SET
  `effect_base_points_1` = 99,
  `effect_base_points_2` = 64,
  `effect_apply_aura_name_2` = 107,
  `effect_3` = 6,
  `effect_die_sides_3` = 1,
  `effect_base_points_3` = -11,
  `effect_implicit_target_a_3` = 1,
  `effect_apply_aura_name_3` = 107,
  `effect_misc_value_a_3` = 3,
  `effect_spell_class_mask_c_3` = 1024,
  `spell_subtext_flags` = 16712190,
  `spell_desc_enus` = 'Increases the armor bonus of your Frost Armor by $56384s1% and increases your threat generated by $56384s2% while Frost Armor is active, but also slows your movement by $56384s3%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 56384;
UPDATE `spell` SET
  `spell_subtext_flags` = 16712190,
  `spell_desc_enus` = 'Increases the armor bonus of your Frost Armor by $56384s1% and increases your threat generated by $56384s2% while Frost Armor is active, but also slows your movement by $56384s3%.',
  `spell_tooltip_flags` = 16712190
WHERE `id` = 56591;

-- Mana Shield
UPDATE `spell` SET
  `attributes_ex_4` = 4096,
  `effect_3` = 6,
  `effect_die_sides_3` = 1,
  `effect_base_points_3` = -6,
  `effect_implicit_target_a_3` = 1,
  `effect_apply_aura_name_3` = 79,
  `effect_misc_value_a_3` = 127,
  `spell_desc_enus` = 'Absorbs $s1 damage, draining mana instead.  Drains $e mana per damage absorbed.  Damage dealt is reduced by $s3%. Lasts $d.',
  `spell_tooltip_enus` = 'Absorbs damage, draining mana instead. Damage dealt reduced by $m3%.',
  `effect_bonus_multiplier_3` = 1.0
WHERE `id` = 1463;
UPDATE `spell` SET
  `effect_3` = 6,
  `effect_die_sides_3` = 1,
  `effect_base_points_3` = -6,
  `effect_implicit_target_a_3` = 1,
  `effect_apply_aura_name_3` = 79,
  `effect_misc_value_a_3` = 127,
  `spell_desc_enus` = 'Absorbs $s1 damage, draining mana instead.  Drains $e mana per damage absorbed.  Damage dealt is reduced by $s3%. Lasts $d.',
  `spell_tooltip_enus` = 'Absorbs damage, draining mana instead. Damage dealt reduced by $m3%.',
  `effect_bonus_multiplier_3` = 1.0
WHERE `id` = 8494;
