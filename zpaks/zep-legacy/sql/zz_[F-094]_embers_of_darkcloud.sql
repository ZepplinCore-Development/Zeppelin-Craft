-- ============================================================================
-- Embers of Darkcloud (F-094 / I-501)
-- ============================================================================
-- Alliance, Thalanaar, Thousand Needles. Sentinel Ysaria Duskleaf (9000015,
-- defined in zz_[F-094]_grimtotem_on_darkcloud.sql) wants the cores of the
-- fire elementals the Grimtotem have bound at Darkcloud Pinnacle. Boiling
-- Elemental 10757 (10 spawns) is covered for the Horde only through the
-- Incendia Agave plants of Sacred Fire 5062. Same mesa as Grimtotem on
-- Darkcloud (91242): offered together (hub rule).
-- Reward choice: ilvl 30 green rings (second of the two Thalanaar gear quests,
-- see The Splithoof Warband for the curve). Budget from `zep world item budget
-- --slot ring --ilvl 30 --quality 2`; price / disenchant from stock ilvl 29-31
-- rings (Ironforge Memorial Ring 4535, Monkey Ring 6748, Band of Thorns 5007).
-- ============================================================================

SET @QUESTID    := 91243;
SET @YSARIA     := 9000015;  -- Sentinel Ysaria Duskleaf, Thalanaar
SET @CORE       := 58373;    -- Smoldering Core (quest item)
SET @ELEMENTAL  := 10757;    -- Boiling Elemental
SET @REW_STR    := 58378;    -- Band of the Bound Flame (Str / Sta)
SET @REW_AGI    := 58379;    -- Emberwalker Ring        (Agi / Sta)
SET @REW_INT    := 58380;    -- Cinderglow Loop         (Int / Spi)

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
    `RewardChoiceItemID1` = @REW_STR,
    `RewardChoiceItemQuantity1` = 1,
    `RewardChoiceItemID2` = @REW_AGI,
    `RewardChoiceItemQuantity2` = 1,
    `RewardChoiceItemID3` = @REW_INT,
    `RewardChoiceItemQuantity3` = 1,
    `RewardFactionID1` = 69,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredItemId1` = @CORE,
    `RequiredItemCount1` = 6,
    `LogTitle` = 'Embers of Darkcloud',
    `LogDescription` = 'Sentinel Ysaria Duskleaf at Thalanaar wants 6 Smoldering Cores from the Boiling Elementals at Darkcloud Pinnacle.',
    `QuestDescription` = 'The red glow over Darkcloud has a source, $N. The Grimtotem geomancers have torn fire elementals out of the deep rock and set them to boiling the springs at the foot of the Pinnacle.$B$BA bound elemental burns around a core - a knot of the binding magic that keeps it in our world. Destroy the elemental and the core is left behind, still warm.$B$BBring me six. Our priestesses can read in them what the Grimtotem are doing, and how to undo it.',
    `QuestCompletionLog` = 'Return to Sentinel Ysaria Duskleaf at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Careful with those cores, $N. Even cooled, they bite.');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 1, 'Six cores, and each one a knot of Grimtotem spite. The priestesses will be busy for weeks.$B$BOne of them asked me to give you this - a ring worked with a sliver of the same binding, turned to serve rather than to burn. Choose the one that suits your hand.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@YSARIA, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@YSARIA, @QUESTID);

-- QUEST ITEM - Smoldering Core (display 9116, as Smoldering Coal 6991)
DELETE FROM `item_template` WHERE `entry` = @CORE;
INSERT INTO `item_template` SET
    `entry` = @CORE,
    `class` = 12,
    `subclass` = 0,
    `name` = 'Smoldering Core',
    `displayid` = 9116,
    `Quality` = 1,
    `Flags` = 2048,
    `BuyCount` = 1,
    `ItemLevel` = 1,
    `maxcount` = 6,
    `stackable` = 6,
    `bonding` = 4,
    `Material` = 4,
    `VerifiedBuild` = 0;

-- REWARDS - item level 30 green rings, bind on pickup
DELETE FROM `item_template` WHERE `entry` IN (@REW_STR, @REW_AGI, @REW_INT);
INSERT INTO `item_template` SET
    `entry` = @REW_STR,
    `class` = 4,
    `subclass` = 0,
    `name` = 'Band of the Bound Flame',
    `displayid` = 9838,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 4000,
    `SellPrice` = 1000,
    `InventoryType` = 11,
    `ItemLevel` = 30,
    `RequiredLevel` = 25,
    `stackable` = 1,
    `stat_type1` = 4,
    `stat_value1` = 3,
    `stat_type2` = 7,
    `stat_value2` = 4,
    `bonding` = 1,
    `Material` = 4,
    `RequiredDisenchantSkill` = 75,
    `DisenchantID` = 5,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_AGI,
    `class` = 4,
    `subclass` = 0,
    `name` = 'Emberwalker Ring',
    `displayid` = 9836,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 4000,
    `SellPrice` = 1000,
    `InventoryType` = 11,
    `ItemLevel` = 30,
    `RequiredLevel` = 25,
    `stackable` = 1,
    `stat_type1` = 3,
    `stat_value1` = 3,
    `stat_type2` = 7,
    `stat_value2` = 4,
    `bonding` = 1,
    `Material` = 4,
    `RequiredDisenchantSkill` = 75,
    `DisenchantID` = 5,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_INT,
    `class` = 4,
    `subclass` = 0,
    `name` = 'Cinderglow Loop',
    `displayid` = 6478,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 4000,
    `SellPrice` = 1000,
    `InventoryType` = 11,
    `ItemLevel` = 30,
    `RequiredLevel` = 25,
    `stackable` = 1,
    `stat_type1` = 5,
    `stat_value1` = 3,
    `stat_type2` = 6,
    `stat_value2` = 3,
    `bonding` = 1,
    `Material` = 4,
    `RequiredDisenchantSkill` = 75,
    `DisenchantID` = 5,
    `VerifiedBuild` = 0;

-- LOOT - quest-only drop, 60% (10 spawns, 6 needed)
DELETE FROM `creature_loot_template` WHERE `Item` = @CORE;
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (@ELEMENTAL, @CORE, 0, 60, 1, 1, 0, 1, 1, 'F-094 Boiling Elemental - Smoldering Core');

DELETE FROM `creature_questitem` WHERE `ItemId` = @CORE;
INSERT INTO `creature_questitem` (`CreatureEntry`, `Idx`, `ItemId`, `VerifiedBuild`) VALUES
    (@ELEMENTAL, 0, @CORE, 0);

-- QUEST POI (WorldMapArea 61). Hull of the 10 Boiling Elemental spawns
-- (zep world quest poi-area --entry 10757), 4 points, on ObjectiveIndex 4 = RequiredItemId1.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5144, -2109, 0),
    (@QUESTID, 0, 1, -4974, -2085, 0),
    (@QUESTID, 0, 2, -4891, -1886, 0),
    (@QUESTID, 0, 3, -4975, -1838, 0),
    (@QUESTID, 1, 0, -4516, -797, 0);
