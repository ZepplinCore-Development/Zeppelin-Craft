-- ACI-596: herb / ore nodes moved out of the ground, doodad models and mid-air, back within reach
-- (zep world terrain nodes-fix: BURIED / FLOAT / UNREACH, herb INSIDE at any depth, ore INSIDE >= 1 yd,
--  plus guids seen hidden in game; terrain-swap zones checked on every ground a node is drawn on).
-- New spot = nearest client ground clear of every doodad mesh, bush leaf card and rock ledge overhead,
-- on the navmesh, no water / WMO / gameobject within 2.5 yd, no detector hit (cli/lib/node_relocate.py).
-- Swap zones: one spot all grounds agree on, else a split by phase bits into per-ground spawns
-- (UPDATE phaseMask on the guid + INSERT clones; lib/node_phase.py). Generated - rerun nodes-fix, do not
-- hand-edit (except '-- keep: <guid> ... (why)' lines: nodes-fix never moves those guids).

-- Peacebloom (map 1): was 443.66 -10703.00 93.32, moved 10.5 yd
UPDATE gameobject SET position_x = 450.4576, position_y = -10711.0027, position_z = 95.1886 WHERE guid = 6000025;
-- Earthroot (map 1): was 958.69 -11627.00 122.28 mask 65535, moved 0.0 yd
UPDATE gameobject SET position_x = 958.6870, position_y = -11627.0000, position_z = 122.2770, phaseMask = 15319 WHERE guid = 6000037;
-- Earthroot (map 1): was 946.56 -11358.90 131.09 mask 65535, moved 0.0 yd
UPDATE gameobject SET position_x = 946.5570, position_y = -11358.9000, position_z = 131.0920, phaseMask = 15319 WHERE guid = 6000047;
-- Copper Vein (map 1): was 1165.11 -11596.10 132.67 mask 65535, moved 0.0 yd
UPDATE gameobject SET position_x = 1165.1100, position_y = -11596.1000, position_z = 132.6730, phaseMask = 15319 WHERE guid = 6000063;
-- Copper Vein (map 1): was 443.85 -10739.00 103.93, moved 6.0 yd
UPDATE gameobject SET position_x = 440.0265, position_y = -10734.3769, position_z = 100.5395 WHERE guid = 6000071;
-- Copper Vein (map 1): was 947.85 -11628.90 132.89 mask 65535, moved 0.0 yd
UPDATE gameobject SET position_x = 947.8470, position_y = -11628.9000, position_z = 132.8920, phaseMask = 15319 WHERE guid = 6000083;
