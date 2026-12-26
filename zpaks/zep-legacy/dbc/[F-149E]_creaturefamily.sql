-- [F-149E] Stag hunter pet family (Tenacity). Retail family is 151, which does not fit the signed tinyint
-- creature_template.family, so 58 (no Cata donor uses it). Scale from Boar 5, retail diet mask 60
-- (cheese, bread, fungus, fruit).
-- category_enum_id 21 (Turtle's): must be in the Tenacity Charge row's Talent.dbc pet mask, or the client
-- hides that talent.
-- Icon: patch-custom-icons (PATCH-I).
DELETE FROM `creaturefamily` WHERE `id` = 58;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (58, '0.6000000238418579', 1, '1.0000000000000000', 60, 904, 270, 60, 1, 21, 'Stag', 16712190, 'Interface\\Icons\\AO_Antlers');
