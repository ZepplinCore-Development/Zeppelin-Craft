-- ACF-149B Hunter Pet Family - Dog: tameable dogs outside Gilneas (ACI-591 Scarlet Crusade mastiffs).
--
-- 1. Every Scarlet Crusade hound drops its hyena model for the Gilneas mastiff (CREATURE\MASTIFF, PATCH-Z
--    displays 30210-30213, four coats, Scarlet red first) and joins family 52 Dog.
-- 2. New wild, tameable Scarlet mastiffs roam the Scarlet sites of Western and Eastern Plaguelands.
--    Spots picked with `zep world terrain scatter "<area>" -n N -f 67 -f 89` (navmesh, outdoors, pathable).
--
-- creature_template_model and new templates load at boot only: worldserver restart.

SET @DOG := 52;
SET @SCALE := 1.15;        -- 0.7 DBC scale x 1.15 = 0.8, the size of the hyena it replaces (2709 = 0.85)

-- ---------------------------------------------------------------------------------------------------
-- 1. Stock Scarlet hounds -> mastiff + family 52 (was family 25 Hyena)
-- ---------------------------------------------------------------------------------------------------
-- Scarlet Tracking Hound (Scarlet Monastery Library, 33-34, already tameable; display was 2709 HyenaSkinRed)
UPDATE `creature_template` SET `family` = @DOG WHERE `entry` = 4304;
-- Scarlet Hound (summoned pet of Scarlet Hunter 1831 via spell 17164, WPL; display was 2709)
UPDATE `creature_template` SET `family` = @DOG WHERE `entry` = 10979;
-- Scarlet Farm Hound (Death Knight start zone, map 609, not tameable; display was 8050 HyenaSkinWhite)
UPDATE `creature_template` SET `family` = @DOG WHERE `entry` = 28766;
-- Onslaught Bloodhound (Scarlet Onslaught, Dragonblight 71-72, tameable; display was 10271)
UPDATE `creature_template` SET `family` = @DOG WHERE `entry` = 27329;
-- Heroic / Mythic Scarlet Tracking Hound: clones of 4304 made by zep-dungeons zz_[AUTO,F-074+F-179]_heroic_creature_loot.sql,
-- which copies the live 4304 row (and its model rows) when it runs, so a regen gives these same values.
UPDATE `creature_template` SET `family` = @DOG WHERE `entry` = 9100805;
UPDATE `creature_template` SET `family` = @DOG WHERE `entry` = 9100844;

-- Model rows: Idx 0 is the stock row (UPDATE), Idx 1-3 are ours (DELETE + INSERT).
UPDATE `creature_template_model` SET `CreatureDisplayID` = 30212, `DisplayScale` = @SCALE WHERE `CreatureID` IN (4304, 10979, 28766, 27329, 9100805, 9100844) AND `Idx` = 0;
DELETE FROM `creature_template_model` WHERE `CreatureID` IN (4304, 10979, 28766, 27329, 9100805, 9100844) AND `Idx` IN (1, 2, 3);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
(4304, 1, 30211, @SCALE, 1, 0), (4304, 2, 30213, @SCALE, 1, 0), (4304, 3, 30210, @SCALE, 1, 0),
(10979, 1, 30211, @SCALE, 1, 0), (10979, 2, 30213, @SCALE, 1, 0), (10979, 3, 30210, @SCALE, 1, 0),
(28766, 1, 30211, @SCALE, 1, 0), (28766, 2, 30213, @SCALE, 1, 0), (28766, 3, 30210, @SCALE, 1, 0),
(27329, 1, 30211, @SCALE, 1, 0), (27329, 2, 30213, @SCALE, 1, 0), (27329, 3, 30210, @SCALE, 1, 0),
(9100805, 1, 30211, @SCALE, 1, 0), (9100805, 2, 30213, @SCALE, 1, 0), (9100805, 3, 30210, @SCALE, 1, 0),
(9100844, 1, 30211, @SCALE, 1, 0), (9100844, 2, 30213, @SCALE, 1, 0), (9100844, 3, 30210, @SCALE, 1, 0);

-- ---------------------------------------------------------------------------------------------------
-- 2. New wild Scarlet mastiffs (entries 901490-901492), Scarlet Crusade faction 67, tameable Dogs
-- ---------------------------------------------------------------------------------------------------
-- 901490 Scarlet Mastiff     52-54  WPL Felstone Field / Dalson's Tears / Ruins of Andorhal Scarlet camps, EPL Scarlet Base Camp
-- 901491 Hearthglen Mastiff  55-57  WPL Northridge Lumber Camp, Hearthglen
-- 901492 Tyr's Hand Mastiff  56-58  EPL Tyr's Hand
-- Stats: de-L33TER `normal` band (HP 1.1, damage 1.05), loot = own entry.
DELETE FROM `creature_template` WHERE `entry` IN (901490, 901491, 901492);
INSERT INTO `creature_template` SET
  `entry` = 901490,
  `name` = 'Scarlet Mastiff',
  `subname` = '',
  `minlevel` = 52,
  `maxlevel` = 54,
  `faction` = 67,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1.05,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 52,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901490,
  `skinloot` = 100003,
  `AIName` = 'SmartAI',
  `MovementType` = 1,
  `HealthModifier` = 1.1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;
INSERT INTO `creature_template` SET
  `entry` = 901491,
  `name` = 'Hearthglen Mastiff',
  `subname` = '',
  `minlevel` = 55,
  `maxlevel` = 57,
  `faction` = 67,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1.05,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 52,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901491,
  `skinloot` = 100003,
  `AIName` = 'SmartAI',
  `MovementType` = 1,
  `HealthModifier` = 1.1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;
INSERT INTO `creature_template` SET
  `entry` = 901492,
  `name` = 'Tyr''s Hand Mastiff',
  `subname` = '',
  `minlevel` = 56,
  `maxlevel` = 58,
  `faction` = 67,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1.05,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 52,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901492,
  `skinloot` = 100003,
  `AIName` = 'SmartAI',
  `MovementType` = 1,
  `HealthModifier` = 1.1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (901490, 901491, 901492);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
(901490, 0, 30212, @SCALE, 1, 0), (901490, 1, 30211, @SCALE, 1, 0), (901490, 2, 30213, @SCALE, 1, 0), (901490, 3, 30210, @SCALE, 1, 0),
(901491, 0, 30212, @SCALE, 1, 0), (901491, 1, 30211, @SCALE, 1, 0), (901491, 2, 30213, @SCALE, 1, 0), (901491, 3, 30210, @SCALE, 1, 0),
(901492, 0, 30212, @SCALE, 1, 0), (901492, 1, 30211, @SCALE, 1, 0), (901492, 2, 30213, @SCALE, 1, 0), (901492, 3, 30210, @SCALE, 1, 0);

-- Standing, weapon state as the Gilneas Wary Mastiff 41561 (bytes2 1)
DELETE FROM `creature_template_addon` WHERE `entry` IN (901490, 901491, 901492);
INSERT INTO `creature_template_addon` (`entry`, `path_id`, `mount`, `bytes1`, `bytes2`, `emote`, `visibilityDistanceType`, `auras`) VALUES
(901490, 0, 0, 0, 1, 0, 0, ''),
(901491, 0, 0, 0, 1, 0, 0, ''),
(901492, 0, 0, 0, 1, 0, 0, '');

-- Bite (17260, as Scarlet Hound 10979) every 6-9 s in combat
DELETE FROM `smart_scripts` WHERE `entryorguid` IN (901490, 901491, 901492) AND `source_type` = 0;
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(901490, 0, 0, 0, 0, 0, 100, 0, 3000, 7000, 6000, 9000, 0, 0, 11, 17260, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Scarlet Mastiff - IC - Cast Bite'),
(901491, 0, 0, 0, 0, 0, 100, 0, 3000, 7000, 6000, 9000, 0, 0, 11, 17260, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Hearthglen Mastiff - IC - Cast Bite'),
(901492, 0, 0, 0, 0, 0, 100, 0, 3000, 7000, 6000, 9000, 0, 0, 11, 17260, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Tyr''s Hand Mastiff - IC - Cast Bite');

-- Loot = own entry: Diseased Wolf 1817's beast parts (no wolf meat) + world-loot references of the entry's levels
DELETE FROM `creature_loot_template` WHERE `Entry` IN (901490, 901491, 901492);
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
(901490, 3, 1000052, 0, 0, 1, 5, 1, 1, 'Scarlet Mastiff - World Loot Level 52'),
(901490, 1, 1000053, 0, 0, 1, 5, 1, 1, 'Scarlet Mastiff - World Loot Level 53'),
(901490, 2, 1000054, 0, 0, 1, 5, 1, 1, 'Scarlet Mastiff - World Loot Level 54'),
(901490, 4583, 0, 33, 0, 1, 0, 1, 1, 'Scarlet Mastiff - Thick Furry Mane'),
(901490, 4584, 0, 12.5, 0, 1, 0, 1, 1, 'Scarlet Mastiff - Large Trophy Paw'),
(901490, 8146, 0, 6, 0, 1, 0, 1, 1, 'Scarlet Mastiff - Wicked Claw'),
(901491, 1, 1000055, 0, 0, 1, 5, 1, 1, 'Hearthglen Mastiff - World Loot Level 55'),
(901491, 2, 1000056, 0, 0, 1, 5, 1, 1, 'Hearthglen Mastiff - World Loot Level 56'),
(901491, 3, 1000057, 0, 0, 1, 5, 1, 1, 'Hearthglen Mastiff - World Loot Level 57'),
(901491, 4583, 0, 33, 0, 1, 0, 1, 1, 'Hearthglen Mastiff - Thick Furry Mane'),
(901491, 4584, 0, 12.5, 0, 1, 0, 1, 1, 'Hearthglen Mastiff - Large Trophy Paw'),
(901491, 8146, 0, 6, 0, 1, 0, 1, 1, 'Hearthglen Mastiff - Wicked Claw'),
(901492, 1, 1000056, 0, 0, 1, 5, 1, 1, 'Tyr''s Hand Mastiff - World Loot Level 56'),
(901492, 2, 1000057, 0, 0, 1, 5, 1, 1, 'Tyr''s Hand Mastiff - World Loot Level 57'),
(901492, 3, 1000058, 0, 0, 1, 5, 1, 1, 'Tyr''s Hand Mastiff - World Loot Level 58'),
(901492, 4583, 0, 33, 0, 1, 0, 1, 1, 'Tyr''s Hand Mastiff - Thick Furry Mane'),
(901492, 4584, 0, 12.5, 0, 1, 0, 1, 1, 'Tyr''s Hand Mastiff - Large Trophy Paw'),
(901492, 8146, 0, 6, 0, 1, 0, 1, 1, 'Tyr''s Hand Mastiff - Wicked Claw');

-- ---------------------------------------------------------------------------------------------------
-- Spawns: guid block 14149000-14149099 (ACF-149B; below 0xFFFFFF), map 0, wander 8 yd, 5 min respawn
-- ---------------------------------------------------------------------------------------------------
DELETE FROM `creature` WHERE `guid` BETWEEN 14149000 AND 14149099;
INSERT INTO `creature` (`guid`, `id`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `equipment_id`, `position_x`, `position_y`, `position_z`, `orientation`, `spawntimesecs`, `wander_distance`, `currentwaypoint`, `curhealth`, `curmana`, `MovementType`, `npcflag`, `unit_flags`, `dynamicflags`, `ScriptName`, `VerifiedBuild`, `CreateObject`, `Comment`) VALUES
-- Scarlet Mastiff 901490: WPL Felstone Field (2), Dalson's Tears (2), Ruins of Andorhal (1); EPL Scarlet Base Camp (3)
(14149001, 901490, 0, 28, 0, 1, 1, 0, 1851.760, -1328.400, 62.417, 0.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Felstone Field'),
(14149002, 901490, 0, 28, 0, 1, 1, 0, 1765.110, -1237.333, 59.965, 0.247, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Felstone Field'),
(14149003, 901490, 0, 28, 0, 1, 1, 0, 1887.090, -1612.130, 60.425, 0.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Dalson''s Tears'),
(14149004, 901490, 0, 28, 0, 1, 1, 0, 1912.900, -1619.900, 61.880, 4.874, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Dalson''s Tears'),
(14149005, 901490, 0, 28, 0, 1, 1, 0, 1432.740, -1459.810, 54.507, 1.116, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Ruins of Andorhal'),
(14149006, 901490, 0, 139, 0, 1, 1, 0, 1666.580, -4812.070, 86.433, 0.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Scarlet Base Camp'),
(14149007, 901490, 0, 139, 0, 1, 1, 0, 1619.770, -4777.130, 91.467, 0.247, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Scarlet Base Camp'),
(14149008, 901490, 0, 139, 0, 1, 1, 0, 1620.100, -4838.940, 88.298, 0.612, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Scarlet Base Camp'),
-- Hearthglen Mastiff 901491: WPL Northridge Lumber Camp (3), Hearthglen (4)
(14149011, 901491, 0, 28, 0, 1, 1, 0, 2373.740, -1675.710, 105.788, 0.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Northridge Lumber Camp'),
(14149012, 901491, 0, 28, 0, 1, 1, 0, 2396.677, -1474.658, 104.674, 0.247, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Northridge Lumber Camp'),
(14149013, 901491, 0, 28, 0, 1, 1, 0, 2480.490, -1623.510, 104.763, 0.612, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Northridge Lumber Camp'),
(14149014, 901491, 0, 28, 0, 1, 1, 0, 2934.610, -1628.620, 146.798, 0.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Hearthglen'),
(14149015, 901491, 0, 28, 0, 1, 1, 0, 2794.667, -1421.460, 145.485, 0.247, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Hearthglen'),
(14149016, 901491, 0, 28, 0, 1, 1, 0, 2712.480, -1641.620, 131.536, 0.612, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Hearthglen'),
(14149017, 901491, 0, 28, 0, 1, 1, 0, 2988.630, -1420.030, 146.698, 2.153, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Hearthglen'),
-- Tyr's Hand Mastiff 901492: EPL Tyr's Hand (6)
(14149021, 901492, 0, 139, 0, 1, 1, 0, 1557.892, -5388.559, 80.267, 0.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Tyr''s Hand'),
(14149022, 901492, 0, 139, 0, 1, 1, 0, 1846.630, -5222.920, 108.350, 0.176, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Tyr''s Hand'),
(14149023, 901492, 0, 139, 0, 1, 1, 0, 1854.000, -5488.750, 106.473, 0.738, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Tyr''s Hand'),
(14149024, 901492, 0, 139, 0, 1, 1, 0, 1611.280, -5622.060, 101.225, 3.851, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Tyr''s Hand'),
(14149025, 901492, 0, 139, 0, 1, 1, 0, 1743.430, -5365.930, 75.812, 4.620, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Tyr''s Hand'),
(14149026, 901492, 0, 139, 0, 1, 1, 0, 1575.100, -5237.590, 95.349, 0.267, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149B Tyr''s Hand');
