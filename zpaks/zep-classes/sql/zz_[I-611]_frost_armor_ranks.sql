-- [I-611] Mage Frost Armor: join the stock Frost Armor (168, 7300, 7301) and Ice Armor
-- (7302 ...) chains into one 9-rank chain, so each new rank replaces the previous one.
-- Names and rank text are in dbc/[F-014]_spell.sql.
DELETE FROM `spell_ranks` WHERE `spell_id` IN (168, 7300, 7301, 7302, 7320, 10219, 10220, 27124, 43008);
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
    (168, 168, 1),
    (168, 7300, 2),
    (168, 7301, 3),
    (168, 7302, 4),
    (168, 7320, 5),
    (168, 10219, 6),
    (168, 10220, 7),
    (168, 27124, 8),
    (168, 43008, 9);

-- The stock Ice Armor proc row (all ranks from 7302) is the same as the Frost Armor row -168,
-- which now covers every rank. 7302 is no longer a first rank, so the core would reject it.
DELETE FROM `spell_proc` WHERE `SpellId` = -7302;

-- Rank 4 now needs rank 3 at the mage trainer, like every other rank.
UPDATE `trainer_spell` SET `ReqAbility1` = 7301 WHERE `TrainerId` = 16 AND `SpellId` = 7302;
