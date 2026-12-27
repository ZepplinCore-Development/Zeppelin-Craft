-- [I-544] 24904 The Battle for Gilneas City - the showdown in Light's Dawn Cathedral square
--
-- Retail ending: Genn charges Sylvanas, she wails him down ("Enough!") and fires a poisoned
-- arrow at him ("Let's see how brave Gilneas gets on without its stubborn leader!"), Prince
-- Liam takes the arrow ("FATHER!!!"), Genn cries "LIAM!! NO!!!", Liam's last words, Sylvanas
-- "Such a waste ... We will meet again!" and leaves.
--
-- The donor only had an ambient loop: Sylvanas 38469 rows 1-4 (event 1, every 180 s: yell 0,
-- Banshee Queen's Wail on the players in range, Shoot on Liam 38474, yell 1) and Liam 38474
-- rows 0-1 (yell 0 + die every 180 s) on a PHASE 1 spawn (13001157). In phase 1024 the player
-- saw her two yells with nobody to shoot, and nothing ever ended (Justin 2026-12-22).
--
-- Chain now (all players, with or without Prince Liam 38218's march, catapult drivers too):
--   Sylvanas 38469 id 11: every 2 s, any player (GM off) within 50 yd -> data 0 1 on Genn 38470 ->
--   his charge + leap (zz_[I-499]_genn_jump.sql; he takes that data once per spawn, so repeats are
--   harmless) -> on landing Genn sets data 1 1 on Sylvanas -> her actionlist 3846900 below.
--   No quest condition is needed: phase 1024 is given only while 24904 is in the log.
--   Not a sight event (OOC_LOS / IC_LOS): vmaps block the view to her from much of the south, east
--   and north of the square. The first trigger was Lorna 38611's OOC_LOS, 26 yd to Sylvanas's
--   south-east: a player could stand in front of Sylvanas and nothing started.
--   Credit 38854 goes to every player within 80 yd at "Such a waste" (no effect on players
--   without 24904 in progress). Then she despawns and respawns 30 s later.
--
-- Staging, all on the line Sylvanas faces (orientation 2.443), distances from her:
--   Genn lands at 17 yd. The wail stuns him there for 30 s; its knockback does not move him,
--   because the stun roots him first.
--   Liam appears at 29 yd, 8 yd to the side, 1 s after her "Let's see how brave ...", stands 1 s,
--   then runs past Genn (18.8 yd at 8 yd/s = 2.4 s) to 12 yd: between the two, 5 yd before Genn.
--   The arrow leaves 0.5 s after he arrives. Move one of these and the others have to follow.
--   Liam must stand more than 10 yd from her: Shoot 20463 has a 5 yd minimum range and the server
--   adds 5 yd of melee reach to it (Spell::CheckRange). Closer, the shot silently fails.
--   Liam takes Genn's faction 2173: his own 2163 is neutral to Sylvanas (16), and a creature may
--   only attack a hostile one, so the server refused her Shoot and no arrow ever flew.
-- The rows are also kept out of the generator: smartai_exclude [0,38469,1..4] and
-- [0,38474,0..1], AI_NAME_PORTS 38474 (cli/commands/goblin_gen/creatures.py).
-- Needs a restart: the live Sylvanas keeps her boot copy of the rows (.reload smart_scripts
-- does not re-arm spawned creatures).

-- Donor ambient loop out; our DATA_SET row in.
DELETE FROM `smart_scripts` WHERE `entryorguid` = 38469 AND `source_type` = 0 AND `id` IN (1, 2, 3, 4, 10, 11);
DELETE FROM `smart_scripts` WHERE `entryorguid` = 38474 AND `source_type` = 0;
DELETE FROM `smart_scripts` WHERE `entryorguid` IN (3846900, 3847400, 3847401) AND `source_type` = 9;
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (38469, 0, 10, 0, 38, 0, 100, 0, 1, 1, 0, 0, 0, 80, 3846900, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - Genn landed beside her (data 1 1) - showdown (I-544)'),
  (38469, 0, 11, 0, 101, 0, 100, 0, 1, 50, 2000, 2000, 2000, 45, 0, 1, 0, 0, 0, 0, 19, 38470, 150, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - a player (phase 1024 = on 24904) within 50 yd - King Genn Greymane charges (I-544)'),
  -- Sylvanas's showdown. It starts by ending any fight: back to her spot, passive, unkillable.
  (3846900, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 42, 0, 5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - cannot be killed during the scene'),
  (3846900, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - drops any fight and returns to her spot'),
  (3846900, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - passive for the scene'),
  (3846900, 9, 3, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - "Enough!" (2.5 s: the 40 yd leap takes 2 s, and the wail would knock Genn out of the air)'),
  (3846900, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 11, 72113, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - Banshee Queen''s Wail (stun + knockback around her)'),
  (3846900, 9, 5, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - "Let''s see how brave Gilneas gets on without its stubborn leader!"'),
  (3846900, 9, 6, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 12, 38474, 3, 60000, 0, 0, 0, 8, 0, 0, 0, 0, -1695.14, 1636.58, 20.6, 5.146, 'Lady Sylvanas Windrunner - Prince Liam Greymane 38474 appears behind Genn (after the wail, so it does not hit him)'),
  (3846900, 9, 7, 0, 0, 0, 100, 0, 3900, 3900, 0, 0, 0, 11, 20463, 2, 0, 0, 0, 0, 19, 38474, 40, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - the arrow meant for Genn, Liam is in its way'),
  (3846900, 9, 8, 0, 0, 0, 100, 0, 300, 300, 0, 0, 0, 45, 0, 1, 0, 0, 0, 0, 19, 38474, 40, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - the arrow lands (12 yd at speed 40): Liam falls (his list 3847401)'),
  (3846900, 9, 9, 0, 0, 0, 100, 0, 15000, 15000, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - "Such a waste ... We will meet again!"'),
  (3846900, 9, 10, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 33, 38854, 0, 0, 0, 0, 0, 18, 80, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - credit 38854 Battle for Gilneas City to the players in the square'),
  (3846900, 9, 11, 0, 0, 0, 100, 0, 5000, 5000, 0, 0, 0, 41, 0, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - leaves; back 30 s later for the next player'),
  -- Prince Liam Greymane 38474 (summoned by the showdown only)
  (38474, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 80, 3847400, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - summoned by Sylvanas''s showdown - run in (I-544)'),
  (38474, 0, 1, 0, 38, 0, 100, 0, 0, 1, 0, 0, 0, 80, 3847401, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - hit by the arrow (data 0 1) - last words (I-544)'),
  (3847400, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - passive (the banshees must not pull him into a fight)'),
  (3847400, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 42, 0, 5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - cannot be killed before his last words'),
  (3847400, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - run'),
  (3847400, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 117, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - no evade (a passive creature evades home when its combat ends)'),
  (3847400, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 2, 2173, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - Genn''s faction, hostile to Sylvanas: she could not shoot him before'),
  (3847400, 9, 5, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "FATHER!!!"'),
  (3847400, 9, 6, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 69, 1, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -1687.25, 1619.52, 20.5, 5.585, 'Prince Liam Greymane - runs past his father, stops between him and Sylvanas'),
  (3847401, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 90, 7, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - falls (stand state dead)'),
  (3847401, 9, 1, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 19, 38470, 40, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - King Genn Greymane 38470 "LIAM!! NO!!!"'),
  (3847401, 9, 2, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "We succeeded, father ..."'),
  (3847401, 9, 3, 0, 0, 0, 100, 0, 4000, 4000, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "We took back our city ... We have ..."'),
  (3847401, 9, 4, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 37, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - dies');

-- The donor's phase-1 Liam who died on a loop in the square: gone (the showdown summons him).
DELETE FROM `creature` WHERE `guid` = 13001157 AND `id` = 38474;
DELETE FROM `creature_addon` WHERE `guid` = 13001157;
