-- ACI-499 / ACF-242: Shaken Survivor 35554 (Greymane Court, phase 8) - variety pass.
--
-- Donor check (2026-12-15): Neltharion and TDB 4.3.4 give 35554 only two displays (30217, 30218 -
-- both women in near-identical pale dresses), no template/per-spawn emote, bytes1 0, no SmartAI,
-- spawndist 0 / MovementType 0 on all 11 spawns, and no C++ script. The port is faithful; the
-- clone look is the source data. Neltharion's unit_flags 33540 also carries 0x4 DISABLE_MOVE
-- (TDB: 32768), which would pin a wanderer in place.
--
-- This file (design, not donor):
-- 1. Each spawn gets its own look: SmartAI RESPAWN (fires at creation and every respawn) morphs
--    it to a fixed display, so neighbours always differ (a random creature_template_model roll
--    cannot promise that, and AC caps it at 4 rows). Pool = the two donor Gilnean women, two
--    Gilnean men (30214 top hat, 30215 grey coat) and seven stock human commoners in muted
--    colours: 18616/18619 Shattrath Human Refugee, 24572/24573/24612/24613 Wintergarde villagers,
--    25311 Stratholme citizen. All render in the ACF-219 client (contact sheet in ACI-499).
-- 2. Idle behaviour per spawn: cowering (EMOTE_STATE_COWER 431, as Panicked Citizen 34851 does),
--    sitting (stand state 1), kneeling (stand state 8), two who mill about (2.5 yd random
--    movement), and three standing who cry / beg / talk / ask at random every 8-20 s.
-- Spawns are matched by donor position (generated guids can shift on a regen).
-- creature_template / creature_addon / smart_scripts need a worldserver restart to show.

UPDATE creature_template SET unit_flags = 33536, AIName = 'SmartAI' WHERE entry = 35554;

DROP TEMPORARY TABLE IF EXISTS tmp_i499_survivor;
CREATE TEMPORARY TABLE tmp_i499_survivor (
  x FLOAT, y FLOAT, display INT, stand INT, emote INT, wander FLOAT,
  e1 INT, e2 INT, e3 INT, label VARCHAR(40));
INSERT INTO tmp_i499_survivor VALUES
  -- raised terrace (z 21.8)
  (-1752.02, 1662.15, 30217, 0, 431, 0,   0,  0, 0, 'cowering'),
  (-1755.11, 1665.08, 18616, 1,   0, 0,   0,  0, 0, 'sitting'),
  (-1750.43, 1668.64, 24613, 0,   0, 2.5, 0,  0, 0, 'milling about'),
  (-1755.61, 1675.00, 24572, 8,   0, 0,   0,  0, 0, 'kneeling'),
  (-1749.05, 1679.07, 18619, 0, 431, 0,   0,  0, 0, 'cowering'),
  (-1741.80, 1673.79, 30214, 0,   0, 2.5, 0,  0, 0, 'milling about'),
  -- court below (z 20.5)
  (-1750.41, 1653.95, 24612, 1,   0, 0,   0,  0, 0, 'sitting'),
  (-1748.46, 1656.11, 24573, 0,   0, 0,  18, 20, 6, 'cries / begs / asks'),
  (-1746.72, 1652.63, 30218, 0, 431, 0,   0,  0, 0, 'cowering'),
  -- by Liam and Crowley
  (-1730.17, 1653.69, 30215, 0,   0, 0,   1,  6, 5, 'talks'),
  (-1730.60, 1651.45, 25311, 0,   0, 0,  18,  1, 20, 'cries / talks');

DROP TEMPORARY TABLE IF EXISTS tmp_i499_survivor_guid;
CREATE TEMPORARY TABLE tmp_i499_survivor_guid AS
  SELECT c.guid, t.*
  FROM creature c JOIN tmp_i499_survivor t
    ON ABS(c.position_x - t.x) < 0.05 AND ABS(c.position_y - t.y) < 0.05
  WHERE c.id = 35554 AND c.map = 0;

UPDATE creature c JOIN tmp_i499_survivor_guid t ON t.guid = c.guid
  SET c.MovementType = IF(t.wander > 0, 1, 0), c.wander_distance = t.wander;

DELETE a FROM creature_addon a JOIN tmp_i499_survivor_guid t ON t.guid = a.guid;
INSERT INTO creature_addon (guid, path_id, mount, bytes1, bytes2, emote, visibilityDistanceType, auras)
  SELECT guid, 0, 0, stand, 1, emote, 0, '' FROM tmp_i499_survivor_guid;

DELETE s FROM smart_scripts s JOIN tmp_i499_survivor_guid t ON s.entryorguid = -t.guid AND s.source_type = 0;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`)
  SELECT -guid, 0, 0, 0, 11, 0, 100, 0, 0, 0, 0, 0, 3, 0, display, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0,
         CONCAT('Shaken Survivor - On Respawn - Morph to ', display, ' (', label, ', I-499)')
  FROM tmp_i499_survivor_guid;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`)
  SELECT -guid, 0, 1, 0, 1, 0, 100, 0, 2000, 10000, 8000, 20000, 10, e1, e2, e3, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0,
         CONCAT('Shaken Survivor - OOC - Random Emote ', e1, '/', e2, '/', e3, ' (I-499)')
  FROM tmp_i499_survivor_guid WHERE e1 > 0;

DROP TEMPORARY TABLE IF EXISTS tmp_i499_survivor_guid;
DROP TEMPORARY TABLE IF EXISTS tmp_i499_survivor;
