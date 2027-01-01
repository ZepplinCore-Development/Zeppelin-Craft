-- F-001H: Tinkering Tools (Engineering) - recipes on the skill line

-- Tinkering Tools crafting recipes linked to Engineering (skill_line 202)
-- acquire_method = 0 (learned from trainer)
DELETE FROM `skilllineability` WHERE `id` = 200025;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES (200025, 202, 91218, 0, 0, 0, 0, 75, 0, 0, 100, 85, 0, 0);
DELETE FROM `skilllineability` WHERE `id` = 200026;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES (200026, 202, 91219, 0, 0, 0, 0, 225, 0, 0, 250, 235, 0, 0);
DELETE FROM `skilllineability` WHERE `id` = 200027;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES (200027, 202, 91220, 0, 0, 0, 0, 300, 0, 0, 325, 310, 0, 0);
DELETE FROM `skilllineability` WHERE `id` = 200028;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES (200028, 202, 91221, 0, 0, 0, 0, 375, 0, 0, 400, 385, 0, 0);

-- [I-195] Eng Screwdriver recipes (91260-91262) removed - dead content. Cleanup DELETE retained.
DELETE FROM `skilllineability` WHERE `id` IN (200054, 200055, 200056);

-- Eng Drill recipes linked to Engineering (skill_line 202), acquire_method = 0 (trainer)
DELETE FROM `skilllineability` WHERE `id` IN (200057, 200058, 200059, 200060);
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
(200057, 202, 91263, 0, 0, 0, 0, 75, 0, 0, 100, 85, 0, 0),
(200058, 202, 91264, 0, 0, 0, 0, 225, 0, 0, 250, 235, 0, 0),
(200059, 202, 91265, 0, 0, 0, 0, 300, 0, 0, 325, 310, 0, 0),
(200060, 202, 91266, 0, 0, 0, 0, 375, 0, 0, 400, 385, 0, 0);
