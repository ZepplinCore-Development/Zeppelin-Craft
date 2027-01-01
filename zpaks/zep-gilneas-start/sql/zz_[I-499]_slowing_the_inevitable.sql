-- ACI-499: 24920 Slowing the Inevitable - "Use the Captured Riding Bat to destroy 6 Forsaken Catapults
-- and 40 Invading Forsaken".
--
-- Chain (all ported): click Captured Riding Bat 38615 (spellclick 56685, conditions 18 = 24920 taken)
-- -> its SAI list 3861500 has the player cast 72472 -> Captured Riding Bat 38540 (SummonProperties 161,
-- control 4: AC seats the caster) -> vehicle 641 seat 7546 (CAN_CONTROL) -> bar 72246 Iron Bomb
-- (TRIGGER_MISSILE -> 72247, 2609 dmg, conditions 13 = 38363/38364/38287) and 72849 Fly Back.
--
-- The bat 38540 ran donor C++ npc_captured_riding_bat_worgen (Neltharion gilneas.cpp): on board Flight
-- 280% (50345) and a server-driven rail - CapturedRidingBatPath (climb), CapturedRidingBatPath2 (27-point
-- loop over the catapult field, at 180% = 47433, repeated) and CapturedRidingBatPath3 (back to the roost
-- beside Genn on quest complete, then unseat + despawn). Vehicle 641 is a rail vehicle (flags 0x4002102F:
-- NO_JUMPING, no ALLOW_PITCHING), so a rider cannot fly it himself; Vehicle.dbc stays unchanged.
-- Port: the three paths as waypoint_data 385400/385401/385402 (reloadable: `.reload waypoint_data`;
-- `waypoints`/SmartWaypointMgr has no reload) driven by SAI WAYPOINT_START (232, pathSource 0).
-- WaypointMovementGenerator flies the path because the bat CanFly (creature_template_movement Flight 1).
-- Fly Back (72849, dummy) and QUEST_COMPLETED 24920 (event 112, own summoner) both start the return path.
-- Every row carries event_flags 0x200 WHILE_CHARMED: the rider's CAN_CONTROL seat charms the bat, and
-- SmartScript::ProcessEvent skips every event of a charmed creature without that flag.
-- Forsaken Catapult 38287 keeps donor unit_flags 768: Iron Bomb (72247, area at a dest) still kills
-- them - proved in fleet run gilneas-28 (6/6 catapults, one bomb each, live flags 768).
-- The empty creature_template_addon DELETE clears a trial row (spawn aura) from 2026-12-15.
-- Aura swaps ADD the next Flight aura before they REMOVE the old one: both carry aura 201 FLY, and
-- removing the last FLY aura from a creature calls MoveFall (AuraEffect::HandleAuraAllowFlight) in
-- the CONTROLLED motion slot, above the waypoint path - the bat dropped from z 54 to the river
-- (z 15) before the return path took over (Fly Back mid-loop, and the climb->loop hand-over).
-- Fly Back pressed on the CLIMB (50345 already on, no 47433 to swap) still fell z 75 -> 50 before the
-- return climbed (24920 Track B + battrace 2026-12-16; mechanism not pinned). So the bat keeps event
-- phases - 1 climb (50345 on), 2 loop (47433 on), 3 returning - and Fly Back / QUEST_COMPLETED run
-- 3854003 (path only) in phase 1 and 3854001 (swap + path) in phase 2.
-- Ride speed (ACI-545, Justin 2027-01-01) = waypoint_data.velocity in yd/s, which overrides the Flight auras'
-- speed (they gave 30 out and back, 22 on the loop; the auras stay, they carry FLY). A smooth path flies as ONE
-- spline at the velocity of the node it starts on, so every node of a path has the same value (core cap 50):
-- 385400 way out 42, 385403 braking leg 28 (last 90 yd before the first catapults), 385401 bombing loop 15,
-- 385402 return 36. The loop starts at its first node over the Forsaken; the donor's first node is its last.
-- The braking leg starts from an actionlist, never directly from WAYPOINT_ENDED: SmartAI::PathEndReached clears
-- the stored path id right after the event, and the new path would then end without a WAYPOINT_ENDED.
-- Home from the loop = two paths (ACI-545): 385404, ONE node (the gate over the Cathedral Quarter), then 385405 from
-- there to the roost. A smooth path puts the bat's own position before node 1, and from up to 600 yd out the curve
-- shot past a node 2 that is only 29 yd further and came back (52 yd ahead, 24 yd back). A one-node path is a
-- straight flight without that. Home from the climb stays on 385402: it starts close to node 1.

UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 38540;

DELETE FROM creature_template_addon WHERE entry = 38540;

DELETE FROM waypoint_data WHERE id IN (385400, 385401, 385402, 385403, 385404, 385405);
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(385400, 1, -1672.2528, 1662.903, 23.74166, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 2, -1686.41149, 1656.935, 26.62966, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 3, -1701.35949, 1643.877, 37.25981, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 4, -1716.85986, 1616.549, 56.22752, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 5, -1686.5581, 1605.887, 63.7063, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 6, -1618.37255, 1613.739, 74.93902, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 7, -1471.39941, 1599.724, 69.68731, NULL, 42, 0, 1, 1, 0, 100, 0),
(385400, 8, -1415.45153, 1630.738, 55.19381, NULL, 42, 0, 1, 1, 0, 100, 0),
(385401, 1, -1289.1, 1749.31, 45.62, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 2, -1253.82, 1752.09, 46.92, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 3, -1196.96, 1701.26, 57.61, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 4, -1122.29, 1647.03, 66.12, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 5, -1064.9, 1663.9, 88.12, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 6, -982.171, 1647.02, 86.98, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 7, -938.282, 1651.12, 98.27, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 8, -884.466, 1668.15, 92.17, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 9, -848.068, 1655.16, 91.07, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 10, -872.21, 1527.7, 84.0, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 11, -917.297, 1494.65, 86.36, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 12, -975.228, 1521.31, 88.73, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 13, -1050.54, 1580.19, 84.41, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 14, -1119.8, 1624.44, 75.58, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 15, -1210.75, 1621.91, 68.46, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 16, -1280.1, 1557.18, 70.7, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 17, -1319.7, 1487.79, 67.61, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 18, -1254.46, 1446.86, 63.37, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 19, -1220.6, 1402.24, 61.43, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 20, -1151.38, 1403.77, 64.11, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 21, -1041.06, 1415.71, 70.7, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 22, -985.144, 1499.41, 81.11, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 23, -978.196, 1582.31, 79.93, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 24, -1041.26, 1603.94, 81.06, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 25, -1150.07, 1647.0, 63.91, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 26, -1283.51, 1640.29, 45.46, NULL, 15, 0, 1, 1, 0, 100, 0),
(385401, 27, -1338.57, 1675.73, 53.77, NULL, 15, 0, 1, 1, 0, 100, 0),
(385402, 1, -1457.12, 1643.85, 106.63, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 2, -1485.87, 1649.65, 104.73, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 3, -1533.54, 1658.16, 107.66, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 4, -1594.63, 1667.45, 91.365, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 5, -1653.68, 1679.71, 70.252, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 6, -1711.71, 1685.06, 31.08, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 7, -1712.43, 1675.55, 28.789, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 8, -1693.55, 1659.78, 23.387, NULL, 36, 0, 1, 1, 0, 100, 0),
(385402, 9, -1671.37, 1653.86, 22.686, NULL, 36, 0, 1, 1, 0, 100, 0),
(385403, 1, -1389.82, 1645.74, 54.72, NULL, 28, 0, 1, 1, 0, 100, 0),
(385403, 2, -1364.20, 1660.73, 54.24, NULL, 28, 0, 1, 1, 0, 100, 0),
(385403, 3, -1338.57, 1675.73, 53.77, NULL, 28, 0, 1, 1, 0, 100, 0),
(385404, 1, -1457.12, 1643.85, 106.63, NULL, 36, 0, 0, 1, 0, 100, 0),
(385405, 1, -1491.44, 1650.64, 105.07, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 2, -1533.54, 1658.16, 107.66, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 3, -1594.63, 1667.45, 91.365, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 4, -1653.68, 1679.71, 70.252, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 5, -1711.71, 1685.06, 31.08, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 6, -1712.43, 1675.55, 28.789, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 7, -1693.55, 1659.78, 23.387, NULL, 36, 0, 1, 1, 0, 100, 0),
(385405, 8, -1671.37, 1653.86, 22.686, NULL, 36, 0, 1, 1, 0, 100, 0);


DELETE FROM smart_scripts WHERE entryorguid = 38540 AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 0,
  link = 0,
  event_type = 27,
  event_flags = 512,
  action_type = 80,
  action_param1 = 3854000,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - On passenger boarded - Run actionlist (take off, climb path 385400)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 1,
  link = 0,
  event_type = 28,
  event_flags = 512,
  action_type = 41,
  action_param1 = 1000,
  target_type = 1,
  comment = 'Captured Riding Bat - On passenger removed - Despawn';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 2,
  link = 0,
  event_type = 109,
  event_flags = 512,
  event_param2 = 385403,
  action_type = 80,
  action_param1 = 3854002,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - On braking leg 385403 ended - Run actionlist (180% aura, bombing loop 385401)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 8,
  link = 0,
  event_phase_mask = 1,
  event_type = 109,
  event_flags = 512,
  event_param2 = 385400,
  action_type = 80,
  action_param1 = 3854004,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - (climb, phase 1) On climb path 385400 ended - Run actionlist (braking leg 385403)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 3,
  link = 0,
  event_phase_mask = 2,
  event_type = 112,
  event_flags = 512,
  event_param1 = 24920,
  event_param2 = 1,
  action_type = 80,
  action_param1 = 3854001,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - (loop, phase 2) On Slowing the Inevitable completed (own summoner) - Run actionlist (fly back)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 4,
  link = 0,
  event_phase_mask = 2,
  event_type = 8,
  event_flags = 512,
  event_param1 = 72849,
  action_type = 80,
  action_param1 = 3854001,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - (loop, phase 2) On Fly Back hit - Run actionlist (fly back)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 5,
  link = 0,
  event_type = 109,
  event_flags = 512,
  event_param2 = 385402,
  action_type = 203,
  target_type = 29,
  comment = 'Captured Riding Bat - On return path 385402 ended (roost by Genn) - Rider exits vehicle';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 6,
  link = 0,
  event_type = 112,
  event_phase_mask = 1,
  event_flags = 512,
  event_param1 = 24920,
  event_param2 = 1,
  action_type = 80,
  action_param1 = 3854003,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - (climb, phase 1) On Slowing the Inevitable completed - Run actionlist (fly back, auras kept)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 7,
  link = 0,
  event_type = 8,
  event_phase_mask = 1,
  event_flags = 512,
  event_param1 = 72849,
  action_type = 80,
  action_param1 = 3854003,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - (climb, phase 1) On Fly Back hit - Run actionlist (fly back, auras kept)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 9,
  link = 0,
  event_type = 109,
  event_flags = 512,
  event_param2 = 385404,
  action_type = 80,
  action_param1 = 3854005,
  action_param2 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - On gate leg 385404 ended - Run actionlist (home path 385405)';
INSERT INTO smart_scripts SET
  entryorguid = 38540,
  source_type = 0,
  id = 10,
  link = 0,
  event_type = 109,
  event_flags = 512,
  event_param2 = 385405,
  action_type = 203,
  target_type = 29,
  comment = 'Captured Riding Bat - On home path 385405 ended (roost by Genn) - Rider exits vehicle';

DELETE FROM smart_scripts WHERE entryorguid IN (3854000, 3854001, 3854002, 3854003, 3854004, 3854005) AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 3854000,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 75,
  action_param1 = 50345,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Add aura Flight 280%';
INSERT INTO smart_scripts SET
  entryorguid = 3854000,
  source_type = 9,
  id = 1,
  link = 0,
  event_type = 0,
  event_flags = 512,
  event_param1 = 1500,
  event_param2 = 1500,
  action_type = 232,
  action_param1 = 385400,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - After 1.5 s start climb path 385400';
INSERT INTO smart_scripts SET
  entryorguid = 3854002,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 75,
  action_param1 = 47433,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Add aura Flight 180% (before the 280% one goes: no MoveFall)';
INSERT INTO smart_scripts SET
  entryorguid = 3854002,
  source_type = 9,
  id = 1,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 28,
  action_param1 = 50345,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Remove aura Flight 280%';
INSERT INTO smart_scripts SET
  entryorguid = 3854002,
  source_type = 9,
  id = 2,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 232,
  action_param1 = 385401,
  action_param2 = 1,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Start catapult-field loop 385401 (repeat)';
INSERT INTO smart_scripts SET
  entryorguid = 3854001,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 75,
  action_param1 = 50345,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Add aura Flight 280% (before the 180% one goes: no MoveFall)';
INSERT INTO smart_scripts SET
  entryorguid = 3854001,
  source_type = 9,
  id = 1,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 28,
  action_param1 = 47433,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Remove aura Flight 180%';
INSERT INTO smart_scripts SET
  entryorguid = 3854001,
  source_type = 9,
  id = 2,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 232,
  action_param1 = 385404,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Start gate leg 385404 (home from the loop)';
INSERT INTO smart_scripts SET
  entryorguid = 3854000,
  source_type = 9,
  id = 2,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 22,
  action_param1 = 1,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Set event phase 1 (climb: Fly Back keeps the 280% aura)';
INSERT INTO smart_scripts SET
  entryorguid = 3854002,
  source_type = 9,
  id = 3,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 22,
  action_param1 = 2,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Set event phase 2 (loop: Fly Back swaps 180% -> 280%)';
INSERT INTO smart_scripts SET
  entryorguid = 3854001,
  source_type = 9,
  id = 3,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 22,
  action_param1 = 3,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Set event phase 3 (returning: no second Fly Back)';
INSERT INTO smart_scripts SET
  entryorguid = 3854003,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 232,
  action_param1 = 385402,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - (from the climb) Start return path 385402, Flight 280% already on';
INSERT INTO smart_scripts SET
  entryorguid = 3854003,
  source_type = 9,
  id = 1,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 22,
  action_param1 = 3,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Set event phase 3 (returning: no second Fly Back)';
INSERT INTO smart_scripts SET
  entryorguid = 3854004,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 232,
  action_param1 = 385403,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Start braking leg 385403';
INSERT INTO smart_scripts SET
  entryorguid = 3854005,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_flags = 512,
  action_type = 232,
  action_param1 = 385405,
  target_type = 1,
  comment = 'Captured Riding Bat - Actionlist - Start home path 385405 to the roost';
