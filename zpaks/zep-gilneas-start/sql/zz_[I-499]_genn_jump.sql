-- [I-499] 24904 The Battle for Gilneas City - King Genn Greymane 38470 charges Sylvanas
--
-- Genn 38470 (phase 1024, Light's Dawn Cathedral square) carries the generated donor rows
-- (zz_[AUTO,F-242]_65_smart_scripts.sql):
--   id 1  DATA_SET 0 1 -> run to the one point of path 3847000, link 30 -> talk 0 "SYLVANAS!!"
--   id 28 on arrival -> JUMP_TO_POS beside Sylvanas 38469 (-1679.88, 1613.69, 20.49),
--         link 29 -> talk 1 "LIAM!! NO!!!"
-- ACI-531: a ONE-point WP_START ends ~4 yd into the run in AC (pathfound MoveTo, every smooth
-- node informs), so the generator turns id 1 into SET_REACT_STATE 2 -> 100 SET_RUN -> 101
-- MOVE_TO_POS point 3847000, and id 28 into MOVEMENTINFORM 8/3847000. Id 31 below keys on the
-- same arrival (it was ESCORT_ENDED 3847000, which no longer fires).
-- Neither the donor SAI nor Neltharion gilneas.cpp ever sends that DATA_SET.
--
-- The trigger is Sylvanas 38469's row id 11, player within 50 yd (zz_[I-544]_battle_showdown.sql).
-- Genn takes the DATA_SET once per spawn (flags 257 = NOT_REPEATABLE + DONT_RESET on ids 0, 1, 32
-- and 33), so a repeat during the scene cannot restart the charge or the militia wave.
-- This file keeps only Genn's own reset:
--   * Genn 38470 id 31: 45 s after the leap (the showdown, ACI-544, runs ~36 s) he despawns, and he respawns at his post 30 s
--     later. He is a shared spawn, so this resets the scene for the next player.
--   * Genn 38470 id 32: on the same DATA_SET 0 1 he goes passive for the charge. Without it the
--     Soultethered Banshees 38473 round Sylvanas pulled him into combat mid-leap and combat
--     movement replaced the jump: he landed ~10 yd short (live test 2026-12-16). Row 1's
--     chain sets react state 2 (aggressive, the donor WP_START's action_param6); id 32 runs after it. The respawn
--     after id 31 re-initializes his react state.
--
--   * Genn 38470 id 33: on the same DATA_SET he becomes an active object. His post is 90 yd from
--     Sylvanas, so a player arriving from the far side can be too far away for his cell to update.
--   * Genn 38470 id 34: on the same DATA_SET evade is disabled. He is passive, and a passive creature
--     evades home (90 yd) as soon as its combat ends.
--   * Genn 38470 id 28 (generated leap): lands 3.2 yd in front of Sylvanas for the sword fight.
--     Her shadow burst then throws him back to 17 yd (staging in the I-544 file).
--   * Genn 38470 id 35 / 36: data 2 1 = the sword fight, data 3 1 = he runs to the fallen Liam
--     (lists 3847001 / 3847002 in the I-544 file).
--   * Genn 38470 id 0: on DATA_SET 0 1, before anything else, despawn every Gilnean Militia
--     382210 within 250 yd (target 11 CREATURE_DISTANCE: entry, maxDist in target_param2). Rows run
--     in id order and the 26 militia summons hang off row 1's link chain, so id 0 clears the old
--     wave before the new one comes. Without it a re-trigger while the first wave lived (300 s
--     summons) stacked a second wave: 26 -> 50 militia (2026-12-18). Donor rows start at id 1.
-- Retired attempts, deleted here so the DB matches:
--   * 3855300 id 7 (Krennan's battle-skip actionlist, SET_DATA after the teleport): never runs,
--     because Krennan's cell stops updating once the player has been teleported away.
--   * Sylvanas 38469 id 5 (OOC_LOS) and id 6 (AGGRO), with conditions 22/6 and 22/7: she is
--     hostile and engaged as soon as the player nears her, so neither event fired.
--   * Genn 38470 id 29 (generated LINK of the leap, was talk 1 "LIAM!! NO!!!" on landing, before
--     Liam was even there): now SET_DATA 1 1 on Sylvanas 38469, which starts her showdown
--     (zz_[I-544]_battle_showdown.sql). Liam's arrow makes Genn yell "LIAM!! NO!!!" from there.
-- Reload: `.reload smart_scripts` + `.reload conditions`.

DELETE FROM `smart_scripts` WHERE (`entryorguid` = 3855300 AND `source_type` = 9 AND `id` = 7)
                               OR (`entryorguid` = 38469 AND `source_type` = 0 AND `id` IN (5, 6))
                               OR (`entryorguid` = 38470 AND `source_type` = 0 AND `id` IN (0, 31, 32, 33, 34, 35, 36));
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (38470, 0, 0, 0, 38, 0, 100, 257, 0, 1, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 11, 382210, 250, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - charge starts: despawn the previous militia wave first (one wave at a time, I-499)'),
  (38470, 0, 31, 0, 34, 0, 100, 0, 8, 3847000, 0, 0, 0, 41, 45000, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - after the leap: despawn 45 s (the I-544 showdown runs ~36 s), respawn 30 s (reset the scene) (I-499)'),
  (38470, 0, 32, 0, 38, 0, 100, 257, 0, 1, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - charge starts: passive, so the banshees cannot pull him out of the leap (I-499)'),
  (38470, 0, 33, 0, 38, 0, 100, 257, 0, 1, 0, 0, 0, 48, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - charge starts: active object, so he runs even with the player far from his post (I-544)'),
  (38470, 0, 34, 0, 38, 0, 100, 257, 0, 1, 0, 0, 0, 117, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - charge starts: no evade, so he cannot run home out of the scene (I-544)'),
  (38470, 0, 35, 0, 38, 0, 100, 0, 2, 1, 0, 0, 0, 80, 3847001, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - data 2 1: sword fight with Sylvanas (I-544)'),
  (38470, 0, 36, 0, 38, 0, 100, 0, 3, 1, 0, 0, 0, 80, 3847002, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - data 3 1: runs to the fallen Liam (I-544)');

DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 22 AND `SourceGroup` IN (6, 7) AND `SourceEntry` = 38469 AND `SourceId` = 0;

-- ACI-544: the leap starts Sylvanas's showdown instead of the early "LIAM!! NO!!!".
UPDATE `smart_scripts` SET `action_type` = 45, `action_param1` = 1, `action_param2` = 1, `target_type` = 19, `target_param1` = 38469, `target_param2` = 100, `comment` = 'King Genn Greymane - landed beside Sylvanas: start her showdown (data 1 1, I-544)' WHERE `entryorguid` = 38470 AND `source_type` = 0 AND `id` = 29;

-- ACI-544: the leap ends 3.2 yd in front of Sylvanas, in sword reach.
UPDATE `smart_scripts` SET `target_x` = -1680.95, `target_y` = 1613.18, `comment` = 'King Genn Greymane - leaps at Sylvanas, lands in sword reach (I-544)' WHERE `entryorguid` = 38470 AND `source_type` = 0 AND `id` = 28;

-- ACI-544: the generated charge row runs once per spawn (see the header).
UPDATE `smart_scripts` SET `event_flags` = 257 WHERE `entryorguid` = 38470 AND `source_type` = 0 AND `id` = 1;
