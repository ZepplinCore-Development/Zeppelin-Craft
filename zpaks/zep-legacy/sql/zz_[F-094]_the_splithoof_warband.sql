-- ============================================================================
-- The Splithoof Warband (F-094 / I-500)
-- ============================================================================
-- Alliance, Thalanaar, Thousand Needles. Falfindel Waywarder (4048) sends you
-- to the Galak warband's main camp at Splithoof Crag (about 1,700 yd south-east
-- of Thalanaar). Galak Windchaser 4096 / Wrangler 4093 / Scout 4094 had no
-- Alliance quest (Horde has Pacify the Centaur 4841). A different area from
-- Camp E'thok, but not gated on Galak Raiders: Splithoof's centaur are the
-- lower level (24-26), so players may well go there first. The link is soft:
-- Galak Raiders' turn-in text points at Splithoof.
-- Reward choice: ilvl 29 green shoulders. Thousand Needles Alliance 21-30 had 4
-- stock quests and no gear; with the 7 Thalanaar quests it is 2/11 = 18.2%
-- (Alliance curve 18.2%, quest_reward_curve.py). Budget from `zep world item
-- budget --slot shoulder --ilvl 29 --quality 2` (9.00, band 8.37-11.64);
-- armor / durability / price from stock ilvl 28-30 greens: Glimmering Mail
-- Pauldrons 6388, Emblazoned Shoulders 6399 / Dervish Spaulders 7415, Sage's
-- Mantle 6617 / Silver-thread Amice 6395.
-- ============================================================================

SET @QUESTID     := 91241;
SET @FALFINDEL   := 4048;   -- Falfindel Waywarder, Thalanaar
SET @WINDCHASER  := 4096;   -- Galak Windchaser
SET @WRANGLER    := 4093;   -- Galak Wrangler
SET @SCOUT       := 4094;   -- Galak Scout
SET @REW_MAIL    := 58375;  -- Thalanaar Warden Pauldrons (mail,    Str / Sta)
SET @REW_AGI     := 58376;  -- Crag Runner Spaulders      (leather, Agi / Sta)
SET @REW_INT     := 58377;  -- Mantle of the Moonroad     (cloth,   Int / Spi)

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 27,
    `MinLevel` = 23,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 2000,
    `Flags` = 8,
    `RewardChoiceItemID1` = @REW_MAIL,
    `RewardChoiceItemQuantity1` = 1,
    `RewardChoiceItemID2` = @REW_AGI,
    `RewardChoiceItemQuantity2` = 1,
    `RewardChoiceItemID3` = @REW_INT,
    `RewardChoiceItemQuantity3` = 1,
    `RewardFactionID1` = 69,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredNpcOrGo1` = @WINDCHASER,
    `RequiredNpcOrGoCount1` = 8,
    `RequiredNpcOrGo2` = @WRANGLER,
    `RequiredNpcOrGoCount2` = 8,
    `RequiredNpcOrGo3` = @SCOUT,
    `RequiredNpcOrGoCount3` = 6,
    `LogTitle` = 'The Splithoof Warband',
    `LogDescription` = 'Falfindel Waywarder at Thalanaar wants you to kill 8 Galak Windchasers, 8 Galak Wranglers and 6 Galak Scouts at Splithoof Crag.',
    `QuestDescription` = 'Camp E''thok is only the Galak''s spear-point. The warband itself holds Splithoof Crag, deep in the Needles to the south-east, where the mesas split around a great cleft in the rock.$B$BFrom Splithoof their scouts range across the canyons, their wranglers break wild kodo for war, and their windchasers sing up the storms that scatter our runners. While the crag stands, the Galak will keep coming back to our road.$B$BIt is a long walk, $N, and the centaur there are many. Break the warband at Splithoof and Thalanaar will remember it.',
    `QuestCompletionLog` = 'Return to Falfindel Waywarder at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Splithoof is a long way from Thalanaar. Did you reach the crag?');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 2, 'The Galak will be licking their wounds for a season at least. That is more than the Sentinels have managed in years.$B$BThalanaar''s armory is small, but it is yours to choose from. Take whichever suits you, $N, and wear it with the outpost''s thanks.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@FALFINDEL, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@FALFINDEL, @QUESTID);

-- REWARDS - item level 29 greens, bind on pickup
DELETE FROM `item_template` WHERE `entry` IN (@REW_MAIL, @REW_AGI, @REW_INT);
INSERT INTO `item_template` SET
    `entry` = @REW_MAIL,
    `class` = 4,
    `subclass` = 3,
    `name` = 'Thalanaar Warden Pauldrons',
    `displayid` = 25806,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 10000,
    `SellPrice` = 2000,
    `InventoryType` = 3,
    `ItemLevel` = 29,
    `RequiredLevel` = 24,
    `stackable` = 1,
    `stat_type1` = 4,
    `stat_value1` = 5,
    `stat_type2` = 7,
    `stat_value2` = 7,
    `armor` = 147,
    `bonding` = 1,
    `Material` = 5,
    `MaxDurability` = 60,
    `RequiredDisenchantSkill` = 50,
    `DisenchantID` = 4,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_AGI,
    `class` = 4,
    `subclass` = 2,
    `name` = 'Crag Runner Spaulders',
    `displayid` = 14950,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 7800,
    `SellPrice` = 1560,
    `InventoryType` = 3,
    `ItemLevel` = 29,
    `RequiredLevel` = 24,
    `stackable` = 1,
    `stat_type1` = 3,
    `stat_value1` = 5,
    `stat_type2` = 7,
    `stat_value2` = 7,
    `armor` = 69,
    `bonding` = 1,
    `Material` = 8,
    `MaxDurability` = 50,
    `RequiredDisenchantSkill` = 50,
    `DisenchantID` = 4,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_INT,
    `class` = 4,
    `subclass` = 1,
    `name` = 'Mantle of the Moonroad',
    `displayid` = 13677,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 6600,
    `SellPrice` = 1320,
    `InventoryType` = 3,
    `ItemLevel` = 29,
    `RequiredLevel` = 24,
    `stackable` = 1,
    `stat_type1` = 5,
    `stat_value1` = 5,
    `stat_type2` = 6,
    `stat_value2` = 4,
    `armor` = 32,
    `bonding` = 1,
    `Material` = 7,
    `MaxDurability` = 45,
    `RequiredDisenchantSkill` = 50,
    `DisenchantID` = 4,
    `VerifiedBuild` = 0;

-- QUEST POI (WorldMapArea 61). Splithoof Crag hull of the 72 Galak Scout /
-- Windchaser / Wrangler spawns (zep world quest poi-area --entry 4094,4096,4093), 8 points,
-- on all three kill objectives (0, 1, 2). -1 = turn-in at Falfindel.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1,  1, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 2,  2, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 3, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5287, -2457, 0),
    (@QUESTID, 0, 1, -5268, -2603, 0),
    (@QUESTID, 0, 2, -5194, -2652, 0),
    (@QUESTID, 0, 3, -4991, -2414, 0),
    (@QUESTID, 0, 4, -4977, -2389, 0),
    (@QUESTID, 0, 5, -4893, -2122, 0),
    (@QUESTID, 0, 6, -5078, -2108, 0),
    (@QUESTID, 0, 7, -5201, -2205, 0),
    (@QUESTID, 1, 0, -5287, -2457, 0),
    (@QUESTID, 1, 1, -5268, -2603, 0),
    (@QUESTID, 1, 2, -5194, -2652, 0),
    (@QUESTID, 1, 3, -4991, -2414, 0),
    (@QUESTID, 1, 4, -4977, -2389, 0),
    (@QUESTID, 1, 5, -4893, -2122, 0),
    (@QUESTID, 1, 6, -5078, -2108, 0),
    (@QUESTID, 1, 7, -5201, -2205, 0),
    (@QUESTID, 2, 0, -5287, -2457, 0),
    (@QUESTID, 2, 1, -5268, -2603, 0),
    (@QUESTID, 2, 2, -5194, -2652, 0),
    (@QUESTID, 2, 3, -4991, -2414, 0),
    (@QUESTID, 2, 4, -4977, -2389, 0),
    (@QUESTID, 2, 5, -4893, -2122, 0),
    (@QUESTID, 2, 6, -5078, -2108, 0),
    (@QUESTID, 2, 7, -5201, -2205, 0),
    (@QUESTID, 3, 0, -4524, -788, 0);
