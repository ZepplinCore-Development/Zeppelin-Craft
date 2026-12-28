-- ACF-242: gangplank and crew of the Gilnean ship moored at the Rut'theran pier (GO 900981, guid 7590020,
-- zz_[I-499]_rutheran_arrival.sql). Quest 14434 lands the player on the pier beside it.
--
-- Ship frame: origin (8616.30, 1029.60, 0), o 2.8711. Local +x = stern (world west), +y = the pier side.
-- Every z is the surface measured in the server's Transportship_Ne.wmo.vmo triangles at that x y.
--   boarding gap in the rail : x 0.8..7.6, deck edge y 10.5, threshold up to z 5.7, deck behind it z 5.1
--   pier                     : edge y 15.5, kerb z 5.3, planks z 5.1..5.2
--   gangplank                : x 1.8..4.6, y 8.9..16.9, top z 5.70 (ship) -> 5.45 (pier). Biggest step on the way
--                              0.6 yd (the client steps up 1.0). Its pier end is 1 yd short of the 78107 landing.
--
-- The plank is SHIPRAMP01_LEVEL.M2 (model_transforms.json: stock ShipRamp01 sheared level), display 10520
-- (dbc/[F-242]_gameobjectdisplayinfo.sql). Not a pitched stock ramp: the server's GO collision uses the yaw only.
-- The server has no vmap for the new model (GameObjectModels.dtree), so only the client collides with the plank:
-- `.gps` FloorZ on it reads the water. Players move by client collision.
--
-- Needs a worldserver restart (new templates, server GameObjectDisplayInfo.dbc) and the PATCH-Z with the model.

SET @plank_guid := 7590021;
SET @crew_guid := 14090201;    -- 14090201-14090204

-- ============================================================
-- 1. The gangplank
-- ============================================================
DELETE FROM gameobject_template WHERE entry = 900983;
INSERT INTO gameobject_template SET
  `entry` = 900983,
  `type` = 5,
  `displayId` = 10520,
  `name` = 'Gangplank',
  `IconName` = '',
  `castBarCaption` = '',
  `unk1` = '',
  `size` = 0.95,
  `AIName` = '',
  `ScriptName` = '';

DELETE FROM gameobject_template_addon WHERE entry = 900983;
INSERT INTO gameobject_template_addon SET
  `entry` = 900983,
  `faction` = 0,
  `flags` = 16;               -- GO_FLAG_NOT_SELECTABLE

DELETE FROM gameobject WHERE guid = @plank_guid;
INSERT INTO gameobject (guid, id, map, zoneId, areaId, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, Comment) VALUES
  (@plank_guid, 900983, 1, 141, 702, 1, 1, 8610.825, 1021.830, 5.567, 1.3003, 0, 0, 0.605307, 0.795992, 300, 100, 1, 'ACF-242 gangplank, Rut''theran pier to the Gilnean ship');

-- ============================================================
-- 2. Admiral Nightwind, who sails the Gilneans over
-- ============================================================
-- Own entry: 36616 (Gilneas) starts 14434 and carries the "I am ready." teleport gossip.
DELETE FROM creature_template WHERE entry = 900971;
INSERT INTO creature_template SET
  `entry` = 900971,                 -- display and bow of 36616
  `name` = 'Admiral Nightwind',
  `subname` = NULL,
  `minlevel` = 15,
  `maxlevel` = 15,
  `exp` = 0,
  `faction` = 1733,           -- stock Night Elf ship crews (Moonspray 24996)
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `unit_class` = 2,
  `unit_flags` = 33536,       -- CAN_SWIM | IMMUNE_TO_PC | IMMUNE_TO_NPC, as the Moonspray's captain
  `unit_flags2` = 2048,
  `type` = 7,
  `RegenHealth` = 1;

DELETE FROM creature_template_model WHERE CreatureID = 900971;
INSERT INTO creature_template_model (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
  (900971, 0, 36847, 1, 1, 0);

DELETE FROM creature_template_addon WHERE entry = 900971;
INSERT INTO creature_template_addon SET
  `entry` = 900971,
  `bytes2` = 1,               -- sheathed (no addon row = melee drawn)
  `auras` = '';

DELETE FROM creature_equip_template WHERE CreatureID = 900971;
INSERT INTO creature_equip_template (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
  (900971, 1, 0, 0, 2552, 0);

-- Rooted: the deck has no navmesh, the map 1 mesh is the sea bed below.
DELETE FROM creature_template_movement WHERE CreatureId = 900971;
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random, InteractionPauseTimer) VALUES
  (900971, 1, 0, 0, 1, 0, 0, 0);

-- ============================================================
-- 3. The crew: displays and weapons of the Moonspray's mariners
-- ============================================================
DELETE FROM creature_template WHERE entry = 900972;
INSERT INTO creature_template SET
  `entry` = 900972,
  `name` = 'Kaldorei Mariner',
  `subname` = NULL,
  `minlevel` = 15,
  `maxlevel` = 15,
  `exp` = 0,
  `faction` = 1733,           -- stock Night Elf ship crews (Moonspray 24996)
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `unit_class` = 1,
  `unit_flags` = 33536,       -- CAN_SWIM | IMMUNE_TO_PC | IMMUNE_TO_NPC, as the Moonspray's captain
  `unit_flags2` = 2048,
  `type` = 7,
  `RegenHealth` = 1;

DELETE FROM creature_template_model WHERE CreatureID = 900972;
INSERT INTO creature_template_model (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
  (900972, 0, 22863, 1, 1, 0),
  (900972, 1, 22864, 1, 1, 0),
  (900972, 2, 22865, 1, 1, 0),
  (900972, 3, 22866, 1, 1, 0);

DELETE FROM creature_template_addon WHERE entry = 900972;
INSERT INTO creature_template_addon SET
  `entry` = 900972,
  `bytes2` = 1,               -- sheathed (no addon row = melee drawn)
  `auras` = '';

DELETE FROM creature_equip_template WHERE CreatureID = 900972;
INSERT INTO creature_equip_template (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
  (900972, 1, 3432, 0, 5258, 0);

-- Rooted: the deck has no navmesh, the map 1 mesh is the sea bed below.
DELETE FROM creature_template_movement WHERE CreatureId = 900972;
INSERT INTO creature_template_movement (CreatureId, Ground, Swim, Flight, Rooted, Chase, Random, InteractionPauseTimer) VALUES
  (900972, 1, 0, 0, 1, 0, 0, 0);

-- ============================================================
-- 4. Spawns
-- ============================================================
DELETE FROM creature WHERE guid BETWEEN @crew_guid AND @crew_guid + 3;
INSERT INTO creature (guid, id, map, zoneId, areaId, spawnMask, phaseMask, equipment_id, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType, Comment) VALUES
  (@crew_guid,     900971, 1, 141, 702, 1, 1, 1, 8614.13, 1025.53, 4.90, 4.4419, 300, 0, 0, 'ACF-242 Rut''theran ship: main deck by the gangplank, facing the pier (ship 1.0, 4.5)'),
  (@crew_guid + 1, 900972, 1, 141, 702, 1, 1, 1, 8618.59, 1036.88, 4.81, 2.2519, 300, 0, 0, 'ACF-242 Rut''theran ship: seaward rail, a Moonspray crew spot (ship -0.3, -7.6)'),
  (@crew_guid + 2, 900972, 1, 141, 702, 1, 1, 1, 8631.48, 1020.72, 4.19, 4.4419, 300, 0, 0, 'ACF-242 Rut''theran ship: fore deck, facing the pier (ship -17.0, 4.5)'),
  (@crew_guid + 3, 900972, 1, 141, 702, 1, 1, 1, 8595.32, 1033.47, 11.73, 6.0671, 300, 0, 0, 'ACF-242 Rut''theran ship: raised aft deck, a Moonspray crew spot (ship 21.3, 1.9)');
