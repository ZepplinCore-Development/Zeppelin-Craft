-- I-373: every mount a player can learn is shared across the account.
--
-- Upstream's account_bound_mount_template is a fixed list. This file adds the
-- learnable mounts it misses, and pairs faction mounts with their twin.
-- `zep world mount-check` compares the list with the live items, quests and
-- trainers: run it after adding any mount.
--
-- Rules the module needs:
--   * A faction mount is EXACTLY 1101 (Alliance) or 690 (Horde), and has one
--     row in account_bound_factionchange_spells. Any other mask is shared as is.
--   * required_skill is the skill checked at learn time: 762 riding, or the
--     profession of the item (202 engineering, 197 tailoring). 0 = no skill.
--   * Runs after zz_[I-373]_mount_level_gates.sql in name order; the worgoblin
--     mask file only touches 1791, so the masks here are final.
--
-- Read into memory at worldserver startup.

DELETE FROM `account_bound_mount_template` WHERE `spell_id` IN (5784, 13819, 23161, 23214, 30174, 34767, 34769, 44151, 44153, 48778, 61309, 61442, 61446, 61451, 75596, 87090, 87091, 91070, 103195, 103196);
INSERT INTO `account_bound_mount_template` (`spell_id`, `allowable_race`, `allowable_class`, `required_level`, `required_skill`, `required_skill_rank`, `comment`) VALUES
-- Class mounts: same class only
(5784,   4095, 256,  20, 762, 75,  'Felsteed'),
(23161,  4095, 256,  40, 762, 150, 'Dreadsteed'),
(13819,  1101, 2,    20, 762, 75,  'Warhorse'),
(34769,  690,  2,    20, 762, 75,  'Summon Warhorse'),
(23214,  1101, 2,    40, 762, 150, 'Charger'),
(34767,  690,  2,    40, 762, 150, 'Summon Charger'),
(48778,  4095, 32,   55, 762, 150, 'Acherus Deathcharger'),
-- No riding skill on the item, level 10 only
(30174,  4095, 1535, 10, 0,   0,   'Riding Turtle'),
(91070,  4095, 1535, 10, 0,   0,   'Giant Murloc'),
-- Profession mounts: the item's own skill gate
(44153,  4095, 1535, 70, 202, 300, 'Flying Machine'),
(44151,  4095, 1535, 70, 202, 375, 'Turbo-Charged Flying Machine'),
(61451,  4095, 1535, 60, 197, 300, 'Flying Carpet'),
(61309,  4095, 1535, 70, 197, 425, 'Magnificent Flying Carpet'),
(75596,  4095, 1535, 70, 197, 425, 'Frosty Flying Carpet'),
(61442,  4095, 1535, 70, 197, 450, 'Swift Mooncloth Carpet'),
(61446,  4095, 1535, 70, 197, 450, 'Swift Spellfire Carpet'),
-- Goblin and worgen racial mounts
(87090,  690,  1535, 20, 762, 75,  'Goblin Trike'),
(87091,  690,  1535, 40, 762, 150, 'Goblin Turbo-Trike'),
(103195, 1101, 1535, 20, 762, 75,  'Mountain Horse'),
(103196, 1101, 1535, 40, 762, 150, 'Swift Mountain Horse');

-- Faction-only mounts that upstream lists as neutral, so the twin was never given
UPDATE `account_bound_mount_template` SET `allowable_race` = 1101 WHERE `spell_id` IN (23510, 61996, 66087);
UPDATE `account_bound_mount_template` SET `allowable_race` = 690  WHERE `spell_id` IN (23509, 61997, 66088);
UPDATE `account_bound_mounts` SET `allowable_race` = 1101 WHERE `spell_id` IN (23510, 61996, 66087);
UPDATE `account_bound_mounts` SET `allowable_race` = 690  WHERE `spell_id` IN (23509, 61997, 66088);

DELETE FROM `account_bound_factionchange_spells` WHERE `alliance_id` IN (13819, 17454, 23214, 61465, 103195, 103196);
INSERT INTO `account_bound_factionchange_spells` (`alliance_id`, `alliance_comment`, `horde_id`, `horde_comment`) VALUES
(13819,  'Warhorse',                 34769, 'Summon Warhorse'),
(17454,  'Unpainted Mechanostrider', 18990, 'Brown Kodo'),
(23214,  'Charger',                  34767, 'Summon Charger'),
(61465,  'Grand Black War Mammoth',  61467, 'Grand Black War Mammoth'),
(103195, 'Mountain Horse',           87090, 'Goblin Trike'),
(103196, 'Swift Mountain Horse',     87091, 'Goblin Turbo-Trike');
