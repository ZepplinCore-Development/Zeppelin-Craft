-- =====================================================
-- TAILORING NEEDLES QUEST SYSTEM
-- =====================================================
-- Journeyman: 8 city quests (90046-90053) [ExclusiveGroup 90046]
-- Artisan: 8 city quests (90054-90061) [ExclusiveGroup 90054]
-- Master: 3 Outland quests (90062-90063, 90115) [ExclusiveGroup 90062]
-- Grand Master: 1 Dalaran quest (90064)
-- Total: 20 quests
--
-- Features:
-- - ExclusiveGroup prevents multiple completions per tier
-- - Reputation rewards for city factions (+5 rep each)
-- - Progressive bolt requirements matching skill tiers
-- - Tailoring-specific benefits: faster crafting speed
-- =====================================================

-- ===================
-- CLEANUP OLD QUESTS
-- ===================
DELETE FROM `quest_template` WHERE `ID` BETWEEN 90046 AND 90064 OR `ID` = 90115;
DELETE FROM `quest_template_addon` WHERE `ID` BETWEEN 90046 AND 90064 OR `ID` = 90115;
DELETE FROM `quest_offer_reward` WHERE `ID` BETWEEN 90046 AND 90064 OR `ID` = 90115;
DELETE FROM `quest_request_items` WHERE `ID` BETWEEN 90046 AND 90064 OR `ID` = 90115;
DELETE FROM `creature_queststarter` WHERE `quest` BETWEEN 90046 AND 90064 OR `quest` = 90115;
DELETE FROM `creature_questender` WHERE `quest` BETWEEN 90046 AND 90064 OR `quest` = 90115;

-- =====================================================
-- JOURNEYMAN TAILORING NEEDLES QUESTS (75+ Tailoring)
-- 10 Bolt of Linen Cloth + 10 Bolt of Woolen Cloth
-- Reward: Journeyman Tailoring Needles (57404)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90046: Stormwind (Georgio Bolero - 1346)
-- -----------------------------------------------------
SET @quest := 90046;
SET @npc := 1346;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 72, -- Stormwind
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'Sewing with a basic needle? Your stitching is taking twice as long as it should. I have proper needles available - bring me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth to replenish my stock, and they''re yours. You''ll notice how much faster the work goes with the right tools.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Georgio Bolero in Stormwind',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Quality cloth. Here are your needles - you''ll notice the speed improvement right away.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90047: Ironforge (Jormund Stonebrow - 5153)
-- -----------------------------------------------------
SET @quest := 90047;
SET @npc := 5153;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 47, -- Ironforge
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'Bah! Still usin'' a basic needle, are ye? No wonder yer stitchin'' takes all day! I''ve got proper needles here - fetch me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth fer me shop, and I''ll trade ye fer them. Ye''ll be stitchin'' faster than ye ever have, I guarantee it.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Jormund Stonebrow in Ironforge',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Aye, fine cloth this! Here ye go - these needles''ll make yer work fly, mark me words!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Got those bolts? 10 Linen and 10 Woolen, aye?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90048: Darnassus (Me'lynn - 4159)
-- -----------------------------------------------------
SET @quest := 90048;
SET @npc := 4159;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 69, -- Darnassus
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'I see you sew without proper tools. Your hands work with grace, but finer needles would quicken your craft considerably. I have needles available. If you bring me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth for my work, I will trade them to you. You will find your stitching flows like water.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Me''lynn in Darnassus',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Elune''s blessings upon you. This cloth is well-woven. May these needles help you craft with greater harmony.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you gathered the bolts I require?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90049: Orgrimmar (Magar - 3363)
-- -----------------------------------------------------
SET @quest := 90049;
SET @npc := 3363;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 76, -- Orgrimmar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'Basic needle? Slow. Stitching takes too long. Need better needles. I have needles. 10 Bolts of Linen Cloth, 10 Bolts of Woolen Cloth. Bring. Trade for needles. Work faster. Simple.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Magar in Orgrimmar',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Good. Fine cloth. Take needles. Work faster now. Lok''tar!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'You have bolts? 10 Linen and 10 Woolen?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90050: Thunder Bluff (Tepa - 3004)
-- -----------------------------------------------------
SET @quest := 90050;
SET @npc := 3004;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 81, -- Thunder Bluff
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = '$GBrother:Sister;, I see you sew without proper tools. The Earth Mother teaches that respect for the craft brings greater speed. I have needles here - bring me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth for my needs, and I will trade them to you. You will find your stitching quickens considerably.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Tepa in Thunder Bluff',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Earth Mother smiles on this exchange. This cloth is well-crafted. May these needles help you sew with wisdom.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bolts, friend?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90051: Undercity (Josef Gregorian - 4576)
-- -----------------------------------------------------
SET @quest := 90051;
SET @npc := 4576;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 68, -- Undercity
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'Sewing with a basic needle? How... inefficient. You''re wasting valuable time with each stitch. I have proper needles available - bring me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth to replenish my stock, and I''ll part with them. Your crafting speed will become considerably less... pitiful.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Josef Gregorian in Undercity',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Acceptable quality. Here are your needles - do try not to waste so much time from now on.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bolts I require?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90052: Exodar (Refik - 16729)
-- -----------------------------------------------------
SET @quest := 90052;
SET @npc := 16729;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 930, -- Exodar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'I observe you sew without refined instruments. Your technique is sound, but proper tools would increase your speed significantly. I have needles available - if you bring me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth to replenish my supplies, I will trade them to you. The Light will guide your hands to swifter crafting.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Refik in The Exodar',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Light be with you. These materials are well-chosen. May these needles aid you in your craft.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you brought the materials I require?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90053: Silvermoon (Keelen Sheets - 16640)
-- -----------------------------------------------------
SET @quest := 90053;
SET @npc := 16640;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 2996, -- Bolt of Linen Cloth
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2997, -- Bolt of Woolen Cloth
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 911, -- Silvermoon City
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Tailoring Needles',
    `LogDescription` = 'Collect bolts to exchange for Journeyman Tailoring Needles',
    `QuestDescription` = 'Sewing with such... primitive methods? How do you expect to maximize your efficiency without proper tools? I have needles available. Bring me 10 Bolts of Linen Cloth and 10 Bolts of Woolen Cloth - quality specimens, mind you - and I''ll trade them to you. Your stitching speed will improve dramatically.$B$BRequired:$B- 10 Bolt of Linen Cloth$B- 10 Bolt of Woolen Cloth',
    `QuestCompletionLog` = 'Return the bolts to Keelen Sheets in Silvermoon City',
    `RewardItem1` = 57404,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90046;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Adequate specimens, I suppose. Here are your needles - do try to maintain some standards with your stitching from now on.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you acquired the bolts I requested?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- =====================================================
-- ARTISAN TAILORING NEEDLES QUESTS (225+ Tailoring)
-- 10 Bolt of Mageweave + 10 Bolt of Runecloth
-- Reward: Artisan Tailoring Needles (57405)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90054: Stormwind (Georgio Bolero - 1346)
-- -----------------------------------------------------
SET @quest := 90054;
SET @npc := 1346;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 72, -- Stormwind
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Your skills are growing, but those Journeyman needles are going blunt on finer cloth - your stitching is slowing down. I have Artisan needles here. Trade in your old Journeyman needles and bring me 10 Bolts of Mageweave and 10 Bolts of Runecloth for my stock, and the Artisan needles are yours. Your crafting speed will increase considerably.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Georgio Bolero in Stormwind',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Perfect quality cloth. I''ll take those old needles - here are your Artisan needles. You''ll sew far faster with each piece now.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Bolts of Mageweave, 10 Bolts of Runecloth, and your old Journeyman needles?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90055: Ironforge (Jormund Stonebrow - 5153)
-- -----------------------------------------------------
SET @quest := 90055;
SET @npc := 5153;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 47, -- Ironforge
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Yer outgrowin'' those Journeyman needles, I see! They''re bluntin'' on the finer cloth - yer stitchin''s slowin'' down! Time fer an upgrade, aye? Trade in yer old needles and fetch me 10 Bolts of Mageweave and 10 Bolts of Runecloth fer me shop, and these Artisan needles are yers. Ye''ll be stitchin'' faster than ever.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Jormund Stonebrow in Ironforge',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Aye, fine cloth this! I''ll take that old set off yer hands. Here''s yer Artisan needles - sharper than a gryphon''s talon!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Got those bolts and yer old Journeyman needles? 10 Mageweave, 10 Runecloth, and the old needles, aye?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90056: Darnassus (Me'lynn - 4159)
-- -----------------------------------------------------
SET @quest := 90056;
SET @npc := 4159;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 69, -- Darnassus
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Your craft deepens, friend. The Journeyman needles have served well, but I see them struggling with finer cloth now - your stitching flows less smoothly. I have Artisan needles available. Trade in your old Journeyman needles and bring me 10 Bolts of Mageweave and 10 Bolts of Runecloth for my work, and the Artisan needles are yours. Your thread will flow like water behind a finer point.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Me''lynn in Darnassus',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'This cloth speaks of your growing mastery. I will accept your old Journeyman needles. May Elune guide your hands as these Artisan needles serve you.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you gathered the bolts and your old Journeyman needles?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90057: Orgrimmar (Magar - 3363)
-- -----------------------------------------------------
SET @quest := 90057;
SET @npc := 3363;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 76, -- Orgrimmar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Journeyman needles too blunt now. Finer cloth. Stitching slower. Need better needles. Trade in old Journeyman needles. 10 Bolts of Mageweave, 10 Bolts of Runecloth. Bring. Get Artisan needles. Work faster with each piece.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Magar in Orgrimmar',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Good cloth. Fine. Give old needles. Take Artisan needles. Much better. Lok''tar!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'You have bolts and old Journeyman needles? 10 Mageweave, 10 Runecloth, old needles?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90058: Thunder Bluff (Tepa - 3004)
-- -----------------------------------------------------
SET @quest := 90058;
SET @npc := 3004;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 81, -- Thunder Bluff
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Friend, your journey continues. The Journeyman needles have guided you well, but I see them growing blunt on finer cloth - your stitching slows. The Earth Mother teaches that better tools bring harmony with the craft. I have Artisan needles for you. Trade in your old Journeyman needles and bring me 10 Bolts of Mageweave and 10 Bolts of Runecloth, and we shall trade. Your work will flow more freely.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Tepa in Thunder Bluff',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Earth Mother smiles on this trade. Your old Journeyman needles have served their purpose well. These Artisan needles will carry you far on your path.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bolts and your old Journeyman needles, friend?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90059: Undercity (Josef Gregorian - 4576)
-- -----------------------------------------------------
SET @quest := 90059;
SET @npc := 4576;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 68, -- Undercity
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Ah, still struggling with those Journeyman needles? How... wasteful. I see them failing on finer cloth - you''re wasting valuable time with each pathetic stitch. I have Artisan needles available. Trade in that inadequate Journeyman set and bring me 10 Bolts of Mageweave and 10 Bolts of Runecloth, and your... pitiful... crafting speed will improve considerably.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Josef Gregorian in Undercity',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Adequate quality, I suppose. I''ll dispose of those pitiful Journeyman needles for you. Here are your Artisan needles - do try to sew with a bit more... efficiency... from now on.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bolts and that old Journeyman set?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90060: Exodar (Refik - 16729)
-- -----------------------------------------------------
SET @quest := 90060;
SET @npc := 16729;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 930, -- Exodar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'I see your mastery grows. Those Journeyman needles served their purpose, but they struggle with finer cloth now - you lose valuable time with each seam. I have Artisan needles available. Trade in your old Journeyman needles and bring me 10 Bolts of Mageweave and 10 Bolts of Runecloth to replenish my workshop, and I will trade them to you. The Light will guide your hands to swifter crafting.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Refik in The Exodar',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Light shines upon this exchange. I will accept your old Journeyman needles. These materials are well-selected. This Artisan set will aid your continued growth.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you brought the materials and your old Journeyman needles?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90061: Silvermoon (Keelen Sheets - 16640)
-- -----------------------------------------------------
SET @quest := 90061;
SET @npc := 16640;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 4339, -- Bolt of Mageweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 14048, -- Bolt of Runecloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 57404, -- Journeyman Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 911, -- Silvermoon City
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Tailoring Needles',
    `LogDescription` = 'Trade in your Journeyman needles and collect bolts to exchange for Artisan Needles',
    `QuestDescription` = 'Still using Journeyman needles for artisan-level cloth? How do you expect to maximize efficiency with such inferior equipment? I see those blunt points wasting precious time. I have Artisan needles available. Relinquish that inferior Journeyman set and bring me 10 Bolts of Mageweave and 10 Bolts of Runecloth - quality specimens, please - and we shall trade. Your crafting efficiency will improve markedly.$B$BRequired:$B- 10 Bolt of Mageweave$B- 10 Bolt of Runecloth$B- Journeyman Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Keelen Sheets in Silvermoon City',
    `RewardItem1` = 57405,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 225,
    `PrevQuestID` = 90046, -- Requires Journeyman tier
    `ExclusiveGroup` = 90054;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Acceptable quality, I suppose. I''ll take that inferior Journeyman set off your hands. Here are your Artisan needles - now perhaps your stitching will meet proper standards.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you acquired the bolts and that inferior Journeyman set?';

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- =====================================================
-- MASTER TAILORING NEEDLES QUESTS (300+ Tailoring)
-- 10 Bolt of Netherweave + 3 Bolt of Imbued Netherweave
-- Reward: Master Tailoring Needles (57406)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90062: Honor Hold (Hama - 18772) [Alliance]
-- -----------------------------------------------------
SET @quest := 90062;
SET @npc := 18772;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 70,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `AllowableRaces` = 1101, -- Alliance
    `RequiredItemId1` = 21840, -- Bolt of Netherweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 21842, -- Bolt of Imbued Netherweave
    `RequiredItemCount2` = 3,
    `RequiredItemId3` = 57405, -- Artisan Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 946, -- Honor Hold
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Master Tailoring Needles',
    `LogDescription` = 'Bring 10 Bolts of Netherweave, 3 Bolts of Imbued Netherweave and your Artisan Tailoring Needles to Hama at Honor Hold in Hellfire Peninsula.',
    `QuestDescription` = 'Every soldier in this keep is wearing something I''ve patched twice over, and the mending pile never shrinks. Netherweave blunts an ordinary needle by the third bolt - I can''t afford slow hands, and neither can you. Bring me netherweave for the war effort, trade in your Artisan needles, and take a Master set that never snags mid-stitch.$B$BRequired:$B- 10 Bolt of Netherweave$B- 3 Bolt of Imbued Netherweave$B- Artisan Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Hama at Honor Hold',
    `RewardItem1` = 57406,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 300,
    `PrevQuestID` = 90054, -- Requires Artisan tier
    `ExclusiveGroup` = 90062;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Excellent quality cloth from this shattered world. I''ll take those Artisan needles - they served their purpose. These Master needles are built for Outland''s harsh fabrics - they will serve you well here.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Bolts of Netherweave, 3 Bolts of Imbued Netherweave, and your old Artisan needles?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90063: Thrallmar (Dalinna - 18749) [Horde]
-- -----------------------------------------------------
SET @quest := 90063;
SET @npc := 18749;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 70,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `AllowableRaces` = 690, -- Horde
    `RequiredItemId1` = 21840, -- Bolt of Netherweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 21842, -- Bolt of Imbued Netherweave
    `RequiredItemCount2` = 3,
    `RequiredItemId3` = 57405, -- Artisan Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 947, -- Thrallmar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Master Tailoring Needles',
    `LogDescription` = 'Bring 10 Bolts of Netherweave, 3 Bolts of Imbued Netherweave and your Artisan Tailoring Needles to Dalinna at Thrallmar in Hellfire Peninsula.',
    `QuestDescription` = 'You feel it the first time you stitch netherweave, $Gbrother:sister; - the cloth pushes back. It was spun in the Nether''s shadow and it has opinions about your needles. Bring me bolts for Thrallmar''s stores, leave the Artisan set with me, and the Master needles will slip through netherweave like it never learned to argue.$B$BRequired:$B- 10 Bolt of Netherweave$B- 3 Bolt of Imbued Netherweave$B- Artisan Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Dalinna at Thrallmar',
    `RewardItem1` = 57406,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 300,
    `PrevQuestID` = 90054, -- Requires Artisan tier
    `ExclusiveGroup` = 90062;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Strength honors this exchange. Your old Artisan needles served well in Azeroth. These Master needles will help you sew Outland''s fabrics more swiftly.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the Outland bolts and your old Artisan needles, friend?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90115: Shattrath Neutral (Eiin - 19213)
-- -----------------------------------------------------
SET @quest := 90115;
SET @npc := 19213;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 70,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 21840, -- Bolt of Netherweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 21842, -- Bolt of Imbued Netherweave
    `RequiredItemCount2` = 3,
    `RequiredItemId3` = 57405, -- Artisan Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 1011, -- Lower City
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Master Tailoring Needles',
    `LogDescription` = 'Bring 10 Bolts of Netherweave, 3 Bolts of Imbued Netherweave and your Artisan Tailoring Needles to Eiin in Shattrath''s Lower City.',
    `QuestDescription` = 'Tailor from Azeroth, welcome to Shattrath. The cloth here is unlike anything from your homeland - netherweave, touched by the Twisting Nether, resistant to ordinary steel. Your Artisan needles will blunt quickly, and your stitching will slow.$B$BI have Master needles crafted specifically for Outland fabrics. Trade in your old Artisan needles and bring me 10 Bolts of Netherweave and 3 Bolts of Imbued Netherweave from these harsh lands, and the Master needles are yours. Reinforced shafts, points ground for nether-touched fibers - you''ll sew faster and with greater precision.$B$BRequired:$B- 10 Bolt of Netherweave$B- 3 Bolt of Imbued Netherweave$B- Artisan Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Eiin in Shattrath City',
    `RewardItem1` = 57406,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 300,
    `PrevQuestID` = 90054, -- Requires Artisan tier
    `ExclusiveGroup` = 90062;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Excellent quality cloth from the shattered world. I''ll take those Artisan needles - they served their purpose in Azeroth. These Master needles are built for Outland''s harsh fabrics - they will pass through netherweave like water and serve you well through your time here.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Bolts of Netherweave, 3 Bolts of Imbued Netherweave, and your old Artisan needles?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- =====================================================
-- GRAND MASTER TAILORING NEEDLES QUEST (375+ Tailoring)
-- 10 Bolt of Frostweave + 3 Bolt of Imbued Frostweave
-- Reward: Grand Master Tailoring Needles (57407)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90064: Dalaran (Charles Worth - 28699)
-- -----------------------------------------------------
SET @quest := 90064;
SET @npc := 28699;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 80,
    `MinLevel` = 0,
    `QuestSortID` = -264, -- Tailoring
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 41510, -- Bolt of Frostweave
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 41511, -- Bolt of Imbued Frostweave
    `RequiredItemCount2` = 3,
    `RequiredItemId3` = 57406, -- Master Tailoring Needles (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 1090, -- Kirin Tor
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Grand Master Tailoring Needles',
    `LogDescription` = 'Bring 10 Bolts of Frostweave, 3 Bolts of Imbued Frostweave and your Master Tailoring Needles to Charles Worth in Dalaran.',
    `QuestDescription` = 'Frostweave is a marvel and a menace - lovely drape, but it comes off the loom half-frozen and it''ll snap an ordinary needle before you finish a hem. Mine are made here in Dalaran, cold-forged and rune-trued. Bring me frostweave bolts, trade in the Master set, and I''ll set you up with Grand Master needles that glide through it warm or frozen.$B$BRequired:$B- 10 Bolt of Frostweave$B- 3 Bolt of Imbued Frostweave$B- Master Tailoring Needles',
    `QuestCompletionLog` = 'Return the bolts to Charles Worth in Dalaran',
    `RewardItem1` = 57407,
    `RewardAmount1` = 1,
    `VerifiedBuild` = '0';

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 197, -- Tailoring
    `RequiredSkillPoints` = 375,
    `PrevQuestID` = 90062; -- Requires Master tier

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Perfect quality cloth from the frozen wastes! I''ll take those Master needles - you''ve outgrown them. These Grand Master needles are masterfully crafted for Northrend''s brutal fabrics. You''ll sew far faster with each piece now!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Bolts of Frostweave, 3 Bolts of Imbued Frostweave, and your old Master needles?';

UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` = @npc;

INSERT INTO `creature_queststarter` VALUES (@npc, @quest);
INSERT INTO `creature_questender` VALUES (@npc, @quest);

-- =====================================================
-- CROSS-CITY QUEST CHAIN FIX
-- PrevQuestID only checks the exact quest ID, not the
-- ExclusiveGroup. Replace with reference conditions so
-- completing ANY city's quest unlocks the next tier.
-- =====================================================

UPDATE `quest_template_addon` SET `PrevQuestID` = 0
    WHERE `ID` BETWEEN 90054 AND 90064 OR `ID` = 90115;

-- Reference condition -90046: completed ANY Journeyman needles quest
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = -90046;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(-90046, 0, 0, 0, 0, 8, 0, 90046, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Stormwind)'),
(-90046, 0, 0, 0, 1, 8, 0, 90047, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Ironforge)'),
(-90046, 0, 0, 0, 2, 8, 0, 90048, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Darnassus)'),
(-90046, 0, 0, 0, 3, 8, 0, 90049, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Orgrimmar)'),
(-90046, 0, 0, 0, 4, 8, 0, 90050, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Thunder Bluff)'),
(-90046, 0, 0, 0, 5, 8, 0, 90051, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Undercity)'),
(-90046, 0, 0, 0, 6, 8, 0, 90052, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Exodar)'),
(-90046, 0, 0, 0, 7, 8, 0, 90053, 0, 0, 0, 0, 0, '', 'JM needles rewarded (Silvermoon)');

-- Reference condition -90054: completed ANY Artisan needles quest
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = -90054;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(-90054, 0, 0, 0, 0, 8, 0, 90054, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Stormwind)'),
(-90054, 0, 0, 0, 1, 8, 0, 90055, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Ironforge)'),
(-90054, 0, 0, 0, 2, 8, 0, 90056, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Darnassus)'),
(-90054, 0, 0, 0, 3, 8, 0, 90057, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Orgrimmar)'),
(-90054, 0, 0, 0, 4, 8, 0, 90058, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Thunder Bluff)'),
(-90054, 0, 0, 0, 5, 8, 0, 90059, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Undercity)'),
(-90054, 0, 0, 0, 6, 8, 0, 90060, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Exodar)'),
(-90054, 0, 0, 0, 7, 8, 0, 90061, 0, 0, 0, 0, 0, '', 'Artisan needles rewarded (Silvermoon)');

-- Reference condition -90062: completed ANY Master needles quest
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = -90062;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(-90062, 0, 0, 0, 0, 8, 0, 90062, 0, 0, 0, 0, 0, '', 'Master needles rewarded (Honor Hold)'),
(-90062, 0, 0, 0, 1, 8, 0, 90063, 0, 0, 0, 0, 0, '', 'Master needles rewarded (Thrallmar)'),
(-90062, 0, 0, 0, 2, 8, 0, 90115, 0, 0, 0, 0, 0, '', 'Master needles rewarded (Shattrath)');

-- Artisan quests: require any Journeyman needles
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 19 AND `SourceEntry` BETWEEN 90054 AND 90061;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(19, 0, 90054, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (SW) - any JM needles'),
(19, 0, 90055, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (IF) - any JM needles'),
(19, 0, 90056, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (Darn) - any JM needles'),
(19, 0, 90057, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (Org) - any JM needles'),
(19, 0, 90058, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (TB) - any JM needles'),
(19, 0, 90059, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (UC) - any JM needles'),
(19, 0, 90060, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (Exo) - any JM needles'),
(19, 0, 90061, 0, 0, -90046, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan Needles (SM) - any JM needles');

-- Master quests: require any Artisan needles
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 19 AND `SourceEntry` IN (90062, 90063, 90115);
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(19, 0, 90062, 0, 0, -90054, 0, 0, 0, 0, 0, 0, 0, '', 'Master Needles (HH) - any Artisan needles'),
(19, 0, 90063, 0, 0, -90054, 0, 0, 0, 0, 0, 0, 0, '', 'Master Needles (Thrall) - any Artisan needles'),
(19, 0, 90115, 0, 0, -90054, 0, 0, 0, 0, 0, 0, 0, '', 'Master Needles (Shat) - any Artisan needles');

-- Grand Master quest: require any Master needles
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 19 AND `SourceEntry` = 90064;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(19, 0, 90064, 0, 0, -90062, 0, 0, 0, 0, 0, 0, 0, '', 'GM Needles (Dalaran) - any Master needles');

-- =====================================================
-- QUEST POIs - turn-in map markers [I-195]
-- One blob per quest at the quest ender (trainer) spawn
-- =====================================================
-- Blobs are organic rings round the ender's spawn, never boxes (ACF-243). Regenerate with
-- zep world quest poi-area 90046,90047,90048,90049,90050,90051,90052,90053,90054,90055,90056,90057,90058,90059,90060,90061,90062,90063,90064,90115 --auto --turn-in
-- Item objectives are gathered/crafted goods (ore, herbs, leather, cloth, potions) found
-- all over the continents: no objective area is drawn for them.
DELETE FROM `quest_poi` WHERE `QuestID` IN (90046,90047,90048,90049,90050,90051,90052,90053,90054,90055,90056,90057,90058,90059,90060,90061,90062,90063,90064,90115);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (90046,90047,90048,90049,90050,90051,90052,90053,90054,90055,90056,90057,90058,90059,90060,90061,90062,90063,90064,90115);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(90046, 0, -1, 0, 301, 0, 0, 1, 0),
(90047, 0, -1, 0, 341, 0, 0, 1, 0),
(90048, 0, -1, 1, 381, 0, 0, 1, 0),
(90049, 0, -1, 1, 321, 0, 0, 1, 0),
(90050, 0, -1, 1, 362, 0, 0, 1, 0),
(90051, 0, -1, 0, 382, 0, 0, 1, 0),
(90052, 0, -1, 1, 471, 0, 0, 1, 0),
(90053, 0, -1, 0, 480, 0, 0, 1, 0),
(90054, 0, -1, 0, 301, 0, 0, 1, 0),
(90055, 0, -1, 0, 341, 0, 0, 1, 0),
(90056, 0, -1, 1, 381, 0, 0, 1, 0),
(90057, 0, -1, 1, 321, 0, 0, 1, 0),
(90058, 0, -1, 1, 362, 0, 0, 1, 0),
(90059, 0, -1, 0, 382, 0, 0, 1, 0),
(90060, 0, -1, 1, 471, 0, 0, 1, 0),
(90061, 0, -1, 0, 480, 0, 0, 1, 0),
(90062, 0, -1, 530, 465, 0, 0, 1, 0),
(90063, 0, -1, 530, 465, 0, 0, 1, 0),
(90064, 0, -1, 571, 510, 0, 0, 1, 0),
(90064, 1, -1, 571, 504, 1, 0, 3, 0),
(90115, 0, -1, 530, 481, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(90046, 0, 0, -8916, 801, 0),
(90046, 0, 1, -8922, 814, 0),
(90046, 0, 2, -8935, 820, 0),
(90046, 0, 3, -8946, 815, 0),
(90046, 0, 4, -8956, 807, 0),
(90046, 0, 5, -8961, 792, 0),
(90046, 0, 6, -8948, 783, 0),
(90046, 0, 7, -8935, 785, 0),
(90046, 0, 8, -8923, 788, 0),
(90047, 0, 0, -4702, -1055, 0),
(90047, 0, 1, -4707, -1041, 0),
(90047, 0, 2, -4721, -1035, 0),
(90047, 0, 3, -4733, -1039, 0),
(90047, 0, 4, -4740, -1049, 0),
(90047, 0, 5, -4746, -1063, 0),
(90047, 0, 6, -4736, -1075, 0),
(90047, 0, 7, -4721, -1071, 0),
(90047, 0, 8, -4711, -1066, 0),
(90048, 0, 0, 10098, 2267, 0),
(90048, 0, 1, 10098, 2282, 0),
(90048, 0, 2, 10084, 2289, 0),
(90048, 0, 3, 10071, 2284, 0),
(90048, 0, 4, 10063, 2274, 0),
(90048, 0, 5, 10063, 2261, 0),
(90048, 0, 6, 10069, 2247, 0),
(90048, 0, 7, 10084, 2245, 0),
(90048, 0, 8, 10093, 2257, 0),
(90049, 0, 0, 1828, -4573, 0),
(90049, 0, 1, 1824, -4559, 0),
(90049, 0, 2, 1810, -4553, 0),
(90049, 0, 3, 1798, -4557, 0),
(90049, 0, 4, 1791, -4568, 0),
(90049, 0, 5, 1787, -4581, 0),
(90049, 0, 6, 1795, -4595, 0),
(90049, 0, 7, 1810, -4591, 0),
(90049, 0, 8, 1819, -4584, 0),
(90050, 0, 0, -1144, 52, 0),
(90050, 0, 1, -1149, 66, 0),
(90050, 0, 2, -1162, 70, 0),
(90050, 0, 3, -1174, 66, 0),
(90050, 0, 4, -1186, 59, 0),
(90050, 0, 5, -1189, 44, 0),
(90050, 0, 6, -1175, 37, 0),
(90050, 0, 7, -1163, 36, 0),
(90050, 0, 8, -1149, 38, 0),
(90051, 0, 0, 1697, 194, 0),
(90051, 0, 1, 1695, 206, 0),
(90051, 0, 2, 1686, 218, 0),
(90051, 0, 3, 1671, 213, 0),
(90051, 0, 4, 1665, 201, 0),
(90051, 0, 5, 1664, 188, 0),
(90051, 0, 6, 1672, 178, 0),
(90051, 0, 7, 1685, 172, 0),
(90051, 0, 8, 1698, 180, 0),
(90052, 0, 0, 5522, 6386, 0),
(90052, 0, 1, 5516, 6397, 0),
(90052, 0, 2, 5508, 6409, 0),
(90052, 0, 3, 5493, 6406, 0),
(90052, 0, 4, 5487, 6393, 0),
(90052, 0, 5, 5487, 6380, 0),
(90052, 0, 6, 5495, 6370, 0),
(90052, 0, 7, 5508, 6365, 0),
(90052, 0, 8, 5522, 6371, 0),
(90053, 0, 0, 7634, -4963, 0),
(90053, 0, 1, 7634, -4948, 0),
(90053, 0, 2, 7620, -4941, 0),
(90053, 0, 3, 7607, -4946, 0),
(90053, 0, 4, 7599, -4956, 0),
(90053, 0, 5, 7599, -4969, 0),
(90053, 0, 6, 7605, -4983, 0),
(90053, 0, 7, 7620, -4985, 0),
(90053, 0, 8, 7628, -4973, 0),
(90054, 0, 0, -8916, 801, 0),
(90054, 0, 1, -8922, 814, 0),
(90054, 0, 2, -8935, 820, 0),
(90054, 0, 3, -8946, 815, 0),
(90054, 0, 4, -8956, 807, 0),
(90054, 0, 5, -8961, 792, 0),
(90054, 0, 6, -8948, 783, 0),
(90054, 0, 7, -8935, 785, 0),
(90054, 0, 8, -8923, 788, 0),
(90055, 0, 0, -4702, -1055, 0),
(90055, 0, 1, -4707, -1041, 0),
(90055, 0, 2, -4721, -1035, 0),
(90055, 0, 3, -4733, -1039, 0),
(90055, 0, 4, -4740, -1049, 0),
(90055, 0, 5, -4746, -1063, 0),
(90055, 0, 6, -4736, -1075, 0),
(90055, 0, 7, -4721, -1071, 0),
(90055, 0, 8, -4711, -1066, 0),
(90056, 0, 0, 10098, 2267, 0),
(90056, 0, 1, 10098, 2282, 0),
(90056, 0, 2, 10084, 2289, 0),
(90056, 0, 3, 10071, 2284, 0),
(90056, 0, 4, 10063, 2274, 0),
(90056, 0, 5, 10063, 2261, 0),
(90056, 0, 6, 10069, 2247, 0),
(90056, 0, 7, 10084, 2245, 0),
(90056, 0, 8, 10093, 2257, 0),
(90057, 0, 0, 1828, -4573, 0),
(90057, 0, 1, 1824, -4559, 0),
(90057, 0, 2, 1810, -4553, 0),
(90057, 0, 3, 1798, -4557, 0),
(90057, 0, 4, 1791, -4568, 0),
(90057, 0, 5, 1787, -4581, 0),
(90057, 0, 6, 1795, -4595, 0),
(90057, 0, 7, 1810, -4591, 0),
(90057, 0, 8, 1819, -4584, 0),
(90058, 0, 0, -1144, 52, 0),
(90058, 0, 1, -1149, 66, 0),
(90058, 0, 2, -1162, 70, 0),
(90058, 0, 3, -1174, 66, 0),
(90058, 0, 4, -1186, 59, 0),
(90058, 0, 5, -1189, 44, 0),
(90058, 0, 6, -1175, 37, 0),
(90058, 0, 7, -1163, 36, 0),
(90058, 0, 8, -1149, 38, 0),
(90059, 0, 0, 1697, 194, 0),
(90059, 0, 1, 1695, 206, 0),
(90059, 0, 2, 1686, 218, 0),
(90059, 0, 3, 1671, 213, 0),
(90059, 0, 4, 1665, 201, 0),
(90059, 0, 5, 1664, 188, 0),
(90059, 0, 6, 1672, 178, 0),
(90059, 0, 7, 1685, 172, 0),
(90059, 0, 8, 1698, 180, 0),
(90060, 0, 0, 5522, 6386, 0),
(90060, 0, 1, 5516, 6397, 0),
(90060, 0, 2, 5508, 6409, 0),
(90060, 0, 3, 5493, 6406, 0),
(90060, 0, 4, 5487, 6393, 0),
(90060, 0, 5, 5487, 6380, 0),
(90060, 0, 6, 5495, 6370, 0),
(90060, 0, 7, 5508, 6365, 0),
(90060, 0, 8, 5522, 6371, 0),
(90061, 0, 0, 7634, -4963, 0),
(90061, 0, 1, 7634, -4948, 0),
(90061, 0, 2, 7620, -4941, 0),
(90061, 0, 3, 7607, -4946, 0),
(90061, 0, 4, 7599, -4956, 0),
(90061, 0, 5, 7599, -4969, 0),
(90061, 0, 6, 7605, -4983, 0),
(90061, 0, 7, 7620, -4985, 0),
(90061, 0, 8, 7628, -4973, 0),
(90062, 0, 0, -691, 2718, 0),
(90062, 0, 1, -697, 2732, 0),
(90062, 0, 2, -710, 2735, 0),
(90062, 0, 3, -722, 2734, 0),
(90062, 0, 4, -736, 2727, 0),
(90062, 0, 5, -734, 2711, 0),
(90062, 0, 6, -721, 2704, 0),
(90062, 0, 7, -710, 2700, 0),
(90062, 0, 8, -696, 2705, 0),
(90063, 0, 0, 226, 2618, 0),
(90063, 0, 1, 216, 2628, 0),
(90063, 0, 2, 207, 2636, 0),
(90063, 0, 3, 192, 2639, 0),
(90063, 0, 4, 184, 2625, 0),
(90063, 0, 5, 188, 2612, 0),
(90063, 0, 6, 195, 2602, 0),
(90063, 0, 7, 208, 2598, 0),
(90063, 0, 8, 222, 2603, 0),
(90064, 0, 0, 5901, 753, 0),
(90064, 0, 1, 5893, 762, 0),
(90064, 0, 2, 5884, 772, 0),
(90064, 0, 3, 5869, 774, 0),
(90064, 0, 4, 5862, 759, 0),
(90064, 0, 5, 5865, 747, 0),
(90064, 0, 6, 5872, 736, 0),
(90064, 0, 7, 5885, 732, 0),
(90064, 0, 8, 5899, 738, 0),
(90064, 1, 0, 5901, 753, 0),
(90064, 1, 1, 5893, 762, 0),
(90064, 1, 2, 5884, 772, 0),
(90064, 1, 3, 5869, 774, 0),
(90064, 1, 4, 5862, 759, 0),
(90064, 1, 5, 5865, 747, 0),
(90064, 1, 6, 5872, 736, 0),
(90064, 1, 7, 5885, 732, 0),
(90064, 1, 8, 5899, 738, 0),
(90115, 0, 0, -2058, 5270, 0),
(90115, 0, 1, -2059, 5285, 0),
(90115, 0, 2, -2074, 5291, 0),
(90115, 0, 3, -2087, 5287, 0),
(90115, 0, 4, -2094, 5276, 0),
(90115, 0, 5, -2095, 5264, 0),
(90115, 0, 6, -2089, 5249, 0),
(90115, 0, 7, -2074, 5249, 0),
(90115, 0, 8, -2066, 5260, 0);
