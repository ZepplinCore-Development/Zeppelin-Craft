-- [F-090] Drums of Battle, level 60 (pattern for the other drums)
-- Copy of the stock drum 29529; spells are in zep-professions/dbc/[F-090]_spell.sql

-- Pattern: Drums of Battle
DELETE FROM `item_template` WHERE `entry` = 57600;
INSERT INTO `item_template` SET
    `entry` = 57600,
    `class` = 9, -- Recipe
    `subclass` = 1, -- Leatherworking
    `name` = 'Pattern: Drums of Battle',
    `description` = 'Teaches you how to make Drums of Battle.',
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
    `spellid_2` = 69386,
    `spelltrigger_2` = 6;

-- Drums of Battle
DELETE FROM `item_template` WHERE `entry` = 57601;
INSERT INTO `item_template` SET
    `entry` = 57601,
    `class` = 0, -- Consumable
    `subclass` = 8, -- Other
    `name` = 'Drums of Battle',
    `displayid` = 41062,
    `Quality` = 3, -- Rare
    `Flags` = 8388672, -- as stock
    `BuyPrice` = 20000,
    `SellPrice` = 5000,
    `ItemLevel` = 60,
    `Material` = 2,
    `BagFamily` = 8, -- Leatherworking supplies
    `RequiredSkill` = 165, -- Leatherworking
    `RequiredSkillRank` = 300,
    `spellid_1` = 901051,
    `spellcharges_1` = -50, -- 50 uses, then the drum is gone
    `spellcooldown_1` = 0,
    `spellcategory_1` = 24, -- shared with every other drum
    `spellcategorycooldown_1` = 120000; -- 2 min

-- As stock 35476: no effect on party members of level 80 or higher
DELETE FROM `spell_script_names` WHERE `spell_id` = 901051;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(901051, 'spell_gen_filter_party_level_80');

-- The craft is a stock Northrend trainer recipe (450 skill); it comes from the pattern only
DELETE FROM `trainer_spell` WHERE `SpellId` = 69386;
