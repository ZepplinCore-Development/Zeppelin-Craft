-- ACF-149C Hunter Pet Family - Fox: tameable foxes outside Gilneas (ACI-592 classic-zone foxes).
--
-- Foxes were tameable only in Gilneas (Blackwald Fox 37492, Fox 36512 / 38881), which only worgen reach.
-- New wild foxes, modelled on Blackwald Fox 37492 (family 50, beast, type_flags 1 = tameable, neutral 190):
--   901493 Hill Fox        11-14  Loch Modan (Alliance; retail Cata name of the Loch Modan fox)
--   901494 Silverpine Fox  12-15  Silverpine Forest (Horde)
-- Coats: the shipped mistfox displays 30301 (red) and 30302 (brown) only; no DBC / PATCH-Z change.
-- Spots: `zep world terrain deadzones-fill "<zone>" --min-radius 32 ...` (ACF-170): open, walkable ground with no
-- spawns or patrols, >= 20 yd from any spawn, off roads and towns; clusters whose level band does not fit skipped.
--
-- New templates and creature_template_model load at boot only: worldserver restart.

-- ---------------------------------------------------------------------------------------------------
-- Templates (de-L33TER `normal` band, wander 8 yd)
-- ---------------------------------------------------------------------------------------------------
DELETE FROM `creature_template` WHERE `entry` IN (901493, 901494);
INSERT INTO `creature_template` SET
  `entry` = 901493,
  `name` = 'Hill Fox',
  `subname` = '',
  `minlevel` = 11,
  `maxlevel` = 14,
  `faction` = 190,
  `speed_walk` = 1,
  `speed_run` = 0.992063,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 50,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901493,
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
  `entry` = 901494,
  `name` = 'Silverpine Fox',
  `subname` = '',
  `minlevel` = 12,
  `maxlevel` = 15,
  `faction` = 190,
  `speed_walk` = 1,
  `speed_run` = 0.992063,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `family` = 50,
  `type` = 1,
  `type_flags` = 1,
  `lootid` = 901494,
  `skinloot` = 100015,
  `AIName` = '',
  `MovementType` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `VerifiedBuild` = 0;

-- Red and brown mistfox coats, as Blackwald Fox 37492
DELETE FROM `creature_template_model` WHERE `CreatureID` IN (901493, 901494);
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
(901493, 0, 30301, 1, 1, 0), (901493, 1, 30302, 1, 1, 0),
(901494, 0, 30301, 1, 1, 0), (901494, 1, 30302, 1, 1, 0);

-- Standing, as Blackwald Fox 37492 (bytes2 1)
DELETE FROM `creature_template_addon` WHERE `entry` IN (901493, 901494);
INSERT INTO `creature_template_addon` (`entry`, `path_id`, `mount`, `bytes1`, `bytes2`, `emote`, `visibilityDistanceType`, `auras`) VALUES
(901493, 0, 0, 0, 1, 0, 0, ''),
(901494, 0, 0, 0, 1, 0, 0, '');

-- Loot = own entry: Blackwald Fox's beast parts (Shed Fur, Fractured Canine) + world-loot references of the entry's levels
DELETE FROM `creature_loot_template` WHERE `Entry` IN (901493, 901494);
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
(901493, 1, 1000011, 0, 0, 1, 5, 1, 1, 'Hill Fox - World Loot Level 11'),
(901493, 2, 1000012, 0, 0, 1, 5, 1, 1, 'Hill Fox - World Loot Level 12'),
(901493, 3, 1000013, 0, 0, 1, 5, 1, 1, 'Hill Fox - World Loot Level 13'),
(901493, 4, 1000014, 0, 0, 1, 5, 1, 1, 'Hill Fox - World Loot Level 14'),
(901493, 85185, 0, 60, 0, 1, 0, 1, 1, 'Hill Fox - Shed Fur'),
(901493, 3299, 0, 18, 0, 1, 0, 1, 1, 'Hill Fox - Fractured Canine'),
(901494, 1, 1000012, 0, 0, 1, 5, 1, 1, 'Silverpine Fox - World Loot Level 12'),
(901494, 2, 1000013, 0, 0, 1, 5, 1, 1, 'Silverpine Fox - World Loot Level 13'),
(901494, 3, 1000014, 0, 0, 1, 5, 1, 1, 'Silverpine Fox - World Loot Level 14'),
(901494, 4, 1000015, 0, 0, 1, 5, 1, 1, 'Silverpine Fox - World Loot Level 15'),
(901494, 85185, 0, 60, 0, 1, 0, 1, 1, 'Silverpine Fox - Shed Fur'),
(901494, 3299, 0, 18, 0, 1, 0, 1, 1, 'Silverpine Fox - Fractured Canine');

-- ---------------------------------------------------------------------------------------------------
-- Spawns: guid block 14150000-14150099 (ACF-149C; below 0xFFFFFF), map 0, wander 8 yd, 5 min respawn.
-- From `deadzones-fill "Loch Modan" --min-radius 32 --clearance 22 -n 2` / `"Silverpine Forest" --min-radius 32 -n 2`
-- (comment = dead-zone patch and its level band). Skipped: Loch Modan's 16-21 / 36-37 patches (Dark Iron, ogre,
-- Dragonmaw, Stonesplinter ground); Silverpine's Lordamere shore (18-20), the Ravenclaw slave pens (1-12), the
-- Greymane Wall (16-73), Ambermill (Crown Thugs) and the Mist Creeper nest.
-- Clearance: `zep world terrain density "<zone>" -g 14150001-14150099`.
-- ---------------------------------------------------------------------------------------------------
DELETE FROM `creature` WHERE `guid` BETWEEN 14150000 AND 14150099;
INSERT INTO `creature` (`guid`, `id`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `equipment_id`, `position_x`, `position_y`, `position_z`, `orientation`, `spawntimesecs`, `wander_distance`, `currentwaypoint`, `curhealth`, `curmana`, `MovementType`, `npcflag`, `unit_flags`, `dynamicflags`, `ScriptName`, `VerifiedBuild`, `CreateObject`, `Comment`) VALUES
-- Hill Fox 901493, Loch Modan (12)
(14150001, 901493, 0, 38, 0, 1, 1, 0, -5141.631, -2766.641, 333.630, 4.947, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Loch Modan NW (10-11)'),
(14150002, 901493, 0, 38, 0, 1, 1, 0, -5191.629, -2808.306, 339.401, 5.717, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Loch Modan NW (10-11)'),
(14150005, 901493, 0, 38, 0, 1, 1, 0, -5724.941, -3299.953, 306.632, 1.522, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Grizzlepaw Ridge (13-15)'),
(14150006, 901493, 0, 38, 0, 1, 1, 0, -5683.276, -3208.290, 319.170, 1.668, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Grizzlepaw Ridge (13-15)'),
(14150009, 901493, 0, 38, 0, 1, 1, 0, -5858.269, -3308.286, 294.610, 0.095, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Loch Modan S (13-15)'),
(14150013, 901493, 0, 38, 0, 1, 1, 0, -4991.637, -3116.627, 316.940, 3.252, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silver Stream Mine (10-13)'),
(14150015, 901493, 0, 38, 0, 1, 1, 0, -4991.637, -2841.638, 326.710, 0.039, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silver Stream Mine (10-12)'),
(14150017, 901493, 0, 38, 0, 1, 1, 0, -4724.981, -2849.971, 328.777, 2.889, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silver Stream Mine N (10-12)'),
(14150018, 901493, 0, 38, 0, 1, 1, 0, -4708.315, -2749.975, 325.891, 1.109, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silver Stream Mine N (10-12)'),
(14150019, 901493, 0, 38, 0, 1, 1, 0, -5199.962, -2949.967, 341.359, 2.915, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Loch Modan W (10-11)'),
(14150021, 901493, 0, 38, 0, 1, 1, 0, -5624.945, -3758.268, 318.465, 1.092, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Ironband''s Excavation Site (14-15)'),
(14150029, 901493, 0, 38, 0, 1, 1, 0, -5574.947, -3183.291, 329.845, 0.233, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Grizzlepaw Ridge (13-15)'),
-- Silverpine Fox 901494, Silverpine Forest (10)
(14150057, 901494, 0, 130, 0, 1, 1, 0, 933.360, 1883.407, 2.919, 0.764, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C North Tide''s Hollow (12-14)'),
(14150058, 901494, 0, 130, 0, 1, 1, 0, 1016.690, 1916.739, 10.133, 5.003, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C North Tide''s Hollow (12-14)'),
(14150059, 901494, 0, 130, 0, 1, 1, 0, 483.378, 1141.770, 95.959, 0.095, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silverpine central (10-13)'),
(14150060, 901494, 0, 130, 0, 1, 1, 0, -683.242, 1416.759, 16.655, 5.699, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silverpine south (15-17)'),
(14150061, 901494, 0, 130, 0, 1, 1, 0, 1033.356, 1650.083, 25.693, 1.911, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silverpine north (11-13)'),
(14150062, 901494, 0, 130, 0, 1, 1, 0, 1091.687, 1641.750, 28.867, 3.134, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silverpine north (11-13)'),
(14150063, 901494, 0, 130, 0, 1, 1, 0, 800.032, 1825.076, 7.047, 3.252, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C North Tide''s Hollow (12-14)'),
(14150064, 901494, 0, 130, 0, 1, 1, 0, 1233.348, 991.776, 37.393, 3.610, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C The Shining Strand (11-14)'),
(14150066, 901494, 0, 130, 0, 1, 1, 0, 1208.349, 1433.425, 50.724, 5.166, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silverpine north-east (11-13)'),
(14150067, 901494, 0, 130, 0, 1, 1, 0, 1208.349, 1400.093, 43.903, 2.889, 300, 8, 0, 1, 0, 1, 0, 0, 0, '', 0, 0, 'ACF-149C Silverpine north-east (11-13)');
