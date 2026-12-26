-- SQL queries generated automatically
-- Created by zep world creature mythic-outland (ACF-074). DO NOT EDIT BY HAND

-- ===== Hellfire Ramparts (map 543) =====

-- Level gate (no key or reputation, unlike Heroic)
DELETE FROM `dungeon_access_template` WHERE `id` = 162;
INSERT INTO `dungeon_access_template` (`id`, `map_id`, `difficulty`, `min_level`, `max_level`, `min_avg_item_level`, `comment`) VALUES (162, 543, 2, 70, 0, 0, 'Hellfire Ramparts - Mythic');

-- Everything that spawns on Heroic spawns on Mythic
UPDATE `creature` SET `spawnMask` = `spawnMask` | 4 WHERE `map` = 543 AND `spawnMask` & 2;
UPDATE `gameobject` SET `spawnMask` = `spawnMask` | 4 WHERE `map` = 543 AND `spawnMask` & 2;

-- Watchkeeper Gargolmar (17306 -> 9103000)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17306);
DELETE FROM `creature_template` WHERE `entry` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103000;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17306) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.4, 3)
WHERE `entry` = 9103000;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103000 WHERE `entry` = 17306;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103000;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103000;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103000;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103000;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103000;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103000;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103000;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103000;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Vazruden the Herald (17307 -> 9103001)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17307);
DELETE FROM `creature_template` WHERE `entry` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103001;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17307) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.4, 3)
WHERE `entry` = 9103001;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103001 WHERE `entry` = 17307;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103001;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103001;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103001;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103001;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103001;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103001;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103001;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103001;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Omor the Unscarred (17308 -> 9103002)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17308);
DELETE FROM `creature_template` WHERE `entry` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103002;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17308) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.4, 3)
WHERE `entry` = 9103002;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103002 WHERE `entry` = 17308;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103002;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103002;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103002;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103002;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103002;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103002;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103002;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103002;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Nazan (17536 -> 9103003)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17536);
DELETE FROM `creature_template` WHERE `entry` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103003;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17536) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.4, 3)
WHERE `entry` = 9103003;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103003 WHERE `entry` = 17536;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103003;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103003;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103003;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103003;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103003;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103003;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103003;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103003;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Vazruden (17537 -> 9103004)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17537);
DELETE FROM `creature_template` WHERE `entry` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103004;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17537) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.4, 3)
WHERE `entry` = 9103004;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103004 WHERE `entry` = 17537;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103004;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103004;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103004;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103004;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103004;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103004;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103004;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103004;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bonechewer Hungerer (17259 -> 9103005)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17259);
DELETE FROM `creature_template` WHERE `entry` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103005;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17259) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103005;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103005 WHERE `entry` = 17259;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103005;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103005;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103005;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103005;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103005;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103005;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103005;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103005;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bonechewer Ravener (17264 -> 9103006)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17264);
DELETE FROM `creature_template` WHERE `entry` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103006;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17264) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103006;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103006 WHERE `entry` = 17264;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103006;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103006;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103006;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103006;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103006;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103006;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103006;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103006;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bleeding Hollow Darkcaster (17269 -> 9103007)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17269);
DELETE FROM `creature_template` WHERE `entry` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103007;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17269) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103007;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103007 WHERE `entry` = 17269;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103007;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103007;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103007;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103007;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103007;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103007;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103007;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103007;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bleeding Hollow Archer (17270 -> 9103008)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17270);
DELETE FROM `creature_template` WHERE `entry` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103008;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17270) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103008;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103008 WHERE `entry` = 17270;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103008;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103008;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103008;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103008;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103008;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103008;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103008;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103008;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bonechewer Destroyer (17271 -> 9103009)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17271);
DELETE FROM `creature_template` WHERE `entry` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103009;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17271) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103009;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103009 WHERE `entry` = 17271;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103009;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103009;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103009;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103009;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103009;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103009;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103009;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103009;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Shattered Hand Warhound (17280 -> 9103010)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17280);
DELETE FROM `creature_template` WHERE `entry` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103010;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17280) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103010;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103010 WHERE `entry` = 17280;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103010;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103010;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103010;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103010;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103010;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103010;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103010;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103010;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bonechewer Ripper (17281 -> 9103011)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17281);
DELETE FROM `creature_template` WHERE `entry` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103011;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17281) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103011;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103011 WHERE `entry` = 17281;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103011;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103011;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103011;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103011;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103011;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103011;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103011;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103011;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Hellfire Watcher (17309 -> 9103012)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17309);
DELETE FROM `creature_template` WHERE `entry` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103012;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17309) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103012;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103012 WHERE `entry` = 17309;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103012;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103012;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103012;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103012;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103012;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103012;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103012;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103012;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bonechewer Beastmaster (17455 -> 9103013)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17455);
DELETE FROM `creature_template` WHERE `entry` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103013;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17455) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103013;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103013 WHERE `entry` = 17455;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103013;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103013;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103013;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103013;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103013;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103013;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103013;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103013;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Bleeding Hollow Scryer (17478 -> 9103014)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17478);
DELETE FROM `creature_template` WHERE `entry` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103014;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17478) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103014;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103014 WHERE `entry` = 17478;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103014;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103014;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103014;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103014;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103014;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103014;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103014;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103014;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Hellfire Sentry (17517 -> 9103015)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17517);
DELETE FROM `creature_template` WHERE `entry` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103015;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17517) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103015;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103015 WHERE `entry` = 17517;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103015;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103015;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103015;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103015;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103015;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103015;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103015;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103015;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Fiendish Hound (17540 -> 9103016)
SET @heroic := (SELECT `difficulty_entry_1` FROM `creature_template` WHERE `entry` = 17540);
DELETE FROM `creature_template` WHERE `entry` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103016;
INSERT INTO `creature_template` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
UPDATE `creature_template` SET
    `name` = CONCAT((SELECT n.`name` FROM (SELECT `name` FROM `creature_template` WHERE `entry` = 17540) n), ' (2)'),
    `HealthModifier` = ROUND(`HealthModifier` * 1.32, 3),
    `DamageModifier` = ROUND(`DamageModifier` * 1.5, 3)
WHERE `entry` = 9103016;
UPDATE `creature_template` SET `difficulty_entry_2` = 9103016 WHERE `entry` = 17540;
DELETE FROM `creature_template_model` WHERE `CreatureID` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_model` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103016;
INSERT INTO `creature_template_model` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_addon` WHERE `entry` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_addon` WHERE `entry` = @heroic;
UPDATE `tmp_mythic` SET `entry` = 9103016;
INSERT INTO `creature_template_addon` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_movement` WHERE `CreatureId` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_movement` WHERE `CreatureId` = @heroic;
UPDATE `tmp_mythic` SET `CreatureId` = 9103016;
INSERT INTO `creature_template_movement` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_resistance` WHERE `CreatureID` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_resistance` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103016;
INSERT INTO `creature_template_resistance` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_template_spell` WHERE `CreatureID` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_template_spell` WHERE `CreatureID` = @heroic;
UPDATE `tmp_mythic` SET `CreatureID` = 9103016;
INSERT INTO `creature_template_spell` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_onkill_reputation` WHERE `creature_id` = @heroic;
UPDATE `tmp_mythic` SET `creature_id` = 9103016;
INSERT INTO `creature_onkill_reputation` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;
DELETE FROM `creature_questitem` WHERE `CreatureEntry` = 9103016;
CREATE TEMPORARY TABLE `tmp_mythic` SELECT * FROM `creature_questitem` WHERE `CreatureEntry` = @heroic;
UPDATE `tmp_mythic` SET `CreatureEntry` = 9103016;
INSERT INTO `creature_questitem` SELECT * FROM `tmp_mythic`;
DROP TEMPORARY TABLE `tmp_mythic`;

-- Heroic SmartAI rows also run on Mythic
UPDATE `smart_scripts` SET `event_flags` = `event_flags` | 8 WHERE `source_type` = 0 AND `event_flags` & 4 AND `entryorguid` IN (17306, 17307, 17308, 17536, 17537, 17259, 17264, 17269, 17270, 17271, 17280, 17281, 17309, 17455, 17478, 17517, 17540);
DELETE FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` = 17478 AND `id` = 7;
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`)
SELECT `entryorguid`, `source_type`, 7, `link`, `event_type`, `event_phase_mask`, `event_chance`, (`event_flags` & ~30) | 8, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, 17434, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, CONCAT((SELECT `name` FROM `creature_template` WHERE `entry` = 17478), ' - In Combat - Cast ''Shadow Bolt'' (Mythic Dungeon)')
FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` = 17478 AND `id` = 4;
UPDATE `smart_scripts` SET `event_flags` = IF(`event_flags` & 6, `event_flags` & ~8, `event_flags` | 6) WHERE `source_type` = 0 AND `entryorguid` = 17478 AND `id` = 4;
DELETE FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` = 17309 AND `id` = 10;
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`)
SELECT `entryorguid`, `source_type`, 10, `link`, `event_type`, `event_phase_mask`, `event_chance`, (`event_flags` & ~30) | 8, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, 17146, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, CONCAT((SELECT `name` FROM `creature_template` WHERE `entry` = 17309), ' - In Combat - Cast ''Shadow Word: Pain'' (Mythic Dungeon)')
FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` = 17309 AND `id` = 0;
UPDATE `smart_scripts` SET `event_flags` = IF(`event_flags` & 6, `event_flags` & ~8, `event_flags` | 6) WHERE `source_type` = 0 AND `entryorguid` = 17309 AND `id` = 0;

-- Mythic casts the Heroic spell (an empty slot falls back to the Normal one)
UPDATE `spelldifficulty_dbc` SET `DifficultySpellID_3` = `DifficultySpellID_2` WHERE `ID` IN (19130, 30636, 30641, 30686, 30695, 30926, 31706, 33793);

-- Boss credit (dungeonencounter rows with difficulty 2)
DELETE FROM `instance_encounters` WHERE `entry` = 1351;
INSERT INTO `instance_encounters` (`entry`, `creditType`, `creditEntry`, `lastEncounterDungeon`, `comment`) VALUES (1351, 0, 17306, 0, 'Watchkeeper Gargolmar');
DELETE FROM `instance_encounters` WHERE `entry` = 1352;
INSERT INTO `instance_encounters` (`entry`, `creditType`, `creditEntry`, `lastEncounterDungeon`, `comment`) VALUES (1352, 0, 17308, 0, 'Omor the Unscarred');
DELETE FROM `instance_encounters` WHERE `entry` = 1353;
INSERT INTO `instance_encounters` (`entry`, `creditType`, `creditEntry`, `lastEncounterDungeon`, `comment`) VALUES (1353, 0, 17537, 458, 'Vazruden the Herald');

