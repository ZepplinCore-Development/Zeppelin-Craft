-- ACI-546 / ACI-499: 26706 Endgame - "Jump on a Hippogryph when Tobias signals you and destroy the Forsaken Zeppelin."
--
-- The invasion is Sylvanas's own, without the Horde (Justin 2026-12-29, as ACI-535): retail's Horde gunship and orc crew
-- are a Forsaken zeppelin and crew here. Entries, stats, spots and scripts are the donor's / ours; only looks, names,
-- weapons, faction and text changed.
--
-- Donor state: Neltharion shortcut the whole encounter. Hippogryph 43747's spellclick (56685) ran actionlist
-- 4374700 = Fade to Black + KILL_CREDIT 43729 after 1.5 s, so the quest finished on the click (user report
-- 2026-12-19). Retail (TDB 4.3.4 spellclick 81877 "Summon Hippogryph" -> vehicle 43751) flew the player to a
-- Horde gunship, Lorna's boarding party fought the crew and Korm Bonegrind "The Machinist", the furnace was
-- rigged and the ship blew up. No donor carries the flight path, the gunship (retail transport) or the crew
-- scripts, so this file rebuilds the encounter on our data:
--
--  1. Click Hippogryph 43747 (spellclick 56685, conditions 18 = 26706 taken, both AUTO): SPELLHIT 56685 summons
--     the ride 43751 at the clicked bird with flags 3 (PersonalSpawn 1 + PreferUnit 2: the clicker is the
--     summoner and the only viewer; flags 1 alone made the clicked bird the summoner and hid the ride from
--     everyone). The clicked bird leaves (FORCE_DESPAWN, back after 30 s). 43751 JUST_SUMMONED: its summoner
--     casts Ride Vehicle Hardcoded (46598) on it - vehicle 641 seat 0 (CAN_CONTROL, the 24920 bat's rail).
--  2. PASSENGER_BOARDED (WHILE_CHARMED 0x200: the CAN_CONTROL seat charms the bird, ACI-545) -> actionlist
--     4375100: if no zeppelin is up, summon Lorna Crowley (deck) 900969 on the deck, whose JUST_SUMMONED raises the
--     Forsaken zeppelin 900982 (type 33 WMO GO, transport_zeppelin.wmo display 3031, server collision in
--     GameObjectModels.dtree) over the bay and mans it; store the rider; Flight 280% (50345); fly path 437510 (26 yd/s) from the
--     dock up beside the zeppelin, then path 437511 (10 yd/s) under the balloon, between two rigging cables and
--     over the rail down onto the fore deck, where the rider is set down: one continuous flight, no TELEPORT (ACI-546; it drew a jump and a
--     loading screen). EXIT_VEHICLE leaves the rider at the bird's own position, so the last point IS the
--     landing spot. The legs and the drop are TIMED (a ridden CAN_CONTROL vehicle runs PossessedAI, WAYPOINT_*
--     events are unreliable: reference_charmed_vehicle_waypoint_events_possessedai).
--  3. ONE zeppelin for everybody (ACI-546): Lorna 900969 runs it, a later rider joins the one that is up. Her crew is
--     held passive until the first landing, so it does not attack a rider in the air:
--     Captain Moulder 43567 (retail: Korm Bonegrind) and three Forsaken Crewmen 42141 (retail: Gunship Grunts). Lorna's landing line follows. The bird goes in a
--     puff of smoke. The bird does NOT cast it: a cast effect hangs on the caster's model and is deleted with
--     it, so Poof 12244 on the bird never showed (ACI-546). Four invisible stalkers 17090 (stock,
--     display 11686) stand under its head, rear and wings, are summoned with the rider's exit so the client has
--     them before the cast, and cast Spawn Smoke x2 (4335). The client fades a despawned creature out over 1 s,
--     longer than the smoke lasts, so 0.4 s into the smoke the bird takes the invisible display 11686: a
--     display change swaps the model at once. The despawn follows, unseen.
--     The deck is baked into the navmesh of terrain swap 656, the one phase 2048 walks on (cli/data/terrain_swaps.json "swap_gameobjects"), so the crew
--     and the player's pet move and fight on it (ACI-546). Moving or turning the ship, or showing it in a phase
--     that resolves to another swap, needs that entry changed and `zep world terrain swap-navmesh 4714` run again.
--     Lorna stays rooted, passive and IMMUNE_TO_NPC.
--  4. The captain JUST_DIED -> SET_DATA 1 1 on the closest deck Lorna -> her list 90096900: crewmen passive, "charges
--     set" line, furnace explosions (46419 / 46225 cosmetic). With the big explosion every player on the deck casts
--     the dummy 56685 on her, which makes each of them the invoker of her SPELLHIT rows: KILL_CREDIT 43729 (also for
--     the dead) and, for the living, the invisible vehicle Parachute 900973, which its own player boards (46598).
--     A rider still in the seat of the hippogryph gets neither.
--     900973 PASSENGER_BOARDED -> its list 90097300: path 9009731 (28 yd/s) throws the rider up and out over the
--     rail between two rigging cables (the balloon is right above, so out and not up), then Parachute (54168) opens and path 9009732 (17 yd/s) drifts down to the Keel Harbor dock
--     beside Lorna 43727. No TELEPORT and no Fade to Black (ACI-546): one continuous view. The rider leaves
--     the seat just above the planks and lands under the parachute, so there is no fall damage. A vehicle and
--     not a jump: SAI JUMP_TO_POS moves creatures only, and the seat also brings a hunter's pet along.
--     Its seat 9574 has no CAN_CONTROL, so 900973 is not charmed and runs its own SmartAI.
--     900973 is NOT a personal spawn: with flags 1 the rider's client never got the vehicle (ACI-546), and other
--     players could not see the rider hanging in it. Its model is invisible.
--     The zeppelin blows up and is gone about 4 s after the launch, with Lorna and the crew. If somebody is flying
--     in or has landed since the launch, it stays and gets a new captain and crew for them instead.
--     The zeppelin, Lorna and the crew are in a phase bit of their own, 4194304 (0x400000). phase_definitions row 9 (end of
--     this file) adds it to a player with 26706 in progress or wearing the hidden marker 67673, which the hippogryph
--     gives its rider and the parachute takes 3.1 s after the launch, just after the big explosion. So it vanishes for
--     the player who was blown off it and stays for the others. The marker also carries a rider whose quest a group
--     member finished while they were still in the air. It must be a phase aura (261): only those make PhaseMgr look
--     again. Not object visibility conditions (type 30): a type 33 GO is always visible and ignores them.
--     That explosion (46225) comes from a stalker 32780 of each launched player's own, which nobody else sees.
--  5. Nobody on the deck and nobody flying in: Lorna removes the zeppelin (first check after 60 s, then every 20 s).
--     Players in GM mode do not count as somebody.
--
-- Deck coordinates: zeppelin origin (-1091, 2178, 111.4), orientation 0 (nose west, towards Keel Harbor), so a
-- ship-local point (lx, ly, lz) is world (-1091 + lx, 2178 + ly, 111.4 + lz); the middle line is ly -7.8. Nobody
-- drops to the floor until they first move, so every z below is the plank height in the drawn (HD) WMO triangles
-- (ACI-546); the collision floor is at most 0.25 yd off. One open deck, lx -19..6, ly -15..0: z -15 at the nose,
-- sloping down to -18.1 aft. In its middle the roof of the companionway (lx -8.5..-2) and the open stairs
-- (lx -2..0); aft of lx 7 the engine. Balloon from z -7.7 up. Kit: Zeppelin-Tools/agent-wow-i499eg/zep/.
--
-- Limits: a player who is dead when the captain dies gets the credit but no parachute.
-- New templates (43751, 43567, 42141, 900969, 900973) and GO 900982 load at worldserver boot only. 900973 also
-- needs vehicle 1419 / seat 9574 (dbc/[I-546]_vehicle.sql, [I-546]_vehicleseat.sql) on server and client.

-- ============================================================
-- The ship: the Undercity zeppelin (hand GO 900982; ACF-242 hand GO block 900980+)
-- ============================================================
DELETE FROM gameobject_template WHERE entry = 900982;
INSERT INTO gameobject_template SET
  `entry` = 900982,
  `type` = 33,                -- DESTRUCTIBLE_BUILDING: the 3.3.5a client draws a WMO display only on types 11/14/15/33
                              -- (reference_wmo_gameobject_type); 33 is also infinitely visible (IsInfiniteGameObject)
  `displayId` = 3031,         -- World\wmo\transports\transport_zeppelin\transport_zeppelin.wmo, the Undercity zeppelins 164871 /
                              -- 176495 (in GameObjectModels.dtree; Justin 2026-12-29: Forsaken ship, not the Horde gunship 8253)
  `name` = 'Forsaken Zeppelin',
  `IconName` = '',
  `castBarCaption` = '',
  `unk1` = '',
  `size` = 1,
  `Data0` = 1000000,          -- intactNumHits: nothing does WMO damage here
  `AIName` = '',
  `ScriptName` = '';

DELETE FROM gameobject_template_addon WHERE entry = 900982;
INSERT INTO gameobject_template_addon SET
  `entry` = 900982,
  `faction` = 0,
  `flags` = 16;               -- GO_FLAG_NOT_SELECTABLE

-- ============================================================
-- Hippogryph ride 43751 (donor template: vehicle 641, as Captured Riding Bat 38540)
-- ============================================================
DELETE FROM creature_template WHERE entry = 43751;
INSERT INTO creature_template SET
  `entry` = 43751,
  `name` = 'Hippogryph',
  `subname` = NULL,
  `IconName` = '',
  `minlevel` = 12,
  `maxlevel` = 12,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33554432,    -- NOT_SELECTABLE (as the bat)
  `unit_flags2` = 2048,
  `type` = 1,
  `type_flags` = 0,
  `VehicleId` = 641,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `ScriptName` = '';

DELETE FROM creature_template_model WHERE CreatureID = 43751;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (43751, 0, 22473, 0.8, 1, 0);       -- the same bird as the clickable 43747

DELETE FROM creature_template_movement WHERE CreatureId = 43751;
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random, InteractionPauseTimer) VALUES
  (43751, 0, 0, 1, 0, 0, 0, 0);       -- CanFly: the waypoint splines fly (as 38540)

-- Dock -> up beside the zeppelin -> under the balloon, over the rail between two cables (bird and rider 2 yd clear, wings
-- at +-3 yd 1 yd clear) -> the fore deck.
-- `velocity` of the first point is the speed of the whole smooth leg. Leg 2 starts while leg 1 still runs, from
-- wherever the bird is, so the flight never stops. Last point = landing (ship-local -12.3, -8.5, plank -16.5 + 0.1).
DELETE FROM waypoint_data WHERE id IN (437510, 437511);
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(437510, 1, -1275.0, 2128.0, 20.0, NULL, 26, 0, 1, 1, 0, 100, 0),
(437510, 2, -1240.0, 2114.0, 48.0, NULL, 26, 0, 1, 1, 0, 100, 0),
(437510, 3, -1195.0, 2102.0, 76.0, NULL, 26, 0, 1, 1, 0, 100, 0),
(437510, 4, -1160.0, 2104.0, 93.0, NULL, 26, 0, 1, 1, 0, 100, 0),
(437510, 5, -1132.0, 2116.0, 99.5, NULL, 26, 0, 1, 1, 0, 100, 0),
(437511, 1, -1113.0, 2134.0, 101.0, NULL, 10, 0, 1, 1, 0, 100, 0),
(437511, 2, -1101.5, 2151.0, 100.0, NULL, 10, 0, 1, 1, 0, 100, 0),
(437511, 3, -1099.2, 2161.0, 98.6, NULL, 10, 0, 1, 1, 0, 100, 0),
(437511, 4, -1100.4, 2166.0, 96.7, NULL, 10, 0, 1, 1, 0, 100, 0),
(437511, 5, -1103.3, 2169.5, 94.98, NULL, 10, 0, 1, 1, 0, 100, 0);

DELETE FROM smart_scripts WHERE entryorguid = 43751 AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 43751, source_type = 0, id = 0, link = 0,
  event_type = 54,
  action_type = 86, action_param1 = 46598, action_param2 = 2, action_param3 = 23,
  target_type = 1,
  comment = 'Hippogryph (ride) - On just summoned - Summoner casts Ride Vehicle Hardcoded on me';
INSERT INTO smart_scripts SET
  entryorguid = 43751, source_type = 0, id = 1, link = 0,
  event_type = 27, event_flags = 512,
  action_type = 80, action_param1 = 4375100, action_param2 = 2, action_param3 = 1,
  target_type = 1,
  comment = 'Hippogryph (ride) - On passenger boarded (while charmed) - Run actionlist (zeppelin, flight, timed drop on the deck)';
INSERT INTO smart_scripts SET
  entryorguid = 43751, source_type = 0, id = 2, link = 0,
  event_type = 28, event_flags = 512,
  action_type = 41, action_param1 = 5000,
  target_type = 1,
  comment = 'Hippogryph (ride) - On passenger removed - Despawn after 5 s (backstop: the actionlist still has to wake the crew after the exit and then despawns the ride itself)';
INSERT INTO smart_scripts SET
  entryorguid = 43751, source_type = 0, id = 3, link = 0,
  event_type = 27, event_flags = 512,
  action_type = 75, action_param1 = 67673,
  target_type = 23,
  comment = 'Hippogryph (ride) - On passenger boarded (while charmed) - Rider gets the hidden marker 67673: keeps seeing the zeppelin even if a group member finishes the quest for them';

-- Actionlist (inside a timed list `unit` is null: PreferUnit summons here would be skipped). Lorna is summoned at a
-- POSITION target, where the core ignores PersonalSpawn: she, the ship and the crew are there for everybody. The
-- conditions of rows 0 and 5 are at the end of this file. Times measured in Track A (ACI-546).
DELETE FROM smart_scripts WHERE entryorguid = 4375100 AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 0, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 12, action_param1 = 900969, action_param2 = 8,
  target_type = 8, target_x = -1107.0, target_y = 2172.5, target_z = 95.78, target_o = 5.6,
  comment = 'Hippogryph (ride) - Actionlist - No zeppelin yet (condition): summon Lorna Crowley (deck), who raises it with its crew';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 1, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 64, action_param1 = 1,
  target_type = 23,
  comment = 'Hippogryph (ride) - Actionlist - Store the rider (summoner) as target list 1';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 2, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 75, action_param1 = 50345,
  target_type = 1,
  comment = 'Hippogryph (ride) - Actionlist - Add aura Flight 280%';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 3, link = 0,
  event_type = 0, event_flags = 512, event_param1 = 1000, event_param2 = 1000,
  action_type = 232, action_param1 = 437510,
  target_type = 1,
  comment = 'Hippogryph (ride) - Actionlist - After 1 s fly path 437510 (26 yd/s) up to the zeppelin';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 4, link = 0,
  event_type = 0, event_flags = 512, event_param1 = 7200, event_param2 = 7200,
  action_type = 232, action_param1 = 437511,
  target_type = 1,
  comment = 'Hippogryph (ride) - Actionlist - Just before leg 1 ends: glide path 437511 (10 yd/s) over the rail onto the deck';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 5, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 12, action_param1 = 900969, action_param2 = 8,
  target_type = 8, target_x = -1107.0, target_y = 2172.5, target_z = 95.78, target_o = 5.6,
  comment = 'Hippogryph (ride) - Actionlist - The zeppelin went down just after the take-off (condition): raise a new one';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 6, link = 0,
  event_type = 0, event_flags = 512, event_param1 = 7500, event_param2 = 7500,
  action_type = 203,
  target_type = 29,
  comment = 'Hippogryph (ride) - Actionlist - The bird stands on the planks - Rider exits vehicle (set down at the bird, no teleport)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 7, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 12, action_param1 = 17090, action_param2 = 3, action_param3 = 5000,
  target_type = 8, target_x = -1104.66, target_y = 2170.97, target_z = 95.29, target_o = 0,
  comment = 'Hippogryph (ride) - Actionlist - Summon invisible smoke stalker at the bird, head (5 s)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 8, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 12, action_param1 = 17090, action_param2 = 3, action_param3 = 5000,
  target_type = 8, target_x = -1102.69, target_y = 2168.84, target_z = 94.8, target_o = 0,
  comment = 'Hippogryph (ride) - Actionlist - Summon invisible smoke stalker at the bird, rear (5 s)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 9, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 12, action_param1 = 17090, action_param2 = 3, action_param3 = 5000,
  target_type = 8, target_x = -1104.67, target_y = 2168.23, target_z = 95.29, target_o = 0,
  comment = 'Hippogryph (ride) - Actionlist - Summon invisible smoke stalker at the bird, left wing (5 s)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 10, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 12, action_param1 = 17090, action_param2 = 3, action_param3 = 5000,
  target_type = 8, target_x = -1101.93, target_y = 2170.77, target_z = 94.61, target_o = 0,
  comment = 'Hippogryph (ride) - Actionlist - Summon invisible smoke stalker at the bird, right wing (5 s)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 11, link = 0,
  event_type = 0, event_flags = 512, event_param1 = 500, event_param2 = 500,
  action_type = 100, action_param1 = 1,
  target_type = 19, target_param1 = 900969, target_param2 = 30,
  comment = 'Hippogryph (ride) - Actionlist - Hand the rider (list 1) to Lorna (deck) for the landing line';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 12, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 45, action_param1 = 2, action_param2 = 1,
  target_type = 19, target_param1 = 900969, target_param2 = 30,
  comment = 'Hippogryph (ride) - Actionlist - Set data 2 1 on Lorna (deck) - a rider has landed';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 13, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 86, action_param1 = 4335, action_param2 = 2, action_param3 = 11, action_param4 = 17090, action_param5 = 10,
  target_type = 1,
  comment = 'Hippogryph (ride) - Actionlist - All four smoke stalkers cast Spawn Smoke x2 (4335; must not hang on the bird, it is deleted with it)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 14, link = 0,
  event_type = 0, event_flags = 512, event_param1 = 400, event_param2 = 400,
  action_type = 3, action_param2 = 11686,
  target_type = 1,
  comment = 'Hippogryph (ride) - Actionlist - Smoke at its thickest - The bird takes the invisible display 11686 (gone at once; a despawn fades for over a second)';
INSERT INTO smart_scripts SET
  entryorguid = 4375100, source_type = 9, id = 15, link = 0,
  event_type = 0, event_flags = 512,
  action_type = 41, action_param1 = 300,
  target_type = 1,
  comment = 'Hippogryph (ride) - Actionlist - The invisible ride despawns 0.3 s later';

-- ============================================================
-- Clickable Hippogryph 43747: the click now summons the ride (replaces donor actionlist 4374700;
-- generator: smartai_exclude rows [0, 43747, 0])
-- ============================================================
DELETE FROM smart_scripts WHERE entryorguid = 43747 AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 43747, source_type = 0, id = 0, link = 1,
  event_type = 8, event_param1 = 56685,
  action_type = 12, action_param1 = 43751, action_param2 = 3, action_param3 = 120000, action_param6 = 3,
  target_type = 1,
  comment = 'Hippogryph - On spellclick (56685) - Summon ride Hippogryph 43751 here (personal, clicker = summoner)';
INSERT INTO smart_scripts SET
  entryorguid = 43747, source_type = 0, id = 1, link = 0,
  event_type = 61,
  action_type = 41, action_param1 = 0, action_param2 = 30,
  target_type = 1,
  comment = 'Hippogryph - Linked - Leave (the ride takes off in its place), back in 30 s';

-- ============================================================
-- Deck actors
-- ============================================================
-- Lorna Crowley (deck) 900969 (ACF-242 hand creature block). Passive, rooted, immune to the crew.
DELETE FROM creature_template WHERE entry = 900969;
INSERT INTO creature_template SET
  `entry` = 900969,
  `name` = 'Lorna Crowley',
  `subname` = NULL,
  `IconName` = '',
  `minlevel` = 12,
  `maxlevel` = 12,
  `exp` = 0,
  `faction` = 2163,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 768,         -- IMMUNE_TO_PC | IMMUNE_TO_NPC: she rigs the furnace, the crew ignores her
  `unit_flags2` = 2048,
  `type` = 7,
  `type_flags` = 0,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 5,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `ScriptName` = '';

DELETE FROM creature_template_model WHERE CreatureID = 900969;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (900969, 0, 33474, 1, 1, 0);        -- Lorna Crowley 43727's display

DELETE FROM creature_equip_template WHERE CreatureID = 900969;
INSERT INTO creature_equip_template (CreatureID, ID, ItemID1, ItemID2, ItemID3, VerifiedBuild) VALUES
  (900969, 1, 2184, 0, 15460, 0);     -- as 43727

-- Captain Moulder 43567 (donor template: Korm Bonegrind "The Machinist", an orc). Look: the stock Forsaken ship captain
-- 28129 (Dread Captain Winge 32659), not worn by anyone else in Gilneas. Faction 118 Undercity has the same flags and
-- groups as the donor's 125 Orgrimmar. ACF-080: rank 1 -> 0, named_solo_fight.
DELETE FROM creature_template WHERE entry = 43567;
INSERT INTO creature_template SET
  `entry` = 43567,
  `name` = 'Captain Moulder',
  `subname` = NULL,
  `IconName` = '',
  `minlevel` = 12,
  `maxlevel` = 12,
  `exp` = 0,
  `faction` = 118,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 0.992063,
  `speed_swim` = 1,
  `speed_flight` = 1,
  `detection_range` = 10,       -- waits aft by the engine until the player comes to him
  `rank` = 0,
  `DamageModifier` = 0.8,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `type` = 7,
  `type_flags` = 0,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 2.2,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `mingold` = 0,
  `maxgold` = 0,
  `flags_extra` = 69206016,  -- NO_PLAYER_DAMAGE_REQ (ACI-531) | IGNORE_ALL_ASSISTANCE_CALLS: the crewmen's pull does not bring him
  `ScriptName` = '';

DELETE FROM creature_template_model WHERE CreatureID = 43567;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (43567, 0, 28129, 1, 1, 0);

DELETE FROM creature_equip_template WHERE CreatureID = 43567;
INSERT INTO creature_equip_template (CreatureID, ID, ItemID1, ItemID2, ItemID3, VerifiedBuild) VALUES
  (43567, 1, 3364, 0, 0, 0);

-- Forsaken Crewman 42141 (donor template: Gunship Grunt, an orc). Looks and weapons of the Forsaken Sailors 36396.
DELETE FROM creature_template WHERE entry = 42141;
INSERT INTO creature_template SET
  `entry` = 42141,
  `name` = 'Forsaken Crewman',
  `subname` = NULL,
  `IconName` = '',
  `minlevel` = 11,
  `maxlevel` = 12,
  `exp` = 0,
  `faction` = 118,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 0.35,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `type` = 7,
  `type_flags` = 0,
  `AIName` = '',              -- plain aggressive melee
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 0.5,      -- all three reach a lone player at once
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `ScriptName` = '';

DELETE FROM creature_template_model WHERE CreatureID = 42141;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (42141, 0, 21956, 1, 1, 0),
  (42141, 1, 21957, 1, 1, 0),
  (42141, 2, 21958, 1, 1, 0);

DELETE FROM creature_equip_template WHERE CreatureID = 42141;
INSERT INTO creature_equip_template (CreatureID, ID, ItemID1, ItemID2, ItemID3, VerifiedBuild) VALUES
  (42141, 1, 3364, 3364, 0, 0);

-- Lorna stands where she is summoned; the crew walks the deck navmesh.
DELETE FROM creature_template_movement WHERE CreatureId IN (900969, 43567, 42141);
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random, InteractionPauseTimer) VALUES
  (900969, 1, 0, 0, 1, 0, 0, 0),
  (43567, 1, 0, 0, 0, 0, 0, 0),
  (42141, 1, 0, 0, 0, 0, 0, 0);

DELETE FROM creature_text WHERE CreatureID IN (900969, 43567);
INSERT INTO creature_text (CreatureID, GroupID, ID, Text, Type, Language, Probability, Emote, Duration, Sound, BroadcastTextId, TextRange, comment) VALUES
  (900969, 0, 0, 'Hold the deck, $N! Their captain is aft, by the engine -- take him down and I''ll get these charges into the furnace!', 14, 0, 100, 5, 0, 0, 0, 0, 'Lorna Crowley (deck) - landing'),
  (900969, 1, 0, 'The charges are set! This ship is going down -- get out of here, $N!', 14, 0, 100, 5, 0, 0, 0, 0, 'Lorna Crowley (deck) - the captain dead'),
  (43567, 0, 0, 'Living vermin on my deck? I''ll feed your bones to the furnace!', 14, 0, 100, 0, 0, 0, 0, 0, 'Captain Moulder - aggro'),
  (43567, 1, 0, 'The... engines... Dark Lady...', 14, 0, 100, 0, 0, 0, 0, 0, 'Captain Moulder - death');

DELETE FROM smart_scripts WHERE entryorguid = 900969 AND source_type = 0;
DELETE FROM smart_scripts WHERE entryorguid = 43567 AND source_type = 0;
DELETE FROM smart_scripts WHERE entryorguid = 42141 AND source_type = 0;
-- Lorna runs the deck. Event phases: 1 manned, 2 after the launch (has somebody landed since?), 3 going down.
-- Data: 1 1 captain dead, 2 1 a rider landed, 3 1 man the deck.
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 0, link = 0,
  event_type = 54,
  action_type = 44, action_param1 = 4194304,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - On just summoned - First: only in the zeppelin phase 4194304 (the ship and crew she summons inherit it)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 1, link = 0,
  event_type = 54,
  action_type = 50, action_param1 = 900982, action_param2 = 86400,
  target_type = 8, target_x = -1091, target_y = 2178, target_z = 111.4, target_o = 0,
  comment = 'Lorna Crowley (deck) - On just summoned - Raise the Forsaken zeppelin over the bay (owned by her, goes with her; SUMMON_GO ignores its summonType param)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 21, link = 0,
  event_type = 54,
  action_type = 8,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - On just summoned - Passive';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 2, link = 0,
  event_type = 54,
  action_type = 45, action_param1 = 3, action_param2 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - On just summoned - Man the deck (data 3 1)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 3, link = 0,
  event_type = 38, event_phase_mask = 1, event_param1 = 1, event_param2 = 1,
  action_type = 80, action_param1 = 90096900, action_param2 = 2, action_param3 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - On data 1 1 (the captain dead) - Run actionlist (blow the ship, credit, home)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 4, link = 5,
  event_type = 38, event_phase_mask = 1, event_param1 = 2, event_param2 = 1,
  action_type = 1,
  target_type = 12, target_param1 = 1,
  comment = 'Lorna Crowley (deck) - On data 2 1 (a rider landed) - Say 0 to that rider (stored list 1)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 5, link = 6,
  event_type = 61,
  action_type = 8, action_param1 = 2,
  target_type = 11, target_param1 = 43567, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Linked - Wake the captain (aggressive)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 6, link = 0,
  event_type = 61,
  action_type = 8, action_param1 = 2,
  target_type = 11, target_param1 = 42141, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Linked - Wake the crewmen (aggressive)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 7, link = 8,
  event_type = 38, event_param1 = 3, event_param2 = 1,
  action_type = 22, action_param1 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - On data 3 1 (man the deck) - Event phase 1, manned';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 8, link = 9,
  event_type = 61,
  action_type = 41,
  target_type = 11, target_param1 = 42141, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Linked - Despawn the old crewmen';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 9, link = 10,
  event_type = 61,
  action_type = 41,
  target_type = 11, target_param1 = 43567, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Linked - Despawn the old captain';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 10, link = 11,
  event_type = 61,
  action_type = 12, action_param1 = 43567, action_param2 = 8,
  target_type = 8, target_x = -1086.5, target_y = 2173.5, target_z = 93.28, target_o = 3.38,
  comment = 'Lorna Crowley (deck) - Linked - Summon Captain Moulder aft by the engine (ship-local 4.5, -4.5, -18.12)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 11, link = 12,
  event_type = 61,
  action_type = 12, action_param1 = 42141, action_param2 = 8,
  target_type = 8, target_x = -1096.5, target_y = 2175.2, target_z = 93.74, target_o = 3.84,
  comment = 'Lorna Crowley (deck) - Linked - Summon Forsaken Crewman (ship-local -5.5, -2.8, -17.66)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 12, link = 13,
  event_type = 61,
  action_type = 12, action_param1 = 42141, action_param2 = 8,
  target_type = 8, target_x = -1096.5, target_y = 2165.0, target_z = 93.74, target_o = 2.56,
  comment = 'Lorna Crowley (deck) - Linked - Summon Forsaken Crewman (ship-local -5.5, -13, -17.66)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 13, link = 14,
  event_type = 61,
  action_type = 12, action_param1 = 42141, action_param2 = 8,
  target_type = 8, target_x = -1087.5, target_y = 2165.0, target_z = 93.24, target_o = 2.86,
  comment = 'Lorna Crowley (deck) - Linked - Summon Forsaken Crewman (ship-local 3.5, -13, -18.16)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 14, link = 15,
  event_type = 61,
  action_type = 8,
  target_type = 11, target_param1 = 43567, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Linked - Hold the captain passive until a rider lands';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 15, link = 0,
  event_type = 61,
  action_type = 8,
  target_type = 11, target_param1 = 42141, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Linked - Hold the crewmen passive until a rider lands';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 16, link = 0,
  event_type = 8, event_param1 = 56685,
  action_type = 33, action_param1 = 43729,
  target_type = 7,
  comment = 'Lorna Crowley (deck) - On spellhit 56685 (each player on the deck, cast for them by list 90096900) - Quest credit Finale Credit 43729 (Zeppelin destroyed)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 17, link = 0,
  event_type = 8, event_param1 = 56685,
  action_type = 12, action_param1 = 900973, action_param2 = 3, action_param3 = 40000, action_param6 = 2,
  target_type = 7,
  comment = 'Lorna Crowley (deck) - On spellhit 56685 - Summon a Parachute of their own where that player stands (flags 2: the player is the summoner; not personal, a personal one never reached the client)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 18, link = 0,
  event_type = 101, event_phase_mask = 2, event_param1 = 1, event_param2 = 45, event_param3 = 200, event_param4 = 200, event_param5 = 200,
  action_type = 80, action_param1 = 90096901, action_param2 = 2, action_param3 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - In phase 2, a player on the deck (landed after the launch) - Run actionlist (new crew, no explosion)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 19, link = 0,
  event_type = 102, event_phase_mask = 1, event_param1 = 1, event_param2 = 60, event_param3 = 60000, event_param4 = 20000, event_param5 = 20000,
  action_type = 80, action_param1 = 90096902, action_param2 = 2,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - In phase 1, nobody on the deck - Run actionlist (remove the zeppelin unless somebody is flying in)';
INSERT INTO smart_scripts SET
  entryorguid = 900969, source_type = 0, id = 20, link = 0,
  event_type = 8, event_param1 = 56685,
  action_type = 12, action_param1 = 32780, action_param2 = 3, action_param3 = 8000, action_param6 = 3,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - On spellhit 56685 - Summon an invisible stalker for that player alone (flags 3), for the explosion behind them';
INSERT INTO smart_scripts SET
  entryorguid = 43567, source_type = 0, id = 0, link = 0,
  event_type = 4,
  action_type = 1,
  target_type = 1,
  comment = 'Captain Moulder - On aggro - Say 0';
INSERT INTO smart_scripts SET
  entryorguid = 43567, source_type = 0, id = 1, link = 2,
  event_type = 6,
  action_type = 1, action_param1 = 1,
  target_type = 1,
  comment = 'Captain Moulder - On death - Say 1';
INSERT INTO smart_scripts SET
  entryorguid = 43567, source_type = 0, id = 2, link = 0,
  event_type = 61,
  action_type = 45, action_param1 = 1, action_param2 = 1,
  target_type = 19, target_param1 = 900969, target_param2 = 80,
  comment = 'Captain Moulder - Linked - Set data 1 1 on Lorna Crowley (deck)';

DELETE FROM smart_scripts WHERE entryorguid = 90096900 AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 0, link = 0,
  event_type = 0,
  action_type = 22, action_param1 = 3,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Event phase 3: going down';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 1, link = 0,
  event_type = 0,
  action_type = 8,
  target_type = 11, target_param1 = 42141, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Actionlist - The crewmen stop fighting (passive)';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 2, link = 0,
  event_type = 0,
  action_type = 1, action_param1 = 1,
  target_type = 18, target_param1 = 50,
  comment = 'Lorna Crowley (deck) - Actionlist - Say 1 to the players';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 3, link = 0,
  event_type = 0, event_param1 = 3000, event_param2 = 3000,
  action_type = 11, action_param1 = 46419, action_param2 = 2,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Furnace explosion (Cosmetic - Explosion)';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 4, link = 0,
  event_type = 0, event_param1 = 1500, event_param2 = 1500,
  action_type = 11, action_param1 = 46225, action_param2 = 2,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Ship explosion (Cosmetic - Huge Explosion)';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 5, link = 0,
  event_type = 0,
  action_type = 86, action_param1 = 56685, action_param2 = 2, action_param3 = 18, action_param4 = 50,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Every player nearby casts CSA Dummy Effect 56685 on her: her spellhit rows give each one credit and a parachute';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 6, link = 0,
  event_type = 0, event_param1 = 2300, event_param2 = 2300,
  action_type = 86, action_param1 = 46225, action_param2 = 2, action_param3 = 11, action_param4 = 32780, action_param5 = 20,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - The personal stalkers cast Cosmetic - Huge Explosion: the zeppelin blows up behind each launched player, for them only (before phase 2, whose late landing cuts this list off)';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 7, link = 0,
  event_type = 0,
  action_type = 22, action_param1 = 2,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Event phase 2: has anybody landed since the launch?';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 8, link = 0,
  event_type = 0, event_param1 = 700, event_param2 = 700,
  action_type = 22, action_param1 = 3,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody has: event phase 3';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 9, link = 0,
  event_type = 0, event_param1 = 800, event_param2 = 800,
  action_type = 41,
  target_type = 20, target_param1 = 900982, target_param2 = 100,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn the zeppelin';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 10, link = 0,
  event_type = 0,
  action_type = 41,
  target_type = 11, target_param1 = 42141, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn the crewmen';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 11, link = 0,
  event_type = 0,
  action_type = 41,
  target_type = 11, target_param1 = 43567, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn the captain';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 12, link = 0,
  event_type = 0,
  action_type = 41, action_param1 = 500,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn herself';
INSERT INTO smart_scripts SET
  entryorguid = 90096900, source_type = 9, id = 13, link = 0,
  event_type = 0,
  action_type = 45, action_param1 = 3, action_param2 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Somebody is flying in (condition): keep the zeppelin and man the deck again';

DELETE FROM smart_scripts WHERE entryorguid = 90096901 AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 90096901, source_type = 9, id = 0, link = 0,
  event_type = 0,
  action_type = 45, action_param1 = 3, action_param2 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Man the deck again for the player who landed late';
INSERT INTO smart_scripts SET
  entryorguid = 90096901, source_type = 9, id = 1, link = 0,
  event_type = 0, event_param1 = 2000, event_param2 = 2000,
  action_type = 45, action_param1 = 2, action_param2 = 1,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Landing line, wake the crew';

DELETE FROM smart_scripts WHERE entryorguid = 90096902 AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 90096902, source_type = 9, id = 0, link = 0,
  event_type = 0,
  action_type = 41,
  target_type = 20, target_param1 = 900982, target_param2 = 100,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn the zeppelin';
INSERT INTO smart_scripts SET
  entryorguid = 90096902, source_type = 9, id = 1, link = 0,
  event_type = 0,
  action_type = 41,
  target_type = 11, target_param1 = 42141, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn the crewmen';
INSERT INTO smart_scripts SET
  entryorguid = 90096902, source_type = 9, id = 2, link = 0,
  event_type = 0,
  action_type = 41,
  target_type = 11, target_param1 = 43567, target_param2 = 80,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn the captain';
INSERT INTO smart_scripts SET
  entryorguid = 90096902, source_type = 9, id = 3, link = 0,
  event_type = 0,
  action_type = 41, action_param1 = 500,
  target_type = 1,
  comment = 'Lorna Crowley (deck) - Actionlist - Nobody flying in (condition): despawn herself';

-- SourceGroup = row id + 1, SourceId = source_type; ConditionTarget 1 = the script's owner, 0 = the invoking player.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry IN (4375100, 900969, 90096900, 90096901, 90096902);
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
(22, 1, 4375100, 9, 0, 29, 1, 900969, 300, 0, 1, 0, 0, '', 'Endgame ride - no Lorna (deck) within 300 yd: no zeppelin up'),
(22, 6, 4375100, 9, 0, 29, 1, 900969, 300, 0, 1, 0, 0, '', 'Endgame ride - no Lorna (deck) within 300 yd: no zeppelin up'),
(22, 10, 90096900, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame ending - no ride 43751 in the air'),
(22, 11, 90096900, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame ending - no ride 43751 in the air'),
(22, 12, 90096900, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame ending - no ride 43751 in the air'),
(22, 13, 90096900, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame ending - no ride 43751 in the air'),
(22, 14, 90096900, 9, 0, 29, 1, 43751, 300, 0, 0, 0, 0, '', 'Endgame ending - a ride 43751 in the air'),
(22, 1, 90096902, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame empty deck - no ride 43751 in the air'),
(22, 2, 90096902, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame empty deck - no ride 43751 in the air'),
(22, 3, 90096902, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame empty deck - no ride 43751 in the air'),
(22, 4, 90096902, 9, 0, 29, 1, 43751, 300, 0, 1, 0, 0, '', 'Endgame empty deck - no ride 43751 in the air'),
(22, 17, 900969, 0, 0, 35, 0, 1, 50, 4, 0, 0, 0, '', 'Endgame launch - player within 50 yd of Lorna in 3D (not swimming under the ship)'),
(22, 17, 900969, 0, 0, 29, 0, 43751, 2, 0, 1, 0, 0, '', 'Endgame launch - player not in the seat of a ride 43751'),
(22, 18, 900969, 0, 0, 35, 0, 1, 50, 4, 0, 0, 0, '', 'Endgame launch - player within 50 yd of Lorna in 3D (not swimming under the ship)'),
(22, 18, 900969, 0, 0, 29, 0, 43751, 2, 0, 1, 0, 0, '', 'Endgame launch - player not in the seat of a ride 43751'),
(22, 18, 900969, 0, 0, 36, 0, 0, 0, 0, 0, 0, 0, '', 'Endgame launch - player alive'),
(22, 19, 900969, 0, 0, 35, 0, 1, 45, 4, 0, 0, 0, '', 'Endgame late landing - player within 45 yd of Lorna in 3D'),
(22, 19, 900969, 0, 0, 29, 0, 900973, 3, 0, 1, 0, 0, '', 'Endgame late landing - player not hanging in a parachute 900973, still close 2 s after the launch'),
(22, 21, 900969, 0, 0, 35, 0, 1, 50, 4, 0, 0, 0, '', 'Endgame launch - player within 50 yd of Lorna in 3D (not swimming under the ship)'),
(22, 21, 900969, 0, 0, 29, 0, 43751, 2, 0, 1, 0, 0, '', 'Endgame launch - player not in the seat of a ride 43751'),
(22, 21, 900969, 0, 0, 36, 0, 0, 0, 0, 0, 0, 0, '', 'Endgame launch - player alive');

-- ============================================================
-- Who sees the zeppelin: phase bit 4194304 (used by nothing else)
-- ============================================================
-- Row 9 adds the bit to the player's 2048 (flags 0 = OR). Its swap map 656 also gives the crew, who are in this bit alone,
-- the navmesh with the deck. Row 27 sits behind the terminator row 20: terrain only, for a player in 2050 | 4194304.
DELETE FROM phase_definitions WHERE zoneId = 4714 AND entry IN (9, 27);
INSERT INTO phase_definitions (`zoneId`, `entry`, `phaseMask`, `phaseId`, `originmap`, `terrainswapmap`, `flags`, `comment`) VALUES
  (4714, 9, 4194304, 0, 654, 656, 0, 'Endgame 26706: the Forsaken Zeppelin (ACI-546)'),
  (4714, 27, 4196354, 0, 654, 656, 0, 'ACI-546 terrain-only rule mask 2050 + Endgame zeppelin');

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 26 AND SourceGroup = 4714 AND SourceEntry = 9;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
(26, 4714, 9, 0, 0, 9, 0, 26706, 0, 0, 0, 0, 0, '', 'Endgame zeppelin phase - 26706 in progress, not complete'),
(26, 4714, 9, 0, 1, 1, 0, 67673, 0, 0, 0, 0, 0, '', 'Endgame zeppelin phase - or wearing the marker 67673 (on the way, on the deck, just launched)');

-- The marker 67673 "Gate Phase" (stock, hidden, endless, used by nothing else) ends outside Gilneas and with the hand-in.
DELETE FROM spell_area WHERE spell = 67673;
INSERT INTO spell_area (spell, area, quest_start, quest_end, aura_spell, racemask, gender, autocast, quest_start_status, quest_end_status) VALUES
(67673, 4714, 0, 26706, 0, 0, 2, 0, 64, 11);

-- ============================================================
-- Parachute 900973: the way off the zeppelin (ACF-242 hand creature block)
-- ============================================================
DELETE FROM creature_template WHERE entry = 900973;
INSERT INTO creature_template SET
  `entry` = 900973,
  `name` = 'Parachute',
  `subname` = NULL,
  `IconName` = '',
  `minlevel` = 12,
  `maxlevel` = 12,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 1,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33555200,    -- NOT_SELECTABLE | IMMUNE_TO_PC | IMMUNE_TO_NPC
  `unit_flags2` = 2048,
  `type` = 10,
  `type_flags` = 0,
  `VehicleId` = 1419,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `ScriptName` = '';

DELETE FROM creature_template_model WHERE CreatureID = 900973;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (900973, 0, 11686, 1, 1, 0);        -- invisible

DELETE FROM creature_template_movement WHERE CreatureId = 900973;
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random, InteractionPauseTimer) VALUES
  (900973, 0, 0, 1, 0, 0, 0, 0);

-- 9009731: up under the balloon and out over the rail between two cables. Checked against the drawn ship from ten
-- standing spots: the rider passes 1.3-1.9 yd clear, 0.6 yd from the far (north) side deck. 9009732 starts while
-- 9009731 still runs: past the moored night elf ship on its north side, down to the dock planks (z 5.5).
DELETE FROM waypoint_data WHERE id IN (9009731, 9009732);
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(9009731, 1, -1096.1, 2170.9, 99.7, NULL, 28, 0, 1, 1, 0, 100, 0),
(9009731, 2, -1101.6, 2150.3, 98.6, NULL, 28, 0, 1, 1, 0, 100, 0),
(9009731, 3, -1106.0, 2122.0, 100.5, NULL, 28, 0, 1, 1, 0, 100, 0),
(9009732, 1, -1132.0, 2094.0, 90.0, NULL, 17, 0, 1, 1, 0, 100, 0),
(9009732, 2, -1180.0, 2102.0, 68.0, NULL, 17, 0, 1, 1, 0, 100, 0),
(9009732, 3, -1225.0, 2131.0, 42.5, NULL, 17, 0, 1, 1, 0, 100, 0),
(9009732, 4, -1262.0, 2147.0, 20.5, NULL, 17, 0, 1, 1, 0, 100, 0),
(9009732, 5, -1282.0, 2145.5, 10.0, NULL, 17, 0, 1, 1, 0, 100, 0),
(9009732, 6, -1296.0, 2138.5, 5.8, NULL, 17, 0, 1, 1, 0, 100, 0);

DELETE FROM smart_scripts WHERE entryorguid = 900973 AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 900973, source_type = 0, id = 0, link = 0,
  event_type = 27,
  action_type = 80, action_param1 = 90097300, action_param2 = 2, action_param3 = 1,
  target_type = 1,
  comment = 'Parachute - On passenger boarded - Run actionlist (blast, parachute, landing)';
INSERT INTO smart_scripts SET
  entryorguid = 900973, source_type = 0, id = 1, link = 0,
  event_type = 60, event_flags = 1, event_param1 = 100, event_param2 = 100,
  action_type = 86, action_param1 = 46598, action_param2 = 2, action_param3 = 23,
  target_type = 1,
  comment = 'Parachute - Once, 0.1 s after the summon - Its player (summoner) casts Ride Vehicle Hardcoded on it: blown off the deck';

-- Times are measured, not event-driven (ACI-548: WAYPOINT_ENDED is unreliable on smooth paths).
DELETE FROM smart_scripts WHERE entryorguid = 90097300 AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 0, link = 0,
  event_type = 0,
  action_type = 64, action_param1 = 1,
  target_type = 29,
  comment = 'Parachute - Actionlist - Store the rider as target list 1';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 1, link = 0,
  event_type = 0,
  action_type = 11, action_param1 = 46419, action_param2 = 2,
  target_type = 1,
  comment = 'Parachute - Actionlist - Explosion under the rider (Cosmetic - Explosion)';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 2, link = 0,
  event_type = 0, event_param1 = 100, event_param2 = 100,
  action_type = 232, action_param1 = 9009731,
  target_type = 1,
  comment = 'Parachute - Actionlist - Fly path 9009731 (28 yd/s): blown up and out over the rail';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 3, link = 0,
  event_type = 0, event_param1 = 1400, event_param2 = 1400,
  action_type = 75, action_param1 = 54168,
  target_type = 29,
  comment = 'Parachute - Actionlist - The parachute opens (aura on the rider)';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 4, link = 0,
  event_type = 0, event_param1 = 100, event_param2 = 100,
  action_type = 232, action_param1 = 9009732,
  target_type = 1,
  comment = 'Parachute - Actionlist - Fly path 9009732 (17 yd/s): drift down to Keel Harbor';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 5, link = 0,
  event_type = 0, event_param1 = 1400, event_param2 = 1400,
  action_type = 28, action_param1 = 67673,
  target_type = 12, target_param1 = 1,
  comment = 'Parachute - Actionlist - 3.1 s after the launch, 0.8 s into the big explosion: remove the marker 67673, the zeppelin is gone for this player';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 6, link = 0,
  event_type = 0, event_param1 = 14000, event_param2 = 14000,
  action_type = 203,
  target_type = 29,
  comment = 'Parachute - Actionlist - Just above the planks: the rider leaves the seat and lands under the parachute';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 7, link = 0,
  event_type = 0, event_param1 = 2000, event_param2 = 2000,
  action_type = 28, action_param1 = 54168,
  target_type = 12, target_param1 = 1,
  comment = 'Parachute - Actionlist - Landed: remove the parachute';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 8, link = 0,
  event_type = 0,
  action_type = 28, action_param1 = 45472,
  target_type = 12, target_param1 = 1,
  comment = 'Parachute - Actionlist - Landed: remove the parachute the core gives on leaving a flying vehicle';
INSERT INTO smart_scripts SET
  entryorguid = 90097300, source_type = 9, id = 9, link = 0,
  event_type = 0,
  action_type = 41,
  target_type = 1,
  comment = 'Parachute - Actionlist - Despawn';

-- ============================================================
-- Quest text: a Forsaken zeppelin, no Horde gunship (offer reward and progress text need no change)
-- ============================================================
UPDATE quest_template SET
  LogDescription = 'Jump on a Hippogryph when Tobias signals you and destroy the Forsaken Zeppelin.',
  QuestDescription = 'We need to get rid of that Forsaken zeppelin if our people have any chance of escaping.$B$BHere''s the plan.  Keel Harbor had its share of rebel sympathizers in the old days.  I''ve managed to round up a hefty amount of incendiary explosives from one of our storehouses.$B$BWe''re going to hit the enemy with a force small enough to fly undetected.  The night elf hippogryphs should do the trick.$B$BTobias will give you the signal when we''re ready to go.',
  ObjectiveText1 = 'Zeppelin destroyed'
WHERE ID = 26706;
