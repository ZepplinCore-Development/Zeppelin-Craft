-- [I-611] Demon Skin: join the stock Demon Skin (687, 696) and Demon Armor (706 ...)
-- chains into one 10-rank chain, so each new rank replaces the previous one.
-- Names and rank text are in dbc/[I-611]_spell.sql.
DELETE FROM `spell_ranks` WHERE `spell_id` IN (687, 696, 706, 1086, 11733, 11734, 11735, 27260, 47793, 47889);
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
    (687, 687, 1),
    (687, 696, 2),
    (687, 706, 3),
    (687, 1086, 4),
    (687, 11733, 5),
    (687, 11734, 6),
    (687, 11735, 7),
    (687, 27260, 8),
    (687, 47793, 9),
    (687, 47889, 10);

-- Rank 3 now needs rank 2 at the warlock trainer, like every other rank.
UPDATE `trainer_spell` SET `ReqAbility1` = 696 WHERE `TrainerId` = 31 AND `SpellId` = 706;
