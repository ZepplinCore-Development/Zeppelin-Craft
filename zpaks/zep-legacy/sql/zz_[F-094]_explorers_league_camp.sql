-- ============================================================================
-- Explorers' League camp, Windbreak Canyon (F-094 / I-510)
-- ============================================================================
-- Alliance, Thousand Needles. The zone's only Alliance hubs are Thalanaar on
-- the Feralas border and the (neutral) Shimmering Flats, both far from the
-- cloud serpents, Roguefeathers and Silithid of the middle and south. This
-- file adds a small Explorers' League survey camp - one excavation tent, a
-- campfire and two dwarves - on flat, dry canyon floor in Windbreak Canyon
-- (area 2303), beside the Elder Cloud Serpents.
--
-- Spot: -5310,-2842 (terrain z -55.9, liquid_at.py dry, ground within 1 yd
-- over a 10 yd ring). Nearest camp or NPC 107 yd (Prate Cloudseer, on a ledge
-- 48 yd up); nearest Galak at Splithoof ~200 yd north. Cloud serpents are
-- faction 14 (enemies: players only), so they leave the dwarves alone.
-- Layout: everything sits off the tent's opening (tent o 4.0 faces south-west):
-- campfire 9 yd out front, a dwarf either side of it facing the fire, banner
-- by the front corner, supplies along the east side.
--
-- Looks reuse stock Explorers' League dwarves whose baked skins already ship
-- (zep-hd-curated BAKEDNPCTEXTURES): Archaeologist Hollee 2913 (display 1286,
-- female, lantern 2714) and Prospector Ryedol 2910 (display 4900, male).
-- The tent reuses stock template 193799 (ExcavationTent01, display 7211,
-- type 5); the fire is Basic Campfire 29784 (type 8, a cooking fire). Supplies
-- by the tent: two Stormwind crates 179972 with a barrel 179967 beside them, and a grain sack
-- 195197 (all stock type 5 with no script). Dig gear: stock Shovel 180651 (type 5).
-- Rope, harpy feather and banner have no decoration template in stock (rope pile
-- 186905 is a type 10 goober, the feathers 153239/186591 are type 3 chests), so
-- 900990-900992 are type 5 copies with no script. The banner is the green
-- dwarven ExcavationBannerStand02, display 10510 from zep-legacy/dbc/[I-510]_gameobjectdisplayinfo.sql
-- (client side: needs PATCH-Z). The feather sits on top of the first crate (crate z + 1.24).
-- Quests at this camp: Cloud Serpent Scales (91259, Tilda), Roguefeather
-- Raiders (91260, Hargun) and The Hive Beneath the Flats (91261, Hargun).
-- ============================================================================

SET @TILDA       := 9000016;  -- Archaeologist Tilda Brassvein (quest giver)
SET @HARGUN      := 9000017;  -- Prospector Hargun Flintbeard
SET @TILDA_GUID  := 3111051;
SET @HARGUN_GUID := 3111052;
SET @TENT        := 193799;   -- stock, ExcavationTent01 (display 7211)
SET @FIRE        := 29784;    -- stock, Basic Campfire
SET @TENT_GUID   := 3111100;
SET @FIRE_GUID   := 3111101;
SET @CRATE       := 179972;   -- stock, Stormwind Crate 01 (display 31)
SET @BARREL      := 179967;   -- stock, Barrel 01 (display 32)
SET @SACK        := 195197;   -- stock, Grain Sack 02 (display 5471)
SET @CRATE1_GUID := 3111102;
SET @CRATE2_GUID := 3111103;
SET @BARREL_GUID := 3111104;
SET @SACK_GUID   := 3111105;
SET @SHOVEL      := 180651;   -- stock, Shovel (display 6479)
SET @ROPE        := 900990;   -- ours, rope coil (display 7538)
SET @FEATHER     := 900991;   -- ours, harpy feather (display 2630)
SET @BANNER      := 900992;   -- ours, Explorers' League banner (display 10510)
SET @SHOVEL_GUID := 3111106;
SET @ROPE_GUID   := 3111107;
SET @FEATHER_GUID := 3111108;
SET @BANNER_GUID := 3111109;

-- ARCHAEOLOGIST TILDA BRASSVEIN - quest giver
DELETE FROM `creature_template` WHERE `entry` = @TILDA;
INSERT INTO `creature_template` SET
    `entry` = @TILDA,
    `name` = 'Archaeologist Tilda Brassvein',
    `subname` = 'Explorers'' League',
    `minlevel` = 32,
    `maxlevel` = 32,
    `faction` = 55,
    `npcflag` = 2,
    `speed_walk` = 1,
    `speed_run` = 1.14286,
    `unit_class` = 1,
    `unit_flags` = 512,
    `unit_flags2` = 2048,
    `type` = 7,
    `HealthModifier` = 1.05,
    `DamageModifier` = 0.95,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `flags_extra` = 2,
    `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` = @TILDA;
INSERT INTO `creature_template_model` SET
    `CreatureID` = @TILDA,
    `Idx` = 0,
    `CreatureDisplayID` = 1286,
    `DisplayScale` = 1,
    `Probability` = 1,
    `VerifiedBuild` = 0;

DELETE FROM `creature_equip_template` WHERE `CreatureID` = @TILDA;
INSERT INTO `creature_equip_template` (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
    (@TILDA, 1, 2714, 0, 0, 0);

-- PROSPECTOR HARGUN FLINTBEARD - quest giver
DELETE FROM `creature_template` WHERE `entry` = @HARGUN;
INSERT INTO `creature_template` SET
    `entry` = @HARGUN,
    `name` = 'Prospector Hargun Flintbeard',
    `subname` = 'Explorers'' League',
    `minlevel` = 32,
    `maxlevel` = 32,
    `faction` = 55,
    `npcflag` = 2,
    `speed_walk` = 1,
    `speed_run` = 1.14286,
    `unit_class` = 1,
    `unit_flags` = 512,
    `unit_flags2` = 2048,
    `type` = 7,
    `HealthModifier` = 1.05,
    `DamageModifier` = 0.95,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `flags_extra` = 2,
    `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` = @HARGUN;
INSERT INTO `creature_template_model` SET
    `CreatureID` = @HARGUN,
    `Idx` = 0,
    `CreatureDisplayID` = 4900,
    `DisplayScale` = 1,
    `Probability` = 1,
    `VerifiedBuild` = 0;

DELETE FROM `creature_equip_template` WHERE `CreatureID` = @HARGUN;
INSERT INTO `creature_equip_template` (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
    (@HARGUN, 1, 1910, 0, 0, 0);

-- SPAWNS - explicit guids (guid-less INSERTs land in the F-011 AUTO block and
-- get wiped). Terrain z from MapHeightReader, all dry.
DELETE FROM `creature` WHERE `id` IN (@TILDA, @HARGUN) OR `guid` IN (@TILDA_GUID, @HARGUN_GUID);
INSERT INTO `creature` SET
    `guid` = @TILDA_GUID,
    `id` = @TILDA,
    `map` = 1,
    `zoneId` = 0,
    `areaId` = 0,
    `spawnMask` = 1,
    `phaseMask` = 1,
    `equipment_id` = 1,
    `position_x` = -5305.8,
    `position_y` = -2844.6,
    `position_z` = -56.18,
    `orientation` = 2.43,
    `spawntimesecs` = 300,
    `wander_distance` = 0,
    `MovementType` = 0,
    `VerifiedBuild` = 0;
INSERT INTO `creature` SET
    `guid` = @HARGUN_GUID,
    `id` = @HARGUN,
    `map` = 1,
    `zoneId` = 0,
    `areaId` = 0,
    `spawnMask` = 1,
    `phaseMask` = 1,
    `equipment_id` = 1,
    `position_x` = -5310.0,
    `position_y` = -2841.0,
    `position_z` = -55.79,
    `orientation` = 5.57,
    `spawntimesecs` = 300,
    `wander_distance` = 0,
    `MovementType` = 0,
    `VerifiedBuild` = 0;

-- TENT, CAMPFIRE AND SUPPLIES (rotation2/3 = sin/cos of half the orientation)
DELETE FROM `gameobject_template` WHERE `entry` IN (@ROPE, @FEATHER, @BANNER);
INSERT INTO `gameobject_template` (`entry`, `type`, `displayId`, `name`, `size`, `AIName`, `ScriptName`) VALUES
    (@ROPE, 5, 7538, 'Coil of Rope', 1, '', ''),
    (@FEATHER, 5, 2630, 'Roguefeather Plume', 1, '', ''),
    (@BANNER, 5, 10510, 'Explorers'' League Banner', 1, '', '');

DELETE FROM `gameobject` WHERE `guid` IN (@TENT_GUID, @FIRE_GUID, @CRATE1_GUID, @CRATE2_GUID, @BARREL_GUID, @SACK_GUID,
    @SHOVEL_GUID, @ROPE_GUID, @FEATHER_GUID, @BANNER_GUID);
INSERT INTO `gameobject` (`guid`, `id`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`, `orientation`, `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecs`, `animprogress`, `state`, `ScriptName`, `VerifiedBuild`, `Comment`) VALUES
    (@TENT_GUID, @TENT, 1, 0, 0, 1, 1, -5302.0, -2836.0, -55.4, 4.0, 0, 0, 0.909297, -0.416147, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp tent'),
    (@FIRE_GUID, @FIRE, 1, 0, 0, 1, 1, -5307.9, -2842.8, -55.98, 0.0, 0, 0, 0, 1, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp fire'),
    (@CRATE1_GUID, @CRATE, 1, 0, 0, 1, 1, -5295.5, -2842.5, -55.93, 0.6, 0, 0, 0.29552, 0.955336, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp crate'),
    (@CRATE2_GUID, @CRATE, 1, 0, 0, 1, 1, -5293.5, -2839.5, -55.47, 1.1, 0, 0, 0.522687, 0.852525, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp crate'),
    (@BARREL_GUID, @BARREL, 1, 0, 0, 1, 1, -5296.5, -2839.6, -55.73, 0.0, 0, 0, 0, 1, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp barrel'),
    (@SACK_GUID, @SACK, 1, 0, 0, 1, 1, -5297.5, -2846.0, -56.29, 2.3, 0, 0, 0.912764, 0.408487, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp grain sack'),
    (@SHOVEL_GUID, @SHOVEL, 1, 0, 0, 1, 1, -5297.5, -2833.5, -55.18, 2.0, 0, 0, 0.841471, 0.540302, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp shovel'),
    (@ROPE_GUID, @ROPE, 1, 0, 0, 1, 1, -5292.5, -2843.0, -55.61, 0.4, 0, 0, 0.198669, 0.980067, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp rope'),
    (@FEATHER_GUID, @FEATHER, 1, 0, 0, 1, 1, -5295.5, -2842.5, -54.69, 1.6, 0, 0, 0.717356, 0.696707, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp feather on crate'),
    (@BANNER_GUID, @BANNER, 1, 0, 0, 1, 1, -5307.6, -2836.4, -55.36, 4.0, 0, 0, 0.909297, -0.416147, 120, 255, 1, '', 0, 'F-094 I-510 Explorers'' League camp banner');
