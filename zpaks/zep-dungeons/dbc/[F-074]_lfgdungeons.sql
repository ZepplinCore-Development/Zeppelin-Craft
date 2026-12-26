-- ACF-074 Outland Mythic dungeons. AutoBalance reads the map's level range from this
-- row: without it nothing in the dungeon is scaled to the group size.

-- Hellfire Ramparts
DELETE FROM `lfgdungeons` WHERE `id` = 458;
INSERT INTO `lfgdungeons` (`id`, `name_enus`, `name_flags`, `min_level`, `max_level`, `target_level`, `target_level_min`, `target_level_max`, `map_id`, `difficulty`, `flags`, `type_id`, `faction`, `texture`, `expansion`, `order_id`, `group_id`, `tooltip_enus`, `tooltip_flags`) VALUES (458, 'Hellfire Ramparts (Mythic)', 16712190, 70, 75, 70, 70, 73, 543, 2, 3, 5, -1, 'HELLFIRECITADEL', 1, 0, 14, '', 16712188);
