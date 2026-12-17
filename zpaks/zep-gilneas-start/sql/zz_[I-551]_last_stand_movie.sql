-- ACI-551 / ACF-242: 14222 Last Stand -> the worgen movie -> the Duskhaven stocks.
--
-- Retail (4.3.4 donor): rewarding 14222 makes Crowley 35566 cast 93477 "Play Movie" (learn 94293 +
-- effect PLAY_MOVIE movie 21, the worgen cinematic) and then 72799 "Last Stand Complete" (teleport to
-- Duskhaven, bind there, Darkflight, racials). The generator now plays the movie itself: Crowley's
-- generated chain carries a SMART_ACTION_PLAY_MOVIE 21 row right after the 93477 cast (smartai.py,
-- ACI-551). Movie 21's files and DBC rows ship in zep-cinematics ([I-551]_movie*.sql, Worgen_1280/1024.avi).
--
-- The teleport lands the player in Duskhaven while the 101 s movie is still playing: spell_area 68630
-- puts them in the stocks and 69123 summons their Krennan 36331, whose JUST_SUMMONED row started the
-- ~34 s Krennan/Genn/Godfrey scene at once - so it played out behind the movie and the player woke to
-- an empty scene. Krennan now waits for the movie:
--   * id 0/3  JUST_SUMMONED      -> event phase 1, timed event 2 in 110 s (fallback: no movie to wait
--                                    for, e.g. a relog in the stocks, or the client never reports the end);
--   * id 4/5/6 MOVIE_COMPLETED 21 (phase 1) -> drop the fallback, phase 2, run the scene (fires on skip too);
--   * id 7     TIMED_EVENT 2 (phase 1)      -> phase 2, run the scene (row 6).
-- Phase 2 makes the scene run once: a later movie completion near this Krennan (another player) is ignored.
-- Known limit: MOVIE_COMPLETED reaches every creature within 150 yd of the player, so a second player
-- finishing the movie while this Krennan still waits would start this one's scene early.
-- Donor row 0 (JUST_SUMMONED -> actionlist) is dropped in the generator (cli/data/gilneas/fixtures/
-- smartai_exclude.json rows) so this file is its only owner. Row 2 (generated) is left alone.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36331 AND id IN (0, 3, 4, 5, 6, 7);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36331, 0, 0, 3, 54, 0, 100, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - Just summoned - Phase 1: wait for the worgen movie (I-551)'),
  (36331, 0, 3, 0, 61, 0, 100, 0, 0, 0, 0, 0, 67, 2, 110000, 110000, 0, 0, 100, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - Linked - Fallback timer 110 s for the stocks scene (I-551)'),
  (36331, 0, 4, 5, 113, 1, 100, 0, 21, 0, 0, 0, 74, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - Worgen movie 21 completed - Drop the fallback timer (I-551)'),
  (36331, 0, 5, 6, 61, 0, 100, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - Linked - Phase 2: scene started (I-551)'),
  (36331, 0, 6, 0, 61, 0, 100, 0, 0, 0, 0, 0, 80, 3633100, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - Linked - Run the stocks scene (I-551)'),
  (36331, 0, 7, 6, 59, 1, 100, 0, 2, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - Fallback timer - Phase 2, start the scene without the movie (I-551)');
