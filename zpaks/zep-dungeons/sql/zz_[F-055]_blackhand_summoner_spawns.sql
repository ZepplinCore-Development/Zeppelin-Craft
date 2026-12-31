-- Remove the trash in Room 1 of UBRS to make room for players to spawn in RDF
-- Explicit guids: creature.guid is auto_increment and the counter now sits inside
-- 12000000-12999999, the block zz_[AUTO,F-011]_40_creature.sql wipes on every apply.
-- Guid-less INSERTs here were silently deleted the next time that file ran.
-- spawnMask 7 = Normal + Heroic + Mythic, like every other spawn of map 229 (the column default is Normal only).
-- 137933 is the stock patrolling Dreadweaver that 3110802 replaces. It is deleted by guid too: stock update
-- 2026_08_30_02 turns it into a Blackhand Veteran (9819), so on a rebuilt world the id match misses it.
DELETE FROM `creature` WHERE (`id` = 9817 OR `id` = 9818) OR (`guid` BETWEEN 3110800 AND 3110827) OR `guid` = 137933;
DELETE FROM `creature_addon` WHERE `guid` = 137933 OR `guid` BETWEEN 3110800 AND 3110827;

INSERT INTO `creature` SET
    `guid` = 3110800,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 122.052,
    `position_y` = -293.157,
    `position_z` = 71.0618,
    `orientation` = 5.49779,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110801,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 154.429,
    `position_y` = -289.456,
    `position_z` = 71.0298,
    `orientation` = 6.17847,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110802,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 156.027,
    `position_y` = -256.98,
    `position_z` = 110.873,
    `orientation` = 0.802851,
    `spawntimesecs` = 7200,
    `MovementType` = 2;

INSERT INTO `creature` SET
    `guid` = 3110803,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 159.043,
    `position_y` = -288.596,
    `position_z` = 71.0319,
    `orientation` = 3.64774,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110804,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 163.503,
    `position_y` = -247.514,
    `position_z` = 111.026,
    `orientation` = 2.0944,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110805,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 169.916,
    `position_y` = -367.141,
    `position_z` = 116.926,
    `orientation` = 1.13446,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110806,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 177.831,
    `position_y` = -367.561,
    `position_z` = 116.926,
    `orientation` = 1.15192,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110807,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 190.633,
    `position_y` = -263.959,
    `position_z` = 77.0332,
    `orientation` = 0.959931,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110808,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 215.519,
    `position_y` = -337.733,
    `position_z` = 76.9524,
    `orientation` = 3.10669,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110809,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 221.518,
    `position_y` = -258.424,
    `position_z` = 82.1293,
    `orientation` = 3.04174,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110810,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 225.861,
    `position_y` = -266.147,
    `position_z` = 82.0873,
    `orientation` = 3.30034,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110811,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 232.84,
    `position_y` = -297.491,
    `position_z` = 77.0546,
    `orientation` = 4.08407,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110812,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 234.324,
    `position_y` = -306.764,
    `position_z` = 77.0605,
    `orientation` = 2.44346,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110813,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 85.6391,
    `position_y` = -366.95,
    `position_z` = 116.926,
    `orientation` = 0.802851,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110814,
    `id` = 9817,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 93.9204,
    `position_y` = -417.965,
    `position_z` = 111.006,
    `orientation` = 2.79253,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110815,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 128.321,
    `position_y` = -295.045,
    `position_z` = 71.0612,
    `orientation` = 3.87463,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110816,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 151.103,
    `position_y` = -358.37,
    `position_z` = 71.0217,
    `orientation` = 1.20428,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110817,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 156.815,
    `position_y` = -283.34,
    `position_z` = 71.0354,
    `orientation` = 1.98968,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110818,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 162.63,
    `position_y` = -243.073,
    `position_z` = 111.034,
    `orientation` = 4.32842,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110819,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 170.606,
    `position_y` = -362.353,
    `position_z` = 116.924,
    `orientation` = 4.86947,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110820,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 179.995,
    `position_y` = -365.894,
    `position_z` = 116.926,
    `orientation` = 3.19395,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110821,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 188.856,
    `position_y` = -258.877,
    `position_z` = 77.0358,
    `orientation` = 6.07375,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110822,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 212.137,
    `position_y` = -339.792,
    `position_z` = 76.9863,
    `orientation` = 1.15192,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110823,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 217.2,
    `position_y` = -259.564,
    `position_z` = 82.1871,
    `orientation` = 6.26573,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110824,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 223.704,
    `position_y` = -297.484,
    `position_z` = 77.0515,
    `orientation` = 5.46288,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110825,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 224.405,
    `position_y` = -307.493,
    `position_z` = 77.0506,
    `orientation` = 0.785398,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110826,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 87.1749,
    `position_y` = -363.085,
    `position_z` = 117.796,
    `orientation` = 4.72984,
    `spawntimesecs` = 7200;

INSERT INTO `creature` SET
    `guid` = 3110827,
    `id` = 9818,
    `map` = 229,
    `spawnMask` = 7,
    `equipment_id` = 1,
    `position_x` = 90.1016,
    `position_y` = -419.204,
    `position_z` = 111.006,
    `orientation` = 0.994838,
    `spawntimesecs` = 7200;

-- Patrol of 3110802: the stock route of 137933 (upper floor of Room 1, 21 points)
INSERT INTO `creature_addon` SET
    `guid` = 3110802,
    `path_id` = 1379330,
    `bytes2` = 1;
