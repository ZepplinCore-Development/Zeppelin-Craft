-- ============================================================================
-- Gelkis clan quests, Desolace (F-042)
-- ============================================================================
-- From the Turtle WoW quests 40620-40632, changed for peace between the clans:
-- no quest sends the player against the Magram, none changes Magram reputation,
-- all are open at Neutral (Turtle asked for Friendly on 40622 / 40624) to both
-- sides. Reputation is RewardFactionOverride (hundredths): 50000 = 500.
--
--   40620 Picking a Side           Uthek 5397     -> Uthek 5397      hyenas (Turtle: 28 Magram)
--   40621 Meeting an Elder Centaur Uthek 5397     -> Yesu'gei 61044  talk
--   40622 Sympathy for the Dead    Yesu'gei 61044 -> Yesu'gei 61044  Scorpashi Snappers, Dread Swoops
--   40624 Protecting the Weak      Yesu'gei 61044 -> Yesu'gei 61044  Scorpashi Lashers, Dread Flyers
-- ============================================================================

SET @UTHEK   := 5397;
SET @YESUGEI := 61044;
SET @GELKIS  := 92;

-- ----------------------------------------------------------------------------
-- NPC: Yesu'gei, in the tents of Gelkis Village
-- ----------------------------------------------------------------------------
DELETE FROM `creature_template` WHERE `entry` = @YESUGEI;
INSERT INTO `creature_template` SET
  `entry` = @YESUGEI,
  `name` = 'Yesu''gei',
  `gossip_menu_id` = 41258,
  `minlevel` = 40,
  `maxlevel` = 40,
  `faction` = 35,
  `npcflag` = 3,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `unit_class` = 1,
  `unit_flags` = 768,
  `unit_flags2` = 2048,
  `type` = 7,
  `HealthModifier` = 1.2,
  `RegenHealth` = 1,
  `flags_extra` = 2,
  `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` = @YESUGEI;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
(@YESUGEI, 0, 9419, 1.1, 1, 0);  -- grey centaur

DELETE FROM `creature_equip_template` WHERE `CreatureID` = @YESUGEI;
INSERT INTO `creature_equip_template` (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
(@YESUGEI, 1, 2527, 0, 0, 0);  -- Battle Staff (Turtle's staff is not one of our items)

DELETE FROM `npc_text` WHERE `ID` = 61044;
INSERT INTO `npc_text` SET
  `ID` = 61044,
  `text0_0` = '<The elderly centaur raises his head to speak to you.>$B$BYou are not of our tribe, yet you walk among us. What brings you here?',
  `Probability0` = 1;

DELETE FROM `gossip_menu` WHERE `MenuID` = 41258;
INSERT INTO `gossip_menu` (`MenuID`, `TextID`) VALUES (41258, 61044);

DELETE FROM `creature` WHERE `id` = @YESUGEI OR `guid` = 10001219;
INSERT INTO `creature` SET
  `guid` = 10001219,
  `id` = @YESUGEI,
  `map` = 1,
  `equipment_id` = 1,
  `position_x` = -1984.37,
  `position_y` = 2600.42,
  `position_z` = 61.9304,
  `orientation` = 2.69063,
  `spawntimesecs` = 300,
  `curhealth` = 1,
  `Comment` = 'Yesu''gei';

-- ----------------------------------------------------------------------------
-- QUESTS
-- ----------------------------------------------------------------------------
DELETE FROM `quest_template` WHERE `ID` IN (40620, 40621, 40622, 40624);

INSERT INTO `quest_template` SET
  `ID` = 40620,
  `QuestType` = 2,
  `QuestLevel` = 35,
  `MinLevel` = 30,
  `QuestSortID` = 405,
  `RewardNextQuest` = 40621,
  `RewardXPDifficulty` = 5,
  `RewardMoney` = 2500,
  `Flags` = 8,
  `RewardFactionID1` = @GELKIS,
  `RewardFactionOverride1` = 50000,
  `RequiredNpcOrGo1` = 4688,  -- Bonepaw Hyena
  `RequiredNpcOrGoCount1` = 10,
  `LogTitle` = 'Picking a Side',
  `LogDescription` = 'Slay 10 Bonepaw Hyenas to prove yourself to Uthek the Wise at Gelkis Village in Desolace.',
  `QuestDescription` = 'You are not Gelkis. You are not even centaur at all. Leave now!$B$BHmm. Still you stand there. Others come to us and ask which clan they should fight. I tell them the earth has drunk enough centaur blood. If you wish to stand at the side of the Gelkis, do not bring me the heads of our cousins. Bring me quiet nights.$B$BThe Bonepaw hyenas run in packs. One pack prowls the slopes north of this village, and others hunt far to the north, beyond the graveyard of the kodo. They follow our hunters and drag away the wounded.$B$BKill them, and I may learn your name.',
  `QuestCompletionLog` = 'Return to Uthek the Wise at Gelkis Village in Desolace.',
  `VerifiedBuild` = 0;

INSERT INTO `quest_template` SET
  `ID` = 40621,
  `QuestType` = 2,
  `QuestLevel` = 35,
  `MinLevel` = 30,
  `QuestSortID` = 405,
  `RewardNextQuest` = 40622,
  `RewardXPDifficulty` = 1,
  `Flags` = 8,
  `RewardFactionID1` = @GELKIS,
  `RewardFactionOverride1` = 20000,
  `LogTitle` = 'Meeting an Elder Centaur',
  `LogDescription` = 'Find and speak with Yesu''gei in the tents of Gelkis Village.',
  `QuestDescription` = 'Perhaps there is more to you than meets the eye, $r. You have shown yourself willing to bleed for the Gelkis, but that does not make you a friend of the Gelkis.$B$BBut, you may be in time. That is not for me to decide. In the tents nearby, seek out the oldest among us. He has even more stories to his name than I do. His name is Yesu''gei.',
  `QuestCompletionLog` = 'Speak with Yesu''gei at Gelkis Village in Desolace.',
  `VerifiedBuild` = 0;

INSERT INTO `quest_template` SET
  `ID` = 40622,
  `QuestType` = 2,
  `QuestLevel` = 32,
  `MinLevel` = 30,
  `QuestSortID` = 405,
  `RewardNextQuest` = 40624,
  `RewardXPDifficulty` = 5,
  `RewardMoney` = 2500,
  `Flags` = 8,
  `RewardFactionID1` = @GELKIS,
  `RewardFactionOverride1` = 50000,
  `RequiredNpcOrGo1` = 4696,  -- Scorpashi Snapper
  `RequiredNpcOrGoCount1` = 8,
  `RequiredNpcOrGo2` = 4692,  -- Dread Swoop
  `RequiredNpcOrGoCount2` = 8,
  `LogTitle` = 'Sympathy for the Dead',
  `LogDescription` = 'Slay 8 Scorpashi Snappers and 8 Dread Swoops for Yesu''gei at Gelkis Village in Desolace.',
  `QuestDescription` = 'You may think that a death is simply a death, $r. But that would be a foolish thought, a foolish thought indeed. To die in glorious combat, received back into the earth, this is a good death.$B$BHmm, I remember friends, good Gelkis, falling down as they trotted, poisoned by stings from Scorpashi. I have seen those laid to rest, picked apart by giant carrion birds. This is disgraceful, and I will not have it happen to any more of my tribe.$B$BProve yourself useful. Go out and kill as many of these creatures to the north as you can find.',
  `QuestCompletionLog` = 'Return to Yesu''gei at Gelkis Village in Desolace.',
  `VerifiedBuild` = 0;

INSERT INTO `quest_template` SET
  `ID` = 40624,
  `QuestType` = 2,
  `QuestLevel` = 36,
  `MinLevel` = 30,
  `QuestSortID` = 405,
  `RewardXPDifficulty` = 5,
  `RewardMoney` = 3500,
  `Flags` = 8,
  `RewardFactionID1` = @GELKIS,
  `RewardFactionOverride1` = 50000,
  `RequiredNpcOrGo1` = 4697,  -- Scorpashi Lasher
  `RequiredNpcOrGoCount1` = 8,
  `RequiredNpcOrGo2` = 4693,  -- Dread Flyer
  `RequiredNpcOrGoCount2` = 8,
  `LogTitle` = 'Protecting the Weak',
  `LogDescription` = 'Slay 8 Scorpashi Lashers and 8 Dread Flyers for Yesu''gei at Gelkis Village in Desolace.',
  `QuestDescription` = 'You have done well so far, but there are bigger predators yet that must be felled. To the north there are the remains of mighty kodo. Majestic creatures, and in death they nourish the earth with their bodies. However, they have made the carrion birds greedy, and they attack weakened centaur too.$B$BGo. Kill the venomous creatures you find, and any carrion birds that may threaten Gelkis Village. You will earn my respect if you do this.',
  `QuestCompletionLog` = 'Return to Yesu''gei at Gelkis Village in Desolace.',
  `VerifiedBuild` = 0;

DELETE FROM `quest_template_addon` WHERE `ID` IN (40620, 40621, 40622, 40624);
INSERT INTO `quest_template_addon` (`ID`, `PrevQuestID`) VALUES
(40620, 0),
(40621, 40620),
(40622, 40621),
(40624, 40622);

DELETE FROM `quest_request_items` WHERE `ID` IN (40620, 40621, 40622, 40624);
INSERT INTO `quest_request_items` (`ID`, `EmoteOnComplete`, `EmoteOnIncomplete`, `CompletionText`) VALUES
(40620, 1, 1, 'Did I not tell you to leave?'),
(40621, 1, 1, 'Hmm, yes?'),
(40622, 1, 1, 'Have you avenged those disrespected Gelkis?'),
(40624, 1, 1, 'Have you brought some protection to the village yet?');

DELETE FROM `quest_offer_reward` WHERE `ID` IN (40620, 40621, 40622, 40624);
INSERT INTO `quest_offer_reward` (`ID`, `Emote1`, `RewardText`) VALUES
(40620, 1, 'You did what? How many?$B$BHah! The night will be quieter, then. You picked a side without spilling one drop of centaur blood. That is rare here.'),
(40621, 1, 'You are the one the scouts spoke of, hmm? The one who hunted the Bonepaw?'),
(40622, 1, 'This brings me some solace, $r, and I am sure the fallen would cheer if they could.'),
(40624, 1, 'I am beginning to like you, hmm.');

DELETE FROM `creature_queststarter` WHERE `quest` IN (40620, 40621, 40622, 40624);
INSERT INTO `creature_queststarter` (`id`, `quest`) VALUES
(@UTHEK, 40620),
(@UTHEK, 40621),
(@YESUGEI, 40622),
(@YESUGEI, 40624);

DELETE FROM `creature_questender` WHERE `quest` IN (40620, 40621, 40622, 40624);
INSERT INTO `creature_questender` (`id`, `quest`) VALUES
(@UTHEK, 40620),
(@YESUGEI, 40621),
(@YESUGEI, 40622),
(@YESUGEI, 40624);

-- ----------------------------------------------------------------------------
-- QUEST POI (zep world quest poi-area 40620-40622 40624 --auto --turn-in --map 1)
-- ----------------------------------------------------------------------------
-- quest POIs: zep world quest poi-area 40620-40622 40624 --auto --turn-in --map 1
-- 40620: own run with --eps 120 --pad 30 (the default --eps 250 joined two hyena packs into one area, ACI-732)
DELETE FROM `quest_poi` WHERE `QuestID` IN (40620,40621,40622,40624);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (40620,40621,40622,40624);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(40620, 0, 0, 1, 101, 0, 0, 1, 0),
(40620, 1, 0, 1, 101, 0, 0, 1, 0),
(40620, 2, -1, 1, 101, 0, 0, 1, 0),
(40620, 3, 0, 1, 101, 0, 0, 1, 0),
(40621, 0, -1, 1, 101, 0, 0, 1, 0),
(40622, 0, 0, 1, 101, 0, 0, 1, 0),
(40622, 1, 0, 1, 101, 0, 0, 1, 0),
(40622, 2, 1, 1, 101, 0, 0, 1, 0),
(40622, 3, 1, 1, 101, 0, 0, 1, 0),
(40622, 4, 1, 1, 101, 0, 0, 1, 0),
(40622, 5, -1, 1, 101, 0, 0, 1, 0),
(40624, 0, 0, 1, 101, 0, 0, 1, 0),
(40624, 1, 0, 1, 101, 0, 0, 1, 0),
(40624, 2, 0, 1, 101, 0, 0, 1, 0),
(40624, 3, 1, 1, 101, 0, 0, 1, 0),
(40624, 4, 1, 1, 101, 0, 0, 1, 0),
(40624, 5, -1, 1, 101, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(40620, 0, 0, -816, 1592, 0),
(40620, 0, 1, -808, 1571, 0),
(40620, 0, 2, -786, 1562, 0),
(40620, 0, 3, -765, 1571, 0),
(40620, 0, 4, -748, 1614, 0),
(40620, 0, 5, -686, 1812, 0),
(40620, 0, 6, -553, 2446, 0),
(40620, 0, 7, -561, 2467, 0),
(40620, 0, 8, -583, 2476, 0),
(40620, 0, 9, -626, 2441, 0),
(40620, 0, 10, -733, 2257, 0),
(40620, 0, 11, -784, 2118, 0),
(40620, 1, 0, -1833, 2536, 0),
(40620, 1, 1, -1832, 2520, 0),
(40620, 1, 2, -1744, 2249, 0),
(40620, 1, 3, -1714, 2219, 0),
(40620, 1, 4, -1675, 2237, 0),
(40620, 1, 5, -1565, 2321, 0),
(40620, 1, 6, -1554, 2348, 0),
(40620, 1, 7, -1568, 2398, 0),
(40620, 1, 8, -1678, 2609, 0),
(40620, 1, 9, -1728, 2655, 0),
(40620, 1, 10, -1755, 2665, 0),
(40620, 1, 11, -1800, 2650, 0),
(40620, 2, 0, -1907, 2605, 0),
(40620, 2, 1, -1911, 2616, 0),
(40620, 2, 2, -1920, 2628, 0),
(40620, 2, 3, -1935, 2624, 0),
(40620, 2, 4, -1941, 2611, 0),
(40620, 2, 5, -1941, 2599, 0),
(40620, 2, 6, -1933, 2588, 0),
(40620, 2, 7, -1920, 2583, 0),
(40620, 2, 8, -1906, 2590, 0),
(40620, 3, 0, -472, 2116, 0),
(40620, 3, 1, -464, 2095, 0),
(40620, 3, 2, -442, 2086, 0),
(40620, 3, 3, -421, 2095, 0),
(40620, 3, 4, -418, 2097, 0),
(40620, 3, 5, -399, 2140, 0),
(40620, 3, 6, -390, 2161, 0),
(40620, 3, 7, -399, 2182, 0),
(40620, 3, 8, -420, 2191, 0),
(40620, 3, 9, -442, 2182, 0),
(40620, 3, 10, -464, 2138, 0),
(40621, 0, 0, -1962, 2600, 0),
(40621, 0, 1, -1968, 2614, 0),
(40621, 0, 2, -1982, 2616, 0),
(40621, 0, 3, -1994, 2616, 0),
(40621, 0, 4, -2008, 2609, 0),
(40621, 0, 5, -2004, 2593, 0),
(40621, 0, 6, -1992, 2586, 0),
(40621, 0, 7, -1981, 2582, 0),
(40621, 0, 8, -1968, 2587, 0),
(40622, 0, 0, -715, 1374, 0),
(40622, 0, 1, -687, 617, 0),
(40622, 0, 2, -676, 588, 0),
(40622, 0, 3, -619, 588, 0),
(40622, 0, 4, -506, 684, 0),
(40622, 0, 5, -58, 1086, 0),
(40622, 0, 6, 213, 1581, 0),
(40622, 0, 7, 287, 1778, 0),
(40622, 0, 8, 308, 1974, 0),
(40622, 0, 9, 268, 2014, 0),
(40622, 0, 10, -237, 1820, 0),
(40622, 0, 11, -580, 1571, 0),
(40622, 1, 0, -1653, 1844, 0),
(40622, 1, 1, -1501, 1354, 0),
(40622, 1, 2, -1489, 1325, 0),
(40622, 1, 3, -1461, 1314, 0),
(40622, 1, 4, -1432, 1325, 0),
(40622, 1, 5, -1421, 1354, 0),
(40622, 1, 6, -1434, 1560, 0),
(40622, 1, 7, -1446, 1716, 0),
(40622, 1, 8, -1458, 1744, 0),
(40622, 1, 9, -1585, 1872, 0),
(40622, 1, 10, -1613, 1884, 0),
(40622, 1, 11, -1641, 1872, 0),
(40622, 2, 0, -824, 1076, 0),
(40622, 2, 1, -647, 582, 0),
(40622, 2, 2, -591, 582, 0),
(40622, 2, 3, -136, 1072, 0),
(40622, 2, 4, 81, 1535, 0),
(40622, 2, 5, 122, 1654, 0),
(40622, 2, 6, 52, 2136, 0),
(40622, 2, 7, -25, 2244, 0),
(40622, 2, 8, -106, 2282, 0),
(40622, 2, 9, -435, 2324, 0),
(40622, 2, 10, -710, 2272, 0),
(40622, 2, 11, -819, 2084, 0),
(40622, 3, 0, -1723, 1151, 0),
(40622, 3, 1, -1516, 877, 0),
(40622, 3, 2, -1487, 865, 0),
(40622, 3, 3, -1252, 839, 0),
(40622, 3, 4, -1186, 878, 0),
(40622, 3, 5, -1174, 906, 0),
(40622, 3, 6, -1106, 1215, 0),
(40622, 3, 7, -1150, 1318, 0),
(40622, 3, 8, -1178, 1329, 0),
(40622, 3, 9, -1513, 1360, 0),
(40622, 3, 10, -1541, 1349, 0),
(40622, 3, 11, -1723, 1208, 0),
(40622, 4, 0, -1857, 2502, 0),
(40622, 4, 1, -1790, 2249, 0),
(40622, 4, 2, -1778, 2221, 0),
(40622, 4, 3, -1566, 2032, 0),
(40622, 4, 4, -1538, 2020, 0),
(40622, 4, 5, -1510, 2032, 0),
(40622, 4, 6, -1498, 2060, 0),
(40622, 4, 7, -1469, 2349, 0),
(40622, 4, 8, -1480, 2378, 0),
(40622, 4, 9, -1754, 2658, 0),
(40622, 4, 10, -1782, 2670, 0),
(40622, 4, 11, -1810, 2658, 0),
(40622, 5, 0, -1962, 2600, 0),
(40622, 5, 1, -1968, 2614, 0),
(40622, 5, 2, -1982, 2616, 0),
(40622, 5, 3, -1994, 2616, 0),
(40622, 5, 4, -2008, 2609, 0),
(40622, 5, 5, -2004, 2593, 0),
(40622, 5, 6, -1992, 2586, 0),
(40622, 5, 7, -1981, 2582, 0),
(40622, 5, 8, -1968, 2587, 0),
(40624, 0, 0, -1615, 1157, 0),
(40624, 0, 1, -1514, 985, 0),
(40624, 0, 2, -1310, 899, 0),
(40624, 0, 3, -1281, 911, 0),
(40624, 0, 4, -1195, 984, 0),
(40624, 0, 5, -969, 1385, 0),
(40624, 0, 6, -957, 1414, 0),
(40624, 0, 7, -878, 1739, 0),
(40624, 0, 8, -890, 1767, 0),
(40624, 0, 9, -946, 1767, 0),
(40624, 0, 10, -1206, 1631, 0),
(40624, 0, 11, -1615, 1213, 0),
(40624, 1, 0, -1307, 2354, 0),
(40624, 1, 1, -1295, 2326, 0),
(40624, 1, 2, -1013, 2171, 0),
(40624, 1, 3, -985, 2160, 0),
(40624, 1, 4, -957, 2171, 0),
(40624, 1, 5, -884, 2221, 0),
(40624, 1, 6, -744, 2389, 0),
(40624, 1, 7, -732, 2417, 0),
(40624, 1, 8, -744, 2446, 0),
(40624, 1, 9, -772, 2457, 0),
(40624, 1, 10, -1267, 2394, 0),
(40624, 1, 11, -1295, 2383, 0),
(40624, 2, 0, -1822, 2523, 0),
(40624, 2, 1, -1796, 2190, 0),
(40624, 2, 2, -1784, 2161, 0),
(40624, 2, 3, -1756, 2150, 0),
(40624, 2, 4, -1728, 2161, 0),
(40624, 2, 5, -1716, 2190, 0),
(40624, 2, 6, -1674, 2304, 0),
(40624, 2, 7, -1700, 2574, 0),
(40624, 2, 8, -1711, 2602, 0),
(40624, 2, 9, -1740, 2614, 0),
(40624, 2, 10, -1768, 2602, 0),
(40624, 2, 11, -1811, 2551, 0),
(40624, 3, 0, -1397, 1382, 0),
(40624, 3, 1, -1386, 1354, 0),
(40624, 3, 2, -1357, 1342, 0),
(40624, 3, 3, -916, 1318, 0),
(40624, 3, 4, -888, 1330, 0),
(40624, 3, 5, -844, 1449, 0),
(40624, 3, 6, -862, 1929, 0),
(40624, 3, 7, -874, 1957, 0),
(40624, 3, 8, -902, 1969, 0),
(40624, 3, 9, -930, 1957, 0),
(40624, 3, 10, -1054, 1853, 0),
(40624, 3, 11, -1341, 1477, 0),
(40624, 4, 0, -1363, 2253, 0),
(40624, 4, 1, -1323, 2213, 0),
(40624, 4, 2, -989, 2152, 0),
(40624, 4, 3, -926, 2181, 0),
(40624, 4, 4, -747, 2283, 0),
(40624, 4, 5, -641, 2384, 0),
(40624, 4, 6, -629, 2412, 0),
(40624, 4, 7, -671, 2625, 0),
(40624, 4, 8, -711, 2665, 0),
(40624, 4, 9, -739, 2653, 0),
(40624, 4, 10, -1283, 2353, 0),
(40624, 4, 11, -1351, 2281, 0),
(40624, 5, 0, -1962, 2600, 0),
(40624, 5, 1, -1968, 2614, 0),
(40624, 5, 2, -1982, 2616, 0),
(40624, 5, 3, -1994, 2616, 0),
(40624, 5, 4, -2008, 2609, 0),
(40624, 5, 5, -2004, 2593, 0),
(40624, 5, 6, -1992, 2586, 0),
(40624, 5, 7, -1981, 2582, 0),
(40624, 5, 8, -1968, 2587, 0);
