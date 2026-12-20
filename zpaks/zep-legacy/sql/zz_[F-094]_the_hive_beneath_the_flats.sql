-- ============================================================================
-- The Hive Beneath the Flats (F-094 / I-510)
-- ============================================================================
-- Alliance, Explorers' League camp in Windbreak Canyon, Thousand Needles.
-- Prospector Hargun Flintbeard (9000017, defined in
-- zz_[F-094]_explorers_league_camp.sql) found silithid boiling out of the
-- salt at the Shimmering Flats. Silithid Hive Drone 4133 (33 spawns, lvl
-- 33-34) had quests only for the Horde (The Swarm Grows 1147 / Parts of the
-- Swarm 1148, which collects their parts), so this is a kill quest.
-- Numbers follow The Swarm Grows 1147 (lvl 35, 3500c), one level lower.
-- Reward choice: ilvl 36 green belts. Thousand Needles Alliance 31-45 paid
-- gear on 2 of 31 quests (6.5%, stock 23.8%), so the camp's last quest
-- carries it. Budget: `zep world item budget --slot waist --ilvl 36
-- --quality 2` (12.00 weighted, 1.03x, in the stock band); armor, durability,
-- price and disenchant from stock ilvl 36 belts (Sparkleshell Belt 15575,
-- Sentinel Girdle 7448, Lilac Sash 6780).
-- ============================================================================

SET @QUESTID  := 91261;
SET @HARGUN   := 9000017;  -- Prospector Hargun Flintbeard
SET @DRONE    := 4133;     -- Silithid Hive Drone
SET @REW_STR  := 58382;    -- Saltcrust Girdle     (mail,    Str / Sta)
SET @REW_AGI  := 58383;    -- Hive-Stalker's Belt  (leather, Agi / Sta)
SET @REW_INT  := 58384;    -- Surveyor's Sash      (cloth,   Int / Spi)

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 34,
    `MinLevel` = 29,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 3200,
    `Flags` = 8,
    `RewardChoiceItemID1` = @REW_STR,
    `RewardChoiceItemQuantity1` = 1,
    `RewardChoiceItemID2` = @REW_AGI,
    `RewardChoiceItemQuantity2` = 1,
    `RewardChoiceItemID3` = @REW_INT,
    `RewardChoiceItemQuantity3` = 1,
    `RewardFactionID1` = 47,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 3149,
    `RequiredNpcOrGo1` = @DRONE,
    `RequiredNpcOrGoCount1` = 12,
    `LogTitle` = 'The Hive Beneath the Flats',
    `LogDescription` = 'Prospector Hargun Flintbeard at the Explorers'' League camp in Windbreak Canyon wants you to kill 12 Silithid Hive Drones at the Shimmering Flats.',
    `QuestDescription` = 'I went down to the Shimmering Flats to sample the salt, $N. The racing goblins can keep their track - it''s what''s under the salt I wanted to see.$B$BI found it, and I wish I hadn''t. Silithid. Bugs the size of a pony, boiling up out of the crust on the far side of the Flats, where there''s nothing to eat but salt and goblins. That means a hive, and a hive that big means a queen somewhere below.$B$BThe League will want to know how far they''ve spread. Go down there and kill twelve of those drones. Count them as you go, and tell me what you see.',
    `QuestCompletionLog` = 'Return to Prospector Hargun Flintbeard at the Explorers'' League camp in Thousand Needles.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Back from the Flats already? How many of them did you see down there?');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 1, 'More than I feared, then. I''ll write to the Hall of Explorers tonight - if there''s a hive under the Flats, Ironforge needs to hear it from us before it hears it from the goblins.$B$BYou''ve earned more than coin for that walk. Take one of these - League issue, made for long days on hard ground.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@HARGUN, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@HARGUN, @QUESTID);

-- REWARDS - item level 36 green belts, bind on pickup
DELETE FROM `item_template` WHERE `entry` IN (@REW_STR, @REW_AGI, @REW_INT);
INSERT INTO `item_template` SET
    `entry` = @REW_STR,
    `class` = 4,
    `subclass` = 3,
    `name` = 'Saltcrust Girdle',
    `displayid` = 27110,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 11500,
    `SellPrice` = 2300,
    `InventoryType` = 6,
    `ItemLevel` = 36,
    `RequiredLevel` = 31,
    `stackable` = 1,
    `stat_type1` = 4,
    `stat_value1` = 6,
    `stat_type2` = 7,
    `stat_value2` = 9,
    `armor` = 122,
    `bonding` = 1,
    `Material` = 5,
    `MaxDurability` = 35,
    `RequiredDisenchantSkill` = 100,
    `DisenchantID` = 6,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_AGI,
    `class` = 4,
    `subclass` = 2,
    `name` = 'Hive-Stalker''s Belt',
    `displayid` = 14999,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 10000,
    `SellPrice` = 2000,
    `InventoryType` = 6,
    `ItemLevel` = 36,
    `RequiredLevel` = 31,
    `stackable` = 1,
    `stat_type1` = 3,
    `stat_value1` = 6,
    `stat_type2` = 7,
    `stat_value2` = 9,
    `armor` = 58,
    `bonding` = 1,
    `Material` = 8,
    `MaxDurability` = 30,
    `RequiredDisenchantSkill` = 100,
    `DisenchantID` = 6,
    `VerifiedBuild` = 0;
INSERT INTO `item_template` SET
    `entry` = @REW_INT,
    `class` = 4,
    `subclass` = 1,
    `name` = 'Surveyor''s Sash',
    `displayid` = 13023,
    `Quality` = 2,
    `BuyCount` = 1,
    `BuyPrice` = 7800,
    `SellPrice` = 1560,
    `InventoryType` = 6,
    `ItemLevel` = 36,
    `RequiredLevel` = 31,
    `stackable` = 1,
    `stat_type1` = 5,
    `stat_value1` = 6,
    `stat_type2` = 6,
    `stat_value2` = 6,
    `armor` = 27,
    `bonding` = 1,
    `Material` = 7,
    `MaxDurability` = 25,
    `RequiredDisenchantSkill` = 100,
    `DisenchantID` = 6,
    `VerifiedBuild` = 0;

-- QUEST POI (WorldMapArea 61). Hull of the 33 Silithid Hive Drone spawns
-- (zep world quest poi-area --entry 4133), 12 points (the client maximum), ObjectiveIndex 0.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  0, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -6628, -3507, 0),
    (@QUESTID, 0, 1, -6588, -3549, 0),
    (@QUESTID, 0, 2, -6539, -3587, 0),
    (@QUESTID, 0, 3, -6498, -3596, 0),
    (@QUESTID, 0, 4, -6448, -3596, 0),
    (@QUESTID, 0, 5, -6364, -3581, 0),
    (@QUESTID, 0, 6, -6320, -3508, 0),
    (@QUESTID, 0, 7, -6314, -3459, 0),
    (@QUESTID, 0, 8, -6354, -3360, 0),
    (@QUESTID, 0, 9, -6474, -3204, 0),
    (@QUESTID, 0, 10, -6488, -3190, 0),
    (@QUESTID, 0, 11, -6498, -3206, 0),
    (@QUESTID, 1, 0, -5310, -2841, 0);
