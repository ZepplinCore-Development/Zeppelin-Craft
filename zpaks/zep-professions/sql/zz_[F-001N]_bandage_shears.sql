-- =====================================================
-- BANDAGE SHEARS (F-001N, First Aid)
-- Passive while in the bags: faster bandage crafts and stronger bandages
-- Buffs 91284-91287: zep-professions/dbc/[F-001N]_spell.sql
-- =====================================================

DELETE FROM `item_template` WHERE `entry` IN (58000, 58001, 58002, 58003);

-- Journeyman: bandage crafts 15% faster, bandages heal 10% more
INSERT INTO `item_template` SET
    `entry` = 58000,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Journeyman Bandage Shears',
    `displayid` = 140276, -- AO_Scissors10Cheap
    `Quality` = 6, -- Artifact
    `BuyPrice` = 10000, -- 1g, replacement vendors only
    `ItemLevel` = 20,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91284,
    `spelltrigger_1` = 5, -- works from the bags
    `spellcooldown_1` = -1,
    `spellcategorycooldown_1` = -1;

-- Artisan: bandage crafts 30% faster, bandages heal 20% more
INSERT INTO `item_template` SET
    `entry` = 58001,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Artisan Bandage Shears',
    `displayid` = 140277, -- AO_Scissors20Cheap
    `Quality` = 6, -- Artifact
    `BuyPrice` = 50000, -- 5g, replacement vendors only
    `ItemLevel` = 60,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91285,
    `spelltrigger_1` = 5, -- works from the bags
    `spellcooldown_1` = -1,
    `spellcategorycooldown_1` = -1;

-- Master: bandage crafts 45% faster, bandages heal 30% more
INSERT INTO `item_template` SET
    `entry` = 58002,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Master Bandage Shears',
    `displayid` = 140278, -- AO_Scissors30Cheap
    `Quality` = 6, -- Artifact
    `BuyPrice` = 100000, -- 10g, replacement vendors only
    `ItemLevel` = 70,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91286,
    `spelltrigger_1` = 5, -- works from the bags
    `spellcooldown_1` = -1,
    `spellcategorycooldown_1` = -1;

-- Grand Master: bandage crafts 60% faster, bandages heal 40% more
INSERT INTO `item_template` SET
    `entry` = 58003,
    `class` = 5, -- Reagent
    `subclass` = 1, -- Tool
    `name` = 'Grand Master Bandage Shears',
    `displayid` = 140279, -- AO_Scissors30Expensive
    `Quality` = 6, -- Artifact
    `BuyPrice` = 200000, -- 20g, replacement vendors only
    `ItemLevel` = 80,
    `maxcount` = 1,
    `stackable` = 1,
    `bonding` = 1, -- Binds on pickup
    `spellid_1` = 91287,
    `spelltrigger_1` = 5, -- works from the bags
    `spellcooldown_1` = -1,
    `spellcategorycooldown_1` = -1;

-- Only the best shears count: exclusive group + rank chain (group lists the first rank only)
DELETE FROM `spell_group` WHERE `id` = 2037;
INSERT INTO `spell_group` (`id`, `spell_id`) VALUES (2037, 91284);

DELETE FROM `spell_group_stack_rules` WHERE `group_id` = 2037;
INSERT INTO `spell_group_stack_rules` (`group_id`, `stack_rule`, `description`) VALUES
(2037, 1, 'Bandage Shears - exclusive with rank priority');

DELETE FROM `spell_ranks` WHERE `first_spell_id` = 91284;
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
(91284, 91284, 1),
(91284, 91285, 2),
(91284, 91286, 3),
(91284, 91287, 4);
