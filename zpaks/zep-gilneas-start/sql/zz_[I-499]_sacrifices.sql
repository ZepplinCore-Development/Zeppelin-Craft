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
--   legs 352310, 352311, 352312 (+ laps 352313), 352314 to the cathedral steps ->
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
-- ACI-540 (2027-01-02 user report, "goes through a caravan ... a jump when there's no reason to jump"):
--   * new route along the drawn streets, both jumps removed: nothing stood at either (section 4);
--   * the "south square" cannon 14090302 moved into the fountain garden, beside the new route.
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
-- 4. The route (ACI-540, 2027-01-02: redrawn, no jumps)
-- ============================================================
-- The donor's loop (plaza, bridge, gardens, street, cathedral), but along the streets as they are
-- DRAWN: round the trees and the parked stagecoach, between the hedges, past both fountains, through
-- the gates beside their fallen leaves, between the cannons and rebels on the cathedral steps. The old
-- points were checked against navmesh and vmaps only, which know no hedges: 98 object hits.
-- SmartAI::StartPath runs a path as ONE spline with straight legs (no pathfinding, no smoothing),
-- so the curves are points. Planner: Zeppelin-Tools/f219-runs/aci540/route/plan.py. After any edit:
--   zep world terrain route-scenery <this file> --id 352310 ... --id 352314    (must find nothing)
--   python3 route/server.py <this file>        (vmaps + navmesh: the pack walks on the mesh)
-- 352310 plaza -> 352311 bridge -> 352312 gardens, street and back to the gate in the cathedral-yard
-- wall = the fork (372 + 42 + 378 yd). Then 352313 = the lap (295 yd, ~32 s: round the long hedge,
-- up the street, through the fountain garden, back to the fork) while the rider is short of 30, or
-- 352314 = up the cathedral steps. Point ids are not referenced by SAI.
-- `waypoints` is read at server start only.
DELETE FROM waypoints WHERE entry IN (352310, 352311, 352312, 352313, 352314);
INSERT INTO waypoints (`entry`, `pointid`, `position_x`, `position_y`, `position_z`, `point_comment`) VALUES
  (352310, 1, -1738.20, 1659.80, 20.500, 'Sacrifices plaza, 1/76'),
  (352310, 2, -1729.30, 1660.81, 20.502, 'Sacrifices plaza, 2/76'),
  (352310, 3, -1725.14, 1662.16, 20.502, 'Sacrifices plaza, 3/76'),
  (352310, 4, -1720.94, 1664.66, 20.518, 'Sacrifices plaza, 4/76'),
  (352310, 5, -1708.94, 1673.30, 20.539, 'Sacrifices plaza, 5/76'),
  (352310, 6, -1706.40, 1674.42, 20.673, 'Sacrifices plaza, 6/76'),
  (352310, 7, -1700.09, 1676.07, 20.830, 'Sacrifices plaza, 7/76'),
  (352310, 8, -1693.55, 1680.81, 20.636, 'Sacrifices plaza, 8/76'),
  (352310, 9, -1688.12, 1683.39, 20.673, 'Sacrifices plaza, 9/76'),
  (352310, 10, -1684.00, 1684.32, 20.566, 'Sacrifices plaza, 10/76'),
  (352310, 11, -1677.62, 1684.41, 20.519, 'Sacrifices plaza, 11/76'),
  (352310, 12, -1674.04, 1683.77, 20.519, 'Sacrifices plaza, 12/76'),
  (352310, 13, -1672.27, 1682.41, 20.519, 'Sacrifices plaza, 13/76'),
  (352310, 14, -1671.71, 1680.62, 20.519, 'Sacrifices plaza, 14/76'),
  (352310, 15, -1671.84, 1674.63, 20.509, 'Sacrifices plaza, 15/76'),
  (352310, 16, -1671.30, 1671.40, 20.507, 'Sacrifices plaza, 16/76'),
  (352310, 17, -1670.06, 1668.92, 20.509, 'Sacrifices plaza, 17/76'),
  (352310, 18, -1665.25, 1662.42, 20.510, 'Sacrifices plaza, 18/76'),
  (352310, 19, -1664.31, 1660.36, 20.510, 'Sacrifices plaza, 19/76'),
  (352310, 20, -1663.79, 1658.22, 20.510, 'Sacrifices plaza, 20/76'),
  (352310, 21, -1664.02, 1635.77, 20.510, 'Sacrifices plaza, 21/76'),
  (352310, 22, -1664.48, 1631.45, 20.510, 'Sacrifices plaza, 22/76'),
  (352310, 23, -1665.36, 1629.32, 20.510, 'Sacrifices plaza, 23/76'),
  (352310, 24, -1666.76, 1627.42, 20.510, 'Sacrifices plaza, 24/76'),
  (352310, 25, -1669.55, 1624.69, 20.510, 'Sacrifices plaza, 25/76'),
  (352310, 26, -1672.22, 1622.69, 20.510, 'Sacrifices plaza, 26/76'),
  (352310, 27, -1675.66, 1621.34, 20.510, 'Sacrifices plaza, 27/76'),
  (352310, 28, -1683.23, 1620.32, 20.510, 'Sacrifices plaza, 28/76'),
  (352310, 29, -1685.28, 1619.25, 20.510, 'Sacrifices plaza, 29/76'),
  (352310, 30, -1687.06, 1617.71, 20.510, 'Sacrifices plaza, 30/76'),
  (352310, 31, -1688.45, 1615.88, 20.510, 'Sacrifices plaza, 31/76'),
  (352310, 32, -1689.18, 1613.86, 20.510, 'Sacrifices plaza, 32/76'),
  (352310, 33, -1689.22, 1612.15, 20.510, 'Sacrifices plaza, 33/76'),
  (352310, 34, -1688.52, 1607.75, 20.509, 'Sacrifices plaza, 34/76'),
  (352310, 35, -1689.16, 1604.75, 20.506, 'Sacrifices plaza, 35/76'),
  (352310, 36, -1690.42, 1602.80, 20.506, 'Sacrifices plaza, 36/76'),
  (352310, 37, -1692.41, 1600.64, 20.567, 'Sacrifices plaza, 37/76'),
  (352310, 38, -1696.49, 1597.36, 20.506, 'Sacrifices plaza, 38/76'),
  (352310, 39, -1699.02, 1596.63, 20.506, 'Sacrifices plaza, 39/76'),
  (352310, 40, -1701.68, 1596.81, 20.506, 'Sacrifices plaza, 40/76'),
  (352310, 41, -1713.14, 1601.18, 20.590, 'Sacrifices plaza, 41/76'),
  (352310, 42, -1716.65, 1603.65, 20.689, 'Sacrifices plaza, 42/76'),
  (352310, 43, -1719.75, 1606.56, 20.533, 'Sacrifices plaza, 43/76'),
  (352310, 44, -1720.80, 1608.39, 20.506, 'Sacrifices plaza, 44/76'),
  (352310, 45, -1721.18, 1610.92, 20.506, 'Sacrifices plaza, 45/76'),
  (352310, 46, -1720.88, 1613.65, 20.506, 'Sacrifices plaza, 46/76'),
  (352310, 47, -1720.10, 1615.81, 20.506, 'Sacrifices plaza, 47/76'),
  (352310, 48, -1715.55, 1621.93, 20.506, 'Sacrifices plaza, 48/76'),
  (352310, 49, -1711.90, 1628.42, 20.506, 'Sacrifices plaza, 49/76'),
  (352310, 50, -1709.50, 1631.42, 20.508, 'Sacrifices plaza, 50/76'),
  (352310, 51, -1699.88, 1641.44, 20.510, 'Sacrifices plaza, 51/76'),
  (352310, 52, -1698.50, 1643.36, 20.510, 'Sacrifices plaza, 52/76'),
  (352310, 53, -1697.57, 1645.48, 20.510, 'Sacrifices plaza, 53/76'),
  (352310, 54, -1697.02, 1650.25, 20.510, 'Sacrifices plaza, 54/76'),
  (352310, 55, -1697.32, 1658.60, 20.510, 'Sacrifices plaza, 55/76'),
  (352310, 56, -1697.92, 1660.82, 20.509, 'Sacrifices plaza, 56/76'),
  (352310, 57, -1698.71, 1662.36, 20.518, 'Sacrifices plaza, 57/76'),
  (352310, 58, -1701.83, 1665.50, 20.812, 'Sacrifices plaza, 58/76'),
  (352310, 59, -1702.78, 1667.17, 20.863, 'Sacrifices plaza, 59/76'),
  (352310, 60, -1703.18, 1669.81, 20.752, 'Sacrifices plaza, 60/76'),
  (352310, 61, -1703.19, 1676.23, 20.871, 'Sacrifices plaza, 61/76'),
  (352310, 62, -1702.92, 1679.11, 20.739, 'Sacrifices plaza, 62/76'),
  (352310, 63, -1702.15, 1681.80, 20.574, 'Sacrifices plaza, 63/76'),
  (352310, 64, -1701.05, 1683.84, 20.427, 'Sacrifices plaza, 64/76'),
  (352310, 65, -1697.44, 1688.84, 20.351, 'Sacrifices plaza, 65/76'),
  (352310, 66, -1695.39, 1694.67, 20.251, 'Sacrifices plaza, 66/76'),
  (352310, 67, -1694.65, 1695.57, 20.244, 'Sacrifices plaza, 67/76'),
  (352310, 68, -1693.30, 1696.45, 20.256, 'Sacrifices plaza, 68/76'),
  (352310, 69, -1688.65, 1698.18, 20.332, 'Sacrifices plaza, 69/76'),
  (352310, 70, -1676.57, 1704.01, 20.511, 'Sacrifices plaza, 70/76'),
  (352310, 71, -1670.54, 1706.36, 20.519, 'Sacrifices plaza, 71/76'),
  (352310, 72, -1665.79, 1706.96, 20.519, 'Sacrifices plaza, 72/76'),
  (352310, 73, -1646.39, 1707.20, 20.506, 'Sacrifices plaza, 73/76'),
  (352310, 74, -1643.67, 1707.88, 20.506, 'Sacrifices plaza, 74/76'),
  (352310, 75, -1638.20, 1710.34, 20.506, 'Sacrifices plaza, 75/76'),
  (352310, 76, -1631.30, 1711.30, 20.506, 'Sacrifices plaza, 76/76'),
  (352311, 1, -1627.50, 1711.40, 21.380, 'Sacrifices bridge, 1/12'),
  (352311, 2, -1624.00, 1711.40, 22.125, 'Sacrifices bridge, 2/12'),
  (352311, 3, -1621.00, 1711.40, 22.367, 'Sacrifices bridge, 3/12'),
  (352311, 4, -1618.00, 1711.40, 22.612, 'Sacrifices bridge, 4/12'),
  (352311, 5, -1615.00, 1711.40, 22.704, 'Sacrifices bridge, 5/12'),
  (352311, 6, -1612.00, 1711.40, 22.704, 'Sacrifices bridge, 6/12'),
  (352311, 7, -1609.00, 1711.40, 22.682, 'Sacrifices bridge, 7/12'),
  (352311, 8, -1606.00, 1711.40, 22.282, 'Sacrifices bridge, 8/12'),
  (352311, 9, -1603.00, 1711.40, 21.897, 'Sacrifices bridge, 9/12'),
  (352311, 10, -1600.00, 1711.40, 21.318, 'Sacrifices bridge, 10/12'),
  (352311, 11, -1596.80, 1711.50, 20.500, 'Sacrifices bridge, 11/12'),
  (352311, 12, -1586.00, 1711.50, 20.504, 'Sacrifices bridge, 12/12'),
  (352312, 1, -1581.00, 1711.40, 20.504, 'Sacrifices garden and street, 1/74'),
  (352312, 2, -1574.13, 1710.50, 20.504, 'Sacrifices garden and street, 2/74'),
  (352312, 3, -1565.56, 1708.05, 20.504, 'Sacrifices garden and street, 3/74'),
  (352312, 4, -1557.89, 1703.77, 20.504, 'Sacrifices garden and street, 4/74'),
  (352312, 5, -1556.22, 1702.28, 20.504, 'Sacrifices garden and street, 5/74'),
  (352312, 6, -1555.27, 1700.78, 20.504, 'Sacrifices garden and street, 6/74'),
  (352312, 7, -1554.46, 1698.14, 20.504, 'Sacrifices garden and street, 7/74'),
  (352312, 8, -1554.10, 1694.79, 20.504, 'Sacrifices garden and street, 8/74'),
  (352312, 9, -1553.97, 1676.85, 20.504, 'Sacrifices garden and street, 9/74'),
  (352312, 10, -1553.56, 1667.19, 20.504, 'Sacrifices garden and street, 10/74'),
  (352312, 11, -1552.93, 1663.98, 20.504, 'Sacrifices garden and street, 11/74'),
  (352312, 12, -1550.17, 1656.23, 20.505, 'Sacrifices garden and street, 12/74'),
  (352312, 13, -1549.87, 1646.86, 20.510, 'Sacrifices garden and street, 13/74'),
  (352312, 14, -1549.14, 1644.68, 20.513, 'Sacrifices garden and street, 14/74'),
  (352312, 15, -1546.82, 1640.64, 20.515, 'Sacrifices garden and street, 15/74'),
  (352312, 16, -1544.96, 1636.00, 20.515, 'Sacrifices garden and street, 16/74'),
  (352312, 17, -1543.94, 1634.56, 20.515, 'Sacrifices garden and street, 17/74'),
  (352312, 18, -1542.18, 1633.10, 20.515, 'Sacrifices garden and street, 18/74'),
  (352312, 19, -1536.29, 1630.28, 20.515, 'Sacrifices garden and street, 19/74'),
  (352312, 20, -1531.84, 1627.14, 20.514, 'Sacrifices garden and street, 20/74'),
  (352312, 21, -1528.40, 1625.56, 20.519, 'Sacrifices garden and street, 21/74'),
  (352312, 22, -1523.19, 1624.42, 20.534, 'Sacrifices garden and street, 22/74'),
  (352312, 23, -1517.43, 1624.63, 20.551, 'Sacrifices garden and street, 23/74'),
  (352312, 24, -1510.10, 1627.43, 20.569, 'Sacrifices garden and street, 24/74'),
  (352312, 25, -1504.49, 1628.35, 20.551, 'Sacrifices garden and street, 25/74'),
  (352312, 26, -1502.39, 1629.15, 20.550, 'Sacrifices garden and street, 26/74'),
  (352312, 27, -1500.45, 1630.91, 20.551, 'Sacrifices garden and street, 27/74'),
  (352312, 28, -1498.02, 1635.14, 20.552, 'Sacrifices garden and street, 28/74'),
  (352312, 29, -1496.66, 1636.62, 20.550, 'Sacrifices garden and street, 29/74'),
  (352312, 30, -1490.02, 1638.98, 20.528, 'Sacrifices garden and street, 30/74'),
  (352312, 31, -1483.87, 1643.47, 20.514, 'Sacrifices garden and street, 31/74'),
  (352312, 32, -1474.50, 1648.61, 20.507, 'Sacrifices garden and street, 32/74'),
  (352312, 33, -1472.32, 1649.40, 20.507, 'Sacrifices garden and street, 33/74'),
  (352312, 34, -1469.51, 1649.94, 20.507, 'Sacrifices garden and street, 34/74'),
  (352312, 35, -1463.61, 1650.50, 20.507, 'Sacrifices garden and street, 35/74'),
  (352312, 36, -1460.29, 1650.47, 20.507, 'Sacrifices garden and street, 36/74'),
  (352312, 37, -1458.67, 1650.00, 20.507, 'Sacrifices garden and street, 37/74'),
  (352312, 38, -1457.44, 1649.03, 20.507, 'Sacrifices garden and street, 38/74'),
  (352312, 39, -1454.45, 1642.59, 20.507, 'Sacrifices garden and street, 39/74'),
  (352312, 40, -1442.15, 1628.19, 20.507, 'Sacrifices garden and street, 40/74'),
  (352312, 41, -1438.86, 1622.59, 20.507, 'Sacrifices garden and street, 41/74'),
  (352312, 42, -1437.48, 1620.82, 20.507, 'Sacrifices garden and street, 42/74'),
  (352312, 43, -1434.93, 1619.23, 20.507, 'Sacrifices garden and street, 43/74'),
  (352312, 44, -1430.69, 1618.62, 20.507, 'Sacrifices garden and street, 44/74'),
  (352312, 45, -1429.03, 1618.09, 20.507, 'Sacrifices garden and street, 45/74'),
  (352312, 46, -1427.14, 1616.83, 20.507, 'Sacrifices garden and street, 46/74'),
  (352312, 47, -1425.21, 1614.76, 20.507, 'Sacrifices garden and street, 47/74'),
  (352312, 48, -1424.05, 1612.76, 20.507, 'Sacrifices garden and street, 48/74'),
  (352312, 49, -1423.29, 1610.08, 20.507, 'Sacrifices garden and street, 49/74'),
  (352312, 50, -1422.89, 1601.24, 20.507, 'Sacrifices garden and street, 50/74'),
  (352312, 51, -1422.35, 1597.97, 20.505, 'Sacrifices garden and street, 51/74'),
  (352312, 52, -1414.59, 1580.23, 20.502, 'Sacrifices garden and street, 52/74'),
  (352312, 53, -1413.99, 1577.71, 20.501, 'Sacrifices garden and street, 53/74'),
  (352312, 54, -1414.06, 1575.14, 20.500, 'Sacrifices garden and street, 54/74'),
  (352312, 55, -1415.19, 1569.75, 20.501, 'Sacrifices garden and street, 55/74'),
  (352312, 56, -1416.28, 1567.71, 20.501, 'Sacrifices garden and street, 56/74'),
  (352312, 57, -1417.82, 1565.91, 20.502, 'Sacrifices garden and street, 57/74'),
  (352312, 58, -1420.76, 1563.49, 20.504, 'Sacrifices garden and street, 58/74'),
  (352312, 59, -1426.10, 1560.69, 20.505, 'Sacrifices garden and street, 59/74'),
  (352312, 60, -1432.35, 1556.46, 20.505, 'Sacrifices garden and street, 60/74'),
  (352312, 61, -1440.31, 1552.87, 20.505, 'Sacrifices garden and street, 61/74'),
  (352312, 62, -1442.44, 1552.37, 20.505, 'Sacrifices garden and street, 62/74'),
  (352312, 63, -1444.15, 1552.35, 20.505, 'Sacrifices garden and street, 63/74'),
  (352312, 64, -1447.11, 1553.20, 20.505, 'Sacrifices garden and street, 64/74'),
  (352312, 65, -1452.72, 1556.25, 20.505, 'Sacrifices garden and street, 65/74'),
  (352312, 66, -1459.34, 1557.86, 20.505, 'Sacrifices garden and street, 66/74'),
  (352312, 67, -1463.48, 1559.35, 20.505, 'Sacrifices garden and street, 67/74'),
  (352312, 68, -1467.11, 1561.77, 20.505, 'Sacrifices garden and street, 68/74'),
  (352312, 69, -1474.17, 1568.73, 20.505, 'Sacrifices garden and street, 69/74'),
  (352312, 70, -1475.94, 1570.90, 20.505, 'Sacrifices garden and street, 70/74'),
  (352312, 71, -1478.43, 1575.19, 20.505, 'Sacrifices garden and street, 71/74'),
  (352312, 72, -1480.14, 1577.31, 20.505, 'Sacrifices garden and street, 72/74'),
  (352312, 73, -1482.26, 1579.00, 20.505, 'Sacrifices garden and street, 73/74'),
  (352312, 74, -1486.50, 1581.50, 20.505, 'Sacrifices garden and street, 74/74'),
  (352313, 1, -1499.09, 1593.24, 20.505, 'Sacrifices lap, 1/52'),
  (352313, 2, -1508.03, 1603.50, 20.507, 'Sacrifices lap, 2/52'),
  (352313, 3, -1509.40, 1605.93, 20.507, 'Sacrifices lap, 3/52'),
  (352313, 4, -1509.96, 1608.17, 20.507, 'Sacrifices lap, 4/52'),
  (352313, 5, -1509.97, 1610.99, 20.508, 'Sacrifices lap, 5/52'),
  (352313, 6, -1509.38, 1613.22, 20.512, 'Sacrifices lap, 6/52'),
  (352313, 7, -1508.22, 1615.23, 20.518, 'Sacrifices lap, 7/52'),
  (352313, 8, -1504.43, 1620.17, 20.532, 'Sacrifices lap, 8/52'),
  (352313, 9, -1500.94, 1626.22, 20.546, 'Sacrifices lap, 9/52'),
  (352313, 10, -1497.50, 1630.80, 20.548, 'Sacrifices lap, 10/52'),
  (352313, 11, -1495.47, 1636.22, 20.548, 'Sacrifices lap, 11/52'),
  (352313, 12, -1494.30, 1637.72, 20.547, 'Sacrifices lap, 12/52'),
  (352313, 13, -1488.12, 1639.93, 20.513, 'Sacrifices lap, 13/52'),
  (352313, 14, -1481.97, 1644.37, 20.520, 'Sacrifices lap, 14/52'),
  (352313, 15, -1473.40, 1649.06, 20.507, 'Sacrifices lap, 15/52'),
  (352313, 16, -1470.20, 1649.83, 20.507, 'Sacrifices lap, 16/52'),
  (352313, 17, -1464.32, 1650.45, 20.507, 'Sacrifices lap, 17/52'),
  (352313, 18, -1460.94, 1650.53, 20.507, 'Sacrifices lap, 18/52'),
  (352313, 19, -1458.83, 1650.07, 20.507, 'Sacrifices lap, 19/52'),
  (352313, 20, -1457.08, 1648.51, 20.507, 'Sacrifices lap, 20/52'),
  (352313, 21, -1455.47, 1644.38, 20.507, 'Sacrifices lap, 21/52'),
  (352313, 22, -1454.29, 1642.37, 20.507, 'Sacrifices lap, 22/52'),
  (352313, 23, -1441.98, 1627.97, 20.507, 'Sacrifices lap, 23/52'),
  (352313, 24, -1437.62, 1620.95, 20.507, 'Sacrifices lap, 24/52'),
  (352313, 25, -1435.10, 1619.28, 20.507, 'Sacrifices lap, 25/52'),
  (352313, 26, -1430.44, 1618.56, 20.507, 'Sacrifices lap, 26/52'),
  (352313, 27, -1428.41, 1617.76, 20.507, 'Sacrifices lap, 27/52'),
  (352313, 28, -1426.25, 1616.00, 20.507, 'Sacrifices lap, 28/52'),
  (352313, 29, -1424.33, 1613.36, 20.507, 'Sacrifices lap, 29/52'),
  (352313, 30, -1423.25, 1609.81, 20.507, 'Sacrifices lap, 30/52'),
  (352313, 31, -1422.87, 1600.96, 20.507, 'Sacrifices lap, 31/52'),
  (352313, 32, -1422.28, 1597.71, 20.505, 'Sacrifices lap, 32/52'),
  (352313, 33, -1415.34, 1582.09, 20.503, 'Sacrifices lap, 33/52'),
  (352313, 34, -1414.15, 1578.74, 20.501, 'Sacrifices lap, 34/52'),
  (352313, 35, -1414.03, 1575.33, 20.500, 'Sacrifices lap, 35/52'),
  (352313, 36, -1415.30, 1569.51, 20.501, 'Sacrifices lap, 36/52'),
  (352313, 37, -1417.03, 1566.76, 20.501, 'Sacrifices lap, 37/52'),
  (352313, 38, -1419.83, 1564.16, 20.503, 'Sacrifices lap, 38/52'),
  (352313, 39, -1426.33, 1560.55, 20.505, 'Sacrifices lap, 39/52'),
  (352313, 40, -1431.77, 1556.79, 20.505, 'Sacrifices lap, 40/52'),
  (352313, 41, -1440.55, 1552.79, 20.505, 'Sacrifices lap, 41/52'),
  (352313, 42, -1442.68, 1552.34, 20.505, 'Sacrifices lap, 42/52'),
  (352313, 43, -1444.82, 1552.45, 20.505, 'Sacrifices lap, 43/52'),
  (352313, 44, -1447.35, 1553.31, 20.505, 'Sacrifices lap, 44/52'),
  (352313, 45, -1452.54, 1556.18, 20.505, 'Sacrifices lap, 45/52'),
  (352313, 46, -1461.01, 1558.37, 20.505, 'Sacrifices lap, 46/52'),
  (352313, 47, -1465.40, 1560.45, 20.505, 'Sacrifices lap, 47/52'),
  (352313, 48, -1468.42, 1562.96, 20.505, 'Sacrifices lap, 48/52'),
  (352313, 49, -1474.67, 1569.29, 20.505, 'Sacrifices lap, 49/52'),
  (352313, 50, -1480.01, 1577.18, 20.505, 'Sacrifices lap, 50/52'),
  (352313, 51, -1482.09, 1578.90, 20.505, 'Sacrifices lap, 51/52'),
  (352313, 52, -1486.50, 1581.50, 20.505, 'Sacrifices lap, 52/52'),
  (352314, 1, -1490.11, 1581.97, 20.505, 'Sacrifices cathedral, 1/14'),
  (352314, 2, -1492.88, 1581.91, 20.505, 'Sacrifices cathedral, 2/14'),
  (352314, 3, -1504.60, 1579.70, 20.505, 'Sacrifices cathedral, 3/14'),
  (352314, 4, -1508.00, 1579.50, 22.124, 'Sacrifices cathedral, 4/14'),
  (352314, 5, -1511.00, 1579.50, 23.724, 'Sacrifices cathedral, 5/14'),
  (352314, 6, -1514.00, 1579.50, 24.926, 'Sacrifices cathedral, 6/14'),
  (352314, 7, -1517.00, 1579.80, 26.060, 'Sacrifices cathedral, 7/14'),
  (352314, 8, -1519.50, 1580.00, 26.549, 'Sacrifices cathedral, 8/14'),
  (352314, 9, -1524.00, 1580.10, 26.558, 'Sacrifices cathedral, 9/14'),
  (352314, 10, -1528.00, 1578.80, 26.561, 'Sacrifices cathedral, 10/14'),
  (352314, 11, -1531.00, 1577.60, 26.903, 'Sacrifices cathedral, 11/14'),
  (352314, 12, -1534.00, 1576.90, 27.754, 'Sacrifices cathedral, 12/14'),
  (352314, 13, -1537.50, 1576.80, 28.524, 'Sacrifices cathedral, 13/14'),
  (352314, 14, -1540.80, 1576.60, 29.229, 'Sacrifices cathedral, 14/14');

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
  (35231, 0, 8, 0, 58, 0, 100, 0, 0, 352310, 0, 0, 80, 3523101, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - plaza done -> bridge'),
  (35231, 0, 9, 0, 58, 0, 100, 0, 0, 352311, 0, 0, 80, 3523102, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - bridge done -> gardens and street'),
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
-- A leg starts from an actionlist, never from the event that ended the last one.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3523000, 3523100, 3523101, 3523102, 3523103, 3523104);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3523100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - phase 2: riding (next boarding is Crowley)'),
  (3523100, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 12, 35230, 8, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - summon Lord Darius Crowley (boards seat 5107 himself)'),
  (3523100, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 41, 600000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - stall net'),
  (3523100, 9, 3, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 53, 2, 352310, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - go (forcedMovement 2 = RUN)'),
  (3523101, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 53, 2, 352311, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - over the bridge'),
  (3523102, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 53, 2, 352312, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sacrifices - gardens, street, back to the fork'),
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
-- facing the road. Guid block 14090300-14090309 (ACF-242 hand spawns).
DELETE FROM creature WHERE guid BETWEEN 14090300 AND 14090309;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType, Comment) VALUES
  (14090300, 900970, 0, 1, 8, -1640.00, 1725.90, 21.296, 4.712, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - street before the bridge'),
  (14090301, 900970, 0, 1, 8, -1484.08, 1655.13, 20.569, 4.900, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - leg 3 east road'),
  (14090302, 900970, 0, 1, 8, -1430.00, 1536.00, 20.615, 2.100, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - fountain garden'),
  (14090303, 900970, 0, 1, 8, -1520.50, 1590.00, 26.540, 3.400, 300, 0, 0, 'ACI-540 Sacrifices Rebel Cannon - cathedral terrace, final barrage');

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 900970;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (900970, 0, 0, 0, 11, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Rebel Cannon (Sacrifices) - spawn -> passive'),
  (900970, 0, 1, 0, 60, 0, 100, 0, 2000, 3000, 2500, 3500, 45, 3, 1, 0, 0, 0, 0, 9, 35229, 0, 30, 1, 0, 0, 0, 0, 'Rebel Cannon (Sacrifices) - volley: stalkers within 30 yd (the burning pack takes 30 % hits, 35229 row 14)'),
  (900970, 0, 2, 0, 38, 0, 100, 0, 4, 1, 0, 0, 45, 3, 2, 0, 0, 0, 0, 9, 35229, 0, 40, 1, 0, 0, 0, 0, 'Rebel Cannon (Sacrifices) - horse at the cathedral (data 4 1) -> final barrage on every burning stalker within 40 yd (35229 row 18)');
