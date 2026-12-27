-- ACI-569 Deadmines boss mechanics: spells.
-- 901100 Ground Smash: Rhahk'Zor (644), Mythic only. Clone of stock 12734 with a 2.5 s cast, so
-- players within 10 yd can run out. 2,470-2,730 physical damage before armour + 2 s stun (12734: 96-128).
-- The number is the 5-player value: AutoBalance scales it down for smaller groups.
-- attributes: 12734's 0x4 (next melee swing: the cast time would never run) and 0x80000 (damage scaled
-- again by creature level) are left out; 262160 is what the stock cast-time stomps have (52237).
-- interrupt_flags 0 + prevention_type 2: it cannot be kicked or silenced, only dodged.
DELETE FROM spell WHERE id = 901100;
INSERT INTO spell SET
  id = 901100,
  mechanic = 12,
  attributes = 262160,
  cast_time_index = 19,
  interrupt_flags = 0,
  proc_chance = 101,
  base_level = 60,
  spell_level = 60,
  duration_index = 39,
  range_index = 1,
  equipped_item_class = -1,
  effect_1 = 2,
  effect_2 = 6,
  effect_die_sides_1 = 261,
  effect_die_sides_2 = 1,
  effect_base_points_1 = 2469,
  effect_base_points_2 = -1,
  effect_implicit_target_a_1 = 22,
  effect_implicit_target_a_2 = 22,
  effect_implicit_target_b_1 = 15,
  effect_implicit_target_b_2 = 15,
  effect_radius_index_1 = 13,
  effect_radius_index_2 = 13,
  effect_apply_aura_name_2 = 12,
  spell_visual_1 = 90211,
  spell_icon_id = 5489,
  spell_name_enus = 'Ground Smash',
  spell_name_flags = 16712190,
  spell_subtext_flags = 16712188,
  spell_desc_enus = 'Smashes the ground, inflicting $s1 Physical damage to enemies within $a1 yards and stunning them for $d.',
  spell_desc_flags = 16712190,
  spell_tooltip_enus = 'Stunned.',
  spell_tooltip_flags = 16712190,
  damage_class = 1,
  prevention_type = 2,
  effect_damage_multiplier_1 = 1,
  effect_damage_multiplier_2 = 1,
  effect_damage_multiplier_3 = 1,
  school_mask = 1;
