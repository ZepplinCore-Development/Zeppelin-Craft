-- ACF-149F Hunter Pet Family - Goat and Ram: tameable rams in the classic zones (Justin, 2026-12-25).
--
-- The critter Ram 2098 (level 5) stood in Loch Modan, the Wetlands and the Alterac Mountains. Those spawns become real
-- beasts (family 57, type_flags 1 = tameable, neutral 190, no flee script), one entry per zone level, and Dun Morogh gets
-- a new wild herd:
--   901499 Snowdrift Ram  6-9 Dun Morogh (new)   901500 Hill Ram     11-14 Loch Modan
--   901501 Crag Ram     20-22 Wetlands           901502 Highland Ram 33-35 Alterac Mountains
-- Still critters: the two pairs of farm rams (guids 162028, 162029, 285022, 285023) on the sealed dwarven farms no
-- player can reach. Coats: the stock ram displays 10000-10003; no DBC / client patch change.
-- Built by Zeppelin-Tools/f149f-spawns/mk.py. New templates load at boot only: worldserver restart.

DELETE FROM `creature_template` WHERE `entry` IN (901499, 901500, 901501, 901502);
INSERT INTO `creature_template` SET
  `entry` = 901499,
  `name` = 'Snowdrift Ram',
  `subname` = '',
  `minlevel` = 6,
  `maxlevel` = 9,
  `exp` = 0,
  `faction` = 190,
  `speed_walk` = 1,
  `speed_run` = 0.857143,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 57,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901499,
  `skinloot` = 100002,
  `AIName` = '',
  `MovementType` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;
INSERT INTO `creature_template` SET
  `entry` = 901500,
  `name` = 'Hill Ram',
  `subname` = '',
  `minlevel` = 11,
  `maxlevel` = 14,
  `exp` = 0,
  `faction` = 190,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 57,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901500,
  `skinloot` = 100015,
  `AIName` = '',
  `MovementType` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;
INSERT INTO `creature_template` SET
  `entry` = 901501,
  `name` = 'Crag Ram',
  `subname` = '',
  `minlevel` = 20,
  `maxlevel` = 22,
  `exp` = 0,
  `faction` = 190,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 57,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901501,
  `skinloot` = 100005,
  `AIName` = '',
  `MovementType` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;
INSERT INTO `creature_template` SET
  `entry` = 901502,
  `name` = 'Highland Ram',
  `subname` = '',
  `minlevel` = 33,
  `maxlevel` = 35,
  `exp` = 0,
  `faction` = 190,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 57,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901502,
  `skinloot` = 100011,
  `AIName` = '',
  `MovementType` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (901499, 901500, 901501, 901502);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
(901499, 0, 10003, 1, 1, 0),
(901499, 1, 10000, 1, 1, 0),
(901500, 0, 10000, 1, 1, 0),
(901500, 1, 10001, 1, 1, 0),
(901500, 2, 10002, 1, 1, 0),
(901500, 3, 10003, 1, 1, 0),
(901501, 0, 10000, 1, 1, 0),
(901501, 1, 10001, 1, 1, 0),
(901501, 2, 10002, 1, 1, 0),
(901501, 3, 10003, 1, 1, 0),
(901502, 0, 10000, 1, 1, 0),
(901502, 1, 10001, 1, 1, 0),
(901502, 2, 10002, 1, 1, 0),
(901502, 3, 10003, 1, 1, 0);

-- Standing, as Ram 2098 (bytes2 1)
DELETE FROM `creature_template_addon` WHERE `entry` IN (901499, 901500, 901501, 901502);
INSERT INTO `creature_template_addon` (`entry`, `path_id`, `mount`, `bytes1`, `bytes2`, `emote`, `visibilityDistanceType`, `auras`) VALUES
(901499, 0, 0, 0, 1, 0, 0, ''),
(901500, 0, 0, 0, 1, 0, 0, ''),
(901501, 0, 0, 0, 1, 0, 0, ''),
(901502, 0, 0, 0, 1, 0, 0, '');

-- Loot = own entry: beast parts + the world-loot references of the entry's levels
DELETE FROM `creature_loot_template` WHERE `Entry` IN (901499, 901500, 901501, 901502);
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
(901499, 1, 1000006, 0, 0, 1, 5, 1, 1, 'Snowdrift Ram - World Loot Level 6'),
(901499, 2, 1000007, 0, 0, 1, 5, 1, 1, 'Snowdrift Ram - World Loot Level 7'),
(901499, 3, 1000008, 0, 0, 1, 5, 1, 1, 'Snowdrift Ram - World Loot Level 8'),
(901499, 4, 1000009, 0, 0, 1, 5, 1, 1, 'Snowdrift Ram - World Loot Level 9'),
(901499, 85185, 0, 60, 0, 1, 0, 1, 1, 'Snowdrift Ram - Shed Fur'),
(901500, 1, 1000011, 0, 0, 1, 5, 1, 1, 'Hill Ram - World Loot Level 11'),
(901500, 2, 1000012, 0, 0, 1, 5, 1, 1, 'Hill Ram - World Loot Level 12'),
(901500, 3, 1000013, 0, 0, 1, 5, 1, 1, 'Hill Ram - World Loot Level 13'),
(901500, 4, 1000014, 0, 0, 1, 5, 1, 1, 'Hill Ram - World Loot Level 14'),
(901500, 85185, 0, 60, 0, 1, 0, 1, 1, 'Hill Ram - Shed Fur'),
(901501, 1, 1000020, 0, 0, 1, 5, 1, 1, 'Crag Ram - World Loot Level 20'),
(901501, 2, 1000021, 0, 0, 1, 5, 1, 1, 'Crag Ram - World Loot Level 21'),
(901501, 3, 1000022, 0, 0, 1, 5, 1, 1, 'Crag Ram - World Loot Level 22'),
(901501, 85185, 0, 60, 0, 1, 0, 1, 1, 'Crag Ram - Shed Fur'),
(901501, 5871, 0, 8, 0, 1, 0, 1, 1, 'Crag Ram - Large Hoof'),
(901502, 1, 1000033, 0, 0, 1, 5, 1, 1, 'Highland Ram - World Loot Level 33'),
(901502, 2, 1000034, 0, 0, 1, 5, 1, 1, 'Highland Ram - World Loot Level 34'),
(901502, 3, 1000035, 0, 0, 1, 5, 1, 1, 'Highland Ram - World Loot Level 35'),
(901502, 85185, 0, 60, 0, 1, 0, 1, 1, 'Highland Ram - Shed Fur'),
(901502, 5871, 0, 8, 0, 1, 0, 1, 1, 'Highland Ram - Large Hoof');

-- Loch Modan: the stock spots are open ground a player walks to; only 8681 moves 36 yd, it stood 6 yd from a Hill Fox.
UPDATE `creature` SET `id` = 901500, `Comment` = 'ACF-149F Loch Modan' WHERE `guid` IN (8227, 9042, 8978, 8974, 8399, 8863);
UPDATE `creature` SET `id` = 901500, `position_x` = -4691.649, `position_y` = -2774.974, `position_z` = 329.864, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Loch Modan' WHERE `guid` = 8681;

-- Wetlands and Alterac: every stock ram stood on a mountain ledge no player can walk to (terrain steeper than 50 degrees
-- all round). Same spawns, moved to open ground below: 21+ yd from every other spawn, patrol, road and town, on the
-- zone's walkable ground (`zep world terrain deadzones`, then pick.py / reach.py).
UPDATE `creature` SET `id` = 901501, `position_x` = -4124.920, `position_y` = -2783.137, `position_z` = 22.326, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 9778;
UPDATE `creature` SET `id` = 901501, `position_x` = -4124.920, `position_y` = -2766.471, `position_z` = 21.378, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 9415;
UPDATE `creature` SET `id` = 901501, `position_x` = -4141.586, `position_y` = -2783.137, `position_z` = 24.403, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 9826;
UPDATE `creature` SET `id` = 901501, `position_x` = -4266.581, `position_y` = -2658.142, `position_z` = 62.860, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 9839;
UPDATE `creature` SET `id` = 901501, `position_x` = -4283.247, `position_y` = -2658.142, `position_z` = 67.202, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 10708;
UPDATE `creature` SET `id` = 901501, `position_x` = -4266.581, `position_y` = -2641.476, `position_z` = 63.265, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 10705;
UPDATE `creature` SET `id` = 901501, `position_x` = -4258.248, `position_y` = -2941.464, `position_z` = 11.582, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 9595;
UPDATE `creature` SET `id` = 901501, `position_x` = -4258.248, `position_y` = -2958.130, `position_z` = 13.570, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 9678;
UPDATE `creature` SET `id` = 901501, `position_x` = -4241.582, `position_y` = -2941.464, `position_z` = 11.584, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Wetlands' WHERE `guid` = 10709;
UPDATE `creature` SET `id` = 901502, `position_x` = 566.708, `position_y` = -1383.257, `position_z` = 80.739, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16580;
UPDATE `creature` SET `id` = 901502, `position_x` = 766.700, `position_y` = -849.945, `position_z` = 167.453, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16582;
UPDATE `creature` SET `id` = 901502, `position_x` = 783.366, `position_y` = -841.612, `position_z` = 165.341, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16620;
UPDATE `creature` SET `id` = 901502, `position_x` = 891.695, `position_y` = -866.611, `position_z` = 128.409, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16626;
UPDATE `creature` SET `id` = 901502, `position_x` = 983.358, `position_y` = -733.283, `position_z` = 109.563, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16618;
UPDATE `creature` SET `id` = 901502, `position_x` = 941.693, `position_y` = -441.628, `position_z` = 139.121, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16619;
UPDATE `creature` SET `id` = 901502, `position_x` = 400.048, `position_y` = -833.279, `position_z` = 128.126, `wander_distance` = 5, `MovementType` = 1, `Comment` = 'ACF-149F Alterac Mountains' WHERE `guid` = 16621;

-- Dun Morogh herd: guid block 14152000-14152099 (below 0xFFFFFF), groups of 2-4 in the dead zones of the level 6-9 ground.
DELETE FROM `creature` WHERE `guid` BETWEEN 14152000 AND 14152099;
INSERT INTO `creature` (`guid`, `id`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `equipment_id`, `position_x`, `position_y`, `position_z`, `orientation`, `spawntimesecs`, `wander_distance`, `currentwaypoint`, `curhealth`, `curmana`, `MovementType`, `npcflag`, `unit_flags`, `dynamicflags`, `ScriptName`, `VerifiedBuild`, `CreateObject`, `Comment`) VALUES
(14152000, 901499, 0, 1, 0, 1, 1, 0, -5083.279, 225.076, 397.221, 0.447, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152001, 901499, 0, 1, 0, 1, 1, 0, -5066.613, 225.076, 390.588, 1.581, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152002, 901499, 0, 1, 0, 1, 1, 0, -5083.279, 208.410, 398.614, 0.871, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152003, 901499, 0, 1, 0, 1, 1, 0, -5099.945, 225.076, 399.888, 0.345, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152004, 901499, 0, 1, 0, 1, 1, 0, -5799.917, -1033.207, 399.039, 5.044, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152005, 901499, 0, 1, 0, 1, 1, 0, -5799.917, -1016.541, 396.875, 3.630, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152006, 901499, 0, 1, 0, 1, 1, 0, -5816.583, -1033.207, 396.000, 2.513, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152007, 901499, 0, 1, 0, 1, 1, 0, -5641.590, 491.732, 386.768, 0.385, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152008, 901499, 0, 1, 0, 1, 1, 0, -5641.590, 508.398, 387.198, 5.059, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152009, 901499, 0, 1, 0, 1, 1, 0, -5641.590, 475.066, 386.427, 1.181, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152010, 901499, 0, 1, 0, 1, 1, 0, -5616.591, 333.405, 388.450, 0.860, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152011, 901499, 0, 1, 0, 1, 1, 0, -5616.591, 350.071, 386.982, 2.422, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152012, 901499, 0, 1, 0, 1, 1, 0, -5708.254, -899.879, 400.693, 0.989, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh'),
(14152013, 901499, 0, 1, 0, 1, 1, 0, -5691.588, -899.879, 399.318, 2.544, 300, 5, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149F Dun Morogh');
