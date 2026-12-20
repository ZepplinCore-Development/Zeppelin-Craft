-- ============================================================================
-- Cloud Serpent Scales (F-094 / I-510)
-- ============================================================================
-- Alliance, Explorers' League camp in Windbreak Canyon, Thousand Needles.
-- Archaeologist Tilda Brassvein (9000016, defined in
-- zz_[F-094]_explorers_league_camp.sql) wants scales from the cloud serpents
-- around her camp. Cloud Serpent 4117, Venomous Cloud Serpent 4118 and Elder
-- Cloud Serpent 4119 (37 spawns, no quest for the Alliance) all drop them.
-- Numbers follow Embers of Darkcloud (91243, lvl 28) without the gear choice:
-- Thalanaar already has 2 gear quests of 7, and a third would put the zone's
-- Alliance 21-30 bracket well over the stock rate. Ironforge 5 (the League).
-- ============================================================================

SET @QUESTID  := 91259;
SET @TILDA    := 9000016;  -- Archaeologist Tilda Brassvein
SET @SCALE    := 58381;    -- Cloud Serpent Scale (quest item)
SET @SERPENT  := 4117;     -- Cloud Serpent
SET @VENOMOUS := 4118;     -- Venomous Cloud Serpent
SET @ELDER    := 4119;     -- Elder Cloud Serpent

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
    `RewardFactionID1` = 47,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredItemId1` = @SCALE,
    `RequiredItemCount1` = 8,
    `LogTitle` = 'Cloud Serpent Scales',
    `LogDescription` = 'Archaeologist Tilda Brassvein at the Explorers'' League camp in Windbreak Canyon wants 8 Cloud Serpent Scales.',
    `QuestDescription` = 'We came to Windbreak Canyon to read the cliffs, $N. Every layer of that rock is a page of history, and nobody has ever sat down and read this book.$B$BThe cloud serpents disagree. They nest up in the walls, and every time one of us climbs a rope to take a sample, down they come. Hargun has the scars, and our first tent is ribbons.$B$BWhile you''re thinning them out, bring me their scales. Light as leather and harder than mail - the armourers in Ironforge will pay the League well for a crate of them, and that pays for rope.',
    `QuestCompletionLog` = 'Return to Archaeologist Tilda Brassvein at the Explorers'' League camp in Thousand Needles.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Any luck with the serpents? Hargun won''t go up the ropes again until the sky''s a bit quieter.');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 4, 'Ha! Look at the sheen on these. Ironforge will be glad of them, and so will Hargun - the sky''s been quiet since you went out.$B$BThe League pays its debts, $N. Take this, and if you''re ever in Ironforge, tell them at the Hall of Explorers that Tilda sent you.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@TILDA, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@TILDA, @QUESTID);

-- QUEST ITEM - Cloud Serpent Scale (display 8284, as Fey Dragon Scale 5583)
DELETE FROM `item_template` WHERE `entry` = @SCALE;
INSERT INTO `item_template` SET
    `entry` = @SCALE,
    `class` = 12,
    `subclass` = 0,
    `name` = 'Cloud Serpent Scale',
    `displayid` = 8284,
    `Quality` = 1,
    `Flags` = 2048,
    `BuyCount` = 1,
    `ItemLevel` = 1,
    `maxcount` = 8,
    `stackable` = 8,
    `bonding` = 4,
    `Material` = 5,
    `VerifiedBuild` = 0;

-- LOOT - quest-only drop, 50% (26 spawns within reach of the camp, 8 needed)
DELETE FROM `creature_loot_template` WHERE `Item` = @SCALE;
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (@SERPENT,  @SCALE, 0, 50, 1, 1, 0, 1, 1, 'F-094 Cloud Serpent - Cloud Serpent Scale'),
    (@VENOMOUS, @SCALE, 0, 50, 1, 1, 0, 1, 1, 'F-094 Venomous Cloud Serpent - Cloud Serpent Scale'),
    (@ELDER,    @SCALE, 0, 50, 1, 1, 0, 1, 1, 'F-094 Elder Cloud Serpent - Cloud Serpent Scale');

DELETE FROM `creature_questitem` WHERE `ItemId` = @SCALE;
INSERT INTO `creature_questitem` (`CreatureEntry`, `Idx`, `ItemId`, `VerifiedBuild`) VALUES
    (@SERPENT,  0, @SCALE, 0),
    (@VENOMOUS, 0, @SCALE, 0),
    (@ELDER,    0, @SCALE, 0);

-- QUEST POI (WorldMapArea 61), ObjectiveIndex 4 = RequiredItemId1.
-- zep world quest poi-area --entry 4117,4118,4119: the two clusters near the camp
-- (18 spawns around the camp, 8 north-west of Freewind Post).
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 2, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5648, -2657, 0),
    (@QUESTID, 0, 1, -5494, -3072, 0),
    (@QUESTID, 0, 2, -5311, -3093, 0),
    (@QUESTID, 0, 3, -5228, -2676, 0),
    (@QUESTID, 1, 0, -5701, -2262, 0),
    (@QUESTID, 1, 1, -5415, -2247, 0),
    (@QUESTID, 1, 2, -5512, -1853, 0),
    (@QUESTID, 1, 3, -5569, -1930, 0),
    (@QUESTID, 2, 0, -5306, -2845, 0);
