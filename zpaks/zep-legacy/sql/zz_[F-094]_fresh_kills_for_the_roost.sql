-- ============================================================================
-- Fresh Kills for the Roost (F-094 / I-497)
-- ============================================================================
-- Horde, Freewind Post, Thousand Needles. Elu (10377), the wind rider
-- apprentice, needs fresh meat for the young wind riders. The Needles Cougar
-- (4124, level 27-28, 41 spawns across the zone) had no Horde quest at all
-- (quest gap scan, 2026-12-12).
-- Drop quest; numbers follow Elu's stock Wind Rider 4767 (lvl 29, Thunder Bluff
-- rep) and Hagar's Alien Egg 4821. No gear: Thousand Needles Horde 21-30 sits on
-- the reward curve with Roguefeathers 91238 carrying the zone's new choice.
-- Offered at the same time as Wind Rider and Roguefeathers (no prerequisite:
-- the cougars roam the whole zone, so a chain would only add walking).
-- ============================================================================

SET @QUESTID := 91237;
SET @ELU     := 10377;  -- Elu, Wind Rider Apprentice, Freewind Post (npcflag 2 already)
SET @HAUNCH  := 58367;  -- Needles Cougar Haunch (quest item)
SET @COUGAR  := 4124;   -- Needles Cougar

DELETE FROM `quest_template` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template` SET
    `ID` = @QUESTID,
    `QuestType` = 2,
    `QuestLevel` = 28,
    `MinLevel` = 24,
    `QuestSortID` = 400,
    `RewardXPDifficulty` = 5,
    `RewardMoney` = 1900,
    `Flags` = 8,
    `RewardFactionID1` = 81,
    `RewardFactionValue1` = 5,
    `AllowableRaces` = 946,
    `RequiredItemId1` = @HAUNCH,
    `RequiredItemCount1` = 8,
    `LogTitle` = 'Fresh Kills for the Roost',
    `LogDescription` = 'Bring 8 Needles Cougar Haunches to Elu at Freewind Post.',
    `QuestDescription` = 'The young wind riders in the roost are always hungry, $N. A wind rider that is raised on scraps grows thin in the wing, and a thin wing cannot carry a rider through the storms over the Needles.$B$BThe cougars that prowl between the mesas are lean and strong, and their meat is what the old riders fed their mounts. Hunt them along the trails below the Post and bring me eight good haunches. The roost will not forget the hunter who fed it.',
    `QuestCompletionLog` = 'Return to Elu at Freewind Post in Thousand Needles.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Listen to them up there. Have you brought meat for the roost?');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 2, 'Fresh, and plenty of it. Hear how they call? They know a hunter''s kill when they smell one.$B$BThe Earth Mother gives to those who care for her children, $N, even the ones with wings. Take this for your trouble, and come and watch them fly when they are grown.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@ELU, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@ELU, @QUESTID);

-- QUEST ITEM - Needles Cougar Haunch (display 2474, as Wild Buck Haunch 58354)
DELETE FROM `item_template` WHERE `entry` = @HAUNCH;
INSERT INTO `item_template` SET
    `entry` = @HAUNCH,
    `class` = 12,
    `subclass` = 0,
    `name` = 'Needles Cougar Haunch',
    `displayid` = 2474,
    `Quality` = 1,
    `Flags` = 2048,
    `BuyCount` = 1,
    `ItemLevel` = 1,
    `maxcount` = 8,
    `stackable` = 8,
    `bonding` = 4,
    `Material` = 8,
    `VerifiedBuild` = 0;

-- LOOT - quest-only drop
DELETE FROM `creature_loot_template` WHERE `Item` = @HAUNCH;
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (@COUGAR, @HAUNCH, 0, 60, 1, 1, 0, 1, 1, 'F-094 Needles Cougar - Needles Cougar Haunch');

DELETE FROM `creature_questitem` WHERE `ItemId` = @HAUNCH;
INSERT INTO `creature_questitem` (`CreatureEntry`, `Idx`, `ItemId`, `VerifiedBuild`) VALUES
    (@COUGAR, 0, @HAUNCH, 0);

-- QUEST POI (Thousand Needles WorldMapArea 61). ObjectiveIndex 4 = RequiredItemId1.
-- Hulls of the cougar spawns (zep world quest poi-area --entry 4124): north mesas 22, south mesas 18.
-- -1 = turn-in at Elu.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 2, -1, 1, 61, 0, 0, 1, 0);

DELETE FROM `quest_poi_points` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
    (@QUESTID, 0, 0, -5584, -1959, 0),
    (@QUESTID, 0, 1, -5469, -2177, 0),
    (@QUESTID, 0, 2, -4775, -1603, 0),
    (@QUESTID, 0, 3, -4189, -888, 0),
    (@QUESTID, 0, 4, -4417, -897, 0),
    (@QUESTID, 0, 5, -4919, -1059, 0),
    (@QUESTID, 0, 6, -5005, -1096, 0),
    (@QUESTID, 0, 7, -5235, -1379, 0),
    (@QUESTID, 1, 0, -5823, -3395, 0),
    (@QUESTID, 1, 1, -5744, -3439, 0),
    (@QUESTID, 1, 2, -5319, -3269, 0),
    (@QUESTID, 1, 3, -5293, -3141, 0),
    (@QUESTID, 1, 4, -5242, -2641, 0),
    (@QUESTID, 1, 5, -5724, -3034, 0),
    (@QUESTID, 1, 6, -5770, -3144, 0),
    (@QUESTID, 2, 0, -5402, -2410, 0);
