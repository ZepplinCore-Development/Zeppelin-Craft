-- [F-149F] Goat hunter pet family (Cunning): rams and goats. Retail family is 129, which does not fit the signed
-- tinyint creature_template.family, so 57 (no Cata donor uses it). Scale from Ravager 31, diet mask 63 (all six foods).
-- category_enum_id 14 (Ravager's): must be in the Cunning Dash and Mobility rows' Talent.dbc pet masks, or the
-- client hides those talents.
-- Icon: ram's head from patch-custom-icons (PATCH-I).
DELETE FROM `creaturefamily` WHERE `id` = 57;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (57, '0.5500000119209290', 1, '0.6999999880790710', 60, 905, 270, 63, 2, 14, 'Goat', 16712190, 'Interface\\Icons\\RoM_mount_goat');
