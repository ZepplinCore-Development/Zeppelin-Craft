-- ============================================================================
-- Galak Raiders (F-094 / I-500)
-- ============================================================================
-- Alliance, Thalanaar (Feralas border), Thousand Needles. Falfindel Waywarder
-- (4048) wants the Galak raiders at Camp E'thok, 500 yd south-east of
-- Thalanaar, thinned. Galak Marauder 4099 / Stormer 4097 had no Alliance quest
-- (gap scan 2026-12-13). Offered together with Thalanaar's Stolen Supplies
-- (91240, same camp: hub rule, never chained).
-- Numbers follow the Horde Pacify the Centaur 4841 (lvl 25, 1800c, rep 5);
-- reputation Darnassus (69) as Ashenvale Alliance 25-30 quests.
-- ============================================================================

SET @QUESTID    := 91239;
SET @FALFINDEL  := 4048;   -- Falfindel Waywarder, Thalanaar (npcflag 2 already)
SET @MARAUDER   := 4099;   -- Galak Marauder
SET @STORMER    := 4097;   -- Galak Stormer

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 27,
    `MinLevel` = 23,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 1800,
    `Flags` = 8,
    `RewardFactionID1` = 69,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredNpcOrGo1` = @MARAUDER,
    `RequiredNpcOrGoCount1` = 6,
    `RequiredNpcOrGo2` = @STORMER,
    `RequiredNpcOrGoCount2` = 6,
    `LogTitle` = 'Galak Raiders',
    `LogDescription` = 'Falfindel Waywarder at Thalanaar wants you to kill 6 Galak Marauders and 6 Galak Stormers at Camp E''thok.',
    `QuestDescription` = 'Thalanaar watches two roads, $N: the forest road west into Feralas, and the stony one east down into the Needles. Lately it is the eastern road that keeps me awake.$B$BThe Galak centaur have pushed their camp right up to our threshold. Camp E''thok lies just south-east of here, and from it their marauders ride out to ambush our runners while their stormers call the wind down on anyone who resists.$B$BThe Sentinels cannot leave the outpost unguarded. Go to Camp E''thok and teach the Galak that this road belongs to the Kaldorei.',
    `QuestCompletionLog` = 'Return to Falfindel Waywarder at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'The road is quiet tonight. Is that your doing, $N, or are the Galak only gathering their strength?');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 2, 'Well fought. The Galak are proud, and pride bleeds easily. They will think twice before riding on Thalanaar''s road again.$B$BBut E''thok is only their forward camp. The rest of the warband still holds Splithoof Crag, deeper in the Needles.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@FALFINDEL, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@FALFINDEL, @QUESTID);

-- QUEST POI (Thousand Needles WorldMapArea 61). Camp E'thok hull of the 22 Galak
-- Marauder / Stormer / Mauler spawns there (zep world quest poi-area --entry 4099,4097,4095,
-- group 1), 7 points, on both kill objectives (0, 1). -1 = turn-in at Falfindel.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1,  1, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 2, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -4735, -1459, 0),
    (@QUESTID, 0, 1, -4718, -1497, 0),
    (@QUESTID, 0, 2, -4691, -1486, 0),
    (@QUESTID, 0, 3, -4577, -1366, 0),
    (@QUESTID, 0, 4, -4492, -1160, 0),
    (@QUESTID, 0, 5, -4625, -1124, 0),
    (@QUESTID, 0, 6, -4691, -1212, 0),
    (@QUESTID, 1, 0, -4735, -1459, 0),
    (@QUESTID, 1, 1, -4718, -1497, 0),
    (@QUESTID, 1, 2, -4691, -1486, 0),
    (@QUESTID, 1, 3, -4577, -1366, 0),
    (@QUESTID, 1, 4, -4492, -1160, 0),
    (@QUESTID, 1, 5, -4625, -1124, 0),
    (@QUESTID, 1, 6, -4691, -1212, 0),
    (@QUESTID, 2, 0, -4524, -788, 0);
