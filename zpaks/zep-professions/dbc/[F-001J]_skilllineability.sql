-- F-001J: Jeweler's Kits - recipes on the skill line

-- JC Fastener recipes linked to Jewelcrafting (skill_line 755), acquire_method = 0 (trainer)
DELETE FROM `skilllineability` WHERE `id` IN (200050, 200051, 200052, 200053);
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
(200050, 755, 91256, 0, 0, 0, 0, 75, 0, 0, 100, 85, 0, 0),
(200051, 755, 91257, 0, 0, 0, 0, 225, 0, 0, 250, 235, 0, 0),
(200052, 755, 91258, 0, 0, 0, 0, 300, 0, 0, 325, 310, 0, 0),
(200053, 755, 91259, 0, 0, 0, 0, 375, 0, 0, 400, 385, 0, 0);

-- JC Kit Assembly recipes linked to Jewelcrafting (skill_line 755), acquire_method = 0 (trainer)
DELETE FROM `skilllineability` WHERE `id` IN (200061, 200062, 200063, 200064);
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
(200061, 755, 91267, 0, 0, 0, 0, 75, 0, 0, 100, 85, 0, 0),
(200062, 755, 91268, 0, 0, 0, 0, 225, 0, 0, 250, 235, 0, 0),
(200063, 755, 91269, 0, 0, 0, 0, 300, 0, 0, 325, 310, 0, 0),
(200064, 755, 91270, 0, 0, 0, 0, 375, 0, 0, 400, 385, 0, 0);
