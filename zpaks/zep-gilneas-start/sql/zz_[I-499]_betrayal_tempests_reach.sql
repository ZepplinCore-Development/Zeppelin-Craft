-- ACI-499, quest 24592 "Betrayal at Tempest's Reach" (Krennan Aranas 37874; kill Lord Walden 37733
-- and Baron Ashbury 37735 under Krennan's Potion of Stealth 85121 -> 70456).
-- 1. Tempest's Reach Watchman 37716: Neltharion shipped the template PACIFIED (unit_flags 0x20000), TDB 4.3.4
--    does not (32768). Pacified watchmen never hit the player, so the stealth meant nothing; and the faction
--    pair 1924 (monster) / 2173 (Godfrey, Genn, Lord Hewell; enemy group monster) is mutually hostile, so the
--    watchmen by Godfrey engaged Hewell and stood in a weapon stance at him for good (user report 2026-12-19,
--    15.webp). Now 32768 | 0x200 IMMUNE_TO_NPC: they fight the player, never the Gilnean lords beside them.
-- 2. Neltharion spawns 9 watchmen, none near the targets (2 of them in phase 1, which nobody on this quest is
--    in). TDB 4.3.4 has 20: the 13 it adds (guards round Walden and Ashbury, the gate group, two patrols) are
--    ported below with TDB positions (all checked against our heightmap, within 0.1 yd), phase 8 like the rest.
-- 3. Walden and Ashbury patrol their TDB paths (Neltharion has MovementType 2 with no path data). Walden's
--    TDB points 8-12 climb to an upper floor at z 86.9 that our ground/navmesh does not show (route check dz 11):
--    dropped, the rest renumbered 1-10.
-- Hand spawn block 14090000-099 (ACI-504..506, ACI-571): this file owns 14090060-14090072.
-- Stealth breaking on spell damage: dbc/[I-499]_spell.sql (70456 aura_interrupt_flags).

-- 4. ACI-577: watchmen at level 10-11 (Neltharion/TDB 8-9), the level of quest 24592 and of Walden/Ashbury (10),
--    so they read as the lords' guards rather than trivial mobs (Justin 2026-12-22: "they should be 10 or 11").
UPDATE creature_template SET unit_flags = 33280, minlevel = 10, maxlevel = 11 WHERE entry = 37716;  -- was 163840 (0x20000 PACIFIED | 0x8000), 8-9

-- Neltharion phase 1 -> 8 (the Tempest's Reach phase of every other watchman, lord and Godfrey)
UPDATE creature SET phaseMask = 8 WHERE guid IN (14000908, 14000909);

DELETE FROM creature_addon WHERE guid BETWEEN 14090060 AND 14090072;
DELETE FROM creature WHERE guid BETWEEN 14090060 AND 14090072;
INSERT INTO creature (guid, id, map, zoneId, areaId, spawnMask, phaseMask, equipment_id, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, currentwaypoint, curhealth, curmana, MovementType, npcflag, unit_flags, dynamicflags, ScriptName, VerifiedBuild, CreateObject, Comment) VALUES
  (14090060, 37716, 0, 0, 0, 1, 8, 1, -2032.55, 999.512, 70.1487, 4.64258, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256328)'),
  (14090061, 37716, 0, 0, 0, 1, 8, 1, -2028.62, 999.696, 70.1487, 4.64258, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256333)'),
  (14090062, 37716, 0, 0, 0, 1, 8, 1, -2019.19, 991.012, 70.1487, 3.40339, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256336)'),
  (14090063, 37716, 0, 0, 0, 1, 8, 1, -2067.86, 969.212, 68.7088, 2.66834, 300, 0, 0, 1, 0, 2, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256335)'),
  (14090064, 37716, 0, 0, 0, 1, 8, 1, -1982.93, 849.196, 64.3992, 0.593412, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256341)'),
  (14090065, 37716, 0, 0, 0, 1, 8, 1, -1976.75, 837.946, 64.3992, 0.907571, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256344)'),
  (14090066, 37716, 0, 0, 0, 1, 8, 1, -1967.13, 836.365, 64.4649, 1.65806, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256349)'),
  (14090067, 37716, 0, 0, 0, 1, 8, 1, -1920.99, 915.005, 80.6521, 3.81633, 300, 0, 0, 1, 0, 2, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256376)'),
  (14090068, 37716, 0, 0, 0, 1, 8, 1, -2093.81, 754.071, 94.5021, 5.20108, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256381)'),
  (14090069, 37716, 0, 0, 0, 1, 8, 1, -2098.83, 750.663, 94.5633, 5.44543, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256382)'),
  (14090070, 37716, 0, 0, 0, 1, 8, 1, -1909.74, 977.146, 76.1206, 5.2709, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256387)'),
  (14090071, 37716, 0, 0, 0, 1, 8, 1, -1914.05, 972.66, 76.113, 5.44543, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256388)'),
  (14090072, 37716, 0, 0, 0, 1, 8, 1, -1901.01, 989.802, 75.6771, 4.76475, 300, 0, 0, 1, 0, 0, 0, 0, 0, '', 0, 1, '[I-499] 24592 watchman (TDB 4.3.4 256391)');

-- per-spawn addon replaces the template addon (never merged): keep bytes2 1 (weapon sheathed state)
INSERT INTO creature_addon (guid, path_id, mount, bytes1, bytes2, emote, visibilityDistanceType, auras, Comment) VALUES
  (14090063, 140900630, 0, 0, 1, 0, 0, '', '[I-499] 24592 watchman patrol (TDB 2563350)'),
  (14090067, 140900670, 0, 0, 1, 0, 0, '', '[I-499] 24592 watchman patrol (TDB 2563760)');

-- Lord Walden 14000921 / Baron Ashbury 14000922 patrol (TDB 2564160 / 2563800)
UPDATE creature SET MovementType = 2 WHERE guid IN (14000921, 14000922);
DELETE FROM creature_addon WHERE guid IN (14000921, 14000922);
INSERT INTO creature_addon (guid, path_id, mount, bytes1, bytes2, emote, visibilityDistanceType, auras, Comment) VALUES
  (14000921, 140900810, 0, 0, 1, 0, 0, '', '[I-499] 24592 Lord Walden patrol (TDB 2564160)'),
  (14000922, 140900800, 0, 0, 1, 0, 0, '', '[I-499] 24592 Baron Ashbury patrol (TDB 2563800)');

DELETE FROM waypoint_data WHERE id IN (140900630, 140900670, 140900800, 140900810);
INSERT INTO waypoint_data (id, point, position_x, position_y, position_z, orientation, delay, move_type, action, action_chance, wpguid, Comment) VALUES
  (140900630, 1, -2067.86, 969.212, 68.7088, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 2, -2078.33, 985.266, 65.6499, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 3, -2088.24, 996.825, 63.3245, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 4, -2078.33, 985.266, 65.6499, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 5, -2067.86, 969.212, 68.7088, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 6, -2056.2, 951.641, 70.049, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 7, -2038.59, 942.616, 69.044, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 8, -2019.12, 939.774, 64.905, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 9, -2009.15, 933.618, 62.094, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 10, -2019.12, 939.774, 64.905, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 11, -2038.59, 942.616, 69.044, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900630, 12, -2056.2, 951.641, 70.049, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563350)'),
  (140900670, 1, -1920.99, 915.005, 80.6521, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 2, -1940.85, 919.736, 77.1021, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 3, -1920.99, 915.005, 80.6521, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 4, -1904.31, 919.311, 81.1282, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 5, -1877.56, 940.715, 78.4633, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 6, -1883.27, 971.464, 76.76, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 7, -1886.76, 988.542, 75.0857, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 8, -1880.54, 1013.76, 69.1918, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 9, -1879.96, 1030.52, 65.1939, NULL, 147, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 10, -1880.54, 1013.76, 69.1918, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 11, -1886.76, 988.542, 75.0857, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 12, -1883.27, 971.464, 76.76, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 13, -1877.56, 940.715, 78.4633, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900670, 14, -1904.31, 919.311, 81.1282, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563760)'),
  (140900800, 1, -2092.38, 765.094, 94.482, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 2, -2090.93, 753.41, 94.3314, NULL, 138, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 3, -2092.38, 765.094, 94.482, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 4, -2098.06, 774.861, 94.1376, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 5, -2100.22, 785.781, 90.1011, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 6, -2102.32, 790.481, 89.9207, NULL, 46, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 7, -2100.22, 785.781, 90.1011, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900800, 8, -2098.09, 774.985, 94.1381, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2563800)'),
  (140900810, 1, -1903.32, 956.846, 76.6655, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 2, -1893.91, 945.547, 77.5602, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 3, -1903.32, 956.846, 76.6655, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 4, -1908.82, 970.604, 76.3778, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 5, -1919.6, 983.722, 77.7388, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 6, -1924.32, 979.88, 77.7379, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 7, -1929.39, 984.134, 77.7379, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 8, -1924.32, 979.88, 77.7379, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 9, -1919.6, 983.722, 77.7388, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)'),
  (140900810, 10, -1908.82, 970.604, 76.3778, NULL, 0, 0, 0, 100, 0, '[I-499] 24592 (TDB 2564160)');
