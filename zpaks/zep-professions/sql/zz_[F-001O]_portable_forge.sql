-- F-001O: Portable Forge (Mining)
-- Four tiers, each crafted from the one before. Right-click: uses up coal and places
-- gameobject 900993 (a forge anyone nearby can use) for the time set by the use spell.
-- Spells and recipes: dbc/[F-001O]_spell.sql, dbc/[F-001O]_skilllineability.sql

-- The placed forge, one for all tiers: spell focus 3 (Forge), radius 10
DELETE FROM `gameobject_template` WHERE `entry` = 900993;
INSERT INTO `gameobject_template` SET
    `entry` = 900993,
    `type` = 8,
    `displayId` = 209,
    `name` = 'Portable Forge',
    `size` = 1,
    `Data0` = 3,
    `Data1` = 10,
    `VerifiedBuild` = 1337;

-- Items. Category 1260 is the cooldown all forge tiers share (12 hours).
-- The two cooldowns differ by 1 ms on purpose: when they are equal the core does not send
-- the other tiers' cooldown at login, and an upgraded forge would look ready when it is not.

-- Bronze: skill 75, 1 minute, 1 Coal
DELETE FROM `item_template` WHERE `entry` = 57704;
INSERT INTO `item_template` SET
    `entry` = 57704,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Bronze Portable Forge',
    `displayid` = 140771,
    `Quality` = 1,
    `Flags` = 64,
    `SellPrice` = 30,
    `ItemLevel` = 20,
    `RequiredSkill` = 186,
    `RequiredSkillRank` = 75,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91276,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1260,
    `spellcategorycooldown_1` = 43199999;

-- Mithril: skill 225, 3 minutes, 5 Coal
DELETE FROM `item_template` WHERE `entry` = 57705;
INSERT INTO `item_template` SET
    `entry` = 57705,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Mithril Portable Forge',
    `displayid` = 140771,
    `Quality` = 2,
    `Flags` = 64,
    `SellPrice` = 90,
    `ItemLevel` = 45,
    `RequiredSkill` = 186,
    `RequiredSkillRank` = 225,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91277,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1260,
    `spellcategorycooldown_1` = 43199999;

-- Fel Iron: skill 300, 10 minutes, 10 Coal
DELETE FROM `item_template` WHERE `entry` = 57706;
INSERT INTO `item_template` SET
    `entry` = 57706,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Fel Iron Portable Forge',
    `displayid` = 140771,
    `Quality` = 3,
    `Flags` = 64,
    `SellPrice` = 900,
    `ItemLevel` = 60,
    `RequiredSkill` = 186,
    `RequiredSkillRank` = 300,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91278,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1260,
    `spellcategorycooldown_1` = 43199999;

-- Cobalt: skill 375, 30 minutes, 20 Coal
DELETE FROM `item_template` WHERE `entry` = 57707;
INSERT INTO `item_template` SET
    `entry` = 57707,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Cobalt Portable Forge',
    `displayid` = 140771,
    `Quality` = 3,
    `Flags` = 64,
    `SellPrice` = 9000,
    `ItemLevel` = 75,
    `RequiredSkill` = 186,
    `RequiredSkillRank` = 375,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91279,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1260,
    `spellcategorycooldown_1` = 43199999;

-- Recipes at the mining trainers
DELETE FROM `trainer_spell` WHERE `SpellId` BETWEEN 91280 AND 91283;
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`, `ReqAbility1`, `ReqAbility2`, `ReqAbility3`, `ReqLevel`) VALUES
(78, 91280, 1000, 186, 75, 0, 0, 0, 0),
(79, 91280, 1000, 186, 75, 0, 0, 0, 0),
(80, 91280, 1000, 186, 75, 0, 0, 0, 0),
(642, 91280, 1000, 186, 75, 0, 0, 0, 0),
(6513, 91280, 1000, 186, 75, 0, 0, 0, 0),
(6623, 91280, 1000, 186, 75, 0, 0, 0, 0),
(6918, 91280, 1000, 186, 75, 0, 0, 0, 0),
(78, 91281, 10000, 186, 225, 0, 0, 0, 0),
(79, 91281, 10000, 186, 225, 0, 0, 0, 0),
(80, 91281, 10000, 186, 225, 0, 0, 0, 0),
(642, 91281, 10000, 186, 225, 0, 0, 0, 0),
(6623, 91281, 10000, 186, 225, 0, 0, 0, 0),
(6918, 91281, 10000, 186, 225, 0, 0, 0, 0),
(78, 91282, 100000, 186, 300, 0, 0, 0, 0),
(79, 91282, 100000, 186, 300, 0, 0, 0, 0),
(78, 91283, 200000, 186, 375, 0, 0, 0, 0),
(79, 91283, 200000, 186, 375, 0, 0, 0, 0);
