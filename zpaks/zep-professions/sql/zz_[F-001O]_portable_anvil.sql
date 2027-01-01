-- F-001O: Portable Anvil (Blacksmithing)
-- Four tiers, each crafted from the one before. Right-click: uses up flux and places
-- gameobject 900994 (an anvil anyone nearby can use) for the time set by the use spell.
-- Spells and recipes: dbc/[F-001O]_spell_anvil.sql, dbc/[F-001O]_skilllineability_anvil.sql
-- The Portable Forge (Mining) is zz_[F-001O]_portable_forge.sql.

-- The placed anvil, one for all tiers: spell focus 1 (Anvil), radius 10
DELETE FROM `gameobject_template` WHERE `entry` = 900994;
INSERT INTO `gameobject_template` SET
    `entry` = 900994,
    `type` = 8,
    `displayId` = 273,
    `name` = 'Portable Anvil',
    `size` = 1,
    `Data0` = 1,
    `Data1` = 10,
    `VerifiedBuild` = 1337;

-- Items. Category 1261 is the cooldown all anvil tiers share (12 hours); the forges use 1260,
-- so one character can place both.
-- The two cooldowns differ by 1 ms on purpose: when they are equal the core does not send
-- the other tiers' cooldown at login, and an upgraded anvil would look ready when it is not.

-- Bronze: skill 75, 2 minutes, 5 Weak Flux
DELETE FROM `item_template` WHERE `entry` = 57013;
INSERT INTO `item_template` SET
    `entry` = 57013,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Bronze Portable Anvil',
    `displayid` = 135222,
    `Quality` = 1,
    `Flags` = 64,
    `SellPrice` = 30,
    `ItemLevel` = 20,
    `RequiredSkill` = 164,
    `RequiredSkillRank` = 75,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91288,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1261,
    `spellcategorycooldown_1` = 43199999;

-- Mithril: skill 225, 5 minutes, 1 Strong Flux
DELETE FROM `item_template` WHERE `entry` = 57014;
INSERT INTO `item_template` SET
    `entry` = 57014,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Mithril Portable Anvil',
    `displayid` = 135223,
    `Quality` = 2,
    `Flags` = 64,
    `SellPrice` = 90,
    `ItemLevel` = 45,
    `RequiredSkill` = 164,
    `RequiredSkillRank` = 225,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91289,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1261,
    `spellcategorycooldown_1` = 43199999;

-- Fel Iron: skill 300, 15 minutes, 3 Strong Flux
DELETE FROM `item_template` WHERE `entry` = 57015;
INSERT INTO `item_template` SET
    `entry` = 57015,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Fel Iron Portable Anvil',
    `displayid` = 135224,
    `Quality` = 3,
    `Flags` = 64,
    `SellPrice` = 900,
    `ItemLevel` = 60,
    `RequiredSkill` = 164,
    `RequiredSkillRank` = 300,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91290,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1261,
    `spellcategorycooldown_1` = 43199999;

-- Cobalt: skill 375, 30 minutes, 1 Elemental Flux
DELETE FROM `item_template` WHERE `entry` = 57016;
INSERT INTO `item_template` SET
    `entry` = 57016,
    `class` = 5,
    `subclass` = 1,
    `name` = 'Cobalt Portable Anvil',
    `displayid` = 135225,
    `Quality` = 3,
    `Flags` = 64,
    `SellPrice` = 9000,
    `ItemLevel` = 75,
    `RequiredSkill` = 164,
    `RequiredSkillRank` = 375,
    `maxcount` = 1,
    `BagFamily` = 1024,
    `bonding` = 1,
    `spellid_1` = 91291,
    `spelltrigger_1` = 0,
    `spellcooldown_1` = 43200000,
    `spellcategory_1` = 1261,
    `spellcategorycooldown_1` = 43199999;

-- Recipes at the blacksmithing trainers. 6500 and 6501 copy trainer 58 in zz_[I-225]_kradu_zula_master_bs.sql;
-- that file sorts after this one, so both end with the same rows.
DELETE FROM `trainer_spell` WHERE `SpellId` BETWEEN 91292 AND 91295;
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`, `ReqAbility1`, `ReqAbility2`, `ReqAbility3`, `ReqLevel`) VALUES
(58, 91292, 1000, 164, 75, 0, 0, 0, 0),
(59, 91292, 1000, 164, 75, 0, 0, 0, 0),
(60, 91292, 1000, 164, 75, 0, 0, 0, 0),
(616, 91292, 1000, 164, 75, 0, 0, 0, 0),
(617, 91292, 1000, 164, 75, 0, 0, 0, 0),
(618, 91292, 1000, 164, 75, 0, 0, 0, 0),
(6500, 91292, 1000, 164, 75, 0, 0, 0, 0),
(6501, 91292, 1000, 164, 75, 0, 0, 0, 0),
(6623, 91292, 1000, 164, 75, 0, 0, 0, 0),
(6918, 91292, 1000, 164, 75, 0, 0, 0, 0),
(58, 91293, 10000, 164, 225, 0, 0, 0, 0),
(59, 91293, 10000, 164, 225, 0, 0, 0, 0),
(60, 91293, 10000, 164, 225, 0, 0, 0, 0),
(618, 91293, 10000, 164, 225, 0, 0, 0, 0),
(6500, 91293, 10000, 164, 225, 0, 0, 0, 0),
(6501, 91293, 10000, 164, 225, 0, 0, 0, 0),
(58, 91294, 100000, 164, 300, 0, 0, 0, 0),
(59, 91294, 100000, 164, 300, 0, 0, 0, 0),
(60, 91294, 100000, 164, 300, 0, 0, 0, 0),
(618, 91294, 100000, 164, 300, 0, 0, 0, 0),
(6500, 91294, 100000, 164, 300, 0, 0, 0, 0),
(6501, 91294, 100000, 164, 300, 0, 0, 0, 0),
(58, 91295, 200000, 164, 375, 0, 0, 0, 0),
(59, 91295, 200000, 164, 375, 0, 0, 0, 0),
(6500, 91295, 200000, 164, 375, 0, 0, 0, 0),
(6501, 91295, 200000, 164, 375, 0, 0, 0, 0);
