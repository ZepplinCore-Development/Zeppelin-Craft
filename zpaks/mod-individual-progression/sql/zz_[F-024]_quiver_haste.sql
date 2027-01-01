-- ACF-024: every quiver and ammo pouch gives ranged haste (table approved by Justin, 2026-12-24).
-- New spells 901202-901204: mod-individual-progression/dbc/[F-024]_spell.sql

-- 10%: 6 to 10 slots
UPDATE `item_template` SET `spellid_1` = 29418, `spelltrigger_1` = 1 WHERE `entry` IN (2101, 5439, 7278, 3573, 11362);
UPDATE `item_template` SET `spellid_1` = 14824, `spelltrigger_1` = 1 WHERE `entry` IN (2102, 5441, 7279, 3574, 11363);
-- 11%: 12 slots
UPDATE `item_template` SET `spellid_1` = 29417, `spelltrigger_1` = 1 WHERE `entry` = 3605;
UPDATE `item_template` SET `spellid_1` = 14825, `spelltrigger_1` = 1 WHERE `entry` = 3604;
-- 12%: 14 slots
UPDATE `item_template` SET `spellid_1` = 29416, `spelltrigger_1` = 1 WHERE `entry` = 7371;
UPDATE `item_template` SET `spellid_1` = 14826, `spelltrigger_1` = 1 WHERE `entry` = 7372;
-- 13%: 16 slots, level 40
UPDATE `item_template` SET `spellid_1` = 29413, `spelltrigger_1` = 1 WHERE `entry` = 8217;
UPDATE `item_template` SET `spellid_1` = 14827, `spelltrigger_1` = 1 WHERE `entry` = 8218;
-- 14%: 16 slots, Ribbly's
UPDATE `item_template` SET `spellid_1` = 29415, `spelltrigger_1` = 1 WHERE `entry` = 2662;
UPDATE `item_template` SET `spellid_1` = 14828, `spelltrigger_1` = 1 WHERE `entry` = 2663;
-- 15%: 16 slots, Alterac Valley, and 18 slots, Ancient Sinew
UPDATE `item_template` SET `spellid_1` = 29414, `spelltrigger_1` = 1 WHERE `entry` IN (19319, 18714);
UPDATE `item_template` SET `spellid_1` = 14829, `spelltrigger_1` = 1 WHERE `entry` = 19320;
-- 16%: TBC general
UPDATE `item_template` SET `spellid_1` = 901202, `spelltrigger_1` = 1 WHERE `entry` IN (29118, 29143, 29144, 34099, 34100);
-- 18%: TBC top
UPDATE `item_template` SET `spellid_1` = 901203, `spelltrigger_1` = 1 WHERE `entry` IN (34105, 34106);
-- 20%: Wrath
UPDATE `item_template` SET `spellid_1` = 901204, `spelltrigger_1` = 1 WHERE `entry` IN (44447, 44448);

-- Thori'dal's own haste (44972) does not stack with a quiver or pouch: the highest counts.
-- Rule 3 on aura 141 needs the core change in AuraEffect::HandleRangedAmmoHaste (ACF-024).
DELETE FROM `spell_group` WHERE `id` = 2038;
INSERT INTO `spell_group` (`id`, `spell_id`) VALUES
(2038, 14824), (2038, 14825), (2038, 14826), (2038, 14827), (2038, 14828), (2038, 14829),
(2038, 29413), (2038, 29414), (2038, 29415), (2038, 29416), (2038, 29417), (2038, 29418),
(2038, 901202), (2038, 901203), (2038, 901204),
(2038, 44972);
DELETE FROM `spell_group_stack_rules` WHERE `group_id` = 2038;
INSERT INTO `spell_group_stack_rules` (`group_id`, `stack_rule`, `description`) VALUES
(2038, 3, 'Quiver, ammo pouch and Legendary Bow haste - highest counts');

-- The flat 15% hunter penalty (cancels the 15% ranged haste every hunter has built in) wants a bow:
-- a hunter with a gun lost it by taking off any armor piece. It now stays on with every weapon.
UPDATE `spell_dbc` SET `EquippedItemClass` = -1, `EquippedItemSubclass` = 0 WHERE `ID` = 89507;
