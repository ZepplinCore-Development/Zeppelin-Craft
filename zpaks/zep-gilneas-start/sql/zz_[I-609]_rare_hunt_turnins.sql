-- ============================================================================
-- Gilneas Rare Hunt turn-in NPCs in every phase of the hunt (ACF-244 / ACI-609)
-- ============================================================================
-- The Gilneas rares spawn in phase mask 3100 (4 + 8 + 16 + 1024 + 2048: from the
-- Duskhaven flood, quest 14386, to the end of the zone). Their quests end at three
-- NPCs whose generated spawns stand in only part of that mask, so a trophy looted
-- before or after could not be handed in. Second spawn per NPC, same spot, in the
-- missing phases only: no player ever sees two of them.
--   38792 Willa Arnes     (Stormglen)       generated 14002117, phase 8    -> 3076
--   37870 Lyros Swiftwind (Tal'doren)       generated 14001007, phase 8    -> 3076
--   38143 Magda Whitewall (Livery Outpost)  generated 14001559, phase 1032 -> 2052
-- Phase 16 only ever comes with 8 (mask 24), so 8 covers it.
-- Hand spawn block 14090000-14090099 (ACF-242): ours 14090080-14090082.
-- ============================================================================
DELETE FROM creature WHERE guid BETWEEN 14090080 AND 14090082;
INSERT INTO creature (guid, id, map, zoneId, areaId, spawnMask, phaseMask, equipment_id, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType, Comment) VALUES
    (14090080, 38792, 0, 0, 0, 1, 3076, 1, -2456.3, 1550.22, 18.775, 2.02458, 300, 0, 0, 'ACI-609 Willa Arnes - other rare hunt phases'),
    (14090081, 37870, 0, 0, 0, 1, 3076, 0, -2057.69, 1270.36, -85.9516, 1.98968, 300, 0, 0, 'ACI-609 Lyros Swiftwind - other rare hunt phases'),
    (14090082, 38143, 0, 0, 0, 1, 2052, 0, -1366.37, 1216.95, 35.609, 4.29351, 300, 0, 0, 'ACI-609 Magda Whitewall - other rare hunt phases');

DELETE FROM creature_addon WHERE guid BETWEEN 14090080 AND 14090082;
INSERT INTO creature_addon (guid, path_id, mount, bytes1, bytes2, emote, visibilityDistanceType, auras) VALUES
    (14090080, 0, 0, 0, 1, 0, 0, ''),
    (14090081, 0, 0, 0, 1, 0, 0, ''),
    (14090082, 0, 0, 0, 1, 0, 0, '');
