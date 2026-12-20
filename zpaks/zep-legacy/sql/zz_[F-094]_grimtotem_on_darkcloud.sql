-- ============================================================================
-- Grimtotem on Darkcloud (F-094 / I-501)
-- ============================================================================
-- Alliance, Thalanaar, Thousand Needles. Thalanaar had one quest giver
-- (Falfindel Waywarder), so this file adds a second: Sentinel Ysaria Duskleaf
-- (9000015), a Sentinel copied from Sentinel Melyria Frostshadow 3880 (display
-- 1957, same faction / class / flags), standing 12 yd east of Falfindel.
-- Her quest sends you to Darkcloud Pinnacle (about 1,300 yd south-east), where
-- the Grimtotem Geomancer 10760 / Stomper 10759 had no quest for either side
-- (Horde has only Grimtotem Spying 5064, a note pickup). Offered together with
-- Embers of Darkcloud (91243, same mesa: hub rule).
-- Numbers follow Grimtotem Spying 5064 (lvl 28) with 2200c, Darnassus 5.
-- ============================================================================

SET @QUESTID    := 91242;
SET @YSARIA     := 9000015;  -- Sentinel Ysaria Duskleaf (new)
SET @YSARIA_GUID := 3111050;
SET @GEOMANCER  := 10760;    -- Grimtotem Geomancer
SET @STOMPER    := 10759;    -- Grimtotem Stomper

-- SENTINEL YSARIA DUSKLEAF - quest giver at Thalanaar
DELETE FROM `creature_template` WHERE `entry` = @YSARIA;
INSERT INTO `creature_template` SET
    `entry` = @YSARIA,
    `name` = 'Sentinel Ysaria Duskleaf',
    `minlevel` = 30,
    `maxlevel` = 30,
    `faction` = 80,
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

DELETE FROM `creature_template_model` WHERE `CreatureID` = @YSARIA;
INSERT INTO `creature_template_model` SET
    `CreatureID` = @YSARIA,
    `Idx` = 0,
    `CreatureDisplayID` = 1957,
    `DisplayScale` = 1,
    `Probability` = 1,
    `VerifiedBuild` = 0;

-- Glaive as Sentinel Melyria (equip 5258)
DELETE FROM `creature_equip_template` WHERE `CreatureID` = @YSARIA;
INSERT INTO `creature_equip_template` (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
    (@YSARIA, 1, 0, 0, 5258, 0);

-- Explicit guid (guid-less INSERTs land in the F-011 AUTO block and get wiped).
-- Dry ground, terrain z -44.1 (liquid_at.py: dry).
DELETE FROM `creature` WHERE `id` = @YSARIA OR `guid` = @YSARIA_GUID;
INSERT INTO `creature` SET
    `guid` = @YSARIA_GUID,
    `id` = @YSARIA,
    `map` = 1,
    `zoneId` = 0,
    `areaId` = 0,
    `spawnMask` = 1,
    `phaseMask` = 1,
    `equipment_id` = 1,
    `position_x` = -4516.0,
    `position_y` = -797.0,
    `position_z` = -44.1,
    `orientation` = 2.2,
    `spawntimesecs` = 300,
    `wander_distance` = 0,
    `MovementType` = 0,
    `VerifiedBuild` = 0;

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 28,
    `MinLevel` = 24,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 2200,
    `Flags` = 8,
    `RewardFactionID1` = 69,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredNpcOrGo1` = @GEOMANCER,
    `RequiredNpcOrGoCount1` = 8,
    `RequiredNpcOrGo2` = @STOMPER,
    `RequiredNpcOrGoCount2` = 8,
    `LogTitle` = 'Grimtotem on Darkcloud',
    `LogDescription` = 'Sentinel Ysaria Duskleaf at Thalanaar wants you to kill 8 Grimtotem Geomancers and 8 Grimtotem Stompers on Darkcloud Pinnacle.',
    `QuestDescription` = 'You have seen the tall mesa to the south-east, $C, the one that wears a crown of cloud even on clear days? That is Darkcloud Pinnacle, and the Grimtotem tauren have claimed it.$B$BThey are not like the tauren of Thunder Bluff. The Grimtotem hate every race that is not their own, and their geomancers have been doing something up there - binding the fire of the earth itself. At night the cloud over the Pinnacle glows red.$B$BWhatever they are building, I would rather it never finished. Climb the Pinnacle and kill their geomancers, and the stompers that guard them. Pass Camp E''thok carefully on the way; the Galak will not let you by unchallenged.',
    `QuestCompletionLog` = 'Return to Sentinel Ysaria Duskleaf at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'The cloud over the Pinnacle still glows at night. Have you been up there, $N?');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 2, 'Without their geomancers the Grimtotem are only angry tauren on a rock. Angry tauren I can live with.$B$BElune guide you, $N. You have done Thalanaar a great service.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@YSARIA, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@YSARIA, @QUESTID);

-- QUEST POI (WorldMapArea 61). Darkcloud Pinnacle hull of the 32 Grimtotem
-- spawns (zep world quest poi-area --entry 10760,10759), 9 points, on both kill objectives.
-- -1 = turn-in at Ysaria.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1,  1, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 2, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5192, -2166, 0),
    (@QUESTID, 0, 1, -4754, -2159, 0),
    (@QUESTID, 0, 2, -4726, -2151, 0),
    (@QUESTID, 0, 3, -4721, -2126, 0),
    (@QUESTID, 0, 4, -4728, -1853, 0),
    (@QUESTID, 0, 5, -4834, -1809, 0),
    (@QUESTID, 0, 6, -4929, -1816, 0),
    (@QUESTID, 0, 7, -5136, -1897, 0),
    (@QUESTID, 0, 8, -5153, -1943, 0),
    (@QUESTID, 1, 0, -5192, -2166, 0),
    (@QUESTID, 1, 1, -4754, -2159, 0),
    (@QUESTID, 1, 2, -4726, -2151, 0),
    (@QUESTID, 1, 3, -4721, -2126, 0),
    (@QUESTID, 1, 4, -4728, -1853, 0),
    (@QUESTID, 1, 5, -4834, -1809, 0),
    (@QUESTID, 1, 6, -4929, -1816, 0),
    (@QUESTID, 1, 7, -5136, -1897, 0),
    (@QUESTID, 1, 8, -5153, -1943, 0),
    (@QUESTID, 2, 0, -4516, -797, 0);
