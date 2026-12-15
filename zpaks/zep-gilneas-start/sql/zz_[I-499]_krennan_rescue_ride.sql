-- I-499, quest 14293 "Save Krennan Aranas" (Gilneas, ACF-242): King Greymane's Horse
-- carries the player to Krennan's tree, the player uses the bar's Rescue Krennan, Krennan
-- jumps on behind and the horse rides both back to Lord Godfrey (the ender).
--
-- The donor ride was C++ (Neltharion gilneas.cpp:489 npc_king_greymanes_horse, reference
-- only) and did not come across, so the quest summoned a horse that never moved.
-- Re-authored as SmartAI per the house ride recipe (I-349 Bastia):
--   * Genn 35550 accept row (generated) casts 68221 on the player: SUMMON 35905 with
--     SummonProperties 488 (control 4 = vehicle). AC's vehicle summon makes the summoner
--     cast Ride Vehicle Hardcoded on it, so the player boards seat 5548 by itself, and
--     the horse is the player's minion (owner = player: 68228's KILL_CREDIT pays him).
--   * dbc/[I-499]_vehicleseat.sql clears CAN_CONTROL on seat 5548, or the player would
--     charm the horse and SmartAI would freeze.
--   * creatures.py AI_NAME_PORTS 35905 / 35907 -> SmartAI; _summons.py now walks summons'
--     own spells, which is what brought 35907 Krennan Aranas (saved) in at all.
--
-- Flow:
--   board (phase 1) -> path 359050 to the foot of the tree (the donor's MoveJump target is
--   the last point) -> Krennan calls "Help! Up here!", the horse whispers the bar hint ->
--   player casts 68219 Rescue Krennan (bar) -> triggers 68228: SUMMON 35907 at the nearest
--   35753 (TARGET_DEST_NEARBY_ENTRY, condition below) + KILL_CREDIT 35753 -> 35907 rides
--   the horse (second seat 5549, his own cast - section 4) -> board (phase 2) -> path 359051 back -> credit again (net),
--   Eject All Passengers 50630, despawn both.
--
-- Event phases separate the two PASSENGER_BOARDED events: phase 1 = waiting for the player,
-- 2 = waiting for Krennan, 3 = riding home. A masked row never fires in phase 0, so
-- JUST_SUMMONED (which runs before the summon's ride cast seats the player) sets phase 1.
--
-- `waypoints` (SmartWaypointMgr) has no reload: worldserver restart.

-- ============================================================
-- 1. Paths (donor arrays verbatim: map 654 -> map 0 is offset 0; every point is
--    within 0.7 yd of our heightmap)
-- ============================================================
DELETE FROM waypoints WHERE entry IN (359050, 359051);
INSERT INTO waypoints (`entry`, `pointid`, `position_x`, `position_y`, `position_z`, `point_comment`) VALUES
  (359050, 1, -1799.85, 1400.92, 19.90, 'to Krennan 1/7'),
  (359050, 2, -1793.70, 1382.46, 19.84, 'to Krennan 2/7'),
  (359050, 3, -1781.20, 1363.38, 19.79, 'to Krennan 3/7'),
  (359050, 4, -1768.12, 1352.79, 19.92, 'to Krennan 4/7'),
  (359050, 5, -1742.03, 1360.28, 19.78, 'to Krennan 5/7'),
  (359050, 6, -1722.16, 1353.59, 19.79, 'to Krennan 6/7'),
  (359050, 7, -1708.80, 1348.28, 19.78, 'to Krennan 7/7'),
  (359050, 8, -1681.62, 1346.71, 15.13, 'down to the foot of the tree (donor MoveJump)'),
  (359051, 1, -1671.19, 1341.73, 15.135, 'home 1/14'),
  (359051, 2, -1665.35, 1345.60, 15.135, 'home 2/14'),
  (359051, 3, -1663.05, 1350.47, 15.135, 'home 3/14'),
  (359051, 4, -1664.16, 1359.29, 15.135, 'home 4/14'),
  (359051, 5, -1670.72, 1362.11, 15.135, 'home 5/14'),
  (359051, 6, -1679.50, 1360.69, 15.135, 'home 6/14'),
  (359051, 7, -1692.02, 1351.74, 15.135, 'home 7/14'),
  (359051, 8, -1703.93, 1351.08, 19.755, 'home 8/14'),
  (359051, 9, -1714.48, 1351.79, 19.782, 'home 9/14'),
  (359051, 10, -1739.10, 1366.54, 20.006, 'home 10/14'),
  (359051, 11, -1760.59, 1395.22, 19.913, 'home 11/14'),
  (359051, 12, -1766.14, 1404.61, 19.807, 'home 12/14'),
  (359051, 13, -1772.10, 1417.43, 19.782, 'home 13/14'),
  (359051, 14, -1771.86, 1433.25, 19.838, 'home 14/14 - beside Lord Godfrey');

-- ============================================================
-- 2. 68228 Rescue Krennan: effect 0 is TARGET_DEST_NEARBY_ENTRY (46). With no condition
--    rows AC fails the whole cast (BAD_IMPLICIT_TARGETS), credit effect included.
-- ============================================================
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 13 AND SourceEntry = 68228;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (13, 1, 68228, 0, 0, 31, 0, 3, 35753, 0, 0, 0, 0, '', 'Rescue Krennan - summon the saved Krennan at Krennan Aranas in his tree (I-499)');

-- ============================================================
-- 2b. Rider bar: 900951 (aura 293 -> OverrideSpellData 494 -> 68219), the ACI-311 cyclone
--    mechanism. The vehicle's own bar cannot work on uncontrolled seat 5548 (proved in
--    ACF-219 Track B 2026-12-14, see ACI-499):
--    * the client fills the bar from SMSG_PET_SPELLS only while PLAYER_FARSIGHT is the
--      vehicle (wowdecomp CGPetInfo::UpdatePetTempBar); AC sets farsight only through the
--      CAN_CONTROL charm, so core I-311's PET_SPELLS arrived and nothing showed;
--    * with farsight forced (bind sight test) the bar showed, but its button goes out as
--      CMSG_PET_ACTION and AC rejects it: "HandlePetAction: Pet ... does not belong to
--      player" (the horse is not the player's charm).
--    With the override the player casts 68219 himself (CMSG_CAST_SPELL), its trigger
--    68228 still summons Krennan and pays the 35753 credit to the player.
--    Not saved to character_aura (CANNOT_BE_SAVED 0x01000000): a logout mid-ride must not
--    keep the bar (the cyclone's 900881 did).
-- ============================================================
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 13 AND SourceEntry = 46330;  -- bind-sight test row, never shipped
DELETE FROM spell_custom_attr WHERE spell_id = 900951;
INSERT INTO spell_custom_attr (`spell_id`, `attributes`) VALUES (900951, 16777216);

-- ============================================================
-- 3. King Greymane's Horse 35905
-- ============================================================
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35905;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (35905, 0, 0, 1, 54, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - the horse is a ride, not a fighter (REACT_PASSIVE)'),
  (35905, 0, 1, 0, 61, 0, 100, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - phase 1: wait for the rider'),
  (35905, 0, 2, 0, 27, 1, 100, 0, 0, 0, 0, 0, 80, 3590500, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - rider aboard -> ride to the tree'),
  (35905, 0, 3, 4, 58, 0, 100, 0, 0, 359050, 0, 0, 1, 0, 0, 0, 0, 0, 0, 19, 35753, 40, 0, 0, 0, 0, 0, 0, 'Save Krennan - at the tree: Krennan calls Help! Up here!'),
  (35905, 0, 4, 0, 61, 0, 100, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - whisper the rider: use the vehicle ability'),
  (35905, 0, 5, 0, 27, 2, 100, 0, 0, 0, 0, 0, 80, 3590501, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - Krennan aboard -> ride home'),
  (35905, 0, 6, 12, 58, 0, 100, 0, 0, 359051, 0, 0, 33, 35753, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - home: Krennan Aranas rescued (net for the 68228 credit)'),
  (35905, 0, 12, 7, 61, 0, 100, 0, 0, 0, 0, 0, 28, 900951, 0, 0, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - strip the rider bar before the eject'),
  (35905, 0, 7, 8, 61, 0, 100, 0, 0, 0, 0, 0, 11, 50630, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - set the riders down'),
  (35905, 0, 8, 9, 61, 0, 100, 0, 0, 0, 0, 0, 41, 3000, 0, 0, 0, 0, 0, 19, 35907, 30, 0, 0, 0, 0, 0, 0, 'Save Krennan - Krennan heads off'),
  (35905, 0, 9, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 2000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - and the horse'),
  (35905, 0, 10, 0, 28, 3, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - rider got off before the end -> despawn'),
  (35905, 0, 11, 0, 27, 1, 100, 0, 0, 0, 0, 0, 75, 900951, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - rider aboard -> rider bar 900951 (Rescue Krennan, section 2b)'),
  (35905, 0, 13, 0, 28, 0, 100, 0, 0, 0, 0, 0, 28, 900951, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - any passenger off -> strip the rider bar');

-- Actionlists: event_param1/2 = delay BEFORE the row. The 600 s FORCE_DESPAWN is a stall
-- net (never strand a rider); the earliest armed despawn wins, so the end rows still rule.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3590500, 3590501, 3590502, 3590700);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3590500, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - phase 2: next boarding is Krennan'),
  (3590500, 9, 1, 0, 0, 0, 100, 0, 2000, 2000, 0, 0, 53, 2, 359050, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - go (forcedMovement 2 = RUN)'),
  (3590500, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 41, 600000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - stall net'),
  (3590501, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 22, 3, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - phase 3: riding home'),
  (3590501, 9, 1, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 53, 2, 359051, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Save Krennan - home (forcedMovement 2 = RUN)'),
  (3590700, 9, 0, 0, 0, 0, 100, 0, 500, 500, 0, 0, 11, 46598, 2, 0, 0, 0, 0, 19, 35905, 15, 0, 0, 0, 0, 0, 0, 'Krennan (saved) - ride the nearest horse (46598, triggered)'),
  (3590700, 9, 1, 0, 0, 0, 100, 0, 2000, 2000, 0, 0, 11, 46598, 2, 0, 0, 0, 0, 19, 35905, 15, 0, 0, 0, 0, 0, 0, 'Krennan (saved) - once more (no-op when already aboard: _EnterVehicle returns on the same vehicle)');

-- ============================================================
-- 4. Krennan Aranas (saved) 35907: boards the horse himself (actionlist 3590700 above)
-- ============================================================
-- 68219 Rescue Krennan has SPELL_ATTR6 0x1000 (originate from controller): the triggered
-- 68228 summon is credited to the RIDER, not the horse. So 35907 is the player's guardian,
-- the horse never gets SUMMONED_UNIT, and "owner/summoner" (target 23) is the player.
-- He therefore seats himself: 46598 Ride Vehicle Hardcoded (bp 0 -> seat -1) on the
-- closest 35905 takes the first free eligible seat - 5549, via flagsB USABLE_FORCED_4
-- (the player holds 5548). Verified in the f242 bot test 2026-12-13.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35907;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (35907, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan (saved) - passive passenger'),
  (35907, 0, 1, 0, 54, 0, 100, 0, 0, 0, 0, 0, 80, 3590700, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan (saved) - on summon -> board the horse');
