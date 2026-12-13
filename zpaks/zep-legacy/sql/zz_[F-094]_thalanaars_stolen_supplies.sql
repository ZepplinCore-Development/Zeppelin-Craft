-- ============================================================================
-- Thalanaar's Stolen Supplies (F-094 / I-500)
-- ============================================================================
-- Alliance, Thalanaar, Thousand Needles. Falfindel Waywarder (4048) wants the
-- supply packs the Galak took from Thalanaar's runners back. Collect from the
-- same Camp E'thok centaur as Galak Raiders (91239): offered together, never
-- chained (hub rule). Galak Mauler 4095 also has the Tome of the Cabal 1802
-- object nearby; Marauder 4099 / Stormer 4097 had no Alliance quest at all.
-- Numbers as Galak Raiders (lvl 27, 1800c, Darnassus 5).
-- ============================================================================

SET @QUESTID    := 91240;
SET @FALFINDEL  := 4048;   -- Falfindel Waywarder, Thalanaar
SET @PACK       := 58372;  -- Thalanaar Supply Pack (quest item)
SET @MAULER     := 4095;   -- Galak Mauler
SET @STORMER    := 4097;   -- Galak Stormer
SET @MARAUDER   := 4099;   -- Galak Marauder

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
    `RequiredItemId1` = @PACK,
    `RequiredItemCount1` = 6,
    `LogTitle` = 'Thalanaar''s Stolen Supplies',
    `LogDescription` = 'Falfindel Waywarder at Thalanaar wants you to recover 6 Thalanaar Supply Packs from the Galak centaur at Camp E''thok.',
    `QuestDescription` = 'Our runners carry everything Thalanaar needs up the Needles road: arrowheads, bandages, moonwell water sealed in clay. Three runners this month came back with nothing but bruises, and one did not come back at all.$B$BThe Galak at Camp E''thok take the packs as trophies. I have watched them through the spyglass, strutting about the fires with our sigil on their belts.$B$BBring back what they took, $N. Any centaur at E''thok might be carrying one.',
    `QuestCompletionLog` = 'Return to Falfindel Waywarder at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Have you found our supply packs? The Sentinels are counting their arrows.');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 4, 'Thalanaar''s sigil, still on the straps. The moonwell water is even unspoiled in most of them - the centaur must not have known what it was.$B$BThank you, $N. The outpost will not go hungry or unarmed this month.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@FALFINDEL, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@FALFINDEL, @QUESTID);

-- QUEST ITEM - Thalanaar Supply Pack (display 1183, as Sack of Supplies 4918)
DELETE FROM `item_template` WHERE `entry` = @PACK;
INSERT INTO `item_template` SET
    `entry` = @PACK,
    `class` = 12,
    `subclass` = 0,
    `name` = 'Thalanaar Supply Pack',
    `displayid` = 1183,
    `Quality` = 1,
    `Flags` = 2048,
    `BuyCount` = 1,
    `ItemLevel` = 1,
    `maxcount` = 6,
    `stackable` = 6,
    `bonding` = 4,
    `Material` = 8,
    `VerifiedBuild` = 0;

-- LOOT - quest-only drop from the three Galak entries that hold Camp E'thok
-- (22 spawns there; they also stand at Splithoof, where the drop still applies)
DELETE FROM `creature_loot_template` WHERE `Item` = @PACK;
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (@MAULER,   @PACK, 0, 40, 1, 1, 0, 1, 1, 'F-094 Galak Mauler - Thalanaar Supply Pack'),
    (@STORMER,  @PACK, 0, 40, 1, 1, 0, 1, 1, 'F-094 Galak Stormer - Thalanaar Supply Pack'),
    (@MARAUDER, @PACK, 0, 40, 1, 1, 0, 1, 1, 'F-094 Galak Marauder - Thalanaar Supply Pack');

DELETE FROM `creature_questitem` WHERE `ItemId` = @PACK;
INSERT INTO `creature_questitem` (`CreatureEntry`, `Idx`, `ItemId`, `VerifiedBuild`) VALUES
    (@MAULER,   0, @PACK, 0),
    (@STORMER,  0, @PACK, 0),
    (@MARAUDER, 0, @PACK, 0);

-- QUEST POI (WorldMapArea 61). Camp E'thok hull as Galak Raiders, on
-- ObjectiveIndex 4 = RequiredItemId1. -1 = turn-in at Falfindel.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -4735, -1459, 0),
    (@QUESTID, 0, 1, -4718, -1497, 0),
    (@QUESTID, 0, 2, -4691, -1486, 0),
    (@QUESTID, 0, 3, -4577, -1366, 0),
    (@QUESTID, 0, 4, -4492, -1160, 0),
    (@QUESTID, 0, 5, -4625, -1124, 0),
    (@QUESTID, 0, 6, -4691, -1212, 0),
    (@QUESTID, 1, 0, -4524, -788, 0);
