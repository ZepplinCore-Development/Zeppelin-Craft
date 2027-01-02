-- =====================================================
-- BANDAGE SHEARS QUESTS (F-001N, First Aid)
-- =====================================================
-- Journeyman:   8 city quests (90184-90191), First Aid 75, 58000
-- Artisan:      8 city quests (90192-90199), First Aid 225, 58001
-- Master:       3 Outland quests (90200-90202), First Aid 300, 58002
-- Grand Master: 1 Dalaran quest (90203), First Aid 375, 58003
--
-- One quest per tier (ExclusiveGroup). Any quest of a tier opens the next one, through the
-- conditions at the bottom. From Artisan on the previous shears are traded in.
-- Items and buffs: zz_[F-001N]_bandage_shears.sql
-- =====================================================

DELETE FROM `quest_template` WHERE `ID` BETWEEN 90184 AND 90203;
DELETE FROM `quest_template_addon` WHERE `ID` BETWEEN 90184 AND 90203;
DELETE FROM `quest_offer_reward` WHERE `ID` BETWEEN 90184 AND 90203;
DELETE FROM `quest_request_items` WHERE `ID` BETWEEN 90184 AND 90203;
DELETE FROM `creature_queststarter` WHERE `quest` BETWEEN 90184 AND 90203;
DELETE FROM `creature_questender` WHERE `quest` BETWEEN 90184 AND 90203;

-- The trainers become quest givers (they already have gossip and trainer flags)
UPDATE `creature_template` SET `npcflag` = `npcflag` | 2 WHERE `entry` IN (
    2327, -- Shaina Fuller (Stormwind)
    5150, -- Nissa Firestone (Ironforge)
    4211, -- Dannelor (Darnassus)
    3373, -- Arnok (Orgrimmar)
    2798, -- Pand Stonebinder (Thunder Bluff)
    4591, -- Mary Edras (Undercity)
    16731, -- Nus (Exodar)
    16662, -- Alestus (Silvermoon)
    19184, -- Mildred Fletcher (Shattrath)
    22477, -- Anchorite Ensham (Terokkar Forest)
    19478 -- Fera Palerunner (Blade's Edge Mountains)
);

-- Olisarra the Kind (Dalaran) had no gossip flag and menu 0, which would offer talent resets:
-- she gets the First Aid trainer menu 5855, like Nus and Alestus
UPDATE `creature_template` SET `npcflag` = `npcflag` | 3, `gossip_menu_id` = 5855 WHERE `entry` = 28706;

-- =====================================================
-- JOURNEYMAN (First Aid 75)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90184: Stormwind (Shaina Fuller - 2327)
-- -----------------------------------------------------
SET @quest := 90184;
SET @npc := 2327;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 72, -- Stormwind
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Shaina Fuller in Stormwind.',
    `QuestDescription` = 'Tearing cloth with your bare hands? Ragged strips take twice as long to roll, and they never sit tight on a wound. I have proper bandage shears available - bring me 10 Linen Bandages and 10 Heavy Linen Bandages for my shelves, and a pair is yours. You''ll finish each bandage sooner, and it will heal better too.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Shaina Fuller in Stormwind.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Clean and tightly rolled. Here are your shears - cut straight, and your patients will be back on their feet sooner.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Linen Bandages and 10 Heavy Linen Bandages?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90185: Ironforge (Nissa Firestone - 5150)
-- -----------------------------------------------------
SET @quest := 90185;
SET @npc := 5150;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 47, -- Ironforge
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Nissa Firestone in Ironforge.',
    `QuestDescription` = 'Bah! Rippin'' cloth with yer teeth, are ye? No wonder yer bandages fall off afore the bleedin'' stops! I''ve got proper shears here - fetch me 10 Linen Bandages and 10 Heavy Linen Bandages fer the next lot o'' burnt smiths, and I''ll trade ye a pair. Ye''ll be cuttin'' faster, and yer bandages''ll mend more, I guarantee it.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Nissa Firestone in Ironforge.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Aye, these''ll hold! Here''s yer shears - they''ll cut truer than a mountaineer''s aim, mark me words!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Got those bandages? 10 Linen and 10 Heavy Linen, aye?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90186: Darnassus (Dannelor - 4211)
-- -----------------------------------------------------
SET @quest := 90186;
SET @npc := 4211;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 69, -- Darnassus
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Dannelor in Darnassus.',
    `QuestDescription` = 'You tear the cloth as a storm tears leaves. A wound asks for gentler work. I have shears that part linen like moonlight on still water. Bring me 10 Linen Bandages and 10 Heavy Linen Bandages for those in my care, and I will trade them to you. Your bandages will be ready sooner, and flesh will close more willingly beneath them.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Dannelor in Darnassus.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Elune''s blessings upon you. These will ease much pain. May your shears always cut in mercy.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you gathered the bandages I require?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90187: Orgrimmar (Arnok - 3373)
-- -----------------------------------------------------
SET @quest := 90187;
SET @npc := 3373;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 76, -- Orgrimmar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Arnok in Orgrimmar.',
    `QuestDescription` = 'You rip cloth with hands. Slow. Edges bad. Warrior bleeds while you rip. I have shears. 10 Linen Bandages, 10 Heavy Linen Bandages. Bring. Trade for shears. Cut faster. Heal more. Simple.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Arnok in Orgrimmar.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Good. Strong bandages. Take shears. Keep warriors standing. Lok''tar!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'You have bandages? 10 Linen and 10 Heavy Linen?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90188: Thunder Bluff (Pand Stonebinder - 2798)
-- -----------------------------------------------------
SET @quest := 90188;
SET @npc := 2798;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 81, -- Thunder Bluff
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Pand Stonebinder in Thunder Bluff.',
    `QuestDescription` = '$GBrother:Sister;, I see you tear your cloth by hand. The Earth Mother gave us the flax, and it is right to cut it with care. I have shears here - bring me 10 Linen Bandages and 10 Heavy Linen Bandages for the wounded of the bluffs, and I will trade them to you. Your hands will work more quickly, and your bandages will give more strength back to the hurt.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Pand Stonebinder in Thunder Bluff.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Earth Mother smiles on this exchange. These bandages will do much good. May your shears serve the wounded with honor.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bandages, friend?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90189: Undercity (Mary Edras - 4591)
-- -----------------------------------------------------
SET @quest := 90189;
SET @npc := 4591;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 68, -- Undercity
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Mary Edras in the Undercity.',
    `QuestDescription` = 'Tearing cloth by hand? How... messy. The living leak so dreadfully while they wait for you. I have proper shears available - bring me 10 Linen Bandages and 10 Heavy Linen Bandages to replenish my stock, and I''ll part with a pair. Your bandages will be finished sooner, and your patients may become considerably less... like me.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Mary Edras in the Undercity.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Acceptable. Hardly a stain on them. Here are your shears - do try to cut only the cloth.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bandages I require?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90190: Exodar (Nus - 16731)
-- -----------------------------------------------------
SET @quest := 90190;
SET @npc := 16731;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 930, -- Exodar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Nus in the Exodar.',
    `QuestDescription` = 'I observe that you tear your cloth without instruments. Your intent is noble, but ragged edges slow your work and trouble the wound. I have shears available - if you bring me 10 Linen Bandages and 10 Heavy Linen Bandages for the injured among us, I will trade them to you. You will prepare each bandage more quickly, and the Light will find an easier path to those you treat.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Nus in the Exodar.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Light be with you. These bandages are well made. May these shears aid you in every act of healing.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you brought the bandages for the injured?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90191: Silvermoon (Alestus - 16662)
-- -----------------------------------------------------
SET @quest := 90191;
SET @npc := 16662;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 20,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 1251, -- Linen Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 2581, -- Heavy Linen Bandage
    `RequiredItemCount2` = 10,
    `RewardFactionID1` = 911, -- Silvermoon City
    `RewardFactionValue1` = 5,
    `LogTitle` = 'My First Bandage Shears',
    `LogDescription` = 'Bring 10 Linen Bandages and 10 Heavy Linen Bandages to Alestus in Silvermoon City.',
    `QuestDescription` = 'You tear your cloth? With your fingers? I have seen wretched beggars dress a wound with more refinement. I have proper shears available. Bring me 10 Linen Bandages and 10 Heavy Linen Bandages - evenly rolled, mind you - and I''ll trade them to you. You will work faster, and your bandages might actually heal someone.$B$BRequired:$B- 10 Linen Bandage$B- 10 Heavy Linen Bandage',
    `QuestCompletionLog` = 'Return to Alestus in Silvermoon City.',
    `RewardItem1` = 58000, -- Journeyman Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 75,
    `ExclusiveGroup` = 90184;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Adequate, I suppose. Here are your shears - do try to maintain some standards from now on.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you acquired the bandages I requested?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- =====================================================
-- ARTISAN (First Aid 225)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90192: Stormwind (Shaina Fuller - 2327)
-- -----------------------------------------------------
SET @quest := 90192;
SET @npc := 2327;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 72, -- Stormwind
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Shaina Fuller in Stormwind.',
    `QuestDescription` = 'Your hands have grown steady, but those Journeyman shears are struggling - I can see where they''ve chewed the silk instead of cutting it. I have Artisan shears here. Trade in your old pair and bring me 10 Heavy Silk Bandages and 10 Mageweave Bandages for my shelves, and they''re yours. You''ll cut faster, and your bandages will heal far more.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Shaina Fuller in Stormwind.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Neat work, every one of them. I''ll take the old pair - here are your Artisan shears. Put them to good use.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Heavy Silk Bandages, 10 Mageweave Bandages, and your old Journeyman shears?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90193: Ironforge (Nissa Firestone - 5150)
-- -----------------------------------------------------
SET @quest := 90193;
SET @npc := 5150;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 47, -- Ironforge
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Nissa Firestone in Ironforge.',
    `QuestDescription` = 'Yer outgrowin'' those Journeyman shears, I see! They''re snaggin'' on the silk and chewin'' up good mageweave! Time fer an upgrade, aye? Trade in yer old pair and fetch me 10 Heavy Silk Bandages and 10 Mageweave Bandages, and these Artisan shears are yers. Ye''ll be done afore yer patient''s finished cursin'', and he''ll mend better fer it.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Nissa Firestone in Ironforge.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Aye, fine bandages these! I''ll take that old pair off yer hands. Here''s yer Artisan shears - sharper than a gryphon''s beak!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Got those bandages and yer old shears? 10 Heavy Silk, 10 Mageweave, and the Journeyman pair, aye?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90194: Darnassus (Dannelor - 4211)
-- -----------------------------------------------------
SET @quest := 90194;
SET @npc := 4211;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 69, -- Darnassus
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Dannelor in Darnassus.',
    `QuestDescription` = 'Your craft deepens, friend. Yet I hear your Journeyman shears whisper against the silk where they should be silent. I have Artisan shears available. Trade in your old pair and bring me 10 Heavy Silk Bandages and 10 Mageweave Bandages for those in my care, and they are yours. Your work will flow like water, and wounds will close like petals at dusk.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Dannelor in Darnassus.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'These speak of your growing mastery. I will accept your old Journeyman shears. May Elune guide your hands as you mend what war has torn.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you gathered the bandages and your old Journeyman shears?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90195: Orgrimmar (Arnok - 3373)
-- -----------------------------------------------------
SET @quest := 90195;
SET @npc := 3373;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 76, -- Orgrimmar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Arnok in Orgrimmar.',
    `QuestDescription` = 'Journeyman shears too dull now. Silk slips. Mageweave frays. Need better shears. Trade in old pair. 10 Heavy Silk Bandages, 10 Mageweave Bandages. Bring. Get Artisan shears. Cut faster. Warriors heal more, fight again.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Arnok in Orgrimmar.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Good bandages. Strong. Give old shears. Take Artisan shears. Much better. Lok''tar!';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'You have bandages and old shears? 10 Heavy Silk, 10 Mageweave, old shears?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90196: Thunder Bluff (Pand Stonebinder - 2798)
-- -----------------------------------------------------
SET @quest := 90196;
SET @npc := 2798;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 81, -- Thunder Bluff
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Pand Stonebinder in Thunder Bluff.',
    `QuestDescription` = 'Friend, your path as a healer continues. The Journeyman shears have guided you well, but they pull at silk now and waste what the Earth Mother gave. I have Artisan shears for you. Trade in your old pair and bring me 10 Heavy Silk Bandages and 10 Mageweave Bandages, and we shall trade. Your work will go more swiftly, and the wounded will rise stronger.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Pand Stonebinder in Thunder Bluff.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Earth Mother smiles on this trade. Your old shears have earned their rest. May this Artisan pair return many to their families.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bandages and your old Journeyman shears, friend?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90197: Undercity (Mary Edras - 4591)
-- -----------------------------------------------------
SET @quest := 90197;
SET @npc := 4591;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 68, -- Undercity
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Mary Edras in the Undercity.',
    `QuestDescription` = 'Ah, still hacking at silk with those Journeyman shears? How... wasteful. I have seen cleaner cuts made by ghouls. I have Artisan shears available. Hand over that pitiful old pair and bring me 10 Heavy Silk Bandages and 10 Mageweave Bandages, and they are yours. You''ll work faster, and your patients will keep a little more of their... precious... blood.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Mary Edras in the Undercity.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Adequate, I suppose. I''ll dispose of that old pair for you. Here are your Artisan shears - do try not to lose a finger. I have no spares left.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the bandages and that old Journeyman pair?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90198: Exodar (Nus - 16731)
-- -----------------------------------------------------
SET @quest := 90198;
SET @npc := 16731;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 930, -- Exodar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Nus in the Exodar.',
    `QuestDescription` = 'I see your mastery grows. Your Journeyman shears served their purpose, but they falter on silk and mageweave, and the injured should not have to wait. I have Artisan shears available. Trade in your old pair and bring me 10 Heavy Silk Bandages and 10 Mageweave Bandages for the injured among us, and I will trade them to you. The Light will guide your hands to swifter and deeper healing.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Nus in the Exodar.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Light shines upon this exchange. I will accept your old Journeyman shears. May this Artisan pair spare many their suffering.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you brought the bandages and your old Journeyman shears?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90199: Silvermoon (Alestus - 16662)
-- -----------------------------------------------------
SET @quest := 90199;
SET @npc := 16662;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 50,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 6451, -- Heavy Silk Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 8544, -- Mageweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58000, -- Journeyman Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 911, -- Silvermoon City
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Artisan Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Silk Bandages, 10 Mageweave Bandages and your Journeyman Bandage Shears to Alestus in Silvermoon City.',
    `QuestDescription` = 'Still using Journeyman shears? On silk? I can scarcely bear to watch. I have Artisan shears available. Relinquish that inferior Journeyman pair and bring me 10 Heavy Silk Bandages and 10 Mageweave Bandages - without creases, please - and we shall trade. You will work markedly faster, and your bandages will finally be worth wearing.$B$BRequired:$B- 10 Heavy Silk Bandage$B- 10 Mageweave Bandage$B- Journeyman Bandage Shears',
    `QuestCompletionLog` = 'Return to Alestus in Silvermoon City.',
    `RewardItem1` = 58001, -- Artisan Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 225,
    `ExclusiveGroup` = 90192;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Acceptable quality, I suppose. I''ll take that inferior pair off your hands. Here are your Artisan shears - a Sin''dorei blade deserves a steady hand.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you acquired the bandages and that inferior Journeyman pair?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- =====================================================
-- MASTER (First Aid 300)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90200: Shattrath (Mildred Fletcher - 19184)
-- -----------------------------------------------------
SET @quest := 90200;
SET @npc := 19184;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 70,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 14530, -- Heavy Runecloth Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 21877, -- Netherweave Cloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58001, -- Artisan Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 1011, -- Lower City
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Master Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Runecloth Bandages, 10 Netherweave Cloth and your Artisan Bandage Shears to Mildred Fletcher in Shattrath''s Lower City.',
    `QuestDescription` = 'Welcome to Shattrath, medic. Refugees reach the Lower City faster than I can patch them up, and the only cloth to be had is netherweave - it turns the edge of ordinary shears within a day. Bring me Heavy Runecloth Bandages for the sick beds and Netherweave Cloth to cut more, trade in your Artisan pair, and take these Master shears. They bite through netherweave cleanly, and what you cut with them heals more.$B$BRequired:$B- 10 Heavy Runecloth Bandage$B- 10 Netherweave Cloth$B- Artisan Bandage Shears',
    `QuestCompletionLog` = 'Return to Mildred Fletcher in Shattrath''s Lower City.',
    `RewardItem1` = 58002, -- Master Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 300,
    `ExclusiveGroup` = 90200;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Bless you, that''s a whole ward seen to. I''ll take the Artisan pair, it will do for the linen. These Master shears are for the hard cases, and Outland has no shortage of those.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Heavy Runecloth Bandages, 10 Netherweave Cloth, and your old Artisan shears?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90201: Auchindoun (Anchorite Ensham - 22477)
-- -----------------------------------------------------
SET @quest := 90201;
SET @npc := 22477;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 70,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 14530, -- Heavy Runecloth Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 21877, -- Netherweave Cloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58001, -- Artisan Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 935, -- The Sha'tar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Master Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Runecloth Bandages, 10 Netherweave Cloth and your Artisan Bandage Shears to Anchorite Ensham at the Sha''tari Base Camp in Terokkar Forest.',
    `QuestDescription` = 'The dead of Auchindoun do not rest, and the living who go among them return with wounds that close slowly. Prayer alone does not suffice here. Bring me Heavy Runecloth Bandages for the injured and Netherweave Cloth for those yet to come. Leave your Artisan shears with me, and I will give you a Master pair, blessed and ground for the cloth of this world. Your hands will be swifter, and your bandages will heal more deeply.$B$BRequired:$B- 10 Heavy Runecloth Bandage$B- 10 Netherweave Cloth$B- Artisan Bandage Shears',
    `QuestCompletionLog` = 'Return to Anchorite Ensham at the Sha''tari Base Camp in Terokkar Forest.',
    `RewardItem1` = 58002, -- Master Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 300,
    `ExclusiveGroup` = 90200;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Light bless your generosity. I will accept your Artisan shears. May this Master pair never rest while there are wounds to bind.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Have you brought the 10 Heavy Runecloth Bandages, the 10 Netherweave Cloth, and your old Artisan shears?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- -----------------------------------------------------
-- Quest 90202: Thunderlord Stronghold (Fera Palerunner - 19478) [Horde]
-- -----------------------------------------------------
SET @quest := 90202;
SET @npc := 19478;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 70,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `AllowableRaces` = 946, -- Horde
    `RequiredItemId1` = 14530, -- Heavy Runecloth Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 21877, -- Netherweave Cloth
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58001, -- Artisan Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 947, -- Thrallmar
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Master Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Runecloth Bandages, 10 Netherweave Cloth and your Artisan Bandage Shears to Fera Palerunner at Thunderlord Stronghold in Blade''s Edge Mountains.',
    `QuestDescription` = 'The ogres and gronn of these mountains break our grunts like dry branches, $Gbrother:sister;, and the spikes finish what the clubs begin. Your Artisan shears were made for gentler lands. Bring me Heavy Runecloth Bandages for the wounded and Netherweave Cloth to cut more, and leave the old pair with me. These Master shears honor the cloth and the one who wears it: quicker to cut, and stronger to mend.$B$BRequired:$B- 10 Heavy Runecloth Bandage$B- 10 Netherweave Cloth$B- Artisan Bandage Shears',
    `QuestCompletionLog` = 'Return to Fera Palerunner at Thunderlord Stronghold in Blade''s Edge Mountains.',
    `RewardItem1` = 58002, -- Master Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 300,
    `ExclusiveGroup` = 90200;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'The Earth Mother sees what you have done for our wounded. Your Artisan shears may rest now. Walk with this Master pair, and let no one bleed who need not.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Do you have the 10 Heavy Runecloth Bandages, the 10 Netherweave Cloth, and your old Artisan shears, friend?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- =====================================================
-- GRAND MASTER (First Aid 375)
-- =====================================================

-- -----------------------------------------------------
-- Quest 90203: Dalaran (Olisarra the Kind - 28706)
-- -----------------------------------------------------
SET @quest := 90203;
SET @npc := 28706;

INSERT INTO `quest_template` SET
    `ID` = @quest,
    `QuestLevel` = 80,
    `MinLevel` = 0,
    `QuestSortID` = -324, -- First Aid
    `RewardXPDifficulty` = 5,
    `Flags` = 136,
    `RequiredItemId1` = 21991, -- Heavy Netherweave Bandage
    `RequiredItemCount1` = 10,
    `RequiredItemId2` = 34721, -- Frostweave Bandage
    `RequiredItemCount2` = 10,
    `RequiredItemId3` = 58002, -- Master Bandage Shears (trade-in)
    `RequiredItemCount3` = 1,
    `RewardFactionID1` = 1090, -- Kirin Tor
    `RewardFactionValue1` = 5,
    `LogTitle` = 'Grand Master Bandage Shears',
    `LogDescription` = 'Bring 10 Heavy Netherweave Bandages, 10 Frostweave Bandages and your Master Bandage Shears to Olisarra the Kind in Dalaran.',
    `QuestDescription` = 'Come in, dear, and mind the cots. Every one of them came down from Icecrown, and frostweave is the only cloth that keeps the cold out of a wound. It also freezes stiff and cracks ordinary shears in two. Mine are warmed by a small enchantment. Bring me Heavy Netherweave Bandages and Frostweave Bandages for these poor souls, trade in your Master pair, and the Grand Master shears are yours. No bandage will be ready sooner, or heal more.$B$BRequired:$B- 10 Heavy Netherweave Bandage$B- 10 Frostweave Bandage$B- Master Bandage Shears',
    `QuestCompletionLog` = 'Return to Olisarra the Kind in Dalaran.',
    `RewardItem1` = 58003, -- Grand Master Bandage Shears
    `RewardAmount1` = 1,
    `VerifiedBuild` = 0;

INSERT INTO `quest_template_addon` SET
    `ID` = @quest,
    `RequiredSkillID` = 129, -- First Aid
    `RequiredSkillPoints` = 375,
    `ExclusiveGroup` = 0;

INSERT INTO `quest_offer_reward` SET
    `ID` = @quest,
    `RewardText` = 'Oh, these are perfect, thank you! I''ll find your Master pair a good home. Take the Grand Master shears, dear, and be as gentle with them as you can - someone will be very glad you came.';

INSERT INTO `quest_request_items` SET
    `ID` = @quest,
    `EmoteOnComplete` = 1,
    `CompletionText` = 'Did you bring the 10 Heavy Netherweave Bandages, 10 Frostweave Bandages, and your old Master shears, dear?';

INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES (@npc, @quest);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES (@npc, @quest);

-- =====================================================
-- TIER CHAIN: any quest of a tier opens every quest of the next
-- =====================================================
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = -90184;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = -90192;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = -90200;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(-90184, 0, 0, 0, 0, 8, 0, 90184, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Stormwind)'),
(-90184, 0, 0, 0, 1, 8, 0, 90185, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Ironforge)'),
(-90184, 0, 0, 0, 2, 8, 0, 90186, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Darnassus)'),
(-90184, 0, 0, 0, 3, 8, 0, 90187, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Orgrimmar)'),
(-90184, 0, 0, 0, 4, 8, 0, 90188, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Thunder Bluff)'),
(-90184, 0, 0, 0, 5, 8, 0, 90189, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Undercity)'),
(-90184, 0, 0, 0, 6, 8, 0, 90190, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Exodar)'),
(-90184, 0, 0, 0, 7, 8, 0, 90191, 0, 0, 0, 0, 0, '', 'Journeyman shears rewarded (Silvermoon)'),
(-90192, 0, 0, 0, 0, 8, 0, 90192, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Stormwind)'),
(-90192, 0, 0, 0, 1, 8, 0, 90193, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Ironforge)'),
(-90192, 0, 0, 0, 2, 8, 0, 90194, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Darnassus)'),
(-90192, 0, 0, 0, 3, 8, 0, 90195, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Orgrimmar)'),
(-90192, 0, 0, 0, 4, 8, 0, 90196, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Thunder Bluff)'),
(-90192, 0, 0, 0, 5, 8, 0, 90197, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Undercity)'),
(-90192, 0, 0, 0, 6, 8, 0, 90198, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Exodar)'),
(-90192, 0, 0, 0, 7, 8, 0, 90199, 0, 0, 0, 0, 0, '', 'Artisan shears rewarded (Silvermoon)'),
(-90200, 0, 0, 0, 0, 8, 0, 90200, 0, 0, 0, 0, 0, '', 'Master shears rewarded (Shattrath)'),
(-90200, 0, 0, 0, 1, 8, 0, 90201, 0, 0, 0, 0, 0, '', 'Master shears rewarded (Auchindoun)'),
(-90200, 0, 0, 0, 2, 8, 0, 90202, 0, 0, 0, 0, 0, '', 'Master shears rewarded (Thunderlord Stronghold)');

DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 19 AND `SourceEntry` BETWEEN 90192 AND 90203;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(19, 0, 90192, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Stormwind) - any Journeyman shears'),
(19, 0, 90193, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Ironforge) - any Journeyman shears'),
(19, 0, 90194, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Darnassus) - any Journeyman shears'),
(19, 0, 90195, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Orgrimmar) - any Journeyman shears'),
(19, 0, 90196, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Thunder Bluff) - any Journeyman shears'),
(19, 0, 90197, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Undercity) - any Journeyman shears'),
(19, 0, 90198, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Exodar) - any Journeyman shears'),
(19, 0, 90199, 0, 0, -90184, 0, 0, 0, 0, 0, 0, 0, '', 'Artisan shears (Silvermoon) - any Journeyman shears'),
(19, 0, 90200, 0, 0, -90192, 0, 0, 0, 0, 0, 0, 0, '', 'Master shears (Shattrath) - any Artisan shears'),
(19, 0, 90201, 0, 0, -90192, 0, 0, 0, 0, 0, 0, 0, '', 'Master shears (Auchindoun) - any Artisan shears'),
(19, 0, 90202, 0, 0, -90192, 0, 0, 0, 0, 0, 0, 0, '', 'Master shears (Thunderlord Stronghold) - any Artisan shears'),
(19, 0, 90203, 0, 0, -90200, 0, 0, 0, 0, 0, 0, 0, '', 'Grand Master shears (Dalaran) - any Master shears');

-- =====================================================
-- QUEST POIs: turn-in areas (bandages and cloth come from everywhere, so no objective area)
-- =====================================================
-- quest POIs: zep world quest poi-area 90184-90203 --auto --turn-in
DELETE FROM `quest_poi` WHERE `QuestID` IN (90184,90185,90186,90187,90188,90189,90190,90191,90192,90193,90194,90195,90196,90197,90198,90199,90200,90201,90202,90203);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (90184,90185,90186,90187,90188,90189,90190,90191,90192,90193,90194,90195,90196,90197,90198,90199,90200,90201,90202,90203);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(90184, 0, -1, 0, 301, 0, 0, 1, 0),
(90185, 0, -1, 0, 341, 0, 0, 1, 0),
(90186, 0, -1, 1, 381, 0, 0, 1, 0),
(90187, 0, -1, 1, 321, 0, 0, 1, 0),
(90188, 0, -1, 1, 362, 0, 0, 1, 0),
(90189, 0, -1, 0, 382, 0, 0, 1, 0),
(90190, 0, -1, 1, 471, 0, 0, 1, 0),
(90191, 0, -1, 0, 480, 0, 0, 1, 0),
(90192, 0, -1, 0, 301, 0, 0, 1, 0),
(90193, 0, -1, 0, 341, 0, 0, 1, 0),
(90194, 0, -1, 1, 381, 0, 0, 1, 0),
(90195, 0, -1, 1, 321, 0, 0, 1, 0),
(90196, 0, -1, 1, 362, 0, 0, 1, 0),
(90197, 0, -1, 0, 382, 0, 0, 1, 0),
(90198, 0, -1, 1, 471, 0, 0, 1, 0),
(90199, 0, -1, 0, 480, 0, 0, 1, 0),
(90200, 0, -1, 530, 481, 0, 0, 1, 0),
(90201, 0, -1, 530, 478, 0, 0, 1, 0),
(90202, 0, -1, 530, 475, 0, 0, 1, 0),
(90203, 0, -1, 571, 510, 0, 0, 1, 0),
(90203, 1, -1, 571, 504, 1, 0, 3, 0); -- Dalaran's own map
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(90184, 0, 0, -8491, 802, 0),
(90184, 0, 1, -8499, 813, 0),
(90184, 0, 2, -8510, 818, 0),
(90184, 0, 3, -8524, 822, 0),
(90184, 0, 4, -8535, 810, 0),
(90184, 0, 5, -8529, 796, 0),
(90184, 0, 6, -8522, 787, 0),
(90184, 0, 7, -8509, 782, 0),
(90184, 0, 8, -8496, 788, 0),
(90185, 0, 0, -4861, -1149, 0),
(90185, 0, 1, -4863, -1138, 0),
(90185, 0, 2, -4872, -1126, 0),
(90185, 0, 3, -4888, -1130, 0),
(90185, 0, 4, -4894, -1143, 0),
(90185, 0, 5, -4894, -1155, 0),
(90185, 0, 6, -4886, -1166, 0),
(90185, 0, 7, -4873, -1172, 0),
(90185, 0, 8, -4859, -1164, 0),
(90186, 0, 0, 10167, 2391, 0),
(90186, 0, 1, 10167, 2404, 0),
(90186, 0, 2, 10156, 2415, 0),
(90186, 0, 3, 10142, 2409, 0),
(90186, 0, 4, 10135, 2397, 0),
(90186, 0, 5, 10135, 2385, 0),
(90186, 0, 6, 10142, 2374, 0),
(90186, 0, 7, 10156, 2368, 0),
(90186, 0, 8, 10168, 2378, 0),
(90187, 0, 0, 1501, -4160, 0),
(90187, 0, 1, 1495, -4150, 0),
(90187, 0, 2, 1487, -4138, 0),
(90187, 0, 3, 1471, -4140, 0),
(90187, 0, 4, 1465, -4154, 0),
(90187, 0, 5, 1466, -4166, 0),
(90187, 0, 6, 1473, -4177, 0),
(90187, 0, 7, 1486, -4181, 0),
(90187, 0, 8, 1501, -4175, 0),
(90188, 0, 0, -975, 207, 0),
(90188, 0, 1, -981, 221, 0),
(90188, 0, 2, -994, 227, 0),
(90188, 0, 3, -1006, 222, 0),
(90188, 0, 4, -1014, 213, 0),
(90188, 0, 5, -1020, 198, 0),
(90188, 0, 6, -1008, 187, 0),
(90188, 0, 7, -995, 191, 0),
(90188, 0, 8, -983, 195, 0),
(90189, 0, 0, 1541, 171, 0),
(90189, 0, 1, 1542, 186, 0),
(90189, 0, 2, 1529, 194, 0),
(90189, 0, 3, 1515, 188, 0),
(90189, 0, 4, 1508, 178, 0),
(90189, 0, 5, 1508, 165, 0),
(90189, 0, 6, 1514, 152, 0),
(90189, 0, 7, 1529, 148, 0),
(90189, 0, 8, 1538, 160, 0),
(90190, 0, 0, 5851, 6652, 0),
(90190, 0, 1, 5847, 6662, 0),
(90190, 0, 2, 5838, 6675, 0),
(90190, 0, 3, 5823, 6671, 0),
(90190, 0, 4, 5817, 6658, 0),
(90190, 0, 5, 5817, 6645, 0),
(90190, 0, 6, 5824, 6635, 0),
(90190, 0, 7, 5838, 6630, 0),
(90190, 0, 8, 5852, 6637, 0),
(90191, 0, 0, 7463, -5210, 0),
(90191, 0, 1, 7460, -5199, 0),
(90191, 0, 2, 7451, -5187, 0),
(90191, 0, 3, 7436, -5191, 0),
(90191, 0, 4, 7430, -5204, 0),
(90191, 0, 5, 7430, -5216, 0),
(90191, 0, 6, 7437, -5227, 0),
(90191, 0, 7, 7451, -5232, 0),
(90191, 0, 8, 7464, -5225, 0),
(90192, 0, 0, -8491, 802, 0),
(90192, 0, 1, -8499, 813, 0),
(90192, 0, 2, -8510, 818, 0),
(90192, 0, 3, -8524, 822, 0),
(90192, 0, 4, -8535, 810, 0),
(90192, 0, 5, -8529, 796, 0),
(90192, 0, 6, -8522, 787, 0),
(90192, 0, 7, -8509, 782, 0),
(90192, 0, 8, -8496, 788, 0),
(90193, 0, 0, -4861, -1149, 0),
(90193, 0, 1, -4863, -1138, 0),
(90193, 0, 2, -4872, -1126, 0),
(90193, 0, 3, -4888, -1130, 0),
(90193, 0, 4, -4894, -1143, 0),
(90193, 0, 5, -4894, -1155, 0),
(90193, 0, 6, -4886, -1166, 0),
(90193, 0, 7, -4873, -1172, 0),
(90193, 0, 8, -4859, -1164, 0),
(90194, 0, 0, 10167, 2391, 0),
(90194, 0, 1, 10167, 2404, 0),
(90194, 0, 2, 10156, 2415, 0),
(90194, 0, 3, 10142, 2409, 0),
(90194, 0, 4, 10135, 2397, 0),
(90194, 0, 5, 10135, 2385, 0),
(90194, 0, 6, 10142, 2374, 0),
(90194, 0, 7, 10156, 2368, 0),
(90194, 0, 8, 10168, 2378, 0),
(90195, 0, 0, 1501, -4160, 0),
(90195, 0, 1, 1495, -4150, 0),
(90195, 0, 2, 1487, -4138, 0),
(90195, 0, 3, 1471, -4140, 0),
(90195, 0, 4, 1465, -4154, 0),
(90195, 0, 5, 1466, -4166, 0),
(90195, 0, 6, 1473, -4177, 0),
(90195, 0, 7, 1486, -4181, 0),
(90195, 0, 8, 1501, -4175, 0),
(90196, 0, 0, -975, 207, 0),
(90196, 0, 1, -981, 221, 0),
(90196, 0, 2, -994, 227, 0),
(90196, 0, 3, -1006, 222, 0),
(90196, 0, 4, -1014, 213, 0),
(90196, 0, 5, -1020, 198, 0),
(90196, 0, 6, -1008, 187, 0),
(90196, 0, 7, -995, 191, 0),
(90196, 0, 8, -983, 195, 0),
(90197, 0, 0, 1541, 171, 0),
(90197, 0, 1, 1542, 186, 0),
(90197, 0, 2, 1529, 194, 0),
(90197, 0, 3, 1515, 188, 0),
(90197, 0, 4, 1508, 178, 0),
(90197, 0, 5, 1508, 165, 0),
(90197, 0, 6, 1514, 152, 0),
(90197, 0, 7, 1529, 148, 0),
(90197, 0, 8, 1538, 160, 0),
(90198, 0, 0, 5851, 6652, 0),
(90198, 0, 1, 5847, 6662, 0),
(90198, 0, 2, 5838, 6675, 0),
(90198, 0, 3, 5823, 6671, 0),
(90198, 0, 4, 5817, 6658, 0),
(90198, 0, 5, 5817, 6645, 0),
(90198, 0, 6, 5824, 6635, 0),
(90198, 0, 7, 5838, 6630, 0),
(90198, 0, 8, 5852, 6637, 0),
(90199, 0, 0, 7463, -5210, 0),
(90199, 0, 1, 7460, -5199, 0),
(90199, 0, 2, 7451, -5187, 0),
(90199, 0, 3, 7436, -5191, 0),
(90199, 0, 4, 7430, -5204, 0),
(90199, 0, 5, 7430, -5216, 0),
(90199, 0, 6, 7437, -5227, 0),
(90199, 0, 7, 7451, -5232, 0),
(90199, 0, 8, 7464, -5225, 0),
(90200, 0, 0, -1570, 5264, 0),
(90200, 0, 1, -1576, 5277, 0),
(90200, 0, 2, -1589, 5283, 0),
(90200, 0, 3, -1600, 5278, 0),
(90200, 0, 4, -1610, 5270, 0),
(90200, 0, 5, -1615, 5255, 0),
(90200, 0, 6, -1602, 5246, 0),
(90200, 0, 7, -1589, 5248, 0),
(90200, 0, 8, -1577, 5251, 0),
(90201, 0, 0, -3720, 5418, 0),
(90201, 0, 1, -3722, 5433, 0),
(90201, 0, 2, -3736, 5439, 0),
(90201, 0, 3, -3749, 5435, 0),
(90201, 0, 4, -3756, 5424, 0),
(90201, 0, 5, -3758, 5412, 0),
(90201, 0, 6, -3752, 5397, 0),
(90201, 0, 7, -3736, 5398, 0),
(90201, 0, 8, -3728, 5409, 0),
(90202, 0, 0, 2434, 5916, 0),
(90202, 0, 1, 2427, 5926, 0),
(90202, 0, 2, 2419, 5938, 0),
(90202, 0, 3, 2404, 5936, 0),
(90202, 0, 4, 2398, 5922, 0),
(90202, 0, 5, 2399, 5910, 0),
(90202, 0, 6, 2406, 5899, 0),
(90202, 0, 7, 2419, 5895, 0),
(90202, 0, 8, 2434, 5901, 0),
(90203, 0, 0, 5882, 749, 0),
(90203, 0, 1, 5878, 764, 0),
(90203, 0, 2, 5864, 769, 0),
(90203, 0, 3, 5851, 765, 0),
(90203, 0, 4, 5844, 755, 0),
(90203, 0, 5, 5840, 742, 0),
(90203, 0, 6, 5848, 728, 0),
(90203, 0, 7, 5863, 731, 0),
(90203, 0, 8, 5872, 739, 0),
(90203, 1, 0, 5882, 749, 0),
(90203, 1, 1, 5878, 764, 0),
(90203, 1, 2, 5864, 769, 0),
(90203, 1, 3, 5851, 765, 0),
(90203, 1, 4, 5844, 755, 0),
(90203, 1, 5, 5840, 742, 0),
(90203, 1, 6, 5848, 728, 0),
(90203, 1, 7, 5863, 731, 0),
(90203, 1, 8, 5872, 739, 0);
