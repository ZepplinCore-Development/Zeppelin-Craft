-- [F-149H] Thunder Lizard hunter pet family (Tenacity). Retail files lizards under 288, which does not fit the signed
-- tinyint creature_template.family. Diet mask 51 (meat, fish, fungus, fruit).
-- Scale from Rhino 43 / Kodo 61: the thunder lizard model is as large as theirs.
-- category_enum_id 7 (Crocolisk's): must be in the Tenacity Charge row's Talent.dbc pet mask, or the client
-- hides that talent.
-- Icon: red horned lizard from patch-custom-icons (PATCH-I).
DELETE FROM `creaturefamily` WHERE `id` = 60;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (60, '0.3499999940395355', 1, '0.5600000023841858', 60, 907, 270, 51, 1, 7, 'Thunder Lizard', 16712190, 'Interface\\Icons\\RoM_mount_lizard');
