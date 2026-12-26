-- [F-149G] Monkey hunter pet family (Cunning), retail family id 51, diet mask 48 (fungus, fruit) as retail.
-- The Cata donor tags its monkeys 51, so `zep goblin gen` keeps that family now that this row exists.
-- Scale from Gorilla 9 (same build): a level 60 pet stands as tall as the wild monkey.
-- category_enum_id 16 (Serpent's): must be in the Cunning Dash and Mobility rows' Talent.dbc pet masks, or the
-- client hides those talents.
-- Icon: monkey face from patch-custom-icons (PATCH-I).
DELETE FROM `creaturefamily` WHERE `id` = 51;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (51, '0.6999999880790710', 1, '1.0000000000000000', 60, 906, 270, 48, 2, 16, 'Monkey', 16712190, 'Interface\\Icons\\AO_ZC6_monkey');
