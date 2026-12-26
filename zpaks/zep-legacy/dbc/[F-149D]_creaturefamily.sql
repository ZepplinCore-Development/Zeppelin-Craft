-- [F-149D] Basilisk hunter pet family (Cunning). Retail family is 130, which does not fit the signed tinyint
-- creature_template.family, so 54 (no Cata donor uses it). Scale from Crocolisk 6 (model of the same size),
-- retail diet mask 3 (meat, fish).
-- category_enum_id 17 (Spider's): must be in the Cunning Dash and Mobility rows' Talent.dbc pet masks, or the
-- client hides those talents.
-- Icon: retail FileDataID 1412204 (hunter_pvp_direbeastbasilisk), in this zpak's mpq (PATCH-Z).
DELETE FROM `creaturefamily` WHERE `id` = 54;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (54, '0.4000000059604645', 1, '0.6000000238418579', 60, 903, 270, 3, 2, 17, 'Basilisk', 16712190, 'Interface\\Icons\\Ability_Hunter_Pet_Basilisk');
