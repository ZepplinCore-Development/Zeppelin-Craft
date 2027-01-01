-- Banana, the raid tier vendor (ACF-064, split per raid by ACF-255).
-- One creature entry per tier; each sells every piece of its own tier and the two consumables.
--   9000010  Tier 1  Molten Core
--   9000011  Tier 2  Blackwing Lair
--   9000012  Tier 3  Ahn'Qiraj Temple and level 60 Naxxramas (the same entry in both)
-- Prices (ItemExtendedCost, Badge of Heroism 58200): 2998 = 5, 3000 = 15, 3002 = 40.
-- A list shows at most 150 rows (MAX_VENDOR_ITEMS).

DELETE FROM `creature_template` WHERE `entry` IN (9000010, 9000011, 9000012);
INSERT INTO `creature_template` SET
    `entry` = 9000010,
    `name` = 'Banana',
    `subname` = 'Efficiency Enthusiast',
    `IconName` = '',
    `minlevel` = 80,
    `maxlevel` = 80,
    `exp` = 2,
    `faction` = 1741,
    `npcflag` = 128,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 8,
    `unit_flags` = 768,
    `unit_flags2` = 2048,
    `type` = 7,
    `VerifiedBuild` = '12340';
INSERT INTO `creature_template` SET
    `entry` = 9000011,
    `name` = 'Banana',
    `subname` = 'Efficiency Enthusiast',
    `IconName` = '',
    `minlevel` = 80,
    `maxlevel` = 80,
    `exp` = 2,
    `faction` = 1741,
    `npcflag` = 128,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 8,
    `unit_flags` = 768,
    `unit_flags2` = 2048,
    `type` = 7,
    `VerifiedBuild` = '12340';
INSERT INTO `creature_template` SET
    `entry` = 9000012,
    `name` = 'Banana',
    `subname` = 'Efficiency Enthusiast',
    `IconName` = '',
    `minlevel` = 80,
    `maxlevel` = 80,
    `exp` = 2,
    `faction` = 1741,
    `npcflag` = 128,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 8,
    `unit_flags` = 768,
    `unit_flags2` = 2048,
    `type` = 7,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` IN (9000010, 9000011, 9000012);
INSERT INTO `creature_template_model` (`CreatureID`, `idx`, `CreatureDisplayID`, `probability`) VALUES
(9000010, 1, 21265, 1.0),
(9000011, 1, 21265, 1.0),
(9000012, 1, 21265, 1.0);

-- Banana Spawns
-- Explicit guids: creature.guid is auto_increment and the counter now sits inside
-- 12000000-12999999, the block zz_[AUTO,F-011]_40_creature.sql wipes on every apply.
-- Guid-less INSERTs here were silently deleted the next time that file ran.
-- Naxxramas: spawnMask 4 = raid difficulty 2, the level 60 version only (1 and 2 are the level 80 raid).
DELETE FROM `creature` WHERE (`id` IN (9000010, 9000011, 9000012)) OR (`guid` BETWEEN 3110720 AND 3110723);
INSERT INTO `creature` (`guid`, `id`, `map`, `zoneId`, `areaId`, `spawnMask`, `phaseMask`, `equipment_id`, `position_x`, `position_y`, `position_z`, `orientation`, `spawntimesecs`, `wander_distance`, `currentwaypoint`, `curhealth`, `curmana`, `MovementType`, `npcflag`, `unit_flags`, `dynamicflags`, `ScriptName`, `VerifiedBuild`) VALUES
(3110720,9000012,531,0,0,1,1,0,-8203.28,2002.19,132.381,2.63284,300,0.0,0,10080,8814,0,0,0,0,'',NULL), -- Ahn'Qiraj Temple
(3110721,9000011,469,0,0,1,1,0,-7622.12,-1095.21,407.206,2.15634,300,0.0,0,10080,8814,0,0,0,0,'',NULL), -- Blackwing Lair
(3110722,9000010,409,0,0,1,1,0,1062.93,-491.835,-108.7,0.639821,300,0.0,0,10080,8814,0,0,0,0,'',NULL), -- Molten Core
(3110723,9000012,533,0,0,4,1,0,3010.5,-3431.5,304.2,3.70,300,0.0,0,10080,8814,0,0,0,0,'',NULL); -- Naxxramas (level 60), arrival platform

-- Banana Vendor Items
DELETE FROM `npc_vendor` WHERE `entry` IN (9000010, 9000011, 9000012);

-- Tier 1: Molten Core, 5 Badges of Heroism a piece
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`, `VerifiedBuild`) VALUES
-- Consumables (5 badges)
(9000010, 0, 57611, 0, 0, 2998, 0), -- Drums of the Raid Leader
(9000010, 0, 58302, 0, 0, 2998, 0), -- Azerite Shard
-- Warrior T1
(9000010, 1, 16866, 0, 0, 2998, 0), -- Helm of Might
(9000010, 1, 16868, 0, 0, 2998, 0), -- Pauldrons of Might
(9000010, 1, 16865, 0, 0, 2998, 0), -- Breastplate of Might
(9000010, 1, 16861, 0, 0, 2998, 0), -- Bracers of Might
(9000010, 1, 16863, 0, 0, 2998, 0), -- Gauntlets of Might
(9000010, 1, 16864, 0, 0, 2998, 0), -- Belt of Might
(9000010, 1, 16867, 0, 0, 2998, 0), -- Legplates of Might
(9000010, 1, 16862, 0, 0, 2998, 0), -- Sabatons of Might
-- Paladin T1
(9000010, 2, 16854, 0, 0, 2998, 0), -- Lawbringer Helm
(9000010, 2, 16856, 0, 0, 2998, 0), -- Lawbringer Spaulders
(9000010, 2, 16853, 0, 0, 2998, 0), -- Lawbringer Chestguard
(9000010, 2, 16857, 0, 0, 2998, 0), -- Lawbringer Bracers
(9000010, 2, 16860, 0, 0, 2998, 0), -- Lawbringer Gauntlets
(9000010, 2, 16858, 0, 0, 2998, 0), -- Lawbringer Belt
(9000010, 2, 16855, 0, 0, 2998, 0), -- Lawbringer Legplates
(9000010, 2, 16859, 0, 0, 2998, 0), -- Lawbringer Boots
-- Hunter T1
(9000010, 3, 16846, 0, 0, 2998, 0), -- Giantstalker's Helmet
(9000010, 3, 16848, 0, 0, 2998, 0), -- Giantstalker's Epaulets
(9000010, 3, 16845, 0, 0, 2998, 0), -- Giantstalker's Breastplate
(9000010, 3, 16850, 0, 0, 2998, 0), -- Giantstalker's Bracers
(9000010, 3, 16852, 0, 0, 2998, 0), -- Giantstalker's Gloves
(9000010, 3, 16851, 0, 0, 2998, 0), -- Giantstalker's Belt
(9000010, 3, 16847, 0, 0, 2998, 0), -- Giantstalker's Leggings
(9000010, 3, 16849, 0, 0, 2998, 0), -- Giantstalker's Boots
-- Rogue T1
(9000010, 4, 16821, 0, 0, 2998, 0), -- Nightslayer Cover
(9000010, 4, 16823, 0, 0, 2998, 0), -- Nightslayer Shoulder Pads
(9000010, 4, 16820, 0, 0, 2998, 0), -- Nightslayer Chestpiece
(9000010, 4, 16825, 0, 0, 2998, 0), -- Nightslayer Bracelets
(9000010, 4, 16826, 0, 0, 2998, 0), -- Nightslayer Gloves
(9000010, 4, 16827, 0, 0, 2998, 0), -- Nightslayer Belt
(9000010, 4, 16822, 0, 0, 2998, 0), -- Nightslayer Pants
(9000010, 4, 16824, 0, 0, 2998, 0), -- Nightslayer Boots
-- Priest T1
(9000010, 5, 16813, 0, 0, 2998, 0), -- Circlet of Prophecy
(9000010, 5, 16816, 0, 0, 2998, 0), -- Mantle of Prophecy
(9000010, 5, 16815, 0, 0, 2998, 0), -- Robes of Prophecy
(9000010, 5, 16819, 0, 0, 2998, 0), -- Vambraces of Prophecy
(9000010, 5, 16812, 0, 0, 2998, 0), -- Gloves of Prophecy
(9000010, 5, 16817, 0, 0, 2998, 0), -- Girdle of Prophecy
(9000010, 5, 16814, 0, 0, 2998, 0), -- Pants of Prophecy
(9000010, 5, 16811, 0, 0, 2998, 0), -- Boots of Prophecy
-- Shaman T1
(9000010, 6, 16842, 0, 0, 2998, 0), -- Earthfury Helmet
(9000010, 6, 16844, 0, 0, 2998, 0), -- Earthfury Epaulets
(9000010, 6, 16841, 0, 0, 2998, 0), -- Earthfury Vestments
(9000010, 6, 16840, 0, 0, 2998, 0), -- Earthfury Bracers
(9000010, 6, 16839, 0, 0, 2998, 0), -- Earthfury Gauntlets
(9000010, 6, 16838, 0, 0, 2998, 0), -- Earthfury Belt
(9000010, 6, 16843, 0, 0, 2998, 0), -- Earthfury Legguards
(9000010, 6, 16837, 0, 0, 2998, 0), -- Earthfury Boots
-- Mage T1
(9000010, 7, 16795, 0, 0, 2998, 0), -- Arcanist Crown
(9000010, 7, 16797, 0, 0, 2998, 0), -- Arcanist Mantle
(9000010, 7, 16798, 0, 0, 2998, 0), -- Arcanist Robes
(9000010, 7, 16799, 0, 0, 2998, 0), -- Arcanist Bindings
(9000010, 7, 16801, 0, 0, 2998, 0), -- Arcanist Gloves
(9000010, 7, 16802, 0, 0, 2998, 0), -- Arcanist Belt
(9000010, 7, 16796, 0, 0, 2998, 0), -- Arcanist Leggings
(9000010, 7, 16800, 0, 0, 2998, 0), -- Arcanist Boots
-- Warlock T1
(9000010, 8, 16808, 0, 0, 2998, 0), -- Felheart Horns
(9000010, 8, 16807, 0, 0, 2998, 0), -- Felheart Shoulder Pads
(9000010, 8, 16809, 0, 0, 2998, 0), -- Felheart Robes
(9000010, 8, 16804, 0, 0, 2998, 0), -- Felheart Bracers
(9000010, 8, 16805, 0, 0, 2998, 0), -- Felheart Gloves
(9000010, 8, 16806, 0, 0, 2998, 0), -- Felheart Belt
(9000010, 8, 16810, 0, 0, 2998, 0), -- Felheart Pants
(9000010, 8, 16803, 0, 0, 2998, 0), -- Felheart Slippers
-- Druid T1
(9000010, 9, 16834, 0, 0, 2998, 0), -- Cenarion Helm
(9000010, 9, 16836, 0, 0, 2998, 0), -- Cenarion Spaulders
(9000010, 9, 16833, 0, 0, 2998, 0), -- Cenarion Vestments
(9000010, 9, 16830, 0, 0, 2998, 0), -- Cenarion Bracers
(9000010, 9, 16831, 0, 0, 2998, 0), -- Cenarion Gloves
(9000010, 9, 16828, 0, 0, 2998, 0), -- Cenarion Belt
(9000010, 9, 16835, 0, 0, 2998, 0), -- Cenarion Leggings
(9000010, 9, 16829, 0, 0, 2998, 0); -- Cenarion Boots

-- Tier 2: Blackwing Lair, 15 Badges of Heroism a piece
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`, `VerifiedBuild`) VALUES
-- Consumables (5 badges)
(9000011, 0, 57611, 0, 0, 2998, 0), -- Drums of the Raid Leader
(9000011, 0, 58302, 0, 0, 2998, 0), -- Azerite Shard
-- Warrior T2
(9000011, 1, 16963, 0, 0, 3000, 0), -- Helm of Wrath
(9000011, 1, 16961, 0, 0, 3000, 0), -- Pauldrons of Wrath
(9000011, 1, 16966, 0, 0, 3000, 0), -- Breastplate of Wrath
(9000011, 1, 16959, 0, 0, 3000, 0), -- Bracelets of Wrath
(9000011, 1, 16964, 0, 0, 3000, 0), -- Gauntlets of Wrath
(9000011, 1, 16960, 0, 0, 3000, 0), -- Waistband of Wrath
(9000011, 1, 16962, 0, 0, 3000, 0), -- Legplates of Wrath
(9000011, 1, 16965, 0, 0, 3000, 0), -- Sabatons of Wrath
-- Paladin T2
(9000011, 2, 16955, 0, 0, 3000, 0), -- Judgement Crown
(9000011, 2, 16953, 0, 0, 3000, 0), -- Judgement Spaulders
(9000011, 2, 16958, 0, 0, 3000, 0), -- Judgement Breastplate
(9000011, 2, 16951, 0, 0, 3000, 0), -- Judgement Bindings
(9000011, 2, 16956, 0, 0, 3000, 0), -- Judgement Gauntlets
(9000011, 2, 16952, 0, 0, 3000, 0), -- Judgement Belt
(9000011, 2, 16954, 0, 0, 3000, 0), -- Judgement Legplates
(9000011, 2, 16957, 0, 0, 3000, 0), -- Judgement Sabatons
-- Hunter T2
(9000011, 3, 16939, 0, 0, 3000, 0), -- Dragonstalker's Helm
(9000011, 3, 16937, 0, 0, 3000, 0), -- Dragonstalker's Spaulders
(9000011, 3, 16942, 0, 0, 3000, 0), -- Dragonstalker's Breastplate
(9000011, 3, 16935, 0, 0, 3000, 0), -- Dragonstalker's Bracers
(9000011, 3, 16940, 0, 0, 3000, 0), -- Dragonstalker's Gauntlets
(9000011, 3, 16936, 0, 0, 3000, 0), -- Dragonstalker's Belt
(9000011, 3, 16938, 0, 0, 3000, 0), -- Dragonstalker's Legguards
(9000011, 3, 16941, 0, 0, 3000, 0), -- Dragonstalker's Greaves
-- Rogue T2
(9000011, 4, 16908, 0, 0, 3000, 0), -- Bloodfang Hood
(9000011, 4, 16832, 0, 0, 3000, 0), -- Bloodfang Spaulders
(9000011, 4, 16905, 0, 0, 3000, 0), -- Bloodfang Chestpiece
(9000011, 4, 16911, 0, 0, 3000, 0), -- Bloodfang Bracers
(9000011, 4, 16907, 0, 0, 3000, 0), -- Bloodfang Gloves
(9000011, 4, 16910, 0, 0, 3000, 0), -- Bloodfang Belt
(9000011, 4, 16909, 0, 0, 3000, 0), -- Bloodfang Pants
(9000011, 4, 16906, 0, 0, 3000, 0), -- Bloodfang Boots
-- Priest T2
(9000011, 5, 16921, 0, 0, 3000, 0), -- Halo of Transcendence
(9000011, 5, 16924, 0, 0, 3000, 0), -- Pauldrons of Transcendence
(9000011, 5, 16923, 0, 0, 3000, 0), -- Robes of Transcendence
(9000011, 5, 16926, 0, 0, 3000, 0), -- Bindings of Transcendence
(9000011, 5, 16920, 0, 0, 3000, 0), -- Handguards of Transcendence
(9000011, 5, 16925, 0, 0, 3000, 0), -- Belt of Transcendence
(9000011, 5, 16922, 0, 0, 3000, 0), -- Leggings of Transcendence
(9000011, 5, 16919, 0, 0, 3000, 0), -- Boots of Transcendence
-- Shaman T2
(9000011, 6, 16947, 0, 0, 3000, 0), -- Helmet of Ten Storms
(9000011, 6, 16945, 0, 0, 3000, 0), -- Epaulets of Ten Storms
(9000011, 6, 16950, 0, 0, 3000, 0), -- Breastplate of Ten Storms
(9000011, 6, 16943, 0, 0, 3000, 0), -- Bracers of Ten Storms
(9000011, 6, 16948, 0, 0, 3000, 0), -- Gauntlets of Ten Storms
(9000011, 6, 16944, 0, 0, 3000, 0), -- Belt of Ten Storms
(9000011, 6, 16946, 0, 0, 3000, 0), -- Legplates of Ten Storms
(9000011, 6, 16949, 0, 0, 3000, 0), -- Greaves of Ten Storms
-- Mage T2
(9000011, 7, 16914, 0, 0, 3000, 0), -- Netherwind Crown
(9000011, 7, 16917, 0, 0, 3000, 0), -- Netherwind Mantle
(9000011, 7, 16916, 0, 0, 3000, 0), -- Netherwind Robes
(9000011, 7, 16918, 0, 0, 3000, 0), -- Netherwind Bindings
(9000011, 7, 16913, 0, 0, 3000, 0), -- Netherwind Gloves
(9000011, 7, 16818, 0, 0, 3000, 0), -- Netherwind Belt
(9000011, 7, 16915, 0, 0, 3000, 0), -- Netherwind Pants
(9000011, 7, 16912, 0, 0, 3000, 0), -- Netherwind Boots
-- Warlock T2
(9000011, 8, 16929, 0, 0, 3000, 0), -- Nemesis Skullcap
(9000011, 8, 16932, 0, 0, 3000, 0), -- Nemesis Spaulders
(9000011, 8, 16931, 0, 0, 3000, 0), -- Nemesis Robes
(9000011, 8, 16934, 0, 0, 3000, 0), -- Nemesis Bracers
(9000011, 8, 16928, 0, 0, 3000, 0), -- Nemesis Gloves
(9000011, 8, 16933, 0, 0, 3000, 0), -- Nemesis Belt
(9000011, 8, 16930, 0, 0, 3000, 0), -- Nemesis Leggings
(9000011, 8, 16927, 0, 0, 3000, 0), -- Nemesis Boots
-- Druid T2
(9000011, 9, 16900, 0, 0, 3000, 0), -- Stormrage Cover
(9000011, 9, 16902, 0, 0, 3000, 0), -- Stormrage Pauldrons
(9000011, 9, 16897, 0, 0, 3000, 0), -- Stormrage Chestguard
(9000011, 9, 16904, 0, 0, 3000, 0), -- Stormrage Bracers
(9000011, 9, 16899, 0, 0, 3000, 0), -- Stormrage Handguards
(9000011, 9, 16903, 0, 0, 3000, 0), -- Stormrage Belt
(9000011, 9, 16901, 0, 0, 3000, 0), -- Stormrage Legguards
(9000011, 9, 16898, 0, 0, 3000, 0); -- Stormrage Boots

-- Tier 3: Ahn'Qiraj Temple and level 60 Naxxramas, 40 Badges of Heroism a piece
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`, `VerifiedBuild`) VALUES
-- Consumables (5 badges)
(9000012, 0, 57611, 0, 0, 2998, 0), -- Drums of the Raid Leader
(9000012, 0, 58302, 0, 0, 2998, 0), -- Azerite Shard
-- Warrior T3
(9000012, 1, 22418, 0, 0, 3002, 0), -- Dreadnaught Helmet
(9000012, 1, 22419, 0, 0, 3002, 0), -- Dreadnaught Pauldrons
(9000012, 1, 22416, 0, 0, 3002, 0), -- Dreadnaught Breastplate
(9000012, 1, 22423, 0, 0, 3002, 0), -- Dreadnaught Bracers
(9000012, 1, 22421, 0, 0, 3002, 0), -- Dreadnaught Gauntlets
(9000012, 1, 22422, 0, 0, 3002, 0), -- Dreadnaught Waistguard
(9000012, 1, 22417, 0, 0, 3002, 0), -- Dreadnaught Legplates
(9000012, 1, 22420, 0, 0, 3002, 0), -- Dreadnaught Sabatons
(9000012, 1, 23059, 0, 0, 3002, 0), -- Ring of the Dreadnaught
-- Paladin T3
(9000012, 2, 22428, 0, 0, 3002, 0), -- Redemption Headpiece
(9000012, 2, 22429, 0, 0, 3002, 0), -- Redemption Spaulders
(9000012, 2, 22425, 0, 0, 3002, 0), -- Redemption Tunic
(9000012, 2, 22424, 0, 0, 3002, 0), -- Redemption Wristguards
(9000012, 2, 22426, 0, 0, 3002, 0), -- Redemption Handguards
(9000012, 2, 22431, 0, 0, 3002, 0), -- Redemption Girdle
(9000012, 2, 22427, 0, 0, 3002, 0), -- Redemption Legguards
(9000012, 2, 22430, 0, 0, 3002, 0), -- Redemption Boots
(9000012, 2, 23066, 0, 0, 3002, 0), -- Ring of Redemption
-- Hunter T3
(9000012, 3, 22438, 0, 0, 3002, 0), -- Cryptstalker Headpiece
(9000012, 3, 22439, 0, 0, 3002, 0), -- Cryptstalker Spaulders
(9000012, 3, 22436, 0, 0, 3002, 0), -- Cryptstalker Tunic
(9000012, 3, 22443, 0, 0, 3002, 0), -- Cryptstalker Wristguards
(9000012, 3, 22441, 0, 0, 3002, 0), -- Cryptstalker Handguards
(9000012, 3, 22442, 0, 0, 3002, 0), -- Cryptstalker Girdle
(9000012, 3, 22437, 0, 0, 3002, 0), -- Cryptstalker Legguards
(9000012, 3, 22440, 0, 0, 3002, 0), -- Cryptstalker Boots
(9000012, 3, 23067, 0, 0, 3002, 0), -- Ring of the Cryptstalker
-- Rogue T3
(9000012, 4, 22478, 0, 0, 3002, 0), -- Bonescythe Helmet
(9000012, 4, 22479, 0, 0, 3002, 0), -- Bonescythe Pauldrons
(9000012, 4, 22476, 0, 0, 3002, 0), -- Bonescythe Breastplate
(9000012, 4, 22483, 0, 0, 3002, 0), -- Bonescythe Bracers
(9000012, 4, 22481, 0, 0, 3002, 0), -- Bonescythe Gauntlets
(9000012, 4, 22482, 0, 0, 3002, 0), -- Bonescythe Waistguard
(9000012, 4, 22477, 0, 0, 3002, 0), -- Bonescythe Legplates
(9000012, 4, 22480, 0, 0, 3002, 0), -- Bonescythe Sabatons
(9000012, 4, 23060, 0, 0, 3002, 0), -- Bonescythe Ring
-- Priest T3
(9000012, 5, 22514, 0, 0, 3002, 0), -- Circlet of Faith
(9000012, 5, 22515, 0, 0, 3002, 0), -- Shoulderpads of Faith
(9000012, 5, 22512, 0, 0, 3002, 0), -- Robe of Faith
(9000012, 5, 22519, 0, 0, 3002, 0), -- Bindings of Faith
(9000012, 5, 22517, 0, 0, 3002, 0), -- Gloves of Faith
(9000012, 5, 22518, 0, 0, 3002, 0), -- Belt of Faith
(9000012, 5, 22513, 0, 0, 3002, 0), -- Leggings of Faith
(9000012, 5, 22516, 0, 0, 3002, 0), -- Sandals of Faith
(9000012, 5, 23061, 0, 0, 3002, 0), -- Ring of Faith
-- Shaman T3
(9000012, 6, 22466, 0, 0, 3002, 0), -- Earthshatter Headpiece
(9000012, 6, 22467, 0, 0, 3002, 0), -- Earthshatter Spaulders
(9000012, 6, 22464, 0, 0, 3002, 0), -- Earthshatter Tunic
(9000012, 6, 22471, 0, 0, 3002, 0), -- Earthshatter Wristguards
(9000012, 6, 22469, 0, 0, 3002, 0), -- Earthshatter Handguards
(9000012, 6, 22470, 0, 0, 3002, 0), -- Earthshatter Girdle
(9000012, 6, 22465, 0, 0, 3002, 0), -- Earthshatter Legguards
(9000012, 6, 22468, 0, 0, 3002, 0), -- Earthshatter Boots
(9000012, 6, 23065, 0, 0, 3002, 0), -- Ring of the Earthshatterer
-- Mage T3
(9000012, 7, 22498, 0, 0, 3002, 0), -- Frostfire Circlet
(9000012, 7, 22499, 0, 0, 3002, 0), -- Frostfire Shoulderpads
(9000012, 7, 22496, 0, 0, 3002, 0), -- Frostfire Robe
(9000012, 7, 22503, 0, 0, 3002, 0), -- Frostfire Bindings
(9000012, 7, 22501, 0, 0, 3002, 0), -- Frostfire Gloves
(9000012, 7, 22502, 0, 0, 3002, 0), -- Frostfire Belt
(9000012, 7, 22497, 0, 0, 3002, 0), -- Frostfire Leggings
(9000012, 7, 22500, 0, 0, 3002, 0), -- Frostfire Sandals
(9000012, 7, 23062, 0, 0, 3002, 0), -- Frostfire Ring
-- Warlock T3
(9000012, 8, 22506, 0, 0, 3002, 0), -- Plagueheart Circlet
(9000012, 8, 22507, 0, 0, 3002, 0), -- Plagueheart Shoulderpads
(9000012, 8, 22504, 0, 0, 3002, 0), -- Plagueheart Robe
(9000012, 8, 22511, 0, 0, 3002, 0), -- Plagueheart Bindings
(9000012, 8, 22509, 0, 0, 3002, 0), -- Plagueheart Gloves
(9000012, 8, 22510, 0, 0, 3002, 0), -- Plagueheart Belt
(9000012, 8, 22505, 0, 0, 3002, 0), -- Plagueheart Leggings
(9000012, 8, 22508, 0, 0, 3002, 0), -- Plagueheart Sandals
(9000012, 8, 23063, 0, 0, 3002, 0), -- Plagueheart Ring
-- Druid T3
(9000012, 9, 22490, 0, 0, 3002, 0), -- Dreamwalker Headpiece
(9000012, 9, 22491, 0, 0, 3002, 0), -- Dreamwalker Spaulders
(9000012, 9, 22488, 0, 0, 3002, 0), -- Dreamwalker Tunic
(9000012, 9, 22495, 0, 0, 3002, 0), -- Dreamwalker Wristguards
(9000012, 9, 22493, 0, 0, 3002, 0), -- Dreamwalker Handguards
(9000012, 9, 22494, 0, 0, 3002, 0), -- Dreamwalker Girdle
(9000012, 9, 22489, 0, 0, 3002, 0), -- Dreamwalker Legguards
(9000012, 9, 22492, 0, 0, 3002, 0), -- Dreamwalker Boots
(9000012, 9, 23064, 0, 0, 3002, 0); -- Ring of the Dreamwalker
