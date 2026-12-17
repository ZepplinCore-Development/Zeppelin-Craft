-- ACI-505 Gilneas druid Bear Form chain: Summon Lunaclaw for the Gilneas Moonkin Stone.
-- Clone of stock 18974 (Cenarion Moondust): same Moonkin Stone focus (943), but SEND_EVENT
-- 900949, whose event_scripts row (zz_[I-505]_druid_bear_form.sql) summons Lunaclaw beside the
-- stone placed at Stormglen instead of the Moonglade/Darkshore one.

DELETE FROM spell WHERE id = 900949;
INSERT INTO spell SET
  `id` = 900949,
  `attributes` = 256,
  `spell_focus_object` = 943,
  `cast_time_index` = 14,
  `interrupt_flags` = 15,
  `proc_chance` = 101,
  `range_index` = 7,
  `speed` = 0.0000000000000000,
  `equipped_item_class` = -1,
  `effect_1` = 61,
  `effect_real_points_per_level_1` = 0.0000000000000000,
  `effect_real_points_per_level_2` = 0.0000000000000000,
  `effect_real_points_per_level_3` = 0.0000000000000000,
  `effect_implicit_target_a_1` = 1,
  `effect_multiple_value_1` = 0.0000000000000000,
  `effect_multiple_value_2` = 0.0000000000000000,
  `effect_multiple_value_3` = 0.0000000000000000,
  `effect_misc_value_a_1` = 900949,
  `effect_points_per_combo_point_1` = 0.0000000000000000,
  `effect_points_per_combo_point_2` = 0.0000000000000000,
  `effect_points_per_combo_point_3` = 0.0000000000000000,
  `spell_visual_1` = 4363,
  `spell_icon_id` = 1,
  `spell_name_enus` = 'Summon Lunaclaw',
  `spell_name_flags` = 16712190,
  `spell_subtext_flags` = 16712188,
  `spell_desc_enus` = 'Apply near a Moonkin Stone to bring forth the stone''s defender, Lunaclaw.',
  `spell_desc_flags` = 16712190,
  `spell_tooltip_flags` = 16712188,
  `effect_damage_multiplier_1` = 1.0000000000000000,
  `effect_damage_multiplier_2` = 1.0000000000000000,
  `effect_damage_multiplier_3` = 0.0000000000000000,
  `school_mask` = 1,
  `effect_bonus_multiplier_1` = 1.0000000000000000,
  `effect_bonus_multiplier_2` = 1.0000000000000000,
  `effect_bonus_multiplier_3` = 1.0000000000000000;
