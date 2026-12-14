-- I-485: herb / ore nodes moved out of the ground, doodad models and mid-air, back within reach
-- (zep world terrain nodes-fix: BURIED / FLOAT / UNREACH, herb INSIDE at any depth, ore INSIDE >= 1 yd,
--  plus guids seen hidden in game).
-- New spot = nearest client ground clear of every doodad mesh, bush leaf card and rock ledge overhead,
-- on the navmesh, no water / WMO / gameobject within 2.5 yd, no detector hit (cli/lib/node_relocate.py).
-- Position only; rotation and pool membership unchanged. Generated - rerun nodes-fix, do not hand-edit
-- (except '-- keep: <guid> ... (why)' lines: nodes-fix never moves those guids).
-- keep: 5712813 5712814 5712815 (Icecrown ice-crevice pool: FLOAT false positive, the pick hung under a crystal; F-219 2026-12-14)

-- Copper Vein (map 0): was 4221.47 -4225.25 71.97, moved 3.0 yd
UPDATE gameobject SET position_x = 4218.6807, position_y = -4224.1456, position_z = 76.3318 WHERE guid = 200603;
-- Copper Vein (map 0): was -10446.20 1932.17 13.12, moved 3.0 yd
UPDATE gameobject SET position_x = -10448.6271, position_y = 1930.4066, position_z = 9.8902 WHERE guid = 207470;
-- Bruiseweed (map 1): was 2428.22 1794.94 394.01, moved 0.5 yd
UPDATE gameobject SET position_x = 2427.7870, position_y = 1794.6900, position_z = 362.2670 WHERE guid = 212638;
-- Wild Steelbloom (map 1): was 2738.14 1455.01 258.38, moved 0.0 yd
UPDATE gameobject SET position_x = 2738.1400, position_y = 1455.0100, position_z = 254.8110 WHERE guid = 212664;
-- Frozen Herb (map 571): was 3335.02 1758.01 135.27, moved 3.0 yd
UPDATE gameobject SET position_x = 3334.4579, position_y = 1760.9569, position_z = 131.7342 WHERE guid = 572123;
-- Cobalt Deposit (map 571): was 6522.98 -3229.22 402.34, moved 0.0 yd
UPDATE gameobject SET position_x = 6522.9800, position_y = -3229.2200, position_z = 403.4320 WHERE guid = 5710569;
-- Rich Cobalt Deposit (map 571): was 6522.98 -3229.22 402.34, moved 0.0 yd
UPDATE gameobject SET position_x = 6522.9800, position_y = -3229.2200, position_z = 403.4320 WHERE guid = 5710570;
-- Saronite Deposit (map 571): was 6522.98 -3229.22 402.34, moved 0.0 yd
UPDATE gameobject SET position_x = 6522.9800, position_y = -3229.2200, position_z = 403.4320 WHERE guid = 5710571;
