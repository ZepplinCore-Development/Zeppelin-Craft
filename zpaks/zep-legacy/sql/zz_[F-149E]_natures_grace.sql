-- ACF-149E Nature's Grace 901081-901086, the Stag pet's signature ability (spells: zpaks/zep-legacy/dbc/[F-149E]_spell.sql).
-- The rank chain makes a pet drop the lower rank when it learns the next one at pet level 16/32/48/64/80.
DELETE FROM `spell_ranks` WHERE `first_spell_id` = 901081;
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
  (901081, 901081, 1), (901081, 901082, 2), (901081, 901083, 3),
  (901081, 901084, 4), (901081, 901085, 5), (901081, 901086, 6);

-- No scaling: the heal is a share of maximum health. The core uses the first rank's row for every rank.
DELETE FROM `spell_bonus_data` WHERE `entry` BETWEEN 901081 AND 901087;
INSERT INTO `spell_bonus_data` (`entry`, `direct_bonus`, `dot_bonus`, `ap_bonus`, `ap_dot_bonus`, `comments`) VALUES
  (901081, 0, 0, 0, 0, 'Pet Skills - Nature''s Grace');
