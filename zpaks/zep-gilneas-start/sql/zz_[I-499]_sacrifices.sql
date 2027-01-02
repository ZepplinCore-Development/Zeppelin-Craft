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
--
-- ACI-540 (2026-12-16 user reports, Joplin ACI-540 has the full record):
--   * torched stalkers died on the spot ("killing the worgen, not rounding them up"): they now
--     follow the horse as a passive, burning pack (section 1b) and scatter at the cathedral;
--   * the horse ran through walls: SAI `waypoints` legs are straight unpathed spline legs
--     (SmartAI::StartPath -> MoveSplinePath), and the donor points hug the corners of the
--     square blocks in the Military District plaza and cross the cathedral-yard wall; leg 2
--     and leg 3 get detour points (section 4);
--   * the jumps were a 10 yd high hop: MoveJump apex = speedZ^2 / (2 * 19.29), so the donor's
--     speedZ 20 is 10.4 yd over a 13 yd jump (section 5).
-- ACI-540 (2026-12-20 user report):
--   * the stalkers were aggressive and ran at the horse unasked: they are DEFENSIVE now (row 9),
--     only the torch rounds one up;
--   * "30 cap in 10 s of a 2 minute ride": the torch hit every stalker in 5 yd; it now takes one
--     per throw with a 2.5 s cooldown (dbc/[I-499]_spell.sql 67063);
--   * the pack lived too long: Rebel Cannons along the road shoot the burning pack, and the
--     cathedral cannon fires a final barrage at the end of the ride (section 7);
--   * the pack ran faster than the horse (1.6 vs 1.3), reached its slot, stood, ran again: run
--     speed 1.3 = the horse's, wider slots 5-13 yd (SmartAI::SetFollow never inherits speed).
-- ACI-540 (2027-01-02 user report, "trouble collecting all 30 ... keep running till players get all 30"):
--   * the torch takes up to 3 stalkers in 10 yd per throw (dbc/[I-499]_spell.sql 67063);
--   * the horse laps the east blocks (waypoints 352313) until the rider's quest is no longer
--     incomplete, and only then turns into the cathedral yard (352314). Sections 4 and 5.
-- ACI-540 (2027-01-02 user report, "they drop combat and drop following"):
--   * the release was a broadcast: EVERY horse that ended (cathedral, or its rider off) sent "scatter"
--     to all burning stalkers within 100 yd, other riders' packs included (the lap passes 60 yd from
--     the cathedral). A stalker now checks itself whether its own horse is gone (section 1b);
--   * a pack at the horse's own speed never closes a gap: stragglers run faster (section 1b).
-- This file sorts after the AUTO files, so it overrides two AUTO-owned sets by DELETE-by-id
-- + INSERT: the 35229 Bloodfang Stalker SAI (AUTO 65_smart_scripts) and the 67063 Throw
-- Torch target conditions (AUTO 70_conditions). Regenerating the AUTO files keeps this
-- override in force.

-- ============================================================
-- 1. Credit: only a torch rounds a stalker up
-- ============================================================
-- Neltharion gave 35229 Bloodfang Stalker KillCredit1 = 35582, so any plain kill of the 340
-- stalkers counted toward the 30 (user report 2026-12-15). TDB 4.3.4 has KillCredit1 0: in
-- Cata the credit is only the torch's SPELLHIT (35229 SAI id 0, AUTO: 67063 hit ->
-- KILL_CREDIT 35582 to the invoker, then the stalker burns and dies).
UPDATE creature_template SET `KillCredit1` = 0 WHERE entry = 35229;  -- was 35582 (Neltharion)

-- ============================================================
-- 1b. A torched stalker joins the chasing pack (ACI-540)
-- ============================================================
-- AUTO's stalker SAI (TDB 4.3.4) killed every torched stalker on the spot (SPELLHIT 67063 ->
-- credit -> DIE). Rounded up instead: credit once, then it burns and runs after the horse.
-- The rider is a low-level passenger, so the pack must never fight him:
--   * the state marker is the burning aura 59216 itself, not an SAI event phase: the hit row
--     needs "not burning" (conditions 22, below) and is NOT_REPEATABLE, and the torch only
--     picks stalkers that are not burning (conditions 13): one credit per stalker. (A first
--     cut used phases 1/2; in the real client the pack ignored the cathedral release, so the
--     phase did not hold. The aura is what the player sees, so it is also what the rows test.)
--   * in the pack: COMBAT_STOP, REACT_PASSIVE, IMMUNE_TO_PC|IMMUNE_TO_NPC (0x300: no player,
--     Northgate Rebel or horse can fight it; the rebels' SET_DATA 1 1 needs "not burning");
--   * the torch's own aura is 89 PERIODIC_DAMAGE_PERCENT 5 % / 3 s with infinite duration
--     (duration index 21): it kills a stalker 60 s after the hit, mid-ride (the ride is
--     ~105 s), and each tick re-enters combat with the horse. So the pack swaps it for 59216
--     Burning Corpse (dummy aura with the fire visual, what AUTO's JUST_DIED row cast);
--   * run speed 1.3 (template 1.14) = the horse's 1.3, FOLLOW the horse (the SPELLHIT invoker;
--     Throw Torch is the horse's spell) at one of six random slots 5-13 yd behind. SmartAI::SetFollow
--     passes inheritSpeed false, so the follower runs at its OWN speed; a faster one (1.6, the first
--     cut) reached its slot, stood until the horse had moved 2-4 yd (FollowMovementGenerator
--     PositionOkay tolerance 0.25 + 2 x range, squared) and ran again: run/stand flicker. At the
--     same speed a follower that trails its slot by more than that stays on one running spline;
--   * pack check, once a second from the torch hit (timed event 1, rows 19-21, burning only):
--       - not following any more (UNIT_STATE_FOLLOW 0x200 ends only when the followed unit, its OWN
--         horse, is gone: cathedral, rider off, logout) -> scatter: run off, despawn 3 s later
--         (FORCE_DESPAWN = normal 300 s respawn). Never a broadcast from the horse: that took the
--         packs of every other rider within reach as well;
--       - no horse within 20 yd -> run speed 1.8 until it has caught up, then 1.3 again. 20 yd is
--         beyond the widest slot, so it is slowed down before it reaches the slot and would stand.
--     Stall net: the follow actionlist despawns the stalker 300 s after the hit;
--   * respawn puts a stalker back to normal: flags, speed 1.14, wander; and DEFENSIVE (also at
--     the first spawn: the ACI-338 core change runs RESPAWN rows at AI init), so a stalker never
--     runs at the horse on its own; Northgate Rebels still pull it into fights (row 12);
--   * Rebel Cannons (section 7) shoot burning pack members: rows 14-18.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35229;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (35229, 0, 0, 1, 8, 0, 100, 1, 67063, 0, 0, 0, 33, 35582, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched (not yet burning) -> Bloodfang Stalker rounded up (35582, to the horse''s rider)'),
  (35229, 0, 1, 2, 61, 0, 100, 0, 0, 0, 0, 0, 27, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> leave combat'),
  (35229, 0, 2, 3, 61, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> passive'),
  (35229, 0, 3, 4, 61, 0, 100, 0, 0, 0, 0, 0, 18, 768, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> IMMUNE_TO_PC|IMMUNE_TO_NPC (never fights the rider)'),
  (35229, 0, 4, 5, 61, 0, 100, 0, 0, 0, 0, 0, 28, 67063, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> drop the torch DoT (5 %/3 s, infinite: would kill it mid-ride)'),
  (35229, 0, 5, 6, 61, 0, 100, 0, 0, 0, 0, 0, 11, 59216, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> keeps burning (59216 visual = in the pack)'),
  (35229, 0, 6, 7, 61, 0, 100, 0, 0, 0, 0, 0, 136, 1, 1, 3, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> run speed 1.3 = the horse''s (a faster follower reaches its slot and stands, run/stand flicker; ACI-540)'),
  (35229, 0, 7, 22, 61, 0, 100, 0, 0, 0, 0, 0, 88, 3522900, 3522905, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> chase the horse (random pack slot)'),
  (35229, 0, 8, 9, 11, 0, 100, 0, 0, 0, 0, 0, 19, 768, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - respawn -> attackable again'),
  (35229, 0, 9, 10, 61, 0, 100, 0, 0, 0, 0, 0, 8, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - spawn/respawn -> DEFENSIVE: never runs at the horse or a passer-by on its own; the torch rounds it up (ACI-540)'),
  (35229, 0, 10, 11, 61, 0, 100, 0, 0, 0, 0, 0, 136, 1, 1, 14286, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - respawn -> template run speed 1.14286'),
  (35229, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 89, 5, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - respawn -> wander (AUTO row 4)'),
  (35229, 0, 12, 0, 38, 0, 100, 0, 1, 1, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36057, 35, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - Northgate Rebel nearby (data 1 1) -> attack it (AUTO row 5; not when burning)'),
  (35229, 0, 13, 0, 59, 0, 100, 1, 1, 0, 0, 0, 80, 3522906, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - pack check: not following any more = its own horse is gone -> scatter (once; allowOverride 1: the pack-slot list is still running its 300 s stall net)'),
  (35229, 0, 14, 15, 38, 0, 30, 0, 3, 1, 0, 0, 142, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - Rebel Cannon volley (data 3 1, invoker = the cannon; burning only, 30 % per volley) -> 1 % health: the cannonball kills it'),
  (35229, 0, 15, 16, 61, 0, 100, 0, 0, 0, 0, 0, 19, 768, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - cannon target -> drop IMMUNE_TO_PC|NPC (else the cannon cannot hit it)'),
  (35229, 0, 16, 21, 61, 0, 100, 0, 0, 0, 0, 0, 134, 6252, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - the cannon fires 6252 Southsea Cannon Fire at it (stock flaming cannonball + explosion, triggered)'),
  (35229, 0, 17, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 3000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - cannon target -> corpse gone 3 s later (normal respawn)'),
  (35229, 0, 18, 15, 38, 0, 100, 0, 3, 2, 0, 0, 142, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - final barrage at the cathedral (data 3 2; burning only, every one) -> 1 % health, then rows 15-17'),
  (35229, 0, 19, 0, 59, 0, 100, 0, 1, 0, 0, 0, 136, 1, 1, 8, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - pack check: horse more than 20 yd away -> run speed 1.8, catch up'),
  (35229, 0, 20, 0, 59, 0, 100, 0, 1, 0, 0, 0, 136, 1, 1, 3, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - pack check: horse within 20 yd -> run speed 1.3 = the horse''s'),
  (35229, 0, 21, 17, 61, 0, 100, 0, 0, 0, 0, 0, 37, 2000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - cannon target -> dies 2 s later even if the cannonball was resisted (else it blinked out alive)'),
  (35229, 0, 22, 0, 61, 0, 100, 0, 0, 0, 0, 0, 67, 1, 1500, 1500, 1000, 1000, 100, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker - torched -> pack check every second (timed event 1, rows 13, 19, 20)');

-- SAI conditions (22: SourceGroup = row id + 1, ConditionTarget 1 = the stalker itself).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 35229 AND SourceId = 0;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (22, 1, 35229, 0, 0, 1, 1, 59216, 0, 0, 1, 0, 0, '', 'Bloodfang Stalker - torch credit only while not burning (ACI-540)'),
  (22, 13, 35229, 0, 0, 1, 1, 59216, 0, 0, 1, 0, 0, '', 'Bloodfang Stalker - fights Northgate Rebels only while not burning (ACI-540)'),
  (22, 14, 35229, 0, 0, 1, 1, 59216, 0, 0, 0, 0, 0, '', 'Bloodfang Stalker - scatters only when burning (ACI-540)'),
  (22, 14, 35229, 0, 0, 21, 1, 512, 0, 0, 1, 0, 0, '', 'Bloodfang Stalker - scatters only when it follows nothing any more, UNIT_STATE_FOLLOW (ACI-540)'),
  (22, 20, 35229, 0, 0, 29, 1, 35231, 20, 0, 1, 0, 0, '', 'Bloodfang Stalker - speeds up only while no horse is within 20 yd (ACI-540)'),
  (22, 21, 35229, 0, 0, 29, 1, 35231, 20, 0, 0, 0, 0, '', 'Bloodfang Stalker - normal pack speed once a horse is within 20 yd (ACI-540)'),
  (22, 15, 35229, 0, 0, 1, 1, 59216, 0, 0, 0, 0, 0, '', 'Bloodfang Stalker - Rebel Cannon volley hits only the burning pack (ACI-540)'),
  (22, 19, 35229, 0, 0, 1, 1, 59216, 0, 0, 0, 0, 0, '', 'Bloodfang Stalker - final cathedral barrage hits only the burning pack (ACI-540)');

-- Pack slots (FOLLOW dist, angle in degrees behind the horse's facing) + the 300 s stall net,
-- and the scatter list. Actionlist invoker = the SPELLHIT invoker = the horse.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid BETWEEN 3522900 AND 3522906;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3522900, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 5, 180, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - slot 5 yd, 180 deg'),
  (3522900, 9, 1, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - stall net'),
  (3522901, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 7, 150, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - slot 7 yd, 150 deg'),
  (3522901, 9, 1, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - stall net'),
  (3522902, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 7, 210, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - slot 7 yd, 210 deg'),
  (3522902, 9, 1, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - stall net'),
  (3522903, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 10, 165, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - slot 10 yd, 165 deg'),
  (3522903, 9, 1, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - stall net'),
  (3522904, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 10, 195, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - slot 10 yd, 195 deg'),
  (3522904, 9, 1, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - stall net'),
  (3522905, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 13, 180, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - slot 13 yd, 180 deg'),
  (3522905, 9, 1, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - stall net'),
  (3522906, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - scatter: stop following'),
  (3522906, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 89, 15, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - scatter: run off (wanders back toward its spawn)'),
  (3522906, 9, 2, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Stalker pack - scatter: gone (normal respawn)');

-- Throw Torch picks only stalkers that are not already burning in the pack (AUTO row = the
-- entry check; ours adds NOT aura 59216 in the same ElseGroup).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 13 AND SourceEntry = 67063;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (13, 7, 67063, 0, 0, 31, 0, 3, 35229, 0, 0, 0, 0, '', 'Throw Torch - Bloodfang Stalker only (AUTO row)'),
  (13, 7, 67063, 0, 0, 1, 0, 59216, 0, 0, 1, 0, 0, '', 'Throw Torch - not one already burning in the pack (ACI-540)');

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
-- 4. The route (donor MoveSmoothPath arrays; map 654 -> map 0 is offset 0) + detours.
--    The two MoveJump targets sit between the legs (section 5, actionlists 3523101/2).
--    SmartAI::StartPath runs a `waypoints` path as ONE spline with straight legs between the
--    points (MoveSplinePath, no pathfinding, no smoothing), so a leg cuts every corner between
--    its points. The donor points hug the corners of the four square blocks in the plaza west
--    of the bridge and cross the thin wall of the cathedral yard: the horse ran through them
--    (ACI-540). Detour points (comment 'new:') keep the donor loop; every leg was sampled every
--    0.5 yd against data/mmaps (cli/lib/navmesh_checker/mmap_query): none is more than 0.9 yd
--    off the navmesh (the bridge deck, donor 12-13 of leg 2, is a WMO floor and reads 1.06).
--    Point z = .map heightmap. Point ids are not referenced by SAI (WAYPOINT_ENDED uses 0 =
--    any point of the path).
-- ============================================================
-- Leg 3 is three paths (ACI-540, 2027-01-02): 352312 ends at the gap in the cathedral-yard wall, the
-- fork. Straight on = 352313, a 343 yd / ~38 s lap north up the street and round the east blocks
-- back to the same fork (147 stalker spawns within 20 yd); left = 352314, through the gap to the
-- steps. Without a lap the ride is the old one. The lap's new street points were sampled like the
-- rest and against the server collision (vmaps, 1.5 yd to each side): clear.
DELETE FROM waypoints WHERE entry IN (352310, 352311, 352312, 352313, 352314);
INSERT INTO waypoints (`entry`, `pointid`, `position_x`, `position_y`, `position_z`, `point_comment`) VALUES
  (352310, 1, -1736.61, 1658.84, 20.48, 'Sacrifices leg 1, 1/2 - donor 1/2'),
  (352310, 2, -1731.24, 1659.45, 20.48, 'Sacrifices leg 1, 2/2 - donor 2/2, jump next'),
  (352311, 1, -1707.74, 1674.33, 20.56, 'Sacrifices leg 2, 1/18 - donor 1/15'),
  (352311, 2, -1685.93, 1684.10, 20.61, 'Sacrifices leg 2, 2/18 - donor 2/15'),
  (352311, 3, -1679.50, 1682.00, 20.50, 'Sacrifices leg 2, 3/18 - new: west of the NW plaza block (donor 3 cut through it)'),
  (352311, 4, -1661.50, 1682.00, 20.49, 'Sacrifices leg 2, 4/18 - new: round its north-west corner'),
  (352311, 5, -1661.50, 1624.00, 20.49, 'Sacrifices leg 2, 5/18 - new: north of both blocks (donor 3-4 ran along their tops)'),
  (352311, 6, -1688.00, 1624.00, 20.49, 'Sacrifices leg 2, 6/18 - new: down the gap between the blocks (donor 4-5 cut the NE block)'),
  (352311, 7, -1699.27, 1592.87, 20.48, 'Sacrifices leg 2, 7/18 - donor 5/15'),
  (352311, 8, -1704.00, 1601.50, 20.59, 'Sacrifices leg 2, 8/18 - new: north of the SE block (donor 6 sat inside it)'),
  (352311, 9, -1722.06, 1608.05, 20.48, 'Sacrifices leg 2, 9/18 - donor 7/15'),
  (352311, 10, -1696.48, 1652.67, 20.48, 'Sacrifices leg 2, 10/18 - donor 8/15'),
  (352311, 11, -1704.00, 1667.00, 20.84, 'Sacrifices leg 2, 11/18 - new: round the tip of the small block (donor 8-9 clipped it)'),
  (352311, 12, -1695.58, 1696.04, 20.19, 'Sacrifices leg 2, 12/18 - donor 9/15'),
  (352311, 13, -1669.93, 1707.13, 20.49, 'Sacrifices leg 2, 13/18 - donor 10/15'),
  (352311, 14, -1631.29, 1711.24, 20.48, 'Sacrifices leg 2, 14/18 - donor 11/15'),
  (352311, 15, -1624.15, 1711.35, 22.09, 'Sacrifices leg 2, 15/18 - donor 12/15'),
  (352311, 16, -1613.37, 1711.46, 22.68, 'Sacrifices leg 2, 16/18 - donor 13/15'),
  (352311, 17, -1596.80, 1711.54, 20.48, 'Sacrifices leg 2, 17/18 - donor 14/15'),
  (352311, 18, -1589.77, 1711.36, 20.48, 'Sacrifices leg 2, 18/18 - donor 15/15, jump next'),
  (352312, 1, -1560.38, 1707.39, 20.485, 'Sacrifices leg 3, 1/18 - donor 1/23'),
  (352312, 2, -1545.91, 1704.00, 20.485, 'Sacrifices leg 3, 2/18 - donor 2/23'),
  (352312, 3, -1545.61, 1667.73, 20.486, 'Sacrifices leg 3, 3/18 - donor 3/23'),
  (352312, 4, -1541.53, 1641.19, 20.484, 'Sacrifices leg 3, 4/18 - donor 4/23'),
  (352312, 5, -1528.36, 1623.41, 20.485, 'Sacrifices leg 3, 5/18 - donor 5/23'),
  (352312, 6, -1493.87, 1641.12, 20.485, 'Sacrifices leg 3, 6/18 - donor 6/23'),
  (352312, 7, -1472.26, 1649.06, 20.485, 'Sacrifices leg 3, 7/18 - donor 7/23'),
  (352312, 8, -1458.14, 1650.80, 20.485, 'Sacrifices leg 3, 8/18 - donor 8/23'),
  (352312, 9, -1434.93, 1622.39, 20.485, 'Sacrifices leg 3, 9/18 - donor 9/23'),
  (352312, 10, -1412.84, 1577.23, 20.481, 'Sacrifices leg 3, 10/18 - donor 10/23'),
  (352312, 11, -1410.55, 1557.72, 20.472, 'Sacrifices leg 3, 11/18 - donor 11/23'),
  (352312, 12, -1428.58, 1545.91, 20.598, 'Sacrifices leg 3, 12/18 - donor 12/23'),
  (352312, 13, -1456.51, 1524.52, 20.596, 'Sacrifices leg 3, 13/18 - donor 13/23'),
  (352312, 14, -1473.89, 1520.94, 20.632, 'Sacrifices leg 3, 14/18 - donor 14/23'),
  (352312, 15, -1487.81, 1528.81, 20.744, 'Sacrifices leg 3, 15/18 - donor 15/23'),
  (352312, 16, -1486.06, 1537.53, 20.621, 'Sacrifices leg 3, 16/18 - donor 16/23'),
  (352312, 17, -1484.54, 1555.14, 20.878, 'Sacrifices leg 3, 17/18 - donor 17/23'),
  (352312, 18, -1481.00, 1576.10, 20.49, 'Sacrifices leg 3, 18/18 - new: to the gap in the cathedral-yard wall (donor 18 sat on the wall) = the fork: lap 352313 or cathedral 352314'),
  (352313, 1, -1486.00, 1582.00, 20.49, 'Sacrifices lap, 1/16 - new: past the gap, straight on'),
  (352313, 2, -1488.30, 1602.00, 20.49, 'Sacrifices lap, 2/16 - new: north up the street'),
  (352313, 3, -1490.50, 1630.00, 20.49, 'Sacrifices lap, 3/16 - new: north up the street'),
  (352313, 4, -1484.00, 1643.00, 20.49, 'Sacrifices lap, 4/16 - new: into leg 3 again'),
  (352313, 5, -1472.26, 1649.06, 20.485, 'Sacrifices lap, 5/16 - = leg 3 point 7'),
  (352313, 6, -1458.14, 1650.80, 20.485, 'Sacrifices lap, 6/16 - = leg 3 point 8'),
  (352313, 7, -1434.93, 1622.39, 20.485, 'Sacrifices lap, 7/16 - = leg 3 point 9'),
  (352313, 8, -1412.84, 1577.23, 20.481, 'Sacrifices lap, 8/16 - = leg 3 point 10'),
  (352313, 9, -1410.55, 1557.72, 20.472, 'Sacrifices lap, 9/16 - = leg 3 point 11'),
  (352313, 10, -1428.58, 1545.91, 20.598, 'Sacrifices lap, 10/16 - = leg 3 point 12'),
  (352313, 11, -1456.51, 1524.52, 20.596, 'Sacrifices lap, 11/16 - = leg 3 point 13'),
  (352313, 12, -1473.89, 1520.94, 20.632, 'Sacrifices lap, 12/16 - = leg 3 point 14'),
  (352313, 13, -1487.81, 1528.81, 20.744, 'Sacrifices lap, 13/16 - = leg 3 point 15'),
  (352313, 14, -1486.06, 1537.53, 20.621, 'Sacrifices lap, 14/16 - = leg 3 point 16'),
  (352313, 15, -1484.54, 1555.14, 20.878, 'Sacrifices lap, 15/16 - = leg 3 point 17'),
  (352313, 16, -1481.00, 1576.10, 20.49, 'Sacrifices lap, 16/16 - = leg 3 point 18 = the fork'),
  (352314, 1, -1487.80, 1583.50, 20.49, 'Sacrifices last leg, 1/5 - new: through the gap (donor 19 was across the wall)'),
  (352314, 2, -1505.43, 1577.94, 20.663, 'Sacrifices last leg, 2/5 - donor 20/23'),
  (352314, 3, -1515.92, 1575.88, 26.085, 'Sacrifices last leg, 3/5 - donor 21/23'),
  (352314, 4, -1533.57, 1580.88, 26.739, 'Sacrifices last leg, 4/5 - donor 22/23'),
  (352314, 5, -1541.82, 1574.20, 29.204, 'Sacrifices last leg, 5/5 - donor 23/23, cathedral steps beside Tobias');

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
  (35231, 0, 6, 0, 58, 0, 100, 0, 0, 352314, 0, 0, 45, 4, 1, 0, 0, 0, 0, 9, 900970, 0, 60, 1, 0, 0, 0, 0, 'Sacrifices - at the cathedral: the Rebel Cannon there fires the final barrage at the pack (ACI-540). Own row, not in the row 10 chain: a row SmartAIMgr skips (e.g. 900970 not loaded yet) would cut the eject off; id 6 runs before row 10''s eject'),
  (35231, 0, 8, 0, 58, 0, 100, 0, 0, 352310, 0, 0, 80, 3523101, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 1 done -> jump, leg 2'),
  (35231, 0, 9, 0, 58, 0, 100, 0, 0, 352311, 0, 0, 80, 3523102, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 2 done -> jump, leg 3'),
  (35231, 0, 10, 11, 58, 0, 100, 0, 0, 352314, 0, 0, 28, 900954, 0, 0, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - at the cathedral: strip the rider bar before the eject'),
  (35231, 0, 11, 12, 61, 0, 100, 0, 0, 0, 0, 0, 86, 88467, 2, 29, 0, 0, 0, 29, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - the rider casts Sanctuary on himself (drops the chasing pack)'),
  (35231, 0, 12, 13, 61, 0, 100, 0, 0, 0, 0, 0, 22, 3, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - phase 3: ride over'),
  (35231, 0, 13, 14, 61, 0, 100, 0, 0, 0, 0, 0, 11, 50630, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - set the riders down'),
  (35231, 0, 14, 15, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - Crowley heads into the cathedral'),
  (35231, 0, 15, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1500, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - and the horse'),
  (35231, 0, 16, 17, 28, 2, 100, 0, 0, 0, 0, 0, 28, 900954, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider got off mid-ride -> strip his bar'),
  (35231, 0, 17, 18, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider got off mid-ride -> Crowley goes'),
  (35231, 0, 18, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider got off mid-ride -> horse goes'),
  (35231, 0, 21, 0, 58, 2, 100, 0, 0, 352312, 0, 0, 86, 56685, 2, 29, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - at the fork: the rider casts the dummy 56685 on the horse = "how many have I got?" (rows 23/24)'),
  (35231, 0, 22, 0, 58, 2, 100, 0, 0, 352313, 0, 0, 86, 56685, 2, 29, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - lap done, at the fork again: ask the rider again'),
  (35231, 0, 23, 0, 8, 2, 100, 0, 56685, 0, 0, 0, 80, 3523103, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider still short of 30 (quest incomplete) -> another lap'),
  (35231, 0, 24, 0, 8, 2, 100, 0, 56685, 0, 0, 0, 80, 3523104, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - rider has 30/30 (or dropped the quest) -> to the cathedral');

-- The fork (ACI-540, 2027-01-02). ESCORT_ENDED has no invoker, so a condition on it cannot read the
-- rider's quest. The rider casting 56685 (stock dummy, no visual, no script) on the horse gives a
-- SPELLHIT event with him as invoker (ConditionTarget 0). 9 QUESTTAKEN = status INCOMPLETE. The
-- next leg starts from an actionlist, never from the event that ended the last one.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 35231 AND SourceId = 0;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (22, 24, 35231, 0, 0, 9, 0, 14212, 0, 0, 0, 0, 0, '', 'Crowley''s Horse - another lap while Sacrifices is incomplete (ACI-540)'),
  (22, 25, 35231, 0, 0, 9, 0, 14212, 0, 0, 1, 0, 0, '', 'Crowley''s Horse - to the cathedral once Sacrifices is not incomplete (ACI-540)');

-- Actionlists: event_param1/2 = delay BEFORE the row. The 600 s FORCE_DESPAWN is a stall
-- net (never strand a rider); the earliest armed despawn wins, so the end rows still rule.
-- JUMP_TO_POS uses target SELF + target_x/y/z (target 8 is a no-op in AC). MoveJump: apex =
-- speedZ^2 / (2 * 19.29), duration = distance / speedXY. The donor's 15/20 made a 10.4 yd hop
-- over the ~13 yd gaps in 0.9 s ("very vertical"); 12/10 is a 2.6 yd arc over ~1.1 s, which is
-- what gravity gives for that flight time (apex = g T^2 / 8). The horse leaves 0.25 s after the
-- leg ends (was 1 s standing still) and the next leg starts 1.3 s after take-off.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3523000, 3523100, 3523101, 3523102, 3523103, 3523104);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3523100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - phase 2: riding (next boarding is Crowley)'),
  (3523100, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 12, 35230, 8, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - summon Lord Darius Crowley (boards seat 5107 himself)'),
  (3523100, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 41, 600000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - stall net'),
  (3523100, 9, 3, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 53, 2, 352310, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - go (forcedMovement 2 = RUN)'),
  (3523101, 9, 0, 0, 0, 0, 100, 0, 250, 250, 0, 0, 97, 12, 10, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1718.71, 1662.46, 20.50, 0, 'Sacrifices - jump 1 (donor target; speeds 12/10: 2.6 yd arc over 1.1 s, ACI-540)'),
  (3523101, 9, 1, 0, 0, 0, 100, 0, 1300, 1300, 0, 0, 53, 2, 352311, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 2'),
  (3523102, 9, 0, 0, 0, 0, 100, 0, 250, 250, 0, 0, 97, 12, 10, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1576.42, 1713.106, 20.484, 0, 'Sacrifices - jump 2 (donor target; speeds 12/10: 2.6 yd arc over 1.1 s, ACI-540)'),
  (3523102, 9, 1, 0, 0, 0, 100, 0, 1300, 1300, 0, 0, 53, 2, 352312, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - leg 3'),
  (3523103, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 53, 2, 352313, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - another lap of the east blocks (ACI-540)'),
  (3523104, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 53, 2, 352314, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - last leg, to the cathedral steps (ACI-540)'),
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

-- ============================================================
-- 7. Rebel Cannon barrage 900970 (ACI-540, 2026-12-20)
-- ============================================================
-- "The worgen persist too long": in retail, rebel cannon fire thins the pack chasing the horse.
-- Four non-vehicle cannons (display 29757 = the cathedral Rebel Cannon 35317, which is the 14218
-- vehicle and must not be clickable along the route) stand beside the road, phase 8 (Sacrifices):
--   * every 2.5-3.5 s each one SET_DATAs 3 1 to the living stalkers within 30 yd; a BURNING one
--     (in a pack) takes the hit with 30 % chance per volley (35229 rows 14-17): 1 % health, its
--     IMMUNE_TO_PC|NPC drops, and the cannon (the DATA_SET invoker) casts stock 6252 Southsea
--     Cannon Fire at it (flaming cannonball missile, fire impact + area explosion, 40 yd, no
--     Cata port) which kills it; the corpse goes 3 s later. 30 % x 2-3 volleys while a pack
--     passes takes about half of it;
--   * the cathedral cannon also fires the final barrage: the horse SET_DATAs it 4 1 at the end of
--     the ride (horse row 6), and it SET_DATAs 3 2 to every stalker within 40 yd (6252's range); every
--     burning one is shot (row 18). The pack check (35229 row 13) scatters
--     anything out of its reach once the horse is gone.
-- The cannon fires on SMART_EVENT_UPDATE (60), not UPDATE_OOC: the first hit puts it in combat
-- with the stalker. It is passive and never targetable (NOT_SELECTABLE | IMMUNE_TO_PC); it must
-- NOT be IMMUNE_TO_NPC (Unit::_IsValidAttackTarget refuses an NPC target to an NPC-immune caster).
-- Faction 2203 = Crowley's (the horse's), hostile to the stalkers' 2179.
-- New template + spawns: worldserver restart.
DELETE FROM creature_template WHERE entry = 900970;
INSERT INTO creature_template SET
  `entry` = 900970,
  `name` = 'Rebel Cannon',
  `subname` = NULL,
  `IconName` = '',
  `minlevel` = 5,
  `maxlevel` = 5,
  `exp` = 0,
  `faction` = 2203,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1,
  `speed_swim` = 1,
  `speed_flight` = 1,
  `detection_range` = 0,
  `rank` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33554688,    -- NOT_SELECTABLE 0x2000000 | IMMUNE_TO_PC 0x100 (not IMMUNE_TO_NPC: see above)
  `unit_flags2` = 2048,
  `type` = 9,                 -- mechanical
  `type_flags` = 0,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 10,
  `ManaModifier` = 1,
  `ArmorModifier` = 10,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `flags_extra` = 2,          -- CIVILIAN: never aggroes
  `ScriptName` = '';

DELETE FROM creature_template_model WHERE CreatureID = 900970;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (900970, 0, 29757, 1, 1, 0);        -- Rebel Cannon 35317's display

DELETE FROM creature_template_movement WHERE CreatureId = 900970;
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random, InteractionPauseTimer) VALUES
  (900970, 1, 0, 0, 1, 0, 0, 0);

-- Spawns beside the road (spots = stalker spawn points, so on the ground and on the mesh),
-- facing the road. Guid block 14090300-14090309 (ACF-242 hand spawns). Distance along the
-- 954 yd route / time into the ~105 s ride: 390 yd / 43 s, 617 / 68 s, 794 / 87 s, cathedral.
DELETE FROM creature WHERE guid BETWEEN 14090300 AND 14090309;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType, Comment) VALUES
  (14090300, 900970, 0, 1, 8, -1640.00, 1725.90, 21.296, 4.712, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - street before the bridge'),
  (14090301, 900970, 0, 1, 8, -1484.08, 1655.13, 20.569, 4.900, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - leg 3 east road'),
  (14090302, 900970, 0, 1, 8, -1440.58, 1519.75, 20.891, 1.700, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - leg 3 south square'),
  (14090303, 900970, 0, 1, 8, -1520.50, 1590.00, 26.540, 3.400, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - cathedral terrace, final barrage');

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 900970;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (900970, 0, 0, 0, 11, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Rebel Cannon (Sacrifices) - spawn -> passive'),
  (900970, 0, 1, 0, 60, 0, 100, 0, 2000, 3000, 2500, 3500, 45, 3, 1, 0, 0, 0, 0, 9, 35229, 0, 30, 1, 0, 0, 0, 0, 'Rebel Cannon (Sacrifices) - volley: stalkers within 30 yd (the burning pack takes 30 % hits, 35229 row 14)'),
  (900970, 0, 2, 0, 38, 0, 100, 0, 4, 1, 0, 0, 45, 3, 2, 0, 0, 0, 0, 9, 35229, 0, 40, 1, 0, 0, 0, 0, 'Rebel Cannon (Sacrifices) - horse at the cathedral (data 4 1) -> final barrage on every burning stalker within 40 yd (35229 row 18)');
