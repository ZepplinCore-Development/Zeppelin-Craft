-- ACI-558, quest 14382 "Two By Sea" (Duskhaven, ACF-242): kill the Forsaken Machinist manning a
-- Forsaken Catapult 36283, board the catapult, Launch yourself onto one of the two Forsaken ships
-- and kill Captain Anson 36397 and Captain Morris 36399.
--
-- What the port lost (all three blocked the quest):
--   1. The two ships. They are ADT WMO placements on the donor map (Gilneas2 = map 654, tiles
--      26_35 / 27_36, SHIP_UD_TRANSPORT.WMO), not gameobjects. OA map 0 has no such placement, so
--      the captains and 15 Forsaken Sailors stood on open water. Placed here as two static
--      DESTRUCTIBLE_BUILDING GOs on stock display 8410 ND_Ship_UD_BG_Transport.wmo (the SotA Horde ship: same 7 groups,
--      same bounding box as the Cata WMO). 8410 is in vmaps GameObjectModels.dtree, so the server
--      has the deck as dynamic collision too (creatures, GetHeight, LOS). Yaw = ADT rotation.y +
--      180 deg; position = the ADT placement origin. Checked by projecting every donor sailor /
--      deck-trigger spawn into the WMO mesh: all 16 land on a deck surface within 0.1 yd.
--   2. The Forsaken Machinist 36292. TDB 4.3.4 seats it as a vehicle accessory (seat 0); the
--      Neltharion dump has no vehicle_template_accessory table and no spawn, so scope never saw
--      it and the catapults ran unmanned: hostile (faction 1735), selectable, never boardable.
--      Template via profile extra_creatures (AUTO), accessory row here.
--   3. The launch. 68659 Launch is a clone of the IoC catapult 66218 (dummy at a trajectory dest +
--      force-cast of a seat-change spell on passenger 0) and needs a script to fling the rider:
--      AC's spell_ioc_launch is exactly that script, bound here. The seat spells carried the
--      ported +1 seat drift (gen spells.py EFFECT_OVERRIDE 69434/96114), and 68659 had no
--      SpellMissile (dbc/[I-558]_spell.sql: missile 1824 = 66218's, the aim arc).
--
-- Catapult design (user decision 2026-12-17: one catapult kind in Duskhaven):
--   manned (phase 1)  : the machinist sits in seat 0, unselectable catapult shells Duskhaven
--                       (donor rows 6/7, Fiery Boulder 68591 on the triggers 36286, no damage);
--   machinist in combat: it tells the catapult (SET_DATA 2 1) -> phase 3, shelling stops;
--                       it has no target any more -> SET_DATA 2 0 -> phase 1, shelling resumes;
--   machinist dead    : SET_DATA 1 1 -> actionlist 3628310: phase 2, selectable, faction 35,
--                       clickable (spellclick 69434 = seat 0, the Launch bar);
--   rider leaves (Launch, or steps off) -> row 9 itself: despawn 3 s later, respawn 30 s
--                       later with a fresh machinist (vehicle install = accessory), shelling;
--   nobody boards in 90 s -> Eject All + the same reset.
-- The donor rows these replace are dropped in gen (cli/data/gilneas/fixtures/smartai_exclude.json
-- rows): 36283 id 9 (PASSENGER_REMOVED -> 3628302, re-hostile without a machinist), 36292 id 1
-- (casts 69434 on the catapult it already sits in: re-seats it to seat 1) and id 2 (DEATH -> cast
-- 98914 on the catapult from a dead caster). All other 36283 / 36292 rows stay AUTO.
--
-- The Forsaken Catapult 38287 (vehicle 627, 52 spawns, phase 2048) is NOT in Duskhaven: every
-- spawn is at x -1295..-816, y 1443..1741 (the 24920 bat-bombing ground, zz_[I-499]_
-- slowing_the_inevitable.sql). Nothing to move.
--
-- Needs a worldserver restart (new creature_template 36292, gameobject_template 900980 and its
-- spawns, spell_script_names, server Spell.dbc seat values) after PATCH-Z.

-- ============================================================
-- 1. The ships
-- ============================================================
DELETE FROM gameobject_template WHERE entry = 900980;
INSERT INTO gameobject_template SET
  `entry` = 900980,
  `type` = 33,                -- DESTRUCTIBLE_BUILDING: the 3.3.5a client draws a WMO display only on
                              -- types 11/15/33; a GENERIC (5) WMO GO is sent but never drawn (seen in
                              -- the F-219 client 2026-12-17: type 5 invisible, stock 191148 type 33
                              -- Pirateship.wmo and 193183 type 11 on this display drawn). Type 11 needs
                              -- TransportAnimation rows (StaticTransport::Create refuses without).
  `displayId` = 8410,
  `name` = 'Forsaken Warship',
  `IconName` = '',
  `castBarCaption` = '',
  `unk1` = '',
  `size` = 1,
  `Data0` = 1000000,          -- intactNumHits: nothing here does WMO damage; never "destroyed"
  `AIName` = '',
  `ScriptName` = '';

DELETE FROM gameobject_template_addon WHERE entry = 900980;
INSERT INTO gameobject_template_addon SET
  `entry` = 900980,
  `faction` = 0,
  `flags` = 16;               -- GO_FLAG_NOT_SELECTABLE

-- state 1 = GO_STATE_READY: AC enables a GO's collision model only in that state.
-- phaseMask 62435 = 65535 minus 4|8|16|1024|2048: the ACI-562 flood terrain swap gives those
-- phases their own Forsaken ship and shipwreck. Two By Sea (14382) runs in phase 2. GO spawn
-- phase loads at boot.
DELETE FROM gameobject WHERE guid IN (7590010, 7590011);
INSERT INTO gameobject (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state) VALUES
  (7590010, 900980, 0, 1, 62435, -2124.2591, 2669.2624, -0.4710, 0.7679449, 0, 0, 0.3746066, 0.9271839, 300, 100, 1),  -- Captain Anson's ship (ADT uid 4259429, rot.y 224)
  (7590011, 900980, 0, 1, 62435, -2224.6810, 2570.6510, -0.0618, 0.7330383, 0, 0, 0.3583679, 0.9335804, 300, 100, 1);  -- Captain Morris's ship (ADT uid 4259428, rot.y 222)

-- The crew walks and fights on the decks (user decision 2026-12-17: no rooting). The decks are
-- GO collision (dynamic tree: GetHeight / floor / LoS, phase-scoped), but the map-0 navmesh has
-- no ship, so a chase or evade planned on it went down through the hull to the player's x/y on
-- the hold floor (F-219 rounds 3 and 5). Phase 2 - the only phase the crew lives in - now walks
-- the SERVER-ONLY swap navmesh 653: map 0 plus both ships baked into the mmaps_generator input
-- (cli/data/terrain_swaps.json "4714".server_swaps, `zep world terrain swap-server-maps 4714
-- --stage-navmesh data/swapnav`), chosen by phase_definitions mask 2 -> terrainswapmap 653
-- (_profile terrain_swap_overrides). PathGenerator::SelectNavMesh takes the swap mesh when it
-- has floor at both ends, so a deck-to-deck chase stays on the planks. Client terrain is
-- unchanged (ZepTerrain.lua treats 653 as base).
-- Ground 1 / Swim 1 / Flight 0 = the stock values for these humanoids; Rooted 0, Chase 0 (run).
DELETE FROM creature_template_movement WHERE CreatureId IN (36396, 36397, 36399);
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random) VALUES
  (36396, 1, 1, 0, 0, 0, 0),  -- Forsaken Sailor (15 on the two decks)
  (36397, 1, 1, 0, 0, 0, 0),  -- Captain Anson (cabin, Anson's ship)
  (36399, 1, 1, 0, 0, 0, 0);  -- Captain Morris (cabin, Morris's ship)

-- Round 5's re-root rows (SET_ROOT on aggro / respawn / reached home) are retired with the
-- rooting; this DELETE removes them from a DB that still has them.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (36396, 36397, 36399) AND id IN (10, 11, 12);

-- ============================================================
-- 2. The machinist rides the catapult (TDB 4.3.4 row)
-- ============================================================
-- summontype 6 = TEMPSUMMON_CORPSE_TIMED_DESPAWN 30 s; minion 0. The catapult's respawn
-- (vehicle install) re-summons it.
DELETE FROM vehicle_template_accessory WHERE entry = 36283;
INSERT INTO vehicle_template_accessory (entry, accessory_entry, seat_id, minion, description, summontype, summontimer) VALUES
  (36283, 36292, 0, 0, 'Forsaken Catapult - Forsaken Machinist (ACI-558)', 6, 30000);

-- Its gun (2552 Monster - Gun, as the Duskhaven Watchmen): drawn in hand and gives Shoot its bullet.
DELETE FROM creature_equip_template WHERE CreatureID = 36292;
INSERT INTO creature_equip_template (CreatureID, ID, ItemID1, ItemID2, ItemID3) VALUES
  (36292, 1, 0, 0, 2552);

-- Machinist: tell the catapult when it fights, gives up, dies. Target = its own catapult, stored
-- by donor row 0 (JUST_SUMMONED -> STORE_TARGET_LIST 1 = invoker = the catapult that summoned it
-- as accessory; every catapult reset summons a new machinist, so it is always current). Not
-- "closest 36283 within 10 yd", which could pick another catapult.
-- The machinist keeps its seat for good (dbc/[I-558]_spell.sql: ride aura 69434 permanent; its donor
-- duration of 60 s dropped every machinist under its catapult one minute after each spawn).
-- A seated passenger never evades (Creature::SelectVictim returns early on a vehicle) and so stays
-- "engaged" for good: SMART_EVENT_EVADE and UPDATE_OOC never fire, AGGRO only the first time. Hence
-- row 12 polls (every 5 s, only while it is not melee attacking, condition below), and in every later
-- fight row 15 (DAMAGED) and row 16 (poll every 1 s while it IS melee attacking, for a fight in which
-- nobody hits it) stop the shelling again. Rows 21/22 on the catapult ignore repeats (phase masks).
-- DAMAGED needs a max damage in event_param2: 0 there rejects every hit.
-- Rows 13/14: the catapult's own PASSENGER_BOARDED rows (donor 1-4, phase 1: catapult unselectable
-- + passive, machinist selectable) never run for the accessory: the machinist boards while the
-- catapult is still in event phase 0, so seat 0's PASSENGER_NOT_SELECTABLE flag stayed on the
-- machinist (no nameplate, untargetable) and the catapult stayed a hostile, attackable mob (F-219
-- 2026-12-17). 1 s after it is summoned (seated by then, in or out of combat) the machinist clears the flag on itself and
-- tells the catapult (SET_DATA 3 1 -> row 23) to take the manned state.
-- Row 17: the seat holds it still, so with melee only it could not touch a player more than about 5 yd
-- from the seat. It shoots instead: 41440 Shoot, a stock creature Shoot that scales with creature level
-- and has NO minimum range (0-45 yd). The usual 6660 has a 5 yd minimum plus both combat reaches, which
-- leaves a ring round the catapult where neither melee nor the gun reaches. Closer than 1 yd (edge to
-- edge) it uses melee; 36 yd covers a hunter's reach. The gun is its creature_equip_template row (loads at boot).
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36292 AND id IN (10, 11, 12, 13, 14, 15, 16, 17);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_param4, target_x, target_y, target_z, target_o, comment) VALUES
  (36292, 0, 10, 0, 6, 0, 100, 0, 0, 0, 0, 0, 0, 45, 1, 1, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - On Death - Set Data 1 1 Forsaken Catapult (free the catapult, ACI-558)'),
  (36292, 0, 11, 0, 4, 0, 100, 0, 0, 0, 0, 0, 0, 45, 2, 1, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - On Aggro - Set Data 2 1 Forsaken Catapult (stop shelling, ACI-558)'),
  (36292, 0, 12, 0, 0, 0, 100, 0, 5000, 5000, 5000, 5000, 0, 45, 2, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - Every 5 s, not attacking anyone (condition) - Set Data 2 0 Forsaken Catapult (resume shelling, ACI-558)'),
  (36292, 0, 13, 14, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 19, 33554688, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - 1 s after spawn (IC or OOC) - Remove Unit Flags NOT_SELECTABLE, IMMUNE_TO_PC (seat flag, ACI-558)'),
  (36292, 0, 14, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 45, 3, 1, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - Linked - Set Data 3 1 Forsaken Catapult (manned, ACI-558)'),
  (36292, 0, 15, 0, 32, 0, 100, 0, 1, 9999999, 0, 0, 0, 45, 2, 1, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - On Damaged - Set Data 2 1 Forsaken Catapult (stop shelling, later fights, ACI-558)'),
  (36292, 0, 16, 0, 0, 0, 100, 0, 1000, 1000, 1000, 1000, 0, 45, 2, 1, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Machinist - Every 1 s, attacking someone (condition) - Set Data 2 1 Forsaken Catapult (stop shelling, ACI-558)');
INSERT INTO smart_scripts SET
  entryorguid = 36292,
  source_type = 0,
  id = 17,
  event_type = 9,          -- RANGE: victim between event_param5 and event_param6 yd (edge to edge)
  event_chance = 100,
  event_param1 = 500,
  event_param2 = 1000,
  event_param3 = 2300,
  event_param4 = 3900,
  event_param5 = 1,
  event_param6 = 36,
  action_type = 11,
  action_param1 = 41440,
  target_type = 2,
  comment = 'Forsaken Machinist - Victim at 1-36 yd - Cast Shoot (fights back from the seat, ACI-558)';

-- Row 12 only while the machinist is not melee attacking, row 16 only while it is (21 UNIT_STATE, 2 = UNIT_STATE_MELEE_ATTACKING;
-- ConditionTarget 1 = itself).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup IN (13, 17) AND SourceEntry = 36292 AND SourceId = 0;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (22, 13, 36292, 0, 0, 21, 1, 2, 0, 0, 1, 0, 0, '', 'Forsaken Machinist row 12 (resume shelling): only while not melee attacking (ACI-558)'),
  (22, 17, 36292, 0, 0, 21, 1, 2, 0, 0, 0, 0, 0, '', 'Forsaken Machinist row 16 (stop shelling): only while melee attacking (ACI-558)');

-- ============================================================
-- 3. The catapult
-- ============================================================
-- event phases: 1 manned (donor), 2 free / ridden (donor), 3 manned + machinist fighting (new).
-- Rows that can run while a player rides (charms) the catapult carry event_flags 0x200
-- WHILE_CHARMED, or SmartScript skips them (Summons guidance, 24920 bat).
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36283 AND id IN (9, 20, 21, 22, 23, 24, 25, 26, 27);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_param4, target_x, target_y, target_z, target_o, comment) VALUES
  (36283, 0, 9, 0, 28, 2, 100, 512, 0, 0, 0, 0, 0, 41, 3000, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Passenger Removed (phase 2) - Despawn in 3 s, respawn in 30 s (reset, ACI-558)'),
  (36283, 0, 20, 0, 38, 5, 100, 0, 1, 1, 0, 0, 0, 80, 3628310, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Data 1 1 (machinist dead) - Run Script 3628310 (ACI-558)'),
  (36283, 0, 21, 0, 38, 1, 100, 0, 2, 1, 0, 0, 0, 22, 3, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Data 2 1 (machinist fighting) - Set Event Phase 3 (stop shelling, ACI-558)'),
  (36283, 0, 22, 0, 38, 4, 100, 0, 2, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Data 2 0 (machinist evaded) - Set Event Phase 1 (shell again, ACI-558)'),
  (36283, 0, 23, 24, 38, 0, 100, 0, 3, 1, 0, 0, 0, 18, 33554688, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Data 3 1 (machinist seated) - Set Unit Flags NOT_SELECTABLE, IMMUNE_TO_PC (ACI-558)'),
  (36283, 0, 24, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Linked - Set React Passive (ACI-558)'),
  (36283, 0, 25, 0, 27, 2, 100, 512, 0, 0, 0, 0, 0, 80, 3628312, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Passenger Boarded (phase 2) - Run Script 3628312 (ridden: stop the 90 s free timer, ACI-558)'),
  (36283, 0, 26, 0, 0, 5, 100, 0, 20000, 20000, 20000, 20000, 0, 41, 0, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Every 20 s, manned (phase 1 or 3) but no live machinist within 3 yd (conditions) - Despawn, respawn in 30 s (watchdog, ACI-558)'),
  (36283, 0, 27, 0, 11, 0, 100, 0, 0, 0, 0, 0, 0, 211, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - On Respawn - Keep the event phase through evade (ACI-558: evade set phase 0, row 20 never fired and the catapult stayed crewless)');

-- Row 26 only fires when no live Forsaken Machinist is within 3 yd of the catapult (ConditionTarget 1 =
-- the catapult itself; an UPDATE event has no invoker).
-- Rows 9 and 25 only react to a PLAYER passenger (ConditionTarget 0 = invoker = the passenger). The
-- dead machinist leaves seat 0 when its corpse goes (summontype 6, 30 s): unguarded, that fired row 9
-- on a freed catapult 30 s after the kill and reset it before anyone could board (2026-12-17).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup IN (10, 26, 27) AND SourceEntry = 36283 AND SourceId = 0;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (22, 10, 36283, 0, 0, 31, 0, 4, 0, 0, 0, 0, 0, '', 'Forsaken Catapult row 9 (passenger removed): only a player passenger (ACI-558)'),
  (22, 26, 36283, 0, 0, 31, 0, 4, 0, 0, 0, 0, 0, '', 'Forsaken Catapult row 25 (passenger boarded): only a player passenger (ACI-558)'),
  (22, 27, 36283, 0, 0, 29, 1, 36292, 3, 0, 1, 0, 0, '', 'Forsaken Catapult row 26 watchdog: no live Forsaken Machinist within 3 yd (ACI-558)');

-- 3628310: the machinist is dead -> boardable vehicle. 90 s to board, then reset.
-- One reset path: every reset is a FORCE_DESPAWN with a 30 s respawn, so the catapult always comes back
-- from its template (faction 1735, flags, npcflag) with a fresh machinist accessory. Row 9 despawns
-- directly instead of calling an actionlist: PASSENGER_REMOVED fires inside the Eject All step of
-- 3628310 / 3628312, and SAI refuses to replace a timed actionlist from inside one ("trying to
-- overwrite timed action list from a timed action"), so the old 3628311 call was dropped there.
-- 3628312 (rider idle 120 s) ends in its own despawn too: its Eject fired row 9 from inside the list,
-- so the catapult was left in phase 2 with no list running.
-- Row 27 keeps the SAI phase through evade: OnReset set phase 0, where row 20 (machinist died) cannot
-- fire - 14000367 sat unselectable, faction 1735, with no machinist, for good (2026-12-17).
-- Row 26 is a watchdog for any other way a manned catapult (phase 1/3) loses its machinist.
-- 3628312: a rider boarded. Calling it replaces 3628310, so the 90 s "nobody boarded" eject no
--          longer throws out a player who is aiming (F-219 2026-12-17: boarded ~60 s after the
--          machinist died, ejected while aiming). No more clicks while ridden: a second player's
--          click took seat 1 (no bar) and kept the catapult up. 120 s AFK guard, then the reset.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3628310, 3628311, 3628312);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_param4, target_x, target_y, target_z, target_o, comment) VALUES
  (3628310, 9, 0, 0, 0, 0, 100, 512, 0, 0, 0, 0, 0, 11, 50630, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Cast Eject All Passengers (the dead machinist keeps seat 0 until its corpse goes; the Ride spell 69434 asks for seat 0)'),
  (3628310, 9, 1, 0, 0, 0, 100, 512, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Set Event Phase 2 (free)'),
  (3628310, 9, 2, 0, 0, 0, 100, 512, 0, 0, 0, 0, 0, 19, 33554432, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Remove Unit Flag NOT_SELECTABLE'),
  (3628310, 9, 3, 0, 0, 0, 100, 512, 0, 0, 0, 0, 0, 2, 35, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Set Faction 35 (clickable)'),
  (3628310, 9, 4, 0, 0, 0, 100, 512, 90000, 90000, 0, 0, 0, 11, 50630, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Cast Eject All Passengers (nobody launched in 90 s)'),
  (3628310, 9, 5, 0, 0, 0, 100, 512, 1000, 1000, 0, 0, 0, 41, 0, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Despawn, respawn in 30 s (new machinist)'),
  (3628311, 9, 0, 0, 0, 0, 100, 512, 3000, 3000, 0, 0, 0, 41, 0, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Despawn, respawn in 30 s (only for catapults loaded before row 9 despawned directly; unused after a restart)'),
  (3628312, 9, 0, 0, 0, 0, 100, 512, 0, 0, 0, 0, 0, 83, 16777216, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Remove Npc Flag SPELLCLICK (ridden)'),
  (3628312, 9, 1, 0, 0, 0, 100, 512, 120000, 120000, 0, 0, 0, 11, 50630, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Cast Eject All Passengers (rider idle 120 s)'),
  (3628312, 9, 2, 0, 0, 0, 100, 512, 1000, 1000, 0, 0, 0, 41, 0, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Catapult - Script - Despawn, respawn in 30 s (new machinist)');

-- ============================================================
-- 4. Launch: fling the rider to the aimed point
-- ============================================================
-- 68659 = 66218 (IoC catapult Launch) clone: effect 1 FORCE_CAST 96114 on TARGET_UNIT_PASSENGER_0.
-- spell_ioc_launch: safe-fall aura 66251 on the hit passenger, ExitVehicle, MoveJump to the
-- spell's destination (speed from the client's aim elevation).
DELETE FROM spell_script_names WHERE spell_id = 68659;
INSERT INTO spell_script_names (spell_id, ScriptName) VALUES
  (68659, 'spell_ioc_launch');
-- Effect 0 (DUMMY) of the Cata spell also has target B = 8 TARGET_UNIT_DEST_AREA_ENTRY with a 20 yd
-- radius, which stock 66218 does not have. Without a condition an ENTRY target takes everyone, and
-- the script flings every PLAYER the spell hits: a second player already on the ship was thrown too.
-- Creatures only for effect 0; the rider is hit by effect 1 (passenger 0).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 13 AND SourceGroup = 1 AND SourceEntry = 68659;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (13, 1, 68659, 0, 0, 31, 0, 3, 0, 0, 0, 0, 0, '', 'Forsaken Catapult Launch - area dummy at the landing point hits creatures only, never other players');
