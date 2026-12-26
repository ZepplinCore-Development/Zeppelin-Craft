-- ACI-557: herb / ore nodes moved out of the ground, doodad models and mid-air, back within reach
-- (zep world terrain nodes-fix: BURIED / FLOAT / UNREACH, herb INSIDE at any depth, ore INSIDE >= 1 yd,
--  plus guids seen hidden in game; terrain-swap zones checked on every ground a node is drawn on).
-- New spot = nearest client ground clear of every doodad mesh, bush leaf card and rock ledge overhead,
-- on the navmesh, no water / WMO / gameobject within 2.5 yd, no detector hit (cli/lib/node_relocate.py).
-- Swap zones: one spot all grounds agree on, else a split by phase bits into per-ground spawns
-- (UPDATE phaseMask on the guid + INSERT clones; lib/node_phase.py). Generated - rerun nodes-fix, do not
-- hand-edit (except '-- keep: <guid> ... (why)' lines: nodes-fix never moves those guids).

-- Silverleaf (map 0): was -1817.33 2401.36 5.06, moved 3.5 yd
UPDATE gameobject SET position_x = -1815.6906, position_y = 2398.2677, position_z = 4.8956 WHERE guid = 7500003;
-- Silverleaf (map 0): was -2064.04 2155.35 41.20, moved 3.0 yd
UPDATE gameobject SET position_x = -2063.8516, position_y = 2158.3441, position_z = 39.8222 WHERE guid = 7500007;
-- Silverleaf (map 0): was -2248.35 2164.93 13.84, moved 14.0 yd
UPDATE gameobject SET position_x = -2251.8826, position_y = 2151.3830, position_z = 13.7046 WHERE guid = 7500010;
-- Peacebloom (map 0): was -2211.80 2381.25 1.65, moved 8.5 yd
UPDATE gameobject SET position_x = -2217.4690, position_y = 2387.5835, position_z = 1.4611 WHERE guid = 7500021;
-- Peacebloom (map 0): was -2255.53 2244.62 2.92, moved 6.5 yd
UPDATE gameobject SET position_x = -2257.3942, position_y = 2250.8469, position_z = 4.4884 WHERE guid = 7500028;
-- Peacebloom (map 0): was -1979.60 2657.55 -1.31 mask 65535, moved 0.0 yd
UPDATE gameobject SET position_x = -1979.6000, position_y = 2657.5500, position_z = -1.3148, phaseMask = 62435 WHERE guid = 7500033;
-- Copper Vein (map 0): was -2273.99 2226.48 0.42 mask 65535, moved 0.0 yd
UPDATE gameobject SET position_x = -2273.9900, position_y = 2226.4800, position_z = 0.4226, phaseMask = 62439 WHERE guid = 7500055;
-- Copper Vein (map 0): was -1886.23 2392.43 26.14, moved 2.0 yd
UPDATE gameobject SET position_x = -1888.2300, position_y = 2392.4300, position_z = 25.9324 WHERE guid = 7500061;
-- Copper Vein (map 0): was -2025.86 2502.30 1.97, moved 0.0 yd
UPDATE gameobject SET position_x = -2025.8600, position_y = 2502.3000, position_z = 2.4133 WHERE guid = 7500066;
-- Copper Vein (map 0): was -2234.70 2477.36 6.30 mask 62439, moved 0.0 yd
UPDATE gameobject SET position_x = -2234.7000, position_y = 2477.3600, position_z = 6.3003, phaseMask = 62435 WHERE guid = 7500076;
-- Copper Vein (map 0): split of 7500076 (was -2234.70 2477.36 6.30), phaseMask 4, moved 0.0 yd
DELETE FROM gameobject WHERE guid = 7590212;
INSERT INTO gameobject (guid, id, map, zoneId, areaId, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, ScriptName, VerifiedBuild, Comment) VALUES (7590212, 1731, 0, 0, 0, 1, 4, -2234.7, 2477.36, 5.3376, 0.0, 0.0, 0.0, 0.0, 1.0, 900, 255, 1, '', 0, '[I-557 nodes-fix] split of 7500076');
