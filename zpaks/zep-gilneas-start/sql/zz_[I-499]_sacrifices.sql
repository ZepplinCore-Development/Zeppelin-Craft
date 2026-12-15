-- I-499, quest 14212 "Sacrifices" (Gilneas City, ACF-242): ride Crowley's Horse with Lord
-- Darius Crowley through the city and throw torches at the Bloodfang Stalkers; each torch hit
-- rounds one up (35582 credit, x30). The ride ends at Light's Dawn Cathedral beside Tobias
-- Mistmantle 35618, the ender.
--
-- The donor ride was C++ (Neltharion gilneas.cpp:681 npc_crowleys_horse_spellclick +
-- npc_crowleys_horse_vehicle, reference only) and did not come across:
--   * the clickable horse 44427 cast 56685 "CSA Dummy Effect 1", whose only handler was that
--     C++ SpellHit (summon 35231, ride it), so a click did nothing ("I cannot get onto
--     Crowley's horse");
--   * 35231 had no SAI, no path and no Crowley (35230, summoned by the C++ into seat 1).
-- Cata data (TDB 4.3.4) drives the click with 67001 "Summon Crowley's Horse" instead: effect
-- 28 summons 35231 with SummonProperties 161 = control 4 (vehicle), so AC seats the clicker
-- itself (Ride Vehicle Hardcoded, first free seat = 5106) and the horse is his minion: the
-- stalkers' KILL_CREDIT (target invoker) pays the player through the owner either way.
--
-- Re-authored as SmartAI per the house ride recipe (I-349 Bastia, 14293 Krennan ride):
--   board (phase 1) -> rider bar 900954 (Throw Torch override, dbc/[I-499]_spell.sql) ->
--   summon Crowley 35230, who boards seat 5107 himself and says his line ->
--   leg 352310 -> jump -> leg 352311 -> jump -> leg 352312 to the cathedral steps ->
--   strip the bar, Sanctuary 88467 (drops the chasing pack), Eject All 50630, despawn.
--   The rider stepping off early despawns horse and Crowley (the donor did the same).
-- Generator side: creatures.py AI_NAME_PORTS 35230/35231 -> SmartAI; profile GILNEAS
-- extra_creatures brings in the 35230 template. dbc/[I-499]_vehicleseat.sql clears
-- CAN_CONTROL on 5106 (a charmed horse freezes its SmartAI).
--
-- `waypoints` (SmartWaypointMgr) has no reload, Spell/OverrideSpellData/VehicleSeat are
-- read from DBC: PATCH-Z parse build + worldserver restart.

-- ============================================================
-- 1. Credit: only a torch rounds a stalker up
-- ============================================================
-- Neltharion gave 35229 Bloodfang Stalker KillCredit1 = 35582, so any plain kill of the 340
-- stalkers counted toward the 30 (user report 2026-12-15). TDB 4.3.4 has KillCredit1 0: in
-- Cata the credit is only the torch's SPELLHIT (35229 SAI id 0, AUTO: 67063 hit ->
-- KILL_CREDIT 35582 to the invoker, then the stalker burns and dies).
UPDATE creature_template SET `KillCredit1` = 0 WHERE entry = 35229;  -- was 35582 (Neltharion)

-- ============================================================
-- 2. The click: 44427 casts 67001 (TDB), not the C++-only dummy 56685
-- ============================================================
DELETE FROM npc_spellclick_spells WHERE npc_entry = 44427;
INSERT INTO npc_spellclick_spells (`npc_entry`, `spell_id`, `cast_flags`, `user_type`) VALUES
  (44427, 67001, 1, 0);
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 18 AND SourceGroup = 44427;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (18, 44427, 67001, 0, 0, 9, 0, 14212, 0, 0, 0, 0, 0, '', 'Crowley''s Horse - click only with Sacrifices taken (I-499)');

-- Rider bar aura: never saved to character_aura (CANNOT_BE_SAVED), a logout mid-ride must
-- not keep the Throw Torch bar.
DELETE FROM spell_custom_attr WHERE spell_id = 900954;
INSERT INTO spell_custom_attr (`spell_id`, `attributes`) VALUES (900954, 16777216);

-- ============================================================
-- 3. Crowley's lines (TDB 4.3.4 creature_text 35230; the donor C++ spoke them, nothing
--    shipped them). Sound 0: TDB's 19696 is VO_GI_Lorna_Mastiff01 in our SoundEntries.
-- ============================================================
DELETE FROM creature_text WHERE CreatureID = 35230;
INSERT INTO creature_text (`CreatureID`, `GroupID`, `ID`, `Text`, `Type`, `Language`, `Probability`, `Emote`, `Duration`, `Sound`, `BroadcastTextId`, `TextRange`, `comment`) VALUES
  (35230, 0, 0, 'Let''s round up as many of them as we can.  Every worgen chasing us is one less worgen chasing the survivors!', 12, 0, 100, 0, 0, 0, 35498, 0, 'Lord Darius Crowley (horse) - rider aboard (I-499)'),
  (35230, 1, 0, 'You''ll never catch us, you blasted mongrels!', 14, 0, 100, 0, 0, 0, 35497, 0, 'Lord Darius Crowley (horse) - on the ride (I-499)');

-- ============================================================
-- 4. The route (donor MoveSmoothPath arrays verbatim; map 654 -> map 0 is offset 0).
--    The two MoveJump targets sit between the legs (section 5, actionlists 3523101/2).
-- ============================================================
DELETE FROM waypoints WHERE entry IN (352310, 352311, 352312);
INSERT INTO waypoints (`entry`, `pointid`, `position_x`, `position_y`, `position_z`, `point_comment`) VALUES
  (352310, 1, -1736.61, 1658.84, 20.48, 'Sacrifices leg 1, 1/2'),
  (352310, 2, -1731.24, 1659.45, 20.48, 'Sacrifices leg 1, 2/2 - jump next'),
  (352311, 1, -1707.74, 1674.33, 20.56, 'Sacrifices leg 2, 1/15'),
  (352311, 2, -1685.93, 1684.10, 20.61, 'Sacrifices leg 2, 2/15'),
  (352311, 3, -1667.90, 1667.73, 20.48, 'Sacrifices leg 2, 3/15'),
  (352311, 4, -1670.10, 1621.12, 20.48, 'Sacrifices leg 2, 4/15'),
  (352311, 5, -1699.27, 1592.87, 20.48, 'Sacrifices leg 2, 5/15'),
  (352311, 6, -1716.76, 1594.91, 20.48, 'Sacrifices leg 2, 6/15'),
  (352311, 7, -1722.06, 1608.05, 20.48, 'Sacrifices leg 2, 7/15'),
  (352311, 8, -1696.48, 1652.67, 20.48, 'Sacrifices leg 2, 8/15'),
  (352311, 9, -1695.58, 1696.04, 20.19, 'Sacrifices leg 2, 9/15'),
  (352311, 10, -1669.93, 1707.13, 20.49, 'Sacrifices leg 2, 10/15'),
  (352311, 11, -1631.29, 1711.24, 20.48, 'Sacrifices leg 2, 11/15'),
  (352311, 12, -1624.15, 1711.35, 22.09, 'Sacrifices leg 2, 12/15'),
  (352311, 13, -1613.37, 1711.46, 22.68, 'Sacrifices leg 2, 13/15'),
  (352311, 14, -1596.80, 1711.54, 20.48, 'Sacrifices leg 2, 14/15'),
  (352311, 15, -1589.77, 1711.36, 20.48, 'Sacrifices leg 2, 15/15 - jump next'),
  (352312, 1, -1560.38, 1707.39, 20.485, 'Sacrifices leg 3, 1/23'),
  (352312, 2, -1545.91, 1704.00, 20.485, 'Sacrifices leg 3, 2/23'),
  (352312, 3, -1545.61, 1667.73, 20.486, 'Sacrifices leg 3, 3/23'),
  (352312, 4, -1541.53, 1641.19, 20.484, 'Sacrifices leg 3, 4/23'),
  (352312, 5, -1528.36, 1623.41, 20.485, 'Sacrifices leg 3, 5/23'),
  (352312, 6, -1493.87, 1641.12, 20.485, 'Sacrifices leg 3, 6/23'),
  (352312, 7, -1472.26, 1649.06, 20.485, 'Sacrifices leg 3, 7/23'),
  (352312, 8, -1458.14, 1650.80, 20.485, 'Sacrifices leg 3, 8/23'),
  (352312, 9, -1434.93, 1622.39, 20.485, 'Sacrifices leg 3, 9/23'),
  (352312, 10, -1412.84, 1577.23, 20.481, 'Sacrifices leg 3, 10/23'),
  (352312, 11, -1410.55, 1557.72, 20.472, 'Sacrifices leg 3, 11/23'),
  (352312, 12, -1428.58, 1545.91, 20.598, 'Sacrifices leg 3, 12/23'),
  (352312, 13, -1456.51, 1524.52, 20.596, 'Sacrifices leg 3, 13/23'),
  (352312, 14, -1473.89, 1520.94, 20.632, 'Sacrifices leg 3, 14/23'),
  (352312, 15, -1487.81, 1528.81, 20.744, 'Sacrifices leg 3, 15/23'),
  (352312, 16, -1486.06, 1537.53, 20.621, 'Sacrifices leg 3, 16/23'),
  (352312, 17, -1484.54, 1555.14, 20.878, 'Sacrifices leg 3, 17/23'),
  (352312, 18, -1500.14, 1562.72, 20.487, 'Sacrifices leg 3, 18/23'),
  (352312, 19, -1499.64, 1569.71, 20.485, 'Sacrifices leg 3, 19/23'),
  (352312, 20, -1505.43, 1577.94, 20.663, 'Sacrifices leg 3, 20/23'),
  (352312, 21, -1515.92, 1575.88, 26.085, 'Sacrifices leg 3, 21/23'),
  (352312, 22, -1533.57, 1580.88, 26.739, 'Sacrifices leg 3, 22/23'),
  (352312, 23, -1541.82, 1574.20, 29.204, 'Sacrifices leg 3, 23/23 - cathedral steps, beside Tobias');

-- ============================================================
-- 5. Crowley's Horse 35231
-- ============================================================
-- Event phases: 1 = waiting for the rider, 2 = riding (Crowley boards in this phase), 3 = over.
-- A masked row never fires in phase 0, so JUST_SUMMONED (before the summon's ride cast seats
-- the player) sets phase 1. Crowley is kept in stored target 1 (SUMMONED_UNIT) for his
-- despawn. Two AC SmartAIMgr traps shaped these rows (both reject the row at load):
--   * SIMPLE_TALK (84) validates the text group against the SCRIPT OWNER's creature_text, not
--     the target's, so the horse cannot voice Crowley: his lines live on his own SAI;
--   * SELF_CAST (85) is missing from the validator switch ("Not handled action_type(85)"):
--     the rider's Sanctuary is a CROSS_CAST (86) with caster = passenger seat 0.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35231;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (35231, 0, 0, 1, 54, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - the horse is a ride, not a fighter (REACT_PASSIVE)'),
  (35231, 0, 1, 2, 61, 0, 100, 0, 0, 0, 0, 0, 42, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - never dies under the chasing stalkers'),
  (35231, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - phase 1: wait for the rider'),
  (35231, 0, 3, 0, 27, 1, 100, 0, 0, 0, 0, 0, 80, 3523100, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider aboard -> fetch Crowley, ride'),
  (35231, 0, 4, 0, 27, 1, 100, 0, 0, 0, 0, 0, 75, 900954, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider aboard -> rider bar 900954 (Throw Torch)'),
  (35231, 0, 5, 0, 17, 0, 100, 0, 35230, 0, 0, 0, 64, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - remember Crowley (stored target 1)'),
  (35231, 0, 8, 0, 58, 0, 100, 0, 0, 352310, 0, 0, 80, 3523101, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 1 done -> jump, leg 2'),
  (35231, 0, 9, 0, 58, 0, 100, 0, 0, 352311, 0, 0, 80, 3523102, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 2 done -> jump, leg 3'),
  (35231, 0, 10, 11, 58, 0, 100, 0, 0, 352312, 0, 0, 28, 900954, 0, 0, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - at the cathedral: strip the rider bar before the eject'),
  (35231, 0, 11, 12, 61, 0, 100, 0, 0, 0, 0, 0, 86, 88467, 2, 29, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - the rider casts Sanctuary on himself (drops the chasing pack)'),
  (35231, 0, 12, 13, 61, 0, 100, 0, 0, 0, 0, 0, 22, 3, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - phase 3: ride over'),
  (35231, 0, 13, 14, 61, 0, 100, 0, 0, 0, 0, 0, 11, 50630, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - set the riders down'),
  (35231, 0, 14, 15, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - Crowley heads into the cathedral'),
  (35231, 0, 15, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1500, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - and the horse'),
  (35231, 0, 16, 17, 28, 2, 100, 0, 0, 0, 0, 0, 28, 900954, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider got off mid-ride -> strip his bar'),
  (35231, 0, 17, 18, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider got off mid-ride -> Crowley goes'),
  (35231, 0, 18, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider got off mid-ride -> horse goes');

-- Actionlists: event_param1/2 = delay BEFORE the row. The 600 s FORCE_DESPAWN is a stall
-- net (never strand a rider); the earliest armed despawn wins, so the end rows still rule.
-- JUMP_TO_POS uses target SELF + target_x/y/z (target 8 is a no-op in AC); donor speeds 15/20.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3523000, 3523100, 3523101, 3523102);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3523100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - phase 2: riding (next boarding is Crowley)'),
  (3523100, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 12, 35230, 8, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - summon Lord Darius Crowley (boards seat 5107 himself)'),
  (3523100, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 41, 600000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - stall net'),
  (3523100, 9, 3, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 53, 2, 352310, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - go (forcedMovement 2 = RUN)'),
  (3523101, 9, 0, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 97, 15, 20, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1718.71, 1662.46, 20.50, 0, 'Sacrifices - jump 1 (donor MoveJump)'),
  (3523101, 9, 1, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 53, 2, 352311, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 2'),
  (3523102, 9, 0, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 97, 15, 20, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1576.42, 1713.106, 20.484, 0, 'Sacrifices - jump 2 (donor MoveJump)'),
  (3523102, 9, 1, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 53, 2, 352312, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 3'),
  (3523000, 9, 0, 0, 0, 0, 100, 0, 500, 500, 0, 0, 11, 46598, 2, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Crowley (horse) - ride his summoner, the horse (46598, triggered; seat 5107)'),
  (3523000, 9, 1, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 11, 46598, 2, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Crowley (horse) - once more (no-op when already aboard)'),
  (3523000, 9, 2, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Crowley (horse) - Let''s round up as many of them as we can');

-- ============================================================
-- 6. Lord Darius Crowley 35230 (rides the horse; summoned by it, so target 23 = the horse)
-- ============================================================
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35230;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (35230, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Crowley (horse) - passive passenger'),
  (35230, 0, 1, 0, 54, 0, 100, 0, 0, 0, 0, 0, 80, 3523000, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Crowley (horse) - on summon -> board the horse'),
  (35230, 0, 2, 0, 60, 0, 100, 0, 20000, 30000, 25000, 40000, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Crowley (horse) - You''ll never catch us, you blasted mongrels! (now and then)');
