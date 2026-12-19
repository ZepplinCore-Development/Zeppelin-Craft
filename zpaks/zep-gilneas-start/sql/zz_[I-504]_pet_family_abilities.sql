-- ACI-504 Dog / Fox signature pet abilities (DBC side: zpaks/zep-gilneas-start/dbc/[I-504]_spell.sql,
-- [I-504]_skillline.sql, [I-504]_skilllineability.sql).
--   Lock Jaw 901001-901006 (Dog, skill line 901) = Pin's numbers; Tailspin 901007-901012 (Fox, 902).
-- spell_ranks makes a pet drop the lower rank when it learns the next one at pet level 16/32/48/64/80.
-- spell_bonus_data mirrors the source abilities: Lock Jaw = Pin (50245..), Tailspin = Claw (16827).

DELETE FROM spell_ranks WHERE first_spell_id IN (901001, 901007);
INSERT INTO spell_ranks (first_spell_id, spell_id, `rank`) VALUES
  (901001, 901001, 1), (901001, 901002, 2), (901001, 901003, 3),
  (901001, 901004, 4), (901001, 901005, 5), (901001, 901006, 6),
  (901007, 901007, 1), (901007, 901008, 2), (901007, 901009, 3),
  (901007, 901010, 4), (901007, 901011, 5), (901007, 901012, 6);

DELETE FROM spell_bonus_data WHERE entry BETWEEN 901001 AND 901012;
INSERT INTO spell_bonus_data (entry, direct_bonus, dot_bonus, ap_bonus, ap_dot_bonus, comments) VALUES
  (901001, 0.333, 0, 0, 0, 'Pet Skills - Lock Jaw (Rank 1)'),
  (901002, 0.333, 0, 0, 0, 'Pet Skills - Lock Jaw (Rank 2)'),
  (901003, 0.333, 0, 0, 0, 'Pet Skills - Lock Jaw (Rank 3)'),
  (901004, 0.333, 0, 0, 0, 'Pet Skills - Lock Jaw (Rank 4)'),
  (901005, 0.333, 0, 0, 0, 'Pet Skills - Lock Jaw (Rank 5)'),
  (901006, 0.333, 0, 0, 0, 'Pet Skills - Lock Jaw (Rank 6)'),
  (901007, 0.119658, 0, 0.07, 0, 'Pet Skills - Tailspin (Rank 1)'),
  (901008, 0.119658, 0, 0.07, 0, 'Pet Skills - Tailspin (Rank 2)'),
  (901009, 0.119658, 0, 0.07, 0, 'Pet Skills - Tailspin (Rank 3)'),
  (901010, 0.119658, 0, 0.07, 0, 'Pet Skills - Tailspin (Rank 4)'),
  (901011, 0.119658, 0, 0.07, 0, 'Pet Skills - Tailspin (Rank 5)'),
  (901012, 0.119658, 0, 0.07, 0, 'Pet Skills - Tailspin (Rank 6)');
