-- ACI-499: 14465 To Greymane Manor - "Speak to Queen Mia Greymane inside Greymane Manor"
-- (giver Gwen Armstead 36452 in Duskhaven, ender Queen Mia Greymane 36606 at the manor).
--
-- Donor (Neltharion DB + gilneas.cpp npc_swift_mountain_horse_worgen, reference only):
--   Gwen SAI: ACCEPTED_QUEST 14465 -> (151235, a Neltharion-only spell with no effects) -> link
--   69255 Summon Swift Mountain Horse on the player -> link 82892 bind to Greymane Manor -> close
--   gossip. 69255 = SUMMON 36741 with SummonProperties 827 (control 4 = vehicle): AC seats the
--   caster on the summon by itself (Ride Vehicle Hardcoded 46598; the effect value 69254+1 drift
--   names no CONTROL_VEHICLE spell, so 69254 Carriage Ride and its Cata phase aura 261 / 32768
--   are never cast). The horse's C++ ran MoveSmoothPath(ToGreymaneManorPath, 14 points) when the
--   player boarded, opened the nearest Gilneas Gate 2 196401 at points 3 and 11
--   (UseDoorOrButton 3 s), unseated the player at point 13 inside the manor grounds and despawned
--   1 s after the player left.
--
-- Why nothing happened here: the generator dropped Gwen's head row 0 (spell 151235 unported), so
--   rows 1-3 (event 61 LINK) had no head and never ran - no horse, and both gates (Duskhaven
--   -1817.8 2333.4 = guid 7500095 phase 4; manor -1681.8 2507.6 = guid 7500094 phase 15) stay
--   closed, so the manor cannot be reached on foot.
--
-- Port (SmartAI + data, no C++):
--   36452 AUTO row 1 (INVOKER_CAST 69255) is promoted to the head: ACCEPTED_QUEST 14465. The rest
--     of the donor chain (row 2 bind 82892, row 3 close gossip) follows. Rows 1 and 2 cast
--     triggered (castFlags 2): untriggered, both casts came back SMSG_CAST_FAILED at quest accept
--     (Track A), while the same 69255 cast by the player from a spell slot summoned the horse.
--   36741 Swift Mountain Horse: SmartAI. Seat 6366 is CAN_CONTROL, so the rider charms the horse
--     and every row carries event_flags 0x200 WHILE_CHARMED.
--     PASSENGER_BOARDED -> actionlist 3674100: active, open BOTH 196401 gates in 400 yd
--     (target 13; both sit in the horse's grid, the phase-4 Duskhaven gate and the phase-15 manor
--     gate), run waypoint_data 367410 (donor ToGreymaneManorPath, about 390 yd, ~40 s), then
--     TIMED, 42 s after boarding (the road ends at ~40.5 s): close both gates, rider
--     EXIT_VEHICLE, despawn (gates first: PASSENGER_REMOVED despawns the horse and ends its
--     actionlist).
--     Why timed: while a player rides a CAN_CONTROL seat the horse's AI is PossessedAI
--     (Unit::UpdateCharmAI), so WaypointReached / PathEndReached never reach SmartAI -
--     WAYPOINT_REACHED (40) and WAYPOINT_ENDED (109) never fire for a ridden vehicle, flags 0x200
--     or not (Track A probe rows on points 5/13/14: none fired). In Track A the ridden horse then
--     runs straight back toward point 1 from ~41 s (a waypoint delay on point 14 did not hold it),
--     so the drop must come right at the road's end, inside the manor gate (window ~38-45 s).
--     Track B (real client, 2026-12-18): accept from Gwen -> seated, both gates open as the horse
--     passes, set down at -1664.2 2525.5 z 98.0 (ground, area 4817) with no return leg.
--     PASSENGER_REMOVED -> despawn 1 s (donor).
--   The gates are left open for the ride only (donor closed them 3 s after the horse passed);
--   Gilneas Gate 1 196399 (phases 1+2) at the Duskhaven spot is a different entry and untouched.
-- A player who took 14465 before this fix has no horse: abandon and take it again from Gwen.

UPDATE smart_scripts SET event_type = 19, event_param1 = 14465, action_param2 = 2,
  comment = 'Gwen Armstead - On quest 14465 To Greymane Manor accepted - Player casts Summon Swift Mountain Horse, triggered (head; donor head 151235 is Neltharion-only)'
  WHERE entryorguid = 36452 AND source_type = 0 AND id = 1;
UPDATE smart_scripts SET action_param2 = 2 WHERE entryorguid = 36452 AND source_type = 0 AND id = 2;

UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 36741;

DELETE FROM waypoint_data WHERE id = 367410;
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(367410, 1, -1896.22, 2256.22, 42.323, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 2, -1864.83, 2287.13, 42.120, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 3, -1853.79, 2302.15, 42.000, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 4, -1834.93, 2319.85, 38.337, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 5, -1812.57, 2337.53, 36.049, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 6, -1785.99, 2366.07, 39.262, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 7, -1779.09, 2416.93, 53.621, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 8, -1770.65, 2448.44, 62.412, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 9, -1751.91, 2463.09, 69.749, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 10, -1713.10, 2466.28, 82.205, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 11, -1703.41, 2474.40, 87.121, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 12, -1693.22, 2491.53, 94.415, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 13, -1687.36, 2499.74, 96.885, NULL, 0, 0, 1, 1, 0, 100, 0),
(367410, 14, -1668.25, 2519.52, 97.924, NULL, 0, 0, 1, 1, 0, 100, 0);

DELETE FROM smart_scripts WHERE entryorguid = 36741 AND source_type = 0;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(36741, 0, 0, 0, 27, 0, 100, 512, 0, 0, 0, 0, 80, 3674100, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Swift Mountain Horse - On passenger boarded - Run actionlist (open the gates, ride to Greymane Manor)'),
(36741, 0, 2, 0, 28, 0, 100, 512, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Swift Mountain Horse - On passenger removed - Despawn in 1 s');

DELETE FROM smart_scripts WHERE entryorguid IN (3674100, 3674101) AND source_type = 9;  -- 3674101 = retired ENDED list
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(3674100, 9, 0, 0, 0, 0, 100, 512, 0, 0, 0, 0, 48, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Swift Mountain Horse - Actionlist - Set active (keep the road loaded)'),
(3674100, 9, 1, 0, 0, 0, 100, 512, 0, 0, 0, 0, 118, 0, 0, 0, 0, 0, 0, 13, 196401, 0, 400, 0, 0, 0, 0, 0, 'Swift Mountain Horse - Actionlist - Open both Gilneas Gate 2 196401 (Duskhaven + manor)'),
(3674100, 9, 2, 0, 0, 0, 100, 512, 1000, 1000, 0, 0, 232, 367410, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Swift Mountain Horse - Actionlist - After 1 s run road 367410 to Greymane Manor'),
(3674100, 9, 3, 0, 0, 0, 100, 512, 41000, 41000, 0, 0, 118, 1, 0, 0, 0, 0, 0, 13, 196401, 0, 400, 0, 0, 0, 0, 0, 'Swift Mountain Horse - Actionlist - 42 s after boarding (the road ends at ~40.5 s): close the gates'),
(3674100, 9, 4, 0, 0, 0, 100, 512, 0, 0, 0, 0, 203, 0, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Swift Mountain Horse - Actionlist - The rider leaves the horse inside the manor grounds'),
(3674100, 9, 5, 0, 0, 0, 100, 512, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Swift Mountain Horse - Actionlist - Despawn in 1 s');
