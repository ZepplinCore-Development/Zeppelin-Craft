-- ACF-149H Storm Chain 901075-901080, the Thunder Lizard pet's signature ability (spells: zpaks/zep-legacy/dbc/[F-149H]_spell.sql).
-- The rank chain makes a pet drop the lower rank when it learns the next one at pet level 16/32/48/64/80.
DELETE FROM `spell_ranks` WHERE `first_spell_id` = 901075;
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
  (901075, 901075, 1), (901075, 901076, 2), (901075, 901077, 3),
  (901075, 901078, 4), (901075, 901079, 5), (901075, 901080, 6);

-- Coefficient of Lightning Breath 24844. The core uses the first rank's row for every rank.
DELETE FROM `spell_bonus_data` WHERE `entry` BETWEEN 901075 AND 901080;
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
  (901075, 0.333, 0, 0, 0, 'Pet Skills - Storm Chain');

-- Stock group 1059 "Attack Speed Debuffs" (Thunder Clap, Frost Fever, Infected Wounds...): only the strongest slow counts.
-- First rank only, the core adds the others.
DELETE FROM `spell_group` WHERE `id` = 1059 AND `spell_id` = 901075;
INSERT INTO `spell_group` (`id`, `spell_id`) VALUES (1059, 901075);
