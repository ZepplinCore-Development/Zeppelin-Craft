-- [F-090] Drums of Panic, level 60
-- Copy of the stock drum 29532; spells are in zep-professions/dbc/[F-090]_spell.sql

-- Pattern: Drums of Panic
DELETE FROM `item_template` WHERE `entry` = 57606;
INSERT INTO `item_template` SET
    `entry` = 57606,
    `class` = 9, -- Recipe
    `subclass` = 1, -- Leatherworking
    `name` = 'Pattern: Drums of Panic',
    `description` = 'Teaches you how to make Drums of Panic.',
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
    `spellid_2` = 80816,
    `spelltrigger_2` = 6;

-- Drums of Panic
DELETE FROM `item_template` WHERE `entry` = 57607;
INSERT INTO `item_template` SET
    `entry` = 57607,
    `class` = 0, -- Consumable
    `subclass` = 8, -- Other
    `name` = 'Drums of Panic',
    `displayid` = 41059,
    `Quality` = 3, -- Rare
    `Flags` = 8388672, -- as stock
    `BuyPrice` = 20000,
    `SellPrice` = 5000,
    `ItemLevel` = 60,
    `Material` = 2,
    `BagFamily` = 8, -- Leatherworking supplies
    `RequiredSkill` = 165, -- Leatherworking
    `RequiredSkillRank` = 300,
    `spellid_1` = 901055,
    `spellcharges_1` = -50, -- 50 uses, then the drum is gone
    `spellcooldown_1` = 0,
    `spellcategory_1` = 24, -- shared with every other drum
    `spellcategorycooldown_1` = 120000; -- 2 min
