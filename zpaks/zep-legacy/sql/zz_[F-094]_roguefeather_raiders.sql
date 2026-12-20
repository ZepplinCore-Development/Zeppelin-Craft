-- ============================================================================
-- Roguefeather Raiders (F-094 / I-510)
-- ============================================================================
-- Alliance, Explorers' League camp in Windbreak Canyon, Thousand Needles.
-- Prospector Hargun Flintbeard (9000017, defined in
-- zz_[F-094]_explorers_league_camp.sql) wants the Screeching Roguefeathers
-- 4101 of Screeching Canyon (west, past Freewind Post) thinned out: they rob the League's supply runs
-- from Thalanaar. Roguefeathers had no Alliance quest; the Horde have our
-- Roguefeathers (91238, Freewind Post), which this follows for numbers
-- (lvl 30, 2200c). Kill only: 11 spawns, 8 needed. No gear (Alliance 21-30
-- would go to 3 of 13 = 23% against the stock 18%). Ironforge 5.
-- ============================================================================

SET @QUESTID      := 91260;
SET @HARGUN       := 9000017;  -- Prospector Hargun Flintbeard
SET @ROGUEFEATHER := 4101;     -- Screeching Roguefeather

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 30,
    `MinLevel` = 25,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 2200,
    `Flags` = 8,
    `RewardFactionID1` = 47,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredNpcOrGo1` = @ROGUEFEATHER,
    `RequiredNpcOrGoCount1` = 8,
    `LogTitle` = 'Roguefeather Raiders',
    `LogDescription` = 'Prospector Hargun Flintbeard at the Explorers'' League camp in Windbreak Canyon wants you to kill 8 Screeching Roguefeathers in Screeching Canyon.',
    `QuestDescription` = 'Every crate we get out here comes down the canyon from Thalanaar, $N, and half of them never reach us. Harpies. Roguefeathers, the night elves call the boldest ones - they nest in Screeching Canyon, west of here past Freewind Post, and drop on anything that moves along the road.$B$BLast week it was our rope and our lamp oil. The week before, my good hammer. I''ve no use for a harpy, but I''ve every use for a hammer.$B$BGo up to Screeching Canyon and teach eight of those Roguefeathers that the League''s crates bite back.',
    `QuestCompletionLog` = 'Return to Prospector Hargun Flintbeard at the Explorers'' League camp in Thousand Needles.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Still hearing them screech, I am. The canyon carries it all the way down here.');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 4, 'Eight of them! That''ll make the rest think twice before they dive on a League crate.$B$BHere - it''s not much, but the League takes care of those who take care of it.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@HARGUN, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@HARGUN, @QUESTID);

-- QUEST POI (WorldMapArea 61). Hull of the 11 Screeching Roguefeather spawns
-- (zep world quest poi-area --entry 4101), 7 points, on ObjectiveIndex 0 = RequiredNpcOrGo1.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5649, -1603, 0),
    (@QUESTID, 0, 1, -5626, -1622, 0),
    (@QUESTID, 0, 2, -5425, -1723, 0),
    (@QUESTID, 0, 3, -5342, -1672, 0),
    (@QUESTID, 0, 4, -5317, -1642, 0),
    (@QUESTID, 0, 5, -5321, -1598, 0),
    (@QUESTID, 0, 6, -5541, -1563, 0),
    (@QUESTID, 1, 0, -5310, -2841, 0);
