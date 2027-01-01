-- F-001O: Portable Anvil recipes on the Blacksmithing skill line (164)
DELETE FROM `skilllineability` WHERE `id` = 200124;
INSERT INTO `skilllineability` SET
    `id` = 200124,
    `skill_line` = 164,
    `spell_id` = 91292,
    `min_skill_value` = 75,
    `acquire_method` = 0,
    `skill_yellow_level` = 85,
    `skill_grey_level` = 100;
DELETE FROM `skilllineability` WHERE `id` = 200125;
INSERT INTO `skilllineability` SET
    `id` = 200125,
    `skill_line` = 164,
    `spell_id` = 91293,
    `min_skill_value` = 225,
    `acquire_method` = 0,
    `skill_yellow_level` = 235,
    `skill_grey_level` = 250;
DELETE FROM `skilllineability` WHERE `id` = 200126;
INSERT INTO `skilllineability` SET
    `id` = 200126,
    `skill_line` = 164,
    `spell_id` = 91294,
    `min_skill_value` = 300,
    `acquire_method` = 0,
    `skill_yellow_level` = 310,
    `skill_grey_level` = 325;
DELETE FROM `skilllineability` WHERE `id` = 200127;
INSERT INTO `skilllineability` SET
    `id` = 200127,
    `skill_line` = 164,
    `spell_id` = 91295,
    `min_skill_value` = 375,
    `acquire_method` = 0,
    `skill_yellow_level` = 385,
    `skill_grey_level` = 400;
