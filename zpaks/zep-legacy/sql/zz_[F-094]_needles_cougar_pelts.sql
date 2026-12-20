-- ============================================================================
-- Needles Cougar Pelts (F-094 / I-502)
-- ============================================================================
-- Alliance, Thalanaar, Thousand Needles. Rendow (1695), Thalanaar's leather
-- armor merchant, wants cougar pelts. Needles Cougar 4124 (41 spawns) had no
-- Alliance quest (Horde: our Fresh Kills for the Roost 91237, haunches).
-- Rendow gets the quest giver flag (stock npcflag 4224 = vendor + armorer -> 4226).
-- creature_questitem Idx 1: Idx 0 on 4124 is the Horde haunch 58367.
-- Numbers as the other Thalanaar quests (lvl 27, 1800c, Darnassus 5).
-- ============================================================================

SET @QUESTID    := 91245;
SET @RENDOW     := 1695;   -- Rendow, Leather Armor Merchant, Thalanaar
SET @PELT       := 58374;  -- Needles Cougar Pelt (quest item)
SET @COUGAR     := 4124;   -- Needles Cougar

-- Stock NPC: one consolidated UPDATE (quest giver flag added to vendor + repair)
UPDATE `creature_template` SET `npcflag` = 4226 WHERE `entry` = @RENDOW;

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
    `RequiredItemId1` = @PELT,
    `RequiredItemCount1` = 8,
    `LogTitle` = 'Needles Cougar Pelts',
    `LogDescription` = 'Rendow at Thalanaar wants 8 Needles Cougar Pelts.',
    `QuestDescription` = 'Feralas leather is fine work, but it is heavy and it rots in the rain. What the Sentinels need on the dry Needles road is something lighter.$B$BThe cougars that hunt the mesas east of here have the best pelts I have seen in years - short, tough fur that sheds dust like water. Bring me eight good ones and I can outfit a whole patrol.$B$BThe cats range all across the upper Needles, $N. You will not have to look far, but watch your back: they hunt the same ground you will.',
    `QuestCompletionLog` = 'Return to Rendow at Thalanaar in Feralas.',
    `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` = @QUESTID;
INSERT INTO `quest_template_addon` (`ID`, `AllowableClasses`, `PrevQuestID`, `ProvidedItemCount`, `SpecialFlags`) VALUES
    (@QUESTID, 0, 0, 0, 0);

DELETE FROM `quest_request_items` WHERE `ID` = @QUESTID;
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
    (@QUESTID, 1, 0, 'Pelts? Let me see them - no holes, I hope.');

DELETE FROM `quest_offer_reward` WHERE `ID` = @QUESTID;
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
    (@QUESTID, 4, 'Now these are pelts. Feel that - light as a leaf and tough as bark.$B$BThe patrol will be wearing these by the next new moon. Come back any time; my shop is open to friends of Thalanaar.');

DELETE FROM `creature_queststarter` WHERE `quest` = @QUESTID;
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@RENDOW, @QUESTID);
DELETE FROM `creature_questender` WHERE `quest` = @QUESTID;
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@RENDOW, @QUESTID);

-- QUEST ITEM - Needles Cougar Pelt (display 1421, as Ghostpaw Pelt 58341)
DELETE FROM `item_template` WHERE `entry` = @PELT;
INSERT INTO `item_template` SET
    `entry` = @PELT,
    `class` = 12,
    `subclass` = 0,
    `name` = 'Needles Cougar Pelt',
    `displayid` = 1421,
    `Quality` = 1,
    `Flags` = 2048,
    `BuyCount` = 1,
    `ItemLevel` = 1,
    `maxcount` = 8,
    `stackable` = 8,
    `bonding` = 4,
    `Material` = 8,
    `VerifiedBuild` = 0;

-- LOOT - quest-only drop, 60%
DELETE FROM `creature_loot_template` WHERE `Item` = @PELT;
INSERT INTO `creature_loot_template` (`Entry`, `Item`, `Reference`, `Chance`, `QuestRequired`, `LootMode`, `GroupId`, `MinCount`, `MaxCount`, `Comment`) VALUES
    (@COUGAR, @PELT, 0, 60, 1, 1, 0, 1, 1, 'F-094 Needles Cougar - Needles Cougar Pelt');

DELETE FROM `creature_questitem` WHERE `ItemId` = @PELT;
INSERT INTO `creature_questitem` (`CreatureEntry`, `Idx`, `ItemId`, `VerifiedBuild`) VALUES
    (@COUGAR, 1, @PELT, 0);

-- QUEST POI (WorldMapArea 61). Hull of the 22 upper-Needles cougar spawns
-- (zep world quest poi-area --entry 4124, group 0), 8 points, on ObjectiveIndex 4.
DELETE FROM `quest_poi` WHERE `QuestID` = @QUESTID;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
    (@QUESTID, 0,  4, 1, 61, 0, 0, 1, 0),
    (@QUESTID, 1, -1, 1, 61, 0, 0, 1, 0);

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
    (@QUESTID, 1, 0, -4492, -768, 0);
