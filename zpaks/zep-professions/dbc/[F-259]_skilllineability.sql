-- ACF-259 Profession Racials: the six new ones (901206-901211) on their race's skill line.
-- acquire_method 2 = the core teaches it at creation and at every login, so existing characters get it too.
-- Dwarf 101, Orc 125, Troll 733, Undead 220, Night Elf 126, Human 754
DELETE FROM `skilllineability` WHERE `id` BETWEEN 200202 AND 200207;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
(200202, 101, 901206, 4, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
(200203, 125, 901207, 2, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
(200204, 733, 901208, 128, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
(200205, 220, 901209, 16, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
(200206, 126, 901210, 8, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
(200207, 754, 901211, 1, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0);
