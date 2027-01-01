-- [F-090] Drums of Speed, level 60
-- Copy of the stock drum 29530; spells are in zep-professions/dbc/[F-090]_spell.sql

-- Pattern: Drums of Speed
DELETE FROM `item_template` WHERE `entry` = 57608;
INSERT INTO `item_template` SET
    `entry` = 57608,
    `class` = 9, -- Recipe
    `subclass` = 1, -- Leatherworking
    `name` = 'Pattern: Drums of Speed',
    `description` = 'Teaches you how to make Drums of Speed.',
    `displayid` = 1102,
    `Quality` = 3, -- Rare
    `Flags` = 64, -- PLAYERCAST
    `BuyPrice` = 120000,
    `SellPrice` = 30000,
    `ItemLevel` = 60,
    `bonding` = 1, -- BOP
    `BagFamily` = 8, -- Leatherworking supplies
    `RequiredSkill` = 165, -- Leatherworking
    `RequiredSkillRank` = 300,
    `spellid_1` = 483, -- Learn Spell
    `spellcharges_1` = -1,
    `spellid_2` = 69388,
    `spelltrigger_2` = 6;

-- Drums of Speed
DELETE FROM `item_template` WHERE `entry` = 57609;
INSERT INTO `item_template` SET
    `entry` = 57609,
    `class` = 0, -- Consumable
    `subclass` = 8, -- Other
    `name` = 'Drums of Speed',
    `displayid` = 41060,
    `Quality` = 3, -- Rare
    `Flags` = 8388672, -- as stock
    `BuyPrice` = 20000,
    `SellPrice` = 5000,
    `ItemLevel` = 60,
    `Material` = 2,
    `BagFamily` = 8, -- Leatherworking supplies
    `RequiredSkill` = 165, -- Leatherworking
    `RequiredSkillRank` = 300,
    `spellid_1` = 901053,
    `spellcharges_1` = -50, -- 50 uses, then the drum is gone
    `spellcooldown_1` = 0,
    `spellcategory_1` = 24, -- shared with every other drum
    `spellcategorycooldown_1` = 120000; -- 2 min

-- The craft is a stock Northrend trainer recipe (450 skill); it comes from the pattern only
DELETE FROM `trainer_spell` WHERE `SpellId` = 69388;
