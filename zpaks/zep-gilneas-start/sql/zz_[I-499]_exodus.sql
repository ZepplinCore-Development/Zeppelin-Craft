-- ACI-499: 24438 Exodus - "Ride the stagecoach to Stormglen" (giver King Genn Greymane 36743,
-- ender 37065 at the Stormglen end of the road).
--
-- Donor (Neltharion gilneas.cpp npc_stagecoach_harness_worgen + DB, reference only):
--   bunny 75133 at the Greymane Manor stables summons a parked coach 43336 (vehicle 958: horses
--   43338 in seats 0/1, carriage 43337 in seat 2). A horse's click (56685, quest 24438 taken)
--   has the player cast server-only 151187 = summon Stagecoach Harness 43353 at himself. 43353
--   carries horses 43338 + carriage 38756 (vehicle 959) as accessories. When the carriage boards
--   the harness: credit 43353 to the player, the player rides the carriage (72764), 2 s later the
--   harness opens Greymane gate 196401 and runs a 35-point spline down to Stormglen, unseats the
--   player at the end, runs 5 more points and despawns.
--
-- Port (SmartAI + data, no C++):
--   75133 UPDATE_OOC once -> summon 43336 (manual despawn) on itself.
--   43338 spellclick 56685 (cond 18: 24438 incomplete or complete) -> SPELLHIT 56685 ->
--     SUMMON_CREATURE 43353 at the bunny's spot with flag PreferUnit (2): the CLICKER is the
--     summoner, so the harness reaches the player as target 23 (OWNER_OR_SUMMONER).
--   43353 (vehicle_template_accessory 43338 x2 + 38756): JUST_SUMMONED -> passive + active;
--     PASSENGER_BOARDED -> strip the spellclick flag of every accessory (no second coach from a
--     moving horse); PASSENGER_BOARDED by 38756 only (cond 22/31) -> actionlist 4335300: player
--     casts 46598 Ride Vehicle Hardcoded on the carriage (target 29 VEHICLE_PASSENGER seat 2,
--     never target 7: every accessory's PASSENGER_BOARDED rewrites the last invoker, so 7 is
--     whichever accessory boarded last; carriage seat 0 = VehicleSeat 8198, no
--     CAN_CONTROL: no charm, SAI keeps running), credit 43353, open the gate, waypoint_data
--     433530 (donor StageCoachPath, run); close the gate 10 s later; 82 s after boarding (the
--     road's end) the player EXIT_VEHICLEs and is set down at the donor drop point (TELEPORT),
--     the harness drives on along 433531 (StageCoachPath2) and despawns 15 s later.
--     The drop is TIMED, never on WAYPOINT_ENDED: on this smooth flying path ENDED fired early
--     (75 yd short) or never (the harness turned home, re-seated the player and replayed the
--     road until the 240 s timer); WAYPOINT_REACHED never fired at all (ACI-548). An actionlist
--     cannot start another actionlist, so the whole ride is one list. Summon type 3 (timed)
--     240 s stays as a stall net.
--   The donor's 72764 Ride Stagecoach (Cata-only) is replaced by stock 46598.
--   Credit is paid when the ride starts, as the donor did; the click works while the quest is
--     incomplete or complete, so a broken ride can be retaken before the turn-in.
-- Client data: dbc/[I-499]_vehicle.sql (959), [I-499]_vehicleseat.sql (8198, 9568-9573),
--   [I-499]_creaturedisplayinfo.sql (33315), [I-499]_creaturemodeldata.sql (3498), and the
--   retroported GilneasStagecoach_Harness/_Carriage M2s in mpq/source-assets (PATCH-Z).
-- The horses use stock display 2410 (RidingHorse, white) at DisplayScale 1.15 = donor 33316.
-- New templates, accessories and VehicleSeat/Vehicle DBC rows load at worldserver start.

-- 38756: carriage that rides in seat 2 of the moving harness 43353; the player sits in its seat 0
DELETE FROM creature_template WHERE entry = 38756;
INSERT INTO creature_template SET
  `entry` = 38756,
  `difficulty_entry_1` = 0,
  `difficulty_entry_2` = 0,
  `difficulty_entry_3` = 0,
  `KillCredit1` = 0,
  `KillCredit2` = 0,
  `name` = 'Stagecoach Carriage',
  `subname` = NULL,
  `IconName` = NULL,
  `gossip_menu_id` = 0,
  `minlevel` = 15,
  `maxlevel` = 15,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `dmgschool` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33554432,
  `unit_flags2` = 2048,
  `dynamicflags` = 0,
  `family` = 0,
  `type` = 1,
  `type_flags` = 1048576,
  `lootid` = 0,
  `pickpocketloot` = 0,
  `skinloot` = 0,
  `PetSpellDataId` = 0,
  `VehicleId` = 959,
  `mingold` = 0,
  `maxgold` = 0,
  `AIName` = '',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RacialLeader` = 0,
  `movementId` = 0,
  `RegenHealth` = 1,
  `CreatureImmunitiesId` = 0,
  `flags_extra` = 0,
  `ScriptName` = '',
  `VerifiedBuild` = 0;

-- 43336: the parked coach at the Greymane Manor stables, summoned by bunny 75133
DELETE FROM creature_template WHERE entry = 43336;
INSERT INTO creature_template SET
  `entry` = 43336,
  `difficulty_entry_1` = 0,
  `difficulty_entry_2` = 0,
  `difficulty_entry_3` = 0,
  `KillCredit1` = 0,
  `KillCredit2` = 0,
  `name` = 'Stagecoach Harness',
  `subname` = NULL,
  `IconName` = NULL,
  `gossip_menu_id` = 0,
  `minlevel` = 15,
  `maxlevel` = 15,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 2.5,
  `speed_run` = 2.5,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `dmgschool` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33554432,
  `unit_flags2` = 2048,
  `dynamicflags` = 0,
  `family` = 0,
  `type` = 10,
  `type_flags` = 1048576,
  `lootid` = 0,
  `pickpocketloot` = 0,
  `skinloot` = 0,
  `PetSpellDataId` = 0,
  `VehicleId` = 958,
  `mingold` = 0,
  `maxgold` = 0,
  `AIName` = '',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RacialLeader` = 0,
  `movementId` = 0,
  `RegenHealth` = 1,
  `CreatureImmunitiesId` = 0,
  `flags_extra` = 0,
  `ScriptName` = '',
  `VerifiedBuild` = 0;

-- 43337: carriage of the parked coach 43336 (display only; the donor's vehicle 959 is not needed here)
DELETE FROM creature_template WHERE entry = 43337;
INSERT INTO creature_template SET
  `entry` = 43337,
  `difficulty_entry_1` = 0,
  `difficulty_entry_2` = 0,
  `difficulty_entry_3` = 0,
  `KillCredit1` = 0,
  `KillCredit2` = 0,
  `name` = 'Stagecoach Carriage',
  `subname` = NULL,
  `IconName` = NULL,
  `gossip_menu_id` = 0,
  `minlevel` = 15,
  `maxlevel` = 15,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 2,
  `speed_run` = 2,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `dmgschool` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33554432,
  `unit_flags2` = 2048,
  `dynamicflags` = 0,
  `family` = 0,
  `type` = 10,
  `type_flags` = 1048576,
  `lootid` = 0,
  `pickpocketloot` = 0,
  `skinloot` = 0,
  `PetSpellDataId` = 0,
  `VehicleId` = 0,
  `mingold` = 0,
  `maxgold` = 0,
  `AIName` = '',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RacialLeader` = 0,
  `movementId` = 0,
  `RegenHealth` = 1,
  `CreatureImmunitiesId` = 0,
  `flags_extra` = 0,
  `ScriptName` = '',
  `VerifiedBuild` = 0;

-- 43338: horse in seats 0/1 of both harnesses; clicking it (56685) starts the ride
DELETE FROM creature_template WHERE entry = 43338;
INSERT INTO creature_template SET
  `entry` = 43338,
  `difficulty_entry_1` = 0,
  `difficulty_entry_2` = 0,
  `difficulty_entry_3` = 0,
  `KillCredit1` = 0,
  `KillCredit2` = 0,
  `name` = 'Stagecoach Horse',
  `subname` = NULL,
  `IconName` = NULL,
  `gossip_menu_id` = 0,
  `minlevel` = 1,
  `maxlevel` = 1,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 16777216,
  `speed_walk` = 1,
  `speed_run` = 1.38571,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `dmgschool` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 0,
  `unit_flags2` = 2048,
  `dynamicflags` = 0,
  `family` = 0,
  `type` = 1,
  `type_flags` = 0,
  `lootid` = 0,
  `pickpocketloot` = 0,
  `skinloot` = 0,
  `PetSpellDataId` = 0,
  `VehicleId` = 0,
  `mingold` = 0,
  `maxgold` = 0,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RacialLeader` = 0,
  `movementId` = 0,
  `RegenHealth` = 1,
  `CreatureImmunitiesId` = 0,
  `flags_extra` = 0,
  `ScriptName` = '',
  `VerifiedBuild` = 0;

DELETE FROM creature_template_model WHERE CreatureID IN (38756, 43336, 43337, 43338);
INSERT INTO creature_template_model (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
(38756, 0, 33315, 1, 1, 0),
(43336, 0, 33314, 1, 1, 0),
(43337, 0, 33315, 1, 1, 0),
(43338, 0, 2410, 1.15, 1, 0);

DELETE FROM creature_model_info WHERE DisplayID = 33315;
INSERT INTO creature_model_info (`DisplayID`, `BoundingRadius`, `CombatReach`, `Gender`, `DisplayID_Other_Gender`, `VerifiedBuild`) VALUES
(33315, 0.6112, 2.031, 2, 0, 0);

UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 43353;

-- The road crosses a 70-yd-wide, 75-yd-deep ravine at x -1910..-1990, y ~1902 (donor points 26-27
-- at z 89.3, our heightmap ~14 below them; no deck in our vmaps/navmesh). A ground walker snaps
-- every waypoint to the floor (UpdateAllowedPositionZ) and would drive off the cliff into the
-- ravine, so the harness may fly (Flight 2 = CanFly, gravity stays on while parked): the
-- WaypointMovementGenerator then sends the donor z values unchanged, as the donor
-- MoveSmoothPath did. `zep world terrain route --id 433530 -s path --map 0`: the ground legs
-- stay within 1.8 yd of the floor.
DELETE FROM creature_template_movement WHERE CreatureId = 43353;
INSERT INTO creature_template_movement (`CreatureId`, `Ground`, `Swim`, `Flight`, `Rooted`, `Chase`, `Random`, `InteractionPauseTimer`) VALUES
(43353, 1, 1, 2, 0, 0, 0, 0);
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 75133;

DELETE FROM vehicle_template_accessory WHERE entry IN (43336, 43353);
INSERT INTO vehicle_template_accessory (`entry`, `accessory_entry`, `seat_id`, `minion`, `description`, `summontype`, `summontimer`) VALUES
(43336, 43338, 0, 1, 'Stagecoach Harness (parked) - Stagecoach Horse', 8, 0),
(43336, 43338, 1, 1, 'Stagecoach Harness (parked) - Stagecoach Horse', 8, 0),
(43336, 43337, 2, 1, 'Stagecoach Harness (parked) - Stagecoach Carriage', 8, 0),
(43353, 43338, 0, 1, 'Stagecoach Harness - Stagecoach Horse', 8, 0),
(43353, 43338, 1, 1, 'Stagecoach Harness - Stagecoach Horse', 8, 0),
(43353, 38756, 2, 1, 'Stagecoach Harness - Stagecoach Carriage', 8, 0);

-- Accessories board through the vehicle's own spellclick spell (Unit::HandleSpellClick with a
-- seat). 43353 already has 46598 from the AUTO port; the parked harness needs the same row.
-- The horse's click is the quest trigger.
DELETE FROM npc_spellclick_spells WHERE npc_entry IN (43336, 43338);
INSERT INTO npc_spellclick_spells (`npc_entry`, `spell_id`, `cast_flags`, `user_type`) VALUES
(43336, 46598, 1, 0),
(43338, 56685, 1, 0);

-- Horse click only while 24438 is in the log (47 QUESTSTATE mask: complete 2 | incomplete 8).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 18 AND SourceGroup = 43338;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(18, 43338, 56685, 0, 0, 47, 0, 24438, 10, 0, 0, 0, 0, '', 'Stagecoach Horse - click only with Exodus 24438 incomplete or complete');

-- The harness's carriage-boarded row (id 2) fires only for the carriage 38756.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 43353 AND SourceId = 0;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(22, 3, 43353, 0, 0, 31, 0, 3, 38756, 0, 0, 0, 0, '', 'Stagecoach Harness - passenger boarded is the carriage 38756');

DELETE FROM waypoint_data WHERE id IN (433530, 433531);
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(433530, 1, -1673.5428, 2519.0561, 97.894, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 2, -1678.7979, 2511.5971, 97.891, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 3, -1680.8464, 2508.8635, 97.857, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 4, -1687.4831, 2500.1662, 96.945, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 5, -1696.0086, 2487.8830, 92.906, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 6, -1700.8616, 2470.8242, 86.408, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 7, -1698.8062, 2440.9846, 78.897, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 8, -1704.9451, 2417.7229, 70.169, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 9, -1725.2908, 2392.9248, 61.103, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 10, -1736.5565, 2360.5629, 63.633, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 11, -1748.5186, 2331.1870, 69.581, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 12, -1760.0035, 2294.9948, 76.946, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 13, -1775.3609, 2272.2072, 81.942, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 14, -1798.2252, 2251.7731, 87.450, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 15, -1818.6234, 2241.6928, 89.314, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 16, -1842.0864, 2210.9514, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 17, -1862.8450, 2183.6892, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 18, -1872.1195, 2148.3818, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 19, -1873.3164, 2092.4111, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 20, -1877.9824, 2056.0166, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 21, -1886.5048, 2025.9160, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 22, -1885.1578, 1995.0469, 89.316, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 23, -1874.3880, 1963.7852, 89.195, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 24, -1879.5952, 1917.3176, 89.149, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 25, -1893.4104, 1903.8516, 89.151, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 26, -1937.7473, 1902.1264, 89.285, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 27, -1995.6499, 1903.1701, 89.285, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 28, -2035.5650, 1913.2331, 83.508, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 29, -2063.2224, 1906.9561, 73.386, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 30, -2089.9965, 1884.4874, 55.930, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 31, -2110.5432, 1853.0971, 38.629, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 32, -2131.7229, 1823.3812, 24.575, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 33, -2159.9445, 1809.6879, 15.531, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 34, -2195.5566, 1808.4870, 12.475, NULL, 0, 0, 1, 1, 0, 100, 0),
(433530, 35, -2211.4545, 1809.9150, 11.911, NULL, 0, 0, 1, 1, 0, 100, 0),
(433531, 1, -2217.166, 1809.894, 11.8072, NULL, 0, 0, 1, 1, 0, 100, 0),
(433531, 2, -2235.310, 1806.164, 11.8462, NULL, 0, 0, 1, 1, 0, 100, 0),
(433531, 3, -2264.772, 1793.851, 11.7698, NULL, 0, 0, 1, 1, 0, 100, 0),
(433531, 4, -2299.698, 1783.104, 11.2539, NULL, 0, 0, 1, 1, 0, 100, 0),
(433531, 5, -2332.370, 1746.180, 11.6016, NULL, 0, 0, 1, 1, 0, 100, 0);

DELETE FROM smart_scripts WHERE entryorguid IN (75133, 43338, 43353) AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 75133,
  source_type = 0,
  id = 0,
  link = 0,
  event_type = 1,
  event_flags = 1,
  event_param1 = 1000,
  event_param2 = 1000,
  action_type = 12,
  action_param1 = 43336,
  action_param2 = 8,
  target_type = 1,
  comment = 'Wondi''s Bunny - Summon Harness - OOC once - Summon parked Stagecoach Harness 43336';
INSERT INTO smart_scripts SET
  entryorguid = 43338,
  source_type = 0,
  id = 0,
  link = 0,
  event_type = 8,
  event_param1 = 56685,
  event_param3 = 3000,
  event_param4 = 3000,
  action_type = 12,
  action_param1 = 43353,
  action_param2 = 3,
  action_param3 = 240000,
  action_param6 = 2,
  target_type = 19,
  target_param1 = 75133,
  target_param2 = 40,
  comment = 'Stagecoach Horse - On click (56685) - Summon Stagecoach Harness 43353 at the stables, clicker = summoner (PreferUnit)';
INSERT INTO smart_scripts SET
  entryorguid = 43353,
  source_type = 0,
  id = 0,
  link = 1,
  event_type = 54,
  action_type = 8,
  action_param1 = 0,
  target_type = 1,
  comment = 'Stagecoach Harness - On summoned - Passive';
INSERT INTO smart_scripts SET
  entryorguid = 43353,
  source_type = 0,
  id = 1,
  link = 0,
  event_type = 61,
  action_type = 48,
  action_param1 = 1,
  target_type = 1,
  comment = 'Stagecoach Harness - Linked - Set active (keep the road loaded)';
INSERT INTO smart_scripts SET
  entryorguid = 43353,
  source_type = 0,
  id = 2,
  link = 0,
  event_type = 27,
  action_type = 80,
  action_param1 = 4335300,
  action_param2 = 2,
  target_type = 1,
  comment = 'Stagecoach Harness - On carriage 38756 boarded (cond 22) - Run actionlist (seat the player, credit, start the road)';
INSERT INTO smart_scripts SET
  entryorguid = 43353,
  source_type = 0,
  id = 3,
  link = 0,
  event_type = 27,
  action_type = 83,
  action_param1 = 16777216,
  target_type = 7,
  comment = 'Stagecoach Harness - On passenger boarded - Remove the passenger''s spellclick flag';
INSERT INTO smart_scripts SET
  entryorguid = 43353,
  source_type = 0,
  id = 5,
  link = 0,
  event_type = 109,
  event_param2 = 433531,
  action_type = 41,
  target_type = 1,
  comment = 'Stagecoach Harness - On path 433531 ended - Despawn (the actionlist despawns it 15 s after the drop anyway)';

DELETE FROM smart_scripts WHERE entryorguid IN (4335300, 4335301) AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 0,
  link = 0,
  event_type = 0,
  event_param1 = 500,
  event_param2 = 500,
  action_type = 86,
  action_param1 = 46598,
  action_param2 = 2,
  action_param3 = 23,
  target_type = 29,
  target_param1 = 2,
  comment = 'Stagecoach Harness - Actionlist - After 0.5 s the player (summoner) casts Ride Vehicle Hardcoded on the carriage (seat 2)';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 1,
  link = 0,
  event_type = 0,
  action_type = 33,
  action_param1 = 43353,
  target_type = 23,
  comment = 'Stagecoach Harness - Actionlist - Quest credit 43353 to the player';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 2,
  link = 0,
  event_type = 0,
  event_param1 = 2000,
  event_param2 = 2000,
  action_type = 118,
  action_param1 = 0,
  target_type = 20,
  target_param1 = 196401,
  target_param2 = 40,
  comment = 'Stagecoach Harness - Actionlist - After 2 s open Gilneas Gate 2 196401';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 3,
  link = 0,
  event_type = 0,
  action_type = 232,
  action_param1 = 433530,
  target_type = 1,
  comment = 'Stagecoach Harness - Actionlist - Start road 433530 to Stormglen';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 4,
  link = 0,
  event_type = 0,
  event_param1 = 10000,
  event_param2 = 10000,
  action_type = 118,
  action_param1 = 1,
  target_type = 20,
  target_param1 = 196401,
  target_param2 = 250,
  comment = 'Stagecoach Harness - Actionlist - After 10 s close Gilneas Gate 2 196401 again';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 5,
  link = 0,
  event_type = 0,
  event_param1 = 69500,
  event_param2 = 69500,
  action_type = 203,
  target_type = 23,
  comment = 'Stagecoach Harness - Actionlist - 82 s after boarding (end of road 433530) the player leaves the carriage';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 6,
  link = 0,
  event_type = 0,
  action_type = 62,
  action_param1 = 0,
  target_type = 23,
  target_x = -2216.7,
  target_y = 1817.4,
  target_z = 11.8,
  target_o = 3.9,
  comment = 'Stagecoach Harness - Actionlist - Set the player down at the Stormglen drop point (donor jump target)';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 7,
  link = 0,
  event_type = 0,
  event_param1 = 1000,
  event_param2 = 1000,
  action_type = 232,
  action_param1 = 433531,
  target_type = 1,
  comment = 'Stagecoach Harness - Actionlist - After 1 s drive on along 433531';
INSERT INTO smart_scripts SET
  entryorguid = 4335300,
  source_type = 9,
  id = 8,
  link = 0,
  event_type = 0,
  event_param1 = 15000,
  event_param2 = 15000,
  action_type = 41,
  target_type = 1,
  comment = 'Stagecoach Harness - Actionlist - Despawn 15 s later (path 433531 is about 10 s)';