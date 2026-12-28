-- F-001O: Portable Forge recipes on the Mining skill line (186)
DELETE FROM `skilllineability` WHERE `id` = 200120;
INSERT INTO `skilllineability` SET
    `id` = 200120,
    `skill_line` = 186,
    `spell_id` = 91280,
    `min_skill_value` = 75,
    `acquire_method` = 0,
    `skill_yellow_level` = 85,
    `skill_grey_level` = 100;
DELETE FROM `skilllineability` WHERE `id` = 200121;
INSERT INTO `skilllineability` SET
    `id` = 200121,
    `skill_line` = 186,
    `spell_id` = 91281,
    `min_skill_value` = 225,
    `acquire_method` = 0,
    `skill_yellow_level` = 235,
    `skill_grey_level` = 250;
DELETE FROM `skilllineability` WHERE `id` = 200122;
INSERT INTO `skilllineability` SET
    `id` = 200122,
    `skill_line` = 186,
    `spell_id` = 91282,
    `min_skill_value` = 300,
    `acquire_method` = 0,
    `skill_yellow_level` = 310,
    `skill_grey_level` = 325;
DELETE FROM `skilllineability` WHERE `id` = 200123;
INSERT INTO `skilllineability` SET
    `id` = 200123,
    `skill_line` = 186,
    `spell_id` = 91283,
    `min_skill_value` = 375,
    `acquire_method` = 0,
    `skill_yellow_level` = 385,
    `skill_grey_level` = 400;
