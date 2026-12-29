-- [I-544] 24904 The Battle for Gilneas City - Genn's Gilnean Militia fight the Forsaken beside the showdown
--
-- King Genn Greymane 38470 summons 26 Gilnean Militia 382210 at his post when he charges. The donor
-- sent them all to one point beside Sylvanas. Only 2-4 Forsaken Infantry stand near it, so the
-- militia killed those and her three banshees within 30 s, ran through the showdown on the way, and
-- then stood still for the rest of their 300 s (Justin 2026-12-27).
--
-- Now both armies meet around (-1722, 1628): 45 yd in front of Sylvanas, behind the spot Genn is
-- thrown back to, in view from everywhere in the square and clear of the scene.
--   * 4 s after the charge 14 Forsaken Infantry 38192 run in, 7 from the west and 7 from the north of
--     the square. Not sooner: they would catch the running Genn, and the militia would follow the
--     fight into the scene. Not more: the 26 militia need about 60 s for 14, as long as the scene lasts.
--   * The militia attack on sight, and the ones without an enemy pick a random infantry within
--     35 yd every 1-2.5 s. 35 yd keeps them away from Sylvanas's banshees.
--   * 62 s after the charge (scene over, Genn gone) they strike down whoever still fights them,
--     cheer, run back to Genn's post and despawn there.
-- Traps: a creature leashes to its home, so both sides get the battle line as home (the militia then
--   where each fight starts, or they would all stack on one point between fights). OnReset at every
--   evade zeroes the SAI phase, hence SET_EVENT_FLAG_RESET 0 first.
-- Prince Liam's squad for the player (rows 10-13, summoner is a player) is not touched: row 0 keeps
--   its condition 22/1 (summoner is not a player), and phase 1 is set only from there.
-- The 38192 rows run on summoned infantry only (JUST_SUMMONED). The generated row 382210 id 0 is in smartai_exclude.
-- Reload: `.reload smart_scripts`; Genn takes the new rows at his next respawn.

DELETE FROM `smart_scripts` WHERE (`entryorguid` = 382210 AND `source_type` = 0 AND `id` IN (0, 14, 15))
                               OR (`entryorguid` = 3822110 AND `source_type` = 9)
                               OR (`entryorguid` = 38192 AND `source_type` = 0 AND `id` IN (2, 3, 4))
                               OR (`entryorguid` = 38470 AND `source_type` = 0 AND `id` IN (37, 38, 39));
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (382210, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 80, 3822110, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - summoned by Genn (condition 22/1) - charge, fight, leave (I-544)'),
  (382210, 0, 14, 0, 4, 1, 100, 0, 0, 0, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - Genn''s wave - home is where the fight starts, so they do not stack up between fights (I-544)'),
  (382210, 0, 15, 0, 1, 1, 100, 0, 1000, 2500, 1000, 2500, 0, 49, 0, 0, 0, 0, 0, 0, 11, 38192, 35, 1, 0, 0, 0, 0, 0, 'Gilnean Militia - Genn''s wave - no enemy: attacks a random Forsaken Infantry 38192 within 35 yd (I-544)'),
  (3822110, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 211, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - keeps the script phase through every evade'),
  (3822110, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - phase 1: rows 14 and 15'),
  (3822110, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - run'),
  (3822110, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -1722, 1628, 20.6, 5.6, 'Gilnean Militia - home is the battle line (leash)'),
  (3822110, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 69, 1, 0, 0, 0, 0, 0, 202, 12, 1, 0, 0, -1722, 1628, 20.6, 0, 'Gilnean Militia - charges to the battle line'),
  (3822110, 9, 5, 0, 0, 0, 100, 0, 62000, 62000, 0, 0, 0, 51, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - the square is won: strikes down whoever still fights it (threat list)'),
  (3822110, 9, 6, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 22, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - looks for no more enemies'),
  (3822110, 9, 7, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 117, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - no evade (a passive creature evades home when its combat ends)'),
  (3822110, 9, 8, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - passive'),
  (3822110, 9, 9, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 27, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - out of combat, or the client drops the cheer'),
  (3822110, 9, 10, 0, 0, 0, 100, 0, 800, 1800, 0, 0, 0, 5, 4, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - cheers'),
  (3822110, 9, 11, 0, 0, 0, 100, 0, 3500, 4500, 0, 0, 0, 69, 2, 0, 0, 0, 0, 0, 202, 8, 1, 0, 0, -1790, 1700, 22.2, 0, 'Gilnean Militia - runs back past Genn''s post'),
  (3822110, 9, 12, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 41, 14000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - despawns there'),
  (38192, 0, 2, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -1722, 1628, 20.6, 2.5, 'Forsaken Infantry - summoned for the militia battle - home is the battle line (leash) (I-544)'),
  (38192, 0, 3, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Infantry - summoned for the militia battle - run (I-544)'),
  (38192, 0, 4, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 69, 1, 0, 0, 0, 0, 0, 202, 12, 1, 0, 0, -1722, 1628, 20.6, 0, 'Forsaken Infantry - summoned for the militia battle - charges to the battle line (I-544)'),
  (38470, 0, 37, 0, 38, 0, 100, 257, 0, 1, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - charge starts: phase 1, the Forsaken counter-attack below (I-544)'),
  (38470, 0, 38, 0, 60, 1, 100, 1, 4000, 4000, 0, 0, 0, 12, 38192, 2, 72000, 0, 0, 0, 202, 6, 7, 0, 0, -1775, 1600, 20.6, 0.5, 'King Genn Greymane - 4 s into his charge: 7 Forsaken Infantry run in from the west (I-544)'),
  (38470, 0, 39, 0, 60, 1, 100, 1, 4000, 4000, 0, 0, 0, 12, 38192, 2, 72000, 0, 0, 0, 202, 6, 7, 0, 0, -1700, 1690, 20.6, 4.4, 'King Genn Greymane - 4 s into his charge: 7 Forsaken Infantry run in from the north (I-544)');
