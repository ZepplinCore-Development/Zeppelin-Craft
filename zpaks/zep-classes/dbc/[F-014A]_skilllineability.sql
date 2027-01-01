-- [F-014A] Time Tree: spellbook entries
-- acquire_method 0 = never taught by the skill itself. Arcane page (237) until the Time tree has its own.
DELETE FROM `skilllineability` WHERE `id` IN (200200, 200201);
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
(200200, 237, 901200, 0, 128, 0, 0, 1, 0, 0, 0, 0, 0, 0),
(200201, 237, 901205, 0, 128, 0, 0, 1, 0, 0, 0, 0, 0, 0);
