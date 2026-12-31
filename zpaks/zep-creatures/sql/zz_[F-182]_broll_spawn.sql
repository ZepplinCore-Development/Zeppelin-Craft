-- =====================================================================
-- F-182 Broll Bearmantle, quest giver at the Argent Tournament Grounds
-- Own template 900974, a copy of stock Broll 32376 with faction 35, so both
-- Alliance and Horde can take and hand in "The Cursed Runeblade" (91182).
-- Stock 32376 (faction 12) stays as it is: the Battle for the Undercity
-- spawn (guid 3109766) uses it, and it also starts and ends the stock
-- Alliance quests 13377 / 13371, which this Broll must not offer.
-- Fixed guid (custom 3110xxx block) for idempotency.
-- A new template loads at worldserver boot only.
-- =====================================================================

SET @BROLL      := 900974;
SET @BROLL_GUID := 3110700;

DELETE FROM `creature_template` WHERE `entry` = @BROLL;
INSERT INTO `creature_template` SET
    `entry` = @BROLL,
    `difficulty_entry_1` = 0,
    `difficulty_entry_2` = 0,
    `difficulty_entry_3` = 0,
    `KillCredit1` = 0,
    `KillCredit2` = 0,
    `name` = 'Broll Bearmantle',
    `subname` = '',
    `IconName` = '',
    `gossip_menu_id` = 0,
    `minlevel` = 80,
    `maxlevel` = 80,
    `exp` = 0,
    `faction` = 35,          -- friendly to both factions (32376 is 12, Stormwind)
    `npcflag` = 2,
    `speed_walk` = 1,
    `speed_run` = 1.14286,
    `speed_swim` = 1,
    `speed_flight` = 1,
    `detection_range` = 20,
    `rank` = 1,
    `dmgschool` = 0,
    `DamageModifier` = 7.5,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `BaseVariance` = 1,
    `RangeVariance` = 1,
    `unit_class` = 2,
    `unit_flags` = 33536,
    `unit_flags2` = 2048,
    `dynamicflags` = 0,
    `family` = 0,
    `type` = 7,
    `type_flags` = 0,
    `lootid` = 0,
    `pickpocketloot` = 0,
    `skinloot` = 0,
    `PetSpellDataId` = 0,
    `VehicleId` = 0,
    `mingold` = 0,
    `maxgold` = 0,
    `AIName` = '',
    `MovementType` = 0,
    `HoverHeight` = 1,
    `HealthModifier` = 250,
    `ManaModifier` = 250,
    `ArmorModifier` = 1,
    `ExperienceModifier` = 1,
    `RacialLeader` = 0,
    `movementId` = 0,
    `RegenHealth` = 1,
    `CreatureImmunitiesId` = 0,
    `flags_extra` = 0,
    `ScriptName` = '',
    `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` = @BROLL;
INSERT INTO `creature_template_model` SET
    `CreatureID`        = @BROLL,
    `Idx`               = 0,
    `CreatureDisplayID` = 26364,
    `DisplayScale`      = 1,
    `Probability`       = 1,
    `VerifiedBuild`     = 0;

DELETE FROM `creature_template_addon` WHERE `entry` = @BROLL;
INSERT INTO `creature_template_addon` SET
    `entry`                  = @BROLL,
    `visibilityDistanceType` = 3;

DELETE FROM `creature` WHERE `guid` = @BROLL_GUID;
INSERT INTO `creature` SET
    `guid`           = @BROLL_GUID,
    `id`            = @BROLL,
    `map`            = 571,        -- Icecrown
    `zoneId`         = 0,
    `areaId`         = 0,
    `spawnMask`      = 1,
    `phaseMask`      = 1,
    `position_x`     = 8465.0,
    `position_y`     = 1080.0,
    `position_z`     = 554.6,
    `orientation`    = 4.97,
    `spawntimesecs`  = 300,
    `MovementType`   = 0,
    `VerifiedBuild`  = 0;
