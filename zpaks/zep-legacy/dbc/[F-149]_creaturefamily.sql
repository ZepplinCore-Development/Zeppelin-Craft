-- [F-149] zep-legacy: creaturefamily
-- Cloud Serpent hunter pet family (Tenacity).
-- category_enum_id 21 (Turtle / Warp Stalker's): Talent.dbc allow_for_pet_flags is a 64-bit mask over this
-- id, so it must be 0-63 and in the Tenacity Charge row's mask (1,3,6,7,9,15,20,21,61,62) or the client
-- hides that talent. The old value 64 was past the mask. Icon path needs escaped backslashes.

-- creaturefamily: 1 inserts
DELETE FROM `creaturefamily` WHERE `id` = 47;
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES (47, '0.4000000059604645', 1, '0.5000000000000000', 60, 900, 270, 1, 1, 21, 'Cloud Serpent', 16712190, 'Interface\\Icons\\Spell_Nature_GuardianWard');
