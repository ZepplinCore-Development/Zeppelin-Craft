-- ACI-532 (ACF-242 Gilneas): quest 24677 "Flank the Forsaken" - the Stout Mountain Horse ride.
-- File tag is [I-499] (the Gilneas chain issue) as the task asked; the content is tracked in ACI-532.
--
-- Chain: Lord Hewell 38764 gossip 530028 (condition: 24677 in the log, see ACI-532 2026-12-27 below)
-- -> KILL_CREDIT 38764, close gossip, the player casts 72772 Summon Stout Mountain Horse
-- -> 38765 with SummonProperties 161 (control 4 = vehicle): AC seats the caster in vehicle 542,
-- seat 6366 (flags 0x4000880B: CAN_CONTROL, no CAN_ENTER_OR_EXIT).
--
-- The ride was donor C++ (Neltharion gilneas.cpp:1670 npc_stout_mountain_horse_worgen, reference
-- only; the Neltharion/TC DB has no smart_scripts for 38765), so the horse came over with no AI and
-- stood still under the rider. Donor behaviour: on summon passive + rooted; 2 s after the player
-- boards, MoveSmoothPath StoutHorsePath (47 points, run speed) from Hewell's yard down to the Livery
-- Outpost; at the last point the player exits and the horse despawns; it also despawns when the
-- rider gets off.
--
-- Port = the ACI-499 charmed-vehicle rail (24920 bat, zz_[I-499]_slowing_the_inevitable.sql), not
-- the clear-CAN_CONTROL recipe: seat 6366 keeps the donor CAN_CONTROL, so no VehicleSeat.dbc /
-- PATCH-Z change and no restart. The rider charms the horse, so:
--   * every row carries event_flags 0x200 WHILE_CHARMED (SmartScript skips a charmed creature's
--     events without it);
--   * the path is `waypoint_data` 387650 (donor array verbatim; map 654 -> map 0 is offset 0)
--     driven by WAYPOINT_START 232 (pathSource 0); WaypointMovementGenerator keeps running while
--     the player charms the vehicle. `.reload waypoint_data` works live.
-- move_type 1 = run (the donor spline set no walk flag), smoothTransition 1 = one curve through
-- the points like MoveSmoothPath. The last point is 16 yd from Lorna Crowley 37783, the ender.
--
-- ACI-532 2026-12-24: the donor's 2 s wait before the path left the rider steering the unrooted
-- horse on the CAN_CONTROL seat for ~3 s. Now the horse is rooted on summon (link 0 -> 5) and the
-- boarding actionlist unroots and starts the path on the same tick, so there is no window.
--
-- ACI-532 2026-12-27: the kill credit is shared with the group (SAI action 33), so one player's
-- click completed the quest for the whole party, and the generated condition (24677 INCOMPLETE) hid
-- the option from everybody who had no horse yet. The option now stays while the quest is in the log,
-- incomplete OR complete, until it is turned in; a rider who lost the horse can also ask again.
-- Hewell's generated actionlist 3876400 is replaced by linked rows: an actionlist holds one invoker
-- and restarts on the next click, so two players clicking together could cost one of them the horse.

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 15 AND SourceGroup = 530028;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(15, 530028, 0, 0, 0, 9, 0, 24677, 0, 0, 0, 0, 0, '', 'Lord Hewell - I need a horse - Flank the Forsaken incomplete'),
(15, 530028, 0, 0, 1, 28, 0, 24677, 0, 0, 0, 0, 0, '', 'Lord Hewell - I need a horse - OR Flank the Forsaken complete, not turned in');

DELETE FROM smart_scripts WHERE (entryorguid = 38764 AND source_type = 0) OR (entryorguid = 3876400 AND source_type = 9);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (38764, 0, 0, 1, 62, 0, 100, 0, 530028, 0, 0, 0, 33, 38764, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Lord Hewell - On gossip I need a horse - Quest credit'),
  (38764, 0, 1, 2, 61, 0, 100, 0, 0, 0, 0, 0, 72, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Lord Hewell - Linked - Close gossip'),
  (38764, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 134, 72772, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Lord Hewell - Linked - Player casts Summon Stout Mountain Horse');

UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 38765;

DELETE FROM waypoint_data WHERE id = 387650;
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(387650, 1, -2046.12, 965.653, 70.0887, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 2, -2053.73, 950.248, 70.0129, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 3, -2040.40, 942.245, 69.2100, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 4, -2020.79, 938.066, 64.9307, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 5, -1999.42, 917.552, 58.2501, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 6, -1992.78, 892.795, 57.6433, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 7, -1985.82, 878.691, 61.4835, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 8, -1969.01, 861.442, 64.4005, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 9, -1955.01, 857.739, 64.3161, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 10, -1926.32, 859.228, 71.4603, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 11, -1896.65, 864.117, 79.8834, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 12, -1886.11, 871.402, 81.8399, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 13, -1877.00, 889.214, 81.6814, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 14, -1876.55, 914.794, 79.1436, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 15, -1879.19, 941.853, 78.2550, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 16, -1881.50, 963.152, 77.0640, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 17, -1885.96, 983.033, 75.7762, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 18, -1876.37, 1036.56, 63.5033, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 19, -1867.14, 1049.39, 60.4200, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 20, -1853.79, 1068.01, 55.1499, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 21, -1843.57, 1136.95, 38.0490, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 22, -1860.09, 1200.80, 25.1542, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 23, -1857.65, 1220.08, 22.5519, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 24, -1851.63, 1221.75, 21.9952, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 25, -1843.69, 1214.65, 21.1310, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 26, -1829.40, 1201.71, 19.5830, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 27, -1809.21, 1183.08, 20.1528, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 28, -1793.25, 1174.40, 21.0935, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 29, -1773.27, 1166.81, 23.0610, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 30, -1752.11, 1161.13, 26.2432, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 31, -1724.49, 1148.41, 26.9646, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 32, -1693.31, 1138.23, 25.7202, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 33, -1647.66, 1111.29, 28.7171, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 34, -1631.86, 1110.57, 29.1591, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 35, -1607.29, 1112.48, 29.9700, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 36, -1592.14, 1117.40, 30.1835, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 37, -1541.07, 1118.50, 30.2189, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 38, -1506.51, 1089.02, 28.9787, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 39, -1481.15, 1080.78, 29.5806, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 40, -1424.15, 1083.04, 28.8977, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 41, -1399.60, 1091.21, 29.6781, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 42, -1369.91, 1111.53, 30.6228, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 43, -1337.12, 1120.90, 34.6645, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 44, -1314.00, 1126.99, 37.3011, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 45, -1337.13, 1154.12, 35.7425, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 46, -1362.07, 1184.01, 34.9061, NULL, 0, 0, 1, 1, 0, 100, 0),
(387650, 47, -1369.61, 1193.97, 35.4457, NULL, 0, 0, 1, 1, 0, 100, 0);

DELETE FROM smart_scripts WHERE entryorguid = 38765 AND source_type = 0;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (38765, 0, 0, 5, 54, 0, 100, 512, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - On summoned - Passive (a ride, not a fighter)'),
  (38765, 0, 5, 0, 61, 0, 100, 512, 0, 0, 0, 0, 103, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - Linked - Root (donor: the rider never steers the horse)'),
  (38765, 0, 1, 0, 27, 0, 100, 512, 0, 0, 0, 0, 80, 3876500, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - On passenger boarded - Run actionlist (ride to the Livery Outpost)'),
  (38765, 0, 2, 0, 109, 0, 100, 512, 0, 387650, 0, 0, 203, 0, 0, 0, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - On path 387650 ended (Livery Outpost) - Rider exits vehicle'),
  (38765, 0, 3, 0, 28, 0, 100, 512, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - On passenger removed - Despawn');

-- Actionlist: event_param1/2 = delay before the row. The 300 s despawn is a stall net (never strand
-- a rider; the whole run is about 2 min); the earliest armed despawn wins.
DELETE FROM smart_scripts WHERE entryorguid = 3876500 AND source_type = 9;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3876500, 9, 0, 0, 0, 0, 100, 512, 0, 0, 0, 0, 103, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - Actionlist - Unroot (the spline follows at once)'),
  (3876500, 9, 1, 0, 0, 0, 100, 512, 0, 0, 0, 0, 232, 387650, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - Actionlist - Start path 387650 at once (ACI-532: no free-steer window)'),
  (3876500, 9, 2, 0, 0, 0, 100, 512, 0, 0, 0, 0, 41, 300000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Stout Mountain Horse - Actionlist - Stall net despawn');
