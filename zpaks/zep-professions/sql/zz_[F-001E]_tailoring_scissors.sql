-- =====================================================
-- TAILORING NEEDLES
-- Reduces craft time for tailoring recipes
-- 4 tiers: Journeyman (15%), Artisan (30%), Master (45%), Grand Master (60%)
-- =====================================================

-- Delete existing entries
DELETE FROM `item_template` WHERE `entry` IN (57404, 57405, 57406, 57407);
DELETE FROM `spell_group` WHERE `id` = 2018;
DELETE FROM `spell_group_stack_rules` WHERE `group_id` = 2018;

-- =====================================================
-- ITEM TEMPLATES
-- =====================================================

-- Journeyman Tailoring Needles ITEM TEMPLATE
DELETE FROM `item_template` WHERE (`entry` = 57404);
INSERT INTO `item_template`
SET `entry` = 57404,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Journeyman Tailoring Needles',
    `displayid` = 140945, -- AO_TailoringDevice01
    `Quality` = 6, -- Artifact
    `ItemLevel` = 20,
    `RequiredSkill` = 0,
    `RequiredSkillRank` = 0,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91164,
    `spelltrigger_1` = 5, -- ON_NO_DELAY_USE (triggers when in inventory)
    `spellcharges_1` = 0,
    `spellcooldown_1` = -1,
    `spellcategory_1` = 0,
    `spellcategorycooldown_1` = -1;

-- Artisan Tailoring Needles ITEM TEMPLATE
DELETE FROM `item_template` WHERE (`entry` = 57405);
INSERT INTO `item_template`
SET `entry` = 57405,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Artisan Tailoring Needles',
    `displayid` = 140944, -- AO_TailoringDevice
    `Quality` = 6, -- Artifact
    `ItemLevel` = 60,
    `RequiredSkill` = 0,
    `RequiredSkillRank` = 0,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91165,
    `spelltrigger_1` = 5, -- ON_NO_DELAY_USE (triggers when in inventory)
    `spellcharges_1` = 0,
    `spellcooldown_1` = -1,
    `spellcategory_1` = 0,
    `spellcategorycooldown_1` = -1;

-- Master Tailoring Needles ITEM TEMPLATE
DELETE FROM `item_template` WHERE (`entry` = 57406);
INSERT INTO `item_template`
SET `entry` = 57406,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Master Tailoring Needles',
    `displayid` = 140946, -- AO_TailoringDevice03
    `Quality` = 6, -- Artifact
    `ItemLevel` = 70,
    `RequiredSkill` = 0,
    `RequiredSkillRank` = 0,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91166,
    `spelltrigger_1` = 5, -- ON_NO_DELAY_USE (triggers when in inventory)
    `spellcharges_1` = 0,
    `spellcooldown_1` = -1,
    `spellcategory_1` = 0,
    `spellcategorycooldown_1` = -1;

-- Grand Master Tailoring Needles ITEM TEMPLATE
DELETE FROM `item_template` WHERE (`entry` = 57407);
INSERT INTO `item_template`
SET `entry` = 57407,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Grand Master Tailoring Needles',
    `displayid` = 140947, -- AO_TailoringDevice50
    `Quality` = 6, -- Artifact
    `ItemLevel` = 80,
    `RequiredSkill` = 0,
    `RequiredSkillRank` = 0,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91167,
    `spelltrigger_1` = 5, -- ON_NO_DELAY_USE (triggers when in inventory)
    `spellcharges_1` = 0,
    `spellcooldown_1` = -1,
    `spellcategory_1` = 0,
    `spellcategorycooldown_1` = -1;

-- =====================================================
-- Spell group + ranks: Tailoring Needles (EXCLUSIVE + rank-aware patch)
-- =====================================================
DELETE FROM `spell_ranks` WHERE `first_spell_id` = 91164;

-- Only first rank needed; AC auto-includes higher ranks via spell_ranks
INSERT INTO `spell_group` SET `id` = 2018, `spell_id` = 91164; -- Journeyman (first rank)

INSERT INTO `spell_group_stack_rules` (`group_id`, `stack_rule`) VALUES
(2018, 1);

INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
(91164, 91164, 1),
(91164, 91165, 2),
(91164, 91166, 3),
(91164, 91167, 4);
