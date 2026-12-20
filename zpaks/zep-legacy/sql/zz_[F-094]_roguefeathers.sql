-- ============================================================================
-- Roguefeathers (F-094 / I-498)
-- ============================================================================
-- Horde, Freewind Post, Thousand Needles. Cliffwatcher Longhorn (10537) has
-- watched the Screeching harpies of Screeching Canyon (north-west of the Post)
-- ambush the wind riders and rob their saddlebags. No Horde quest sends players
-- into the canyon: Screeching Roguefeather (4101, 11 spawns) was a scan gap and
-- the Screeching Harpy 4100 / Windcaller 4104 (6 spawns each) had none either.
-- Kill + collect from the same camp, one quest (hub rule: never chained).
-- Numbers follow Longhorn's Grimtotem Spying 5064 and Hagar's Alien Egg 4821
-- (lvl 26-28, Thunder Bluff rep).
-- Reward choice: ilvl 30 green boots. Thousand Needles Horde 21-30 is at 6/20
-- gear quests (30%); with 91237 + 91238 it is 7/22 = 31.8% (Horde curve 31.5%,
-- quest_reward_curve.py). Budgets from `zep world item budget --slot feet
-- --ilvl 30 --quality 2` (8.17, band 7.60-10.58); armor / durability / price
-- interpolated from stock ilvl 29-31 greens: Battleforge Boots 6590 / Glimmering
-- Mail Greaves 4073, Trailblazer Boots 10653 / Lancer Boots 6752, Raincaller
-- Boots 14195 / Durable Boots 9820.
-- ============================================================================

SET @QUESTID   := 91238;
SET @LONGHORN  := 10537;  -- Cliffwatcher Longhorn, Freewind Post (npcflag 2 already)
SET @SATCHEL   := 58368;  -- Stolen Freewind Satchel (quest item)
SET @HARPY     := 4100;   -- Screeching Harpy
SET @ROGUE     := 4101;   -- Screeching Roguefeather
SET @WINDCALL  := 4104;   -- Screeching Windcaller
SET @REW_MAIL  := 58369;  -- Windrider Sabatons     (mail,    Str / Sta)
SET @REW_AGI   := 58370;  -- Canyon Stalker Boots   (leather, Agi / Sta)
SET @REW_INT   := 58371;  -- Featherdown Slippers   (cloth,   Int / Spi)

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
    `RewardChoiceItemID1` = @REW_MAIL,
    `RewardChoiceItemQuantity1` = 1,
    `RewardChoiceItemID2` = @REW_AGI,
    `RewardChoiceItemQuantity2` = 1,
    `RewardChoiceItemID3` = @REW_INT,
    `RewardChoiceItemQuantity3` = 1,
    `RewardFactionID1` = 81,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 946,
    `RequiredNpcOrGo1` = @ROGUE,
    `RequiredNpcOrGoCount1` = 8,
    `RequiredItemId1` = @SATCHEL,
    `RequiredItemCount1` = 5,
    `LogTitle` = 'Roguefeathers',
    `LogDescription` = 'Cliffwatcher Longhorn at Freewind Post wants you to kill 8 Screeching Roguefeathers and recover 5 Stolen Freewind Satchels from the harpies of Screeching Canyon.',
    `QuestDescription` = 'From this cliff I see everything that moves on the Needles, $N, and lately I see too much.$B$BThe harpies of Screeching Canyon, north and west of here, have learned to wait in the rocks for our wind riders. When a rider flies low through the canyon they rise screaming, and the boldest of them, the ones the riders call Roguefeathers, tear the saddlebags right off the harness. Letters, supplies, a shaman''s totems - all of it carried off to their nests.$B$BGo to the canyon. Thin the Roguefeathers so the riders can fly in peace, and bring back what the harpies stole.',
    `QuestCompletionLog` = 'Return to Cliffwatcher Longhorn at Freewind Post in Thousand Needles.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'I heard the screaming from the canyon even up here. Were they yours, or theirs?');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 4, 'The riders will fly easier tonight, and so will I.$B$BThese satchels will go back to their owners - most of them, anyway. One rider left a pair of boots in his saddlebag and swears he will never fly the canyon again. He will not miss them, and you have earned them more than he has.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@LONGHORN, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@LONGHORN, @QUESTID);

-- QUEST ITEM - Stolen Freewind Satchel (display 1625, as Ambassador's Satchel 1923)
DELETE FROM `item_template` WHERE `entry` = @SATCHEL;
INSERT INTO `item_template` SET
    `entry` = @SATCHEL,
    `class` = 12,
    `subclass` = 0,
    `name` = 'Stolen Freewind Satchel',
    `displayid` = 1625,
    `Quality` = 1,
    `Flags` = 2048,
    `BuyCount` = 1,
    `ItemLevel` = 1,
    `maxcount` = 5,
    `stackable` = 5,
    `bonding` = 4,
    `Material` = 8,
    `VerifiedBuild` = 0;

-- REWARDS - item level 30 greens, bind on pickup
DELETE FROM `item_template` WHERE `entry` IN (@REW_MAIL, @REW_AGI, @REW_INT);
INSERT INTO `item_template` SET
    `entry` = @REW_MAIL,
    `class` = 4,
    `subclass` = 3,
    `name` = 'Windrider Sabatons',
    `displayid` = 25793,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 10000,
    `SellPrice` = 2000,
    `InventoryType` = 8,
    `ItemLevel` = 30,
    `RequiredLevel` = 25,
    `stackable` = 1,
    `stat_type1` = 4,
    `stat_value1` = 4,
    `stat_type2` = 7,
    `stat_value2` = 6,
    `armor` = 136,
    `bonding` = 1,
    `Material` = 5,
    `MaxDurability` = 50,
    `RequiredDisenchantSkill` = 50,
    `DisenchantID` = 4,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_AGI,
    `class` = 4,
    `subclass` = 2,
    `name` = 'Canyon Stalker Boots',
    `displayid` = 9174,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 8100,
    `SellPrice` = 1620,
    `InventoryType` = 8,
    `ItemLevel` = 30,
    `RequiredLevel` = 25,
    `stackable` = 1,
    `stat_type1` = 3,
    `stat_value1` = 4,
    `stat_type2` = 7,
    `stat_value2` = 6,
    `armor` = 64,
    `bonding` = 1,
    `Material` = 8,
    `MaxDurability` = 45,
    `RequiredDisenchantSkill` = 50,
    `DisenchantID` = 4,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_INT,
    `class` = 4,
    `subclass` = 1,
    `name` = 'Featherdown Slippers',
    `displayid` = 14645,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 6900,
    `SellPrice` = 1380,
    `InventoryType` = 8,
    `ItemLevel` = 30,
    `RequiredLevel` = 25,
    `stackable` = 1,
    `stat_type1` = 5,
    `stat_value1` = 4,
    `stat_type2` = 6,
    `stat_value2` = 4,
    `armor` = 30,
    `bonding` = 1,
    `Material` = 7,
    `MaxDurability` = 35,
    `RequiredDisenchantSkill` = 50,
    `DisenchantID` = 4,
    `VerifiedBuild` = 0;

-- LOOT - quest-only drop from every Screeching harpy in the canyon (23 spawns)
DELETE FROM `creature_loot_template` WHERE `Item` = @SATCHEL;
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (@HARPY,    @SATCHEL, 0, 40, 1, 1, 0, 1, 1, 'F-094 Screeching Harpy - Stolen Freewind Satchel'),
    (@ROGUE,    @SATCHEL, 0, 40, 1, 1, 0, 1, 1, 'F-094 Screeching Roguefeather - Stolen Freewind Satchel'),
    (@WINDCALL, @SATCHEL, 0, 40, 1, 1, 0, 1, 1, 'F-094 Screeching Windcaller - Stolen Freewind Satchel');

DELETE FROM `creature_questitem` WHERE `ItemId` = @SATCHEL;
INSERT INTO `creature_questitem` (`CreatureEntry`, `Idx`, `ItemId`, `VerifiedBuild`) VALUES
    (@HARPY,    0, @SATCHEL, 0),
    (@ROGUE,    0, @SATCHEL, 0),
    (@WINDCALL, 0, @SATCHEL, 0);

-- QUEST POI (Thousand Needles WorldMapArea 61). Screeching Canyon hull of the 23
-- harpy spawns (zep world quest poi-area --entry 4100,4101,4104), 10 points, on both objectives:
-- 0 = RequiredNpcOrGo1 (Roguefeathers), 4 = RequiredItemId1 (satchels). -1 = turn-in.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 2, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5654, -1572, 0),
    (@QUESTID, 0, 1, -5649, -1604, 0),
    (@QUESTID, 0, 2, -5626, -1623, 0),
    (@QUESTID, 0, 3, -5417, -1718, 0),
    (@QUESTID, 0, 4, -5362, -1706, 0),
    (@QUESTID, 0, 5, -5327, -1689, 0),
    (@QUESTID, 0, 6, -5317, -1643, 0),
    (@QUESTID, 0, 7, -5320, -1600, 0),
    (@QUESTID, 0, 8, -5536, -1544, 0),
    (@QUESTID, 0, 9, -5615, -1560, 0),
    (@QUESTID, 1, 0, -5654, -1572, 0),
    (@QUESTID, 1, 1, -5649, -1604, 0),
    (@QUESTID, 1, 2, -5626, -1623, 0),
    (@QUESTID, 1, 3, -5417, -1718, 0),
    (@QUESTID, 1, 4, -5362, -1706, 0),
    (@QUESTID, 1, 5, -5327, -1689, 0),
    (@QUESTID, 1, 6, -5317, -1643, 0),
    (@QUESTID, 1, 7, -5320, -1600, 0),
    (@QUESTID, 1, 8, -5536, -1544, 0),
    (@QUESTID, 1, 9, -5615, -1560, 0),
    (@QUESTID, 2, 0, -5455, -2443, 0);
