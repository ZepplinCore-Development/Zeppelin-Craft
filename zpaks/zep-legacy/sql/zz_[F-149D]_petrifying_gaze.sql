-- ACF-149D Petrifying Gaze 901013-901018, the Basilisk pet's signature ability (spells: zpaks/zep-legacy/dbc/[F-149D]_spell.sql).
-- The rank chain makes a pet drop the lower rank when it learns the next one at pet level 16/32/48/64/80.
DELETE FROM `spell_ranks` WHERE `first_spell_id` = 901013;
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
  (901013, 901013, 1), (901013, 901014, 2), (901013, 901015, 3),
  (901013, 901016, 4), (901013, 901017, 5), (901013, 901018, 6);

-- Coefficient of Lightning Breath 24844. The core uses the first rank's row for every rank.
DELETE FROM `spell_bonus_data` WHERE `entry` BETWEEN 901013 AND 901019;
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
  (901013, 0.333, 0, 0, 0, 'Pet Skills - Petrifying Gaze');
