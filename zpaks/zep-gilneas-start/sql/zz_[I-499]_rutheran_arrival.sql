-- ACI-499, quest 14434 "Rut'theran Village" (ACF-242 exit): Admiral Nightwind 36616 sails the
-- Gilneans to Teldrassil (gossip 530033 -> 78107 Teleport to Rut'theran).
--
-- What the port lost:
--   1. The landing. 78107's donor target (8343.86, 1165.28, 4.40) stands on Cataclysm's new
--      Rut'theran docks (TELDRASSIL_DOCK.WMO, Kalimdor_29_16/30_16 _obj0, uids 5589955-57). OA
--      Kalimdor_29_16 / 30_16 are empty sea tiles (no MODF): the player fell into the Veiled Sea
--      over a -339 yd seabed, 270 yd west of the WotLK pier.
--   2. The quest ender. Krennan Aranas 42968 stands on those Cata docks (8355.05, 990.66, 21.85,
--      over -150 yd of water here); the port only takes Gilneas spawns, so 14434 had no ender at
--      all and its POI pointed off the Teldrassil world map (WorldMapArea 41 ends at x 8437.5).
--
-- Fix, the ACF-011B Bladefist Bay pattern (permanent ship + dock at the arrival): the WotLK
-- Rut'theran pier (OA Kalimdor_30_15 KALIDARDOCK01 pieces 269428-269434, stock WMO, in the server
-- vmaps) is the dock; a Night Elf ship is moored along its north side as a static
-- DESTRUCTIBLE_BUILDING GO on stock display 7087 Transportship_NE.wmo (the Moonspray's own model,
-- in vmaps GameObjectModels.dtree, so the server has the hull as collision). The landing and
-- Krennan move onto the pier planks beside it.
--
-- Geometry (KALIDARDOCK01 parsed: planks at local z ~8.8, deck local y -8.4..7.5, piece yaw =
-- MODF rot.y + 180 = -15.5 deg along the pier):
--   ship  : pier origin line + 21 yd north (planks end 5-7 yd north of it, `.gps` FloorZ probes;
--           hull half-width 13.8 at the waterline, 11.3 at the deck), z 0 = the
--           Moonspray's own berth height (TaxiPathNode 293 node 5, 8534.3 1018.0 0), bow west
--           (o 164.5 deg). Seabed under the hull -10..-22 (keel -13.7 only at midships).
--           West end ~8571 / 1042: 14 yd clear of the Moonspray's berth and approach (x <= 8557).
--   player: piece 269431 local (0, 3), facing up the pier to the village (o -15.5 deg).
--   Krennan: piece 269432 local (2, -2), facing the landing.
--
-- Hearth: retail's 14434 reward text says "your people have been granted shelter in the lands of
-- the kaldorei"; like Warchief's Emissary binding goblins to Orgrimmar (74029), the turn-in binds
-- the player where they stand on the pier (stock 26 Bind Self: EffectBind with no
-- spell_target_position = the caster's spot, area 702 Rut'theran Village). Until then the hearth
-- is still Greymane Manor (82892).
--
-- Phase: the player left Gilneas in phase 2050 (2048 after the battle | 2 "issue fix") and KEPT it
-- on Teldrassil (ACF-219 Track A: `.gps` Phase 2050 on the pier, no creature visible). F-194
-- PhaseMgr::Recalculate returns early for a zone with no phase_definitions ("leave the phasemask
-- as-is"), so nothing resets the Gilneas mask; only a relog did. Section 5 gives Teldrassil one
-- unconditional OVERWRITE definition -> phase 1 on arrival. (Root cause is core: any exit from a
-- phased zone into an unphased one keeps the mask; reported in ACI-499.)
-- The ship and Krennan are phase 1 like the rest of Rut'theran.
--
-- Needs a worldserver restart (new creature_template 42968, gameobject_template 900981, both
-- spawns, SAI, phase_definitions: none of them has a reload). spell_target_position and quest relations alone take `.reload
-- spell_target_position` / `.reload creature_questender`.

SET @ship_guid := 7590020;     -- hand GO block (7590010-11 = ACI-558 ships)
SET @krennan_guid := 14090200; -- hand creature block above 14090100-119 (ACI-571 draft, deleted)

-- ============================================================
-- 1. The landing: on the pier, beside the moored ship
-- ============================================================
UPDATE spell_target_position SET
  MapID = 1,
  PositionX = 8606.40,
  PositionY = 1013.80,
  PositionZ = 5.40,
  Orientation = 5.9917
WHERE ID = 78107 AND EffectIndex = 1;

-- ============================================================
-- 2. The ship
-- ============================================================
DELETE FROM gameobject_template WHERE entry = 900981;
INSERT INTO gameobject_template SET
  `entry` = 900981,
  `type` = 33,                -- DESTRUCTIBLE_BUILDING: the 3.3.5a client draws a WMO GO only on
                              -- types 11/14/15/33 (type 5 = blue cube, ACI-558)
  `displayId` = 7087,         -- Transportship_NE.wmo, the Moonspray's model
  `name` = 'Kaldorei Transport',
  `IconName` = '',
  `castBarCaption` = '',
  `unk1` = '',
  `size` = 1,
  `Data0` = 1000000,          -- intactNumHits: never "destroyed"
  `AIName` = '',
  `ScriptName` = '';

DELETE FROM gameobject_template_addon WHERE entry = 900981;
INSERT INTO gameobject_template_addon SET
  `entry` = 900981,
  `faction` = 0,
  `flags` = 16;               -- GO_FLAG_NOT_SELECTABLE

-- state 1 = GO_STATE_READY (AC enables GO collision only in that state). Yaw 164.5 deg.
DELETE FROM gameobject WHERE guid = @ship_guid;
INSERT INTO gameobject (guid, id, map, zoneId, areaId, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, Comment) VALUES
  (@ship_guid, 900981, 1, 141, 702, 1, 1, 8616.30, 1029.60, 0.0, 2.8711, 0, 0, 0.9908, 0.1351, 300, 100, 1, 'ACI-499 Gilnean refugee ship moored at the Rut''theran pier');

-- ============================================================
-- 3. Krennan Aranas, the 14434 ender, on the pier
-- ============================================================
DELETE FROM creature_template WHERE entry = 42968;
INSERT INTO creature_template SET
  `entry` = 42968,
  `difficulty_entry_1` = 0,
  `difficulty_entry_2` = 0,
  `difficulty_entry_3` = 0,
  `KillCredit1` = 0,
  `KillCredit2` = 0,
  `name` = 'Krennan Aranas',
  `subname` = 'Royal Chemist',
  `IconName` = NULL,
  `gossip_menu_id` = 0,
  `minlevel` = 15,
  `maxlevel` = 15,
  `exp` = 0,
  `faction` = 2163,
  `npcflag` = 2,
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
  `unit_class` = 2,
  `unit_flags` = 32768,
  `unit_flags2` = 2048,
  `dynamicflags` = 0,
  `family` = 0,
  `type` = 7,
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

DELETE FROM creature_template_model WHERE CreatureID = 42968;
INSERT INTO creature_template_model SET
  `CreatureID` = 42968,
  `Idx` = 0,
  `CreatureDisplayID` = 29301,  -- donor modelid1, same display as the Gilneas Royal Chemist entries
  `DisplayScale` = 1,
  `Probability` = 1,
  `VerifiedBuild` = 0;

-- bytes2 1 = sheathed (an entry with no addon row is forced melee-drawn).
DELETE FROM creature_template_addon WHERE entry = 42968;
INSERT INTO creature_template_addon SET
  `entry` = 42968,
  `path_id` = 0,
  `mount` = 0,
  `bytes1` = 0,
  `bytes2` = 1,
  `emote` = 0,
  `visibilityDistanceType` = 0,
  `auras` = '';

DELETE FROM creature_equip_template WHERE CreatureID = 42968;
INSERT INTO creature_equip_template (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
  (42968, 1, 2198, 0, 0, 0);    -- as Royal Chemist 37874

DELETE FROM creature WHERE guid = @krennan_guid;
INSERT INTO creature (guid, id, map, zoneId, areaId, spawnMask, phaseMask, equipment_id, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType, Comment) VALUES
  (@krennan_guid, 42968, 1, 141, 702, 1, 1, 1, 8624.39, 1003.23, 4.85, 2.6110, 300, 0, 0, 'ACI-499 14434 ender on the Rut''theran pier');

DELETE FROM creature_questender WHERE quest = 14434;
INSERT INTO creature_questender (id, quest) VALUES
  (42968, 14434);

-- Turn-in binds the hearth to the pier (see header).
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 42968;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_param4, target_x, target_y, target_z, target_o, comment) VALUES
  (42968, 0, 0, 0, 20, 0, 100, 0, 14434, 0, 0, 0, 0, 134, 26, 2, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - On Quest 14434 Rewarded - Invoker Cast Bind Self (hearth = Rut''theran pier, ACI-499)');

-- ============================================================
-- 4. The POI: Krennan on the Teldrassil map (WorldMapArea 41), not the Cata docks
-- ============================================================
UPDATE quest_poi SET WorldMapAreaId = 41, Flags = 1 WHERE QuestID = 14434 AND id = 0;
UPDATE quest_poi_points SET X = 8624, Y = 1003 WHERE QuestID = 14434 AND Idx1 = 0 AND Idx2 = 0;

-- ============================================================
-- 5. Teldrassil phase: reset the Gilneas mask on arrival
-- ============================================================
-- flags 1 = PHASE_FLAG_OVERWRITE_EXISTING; no conditions = always applies. phase_definitions loads
-- at boot only (no .reload). Teldrassil has no spell_area phase auras that this would override.
DELETE FROM phase_definitions WHERE zoneId = 141;
INSERT INTO phase_definitions (`zoneId`, `entry`, `phaseMask`, `phaseId`, `originmap`, `terrainswapmap`, `flags`, `comment`) VALUES
  (141, 0, 1, 0, 0, 0, 1, 'Teldrassil: phase 1 (clears the Gilneas mask a worgen arrives with, ACI-499 14434)');
