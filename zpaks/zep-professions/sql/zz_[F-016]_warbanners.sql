-- [F-016] Warbanners: Tailoring raid consumables
-- Item block 59200-59229:
--   59200-59204 level 60, 59205-59209 level 70, 59210-59214 level 80
--   (each tier: Shielding, Armor, Last Stand, Resilience, Versatility)
--   59215-59229 Tailoring patterns, same order
-- Banners are unbound: anyone can carry and trade them, only a tailor of the tier can use them.

-- Warbanner of Shielding (level 80)
DELETE FROM `item_template` WHERE `entry` = 59210;
INSERT INTO `item_template` SET
    `entry` = 59210,
    `class` = 0,
    `subclass` = 8,
    `name` = 'Warbanner of Shielding',
    `displayid` = 135378,
    `Quality` = 3,
    `BuyPrice` = 20000,
    `SellPrice` = 5000,
    `ItemLevel` = 80,
    `RequiredLevel` = 80,
    `RequiredSkill` = 197,
    `RequiredSkillRank` = 450,
    `stackable` = 20,
    `spellid_1` = 901031,
    `spellcharges_1` = -1,
    `spellcooldown_1` = -1,
    `spellcategorycooldown_1` = -1,
    `Material` = 7;

-- Rally Fatigue (901020) on every target a banner hits (type 1 = on hit)
DELETE FROM `spell_linked_spell` WHERE `spell_effect` = 901020;
INSERT INTO `spell_linked_spell` (`spell_trigger`, `spell_effect`, `type`, `comment`) VALUES
(901031, 901020, 1, 'Warbanner of Shielding (80) - Rally Fatigue');
