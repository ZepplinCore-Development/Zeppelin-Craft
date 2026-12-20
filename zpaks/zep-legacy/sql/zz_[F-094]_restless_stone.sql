-- ============================================================================
-- Restless Stone (F-094 / I-501)
-- ============================================================================
-- Alliance, Thalanaar, Thousand Needles. Sentinel Ysaria Duskleaf (9000015,
-- defined in zz_[F-094]_grimtotem_on_darkcloud.sql) wants the Thundering
-- Boulderkin that roam the Needles road just east of Thalanaar put down.
-- Boulderkin 4120 (8 spawns by Thalanaar, 14 in the zone) had no Alliance
-- quest (Horde: A Different Approach 9431, Purifying Earth). A different area
-- from Darkcloud, no prerequisite (hub rule: offered together).
-- Numbers as the other Thalanaar quests (lvl 28, 2000c, Darnassus 5).
-- ============================================================================

SET @QUESTID    := 91244;
SET @YSARIA     := 9000015;  -- Sentinel Ysaria Duskleaf, Thalanaar
SET @BOULDERKIN := 4120;     -- Thundering Boulderkin

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 28,
    `MinLevel` = 24,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 2000,
    `Flags` = 8,
    `RewardFactionID1` = 69,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredNpcOrGo1` = @BOULDERKIN,
    `RequiredNpcOrGoCount1` = 6,
    `LogTitle` = 'Restless Stone',
    `LogDescription` = 'Sentinel Ysaria Duskleaf at Thalanaar wants you to destroy 6 Thundering Boulderkin on the road east of Thalanaar.',
    `QuestDescription` = 'Listen. Do you hear it, under the wind? That rumble is not thunder.$B$BSince the Grimtotem began their work on Darkcloud, the stone itself has grown restless. Boulderkin - living rock, the size of a moonkin - have climbed up out of the canyons and now walk the road just east of our gate. They crush anything in their path, and our runners have learned to wait hours for them to pass.$B$BI cannot spare the Sentinels to break rocks, $N. You can. Clear six of them from the road.',
    `QuestCompletionLog` = 'Return to Sentinel Ysaria Duskleaf at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'The road still rumbles, $N.');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 4, 'Quiet at last. The runners will thank you, even if they never learn your name.$B$BThe stone will not rest for good until the Grimtotem stop what they are doing on Darkcloud. But today, at least, the road is ours.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@YSARIA, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@YSARIA, @QUESTID);

-- QUEST POI (WorldMapArea 61). Hull of the 8 Boulderkin spawns east of
-- Thalanaar (zep world quest poi-area --entry 4120, group 0), 5 points, on objective 0.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -4797, -1036, 0),
    (@QUESTID, 0, 1, -4346, -1038, 0),
    (@QUESTID, 0, 2, -4325, -985, 0),
    (@QUESTID, 0, 3, -4355, -792, 0),
    (@QUESTID, 0, 4, -4662, -906, 0),
    (@QUESTID, 1, 0, -4516, -797, 0);
