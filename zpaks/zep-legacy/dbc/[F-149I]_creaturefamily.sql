-- [F-149I] Kodo hunter pet family (Tenacity): kodos and clefthoofs. A new family, because 3.3.5 family 43
-- (Clefthoof in retail) is the exotic Rhino. Scale and diet mask 60 (cheese, bread, fungus, fruit) from Rhino 43:
-- kodo and clefthoof displays are as large as the rhino's.
-- category_enum_id 61 (Rhino's): must be in the Tenacity Charge row's Talent.dbc pet mask, or the client
-- hides that talent.
-- Icon: stock.
DELETE FROM `creaturefamily` WHERE `id` = 61;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (61, '0.3499999940395355', 1, '0.5600000023841858', 60, 908, 270, 60, 1, 61, 'Kodo', 16712190, 'Interface\\Icons\\Ability_Mount_Kodo_03');
