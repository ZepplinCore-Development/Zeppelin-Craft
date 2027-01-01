-- ACF-024: ranged haste on quivers and ammo pouches
-- 10 to 15% use the stock spells (quivers 29413-29418, pouches 14824-14829); 16, 18 and 20% are new.
-- Items: mod-individual-progression/sql/zz_[F-024]_quiver_haste.sql

-- The stock spells want a bow or gun equipped. The core then drops the haste whenever the ranged weapon
-- is taken off or swapped, and nothing casts it again until the quiver is put back on or a new login.
UPDATE spell SET
  equipped_item_class = -1,
  equipped_item_subclass_mask = 0
WHERE id IN (14824, 14825, 14826, 14827, 14828, 14829, 29413, 29414, 29415, 29416, 29417, 29418);

-- Legendary Bow Haste (Thori'dal): same aura type as the quivers, so that the spell group in
-- zz_[F-024]_quiver_haste.sql lets only the higher of the two count, as its tooltip says.
UPDATE spell SET effect_apply_aura_name_1 = 141 WHERE id = 44972;

-- 16% ranged haste
DELETE FROM spell WHERE id = 901202;
INSERT INTO spell SET
  id = 901202,
  attributes = 65728,
  attributes_ex_1 = 268435456,
  cast_time_index = 1,
  proc_chance = 101,
  duration_index = 21,
  range_index = 1,
  speed = 40.0000000000000000,
  equipped_item_class = -1,
  effect_1 = 6,
  effect_die_sides_1 = 1,
  effect_base_points_1 = 15,
  effect_implicit_target_a_1 = 1,
  effect_apply_aura_name_1 = 141,
  spell_icon_id = 537,
  spell_name_enus = 'Haste',
  spell_name_flags = 16712190,
  spell_subtext_flags = 16712188,
  spell_desc_enus = 'Increases ranged attack speed by $s1%.',
  spell_desc_flags = 16712190,
  spell_tooltip_flags = 16712188,
  spell_class_set = 9,
  effect_damage_multiplier_1 = 1.0000000000000000,
  effect_damage_multiplier_2 = 1.0000000000000000,
  effect_damage_multiplier_3 = 1.0000000000000000,
  school_mask = 1;

-- 18% ranged haste
DELETE FROM spell WHERE id = 901203;
INSERT INTO spell SET
  id = 901203,
  attributes = 65728,
  attributes_ex_1 = 268435456,
  cast_time_index = 1,
  proc_chance = 101,
  duration_index = 21,
  range_index = 1,
  speed = 40.0000000000000000,
  equipped_item_class = -1,
  effect_1 = 6,
  effect_die_sides_1 = 1,
  effect_base_points_1 = 17,
  effect_implicit_target_a_1 = 1,
  effect_apply_aura_name_1 = 141,
  spell_icon_id = 537,
  spell_name_enus = 'Haste',
  spell_name_flags = 16712190,
  spell_subtext_flags = 16712188,
  spell_desc_enus = 'Increases ranged attack speed by $s1%.',
  spell_desc_flags = 16712190,
  spell_tooltip_flags = 16712188,
  spell_class_set = 9,
  effect_damage_multiplier_1 = 1.0000000000000000,
  effect_damage_multiplier_2 = 1.0000000000000000,
  effect_damage_multiplier_3 = 1.0000000000000000,
  school_mask = 1;

-- 20% ranged haste
DELETE FROM spell WHERE id = 901204;
INSERT INTO spell SET
  id = 901204,
  attributes = 65728,
  attributes_ex_1 = 268435456,
  cast_time_index = 1,
  proc_chance = 101,
  duration_index = 21,
  range_index = 1,
  speed = 40.0000000000000000,
  equipped_item_class = -1,
  effect_1 = 6,
  effect_die_sides_1 = 1,
  effect_base_points_1 = 19,
  effect_implicit_target_a_1 = 1,
  effect_apply_aura_name_1 = 141,
  spell_icon_id = 537,
  spell_name_enus = 'Haste',
  spell_name_flags = 16712190,
  spell_subtext_flags = 16712188,
  spell_desc_enus = 'Increases ranged attack speed by $s1%.',
  spell_desc_flags = 16712190,
  spell_tooltip_flags = 16712188,
  spell_class_set = 9,
  effect_damage_multiplier_1 = 1.0000000000000000,
  effect_damage_multiplier_2 = 1.0000000000000000,
  effect_damage_multiplier_3 = 1.0000000000000000,
  school_mask = 1;
