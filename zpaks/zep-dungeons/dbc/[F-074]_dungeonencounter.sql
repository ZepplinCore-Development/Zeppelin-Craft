-- ACF-074 Outland Mythic encounters (difficulty 2). World side: instance_encounters, same ids.

-- Hellfire Ramparts
DELETE FROM `dungeonencounter` WHERE `id` IN (1351, 1352, 1353);
INSERT INTO `dungeonencounter` (`id`, `map_id`, `difficulty`, `order_index`, `bit`, `name_enus`, `name_flags`, `icon_id`) VALUES
(1351, 543, 2, 1000, 0, 'Watchkeeper Gargolmar', 16712190, 0),
(1352, 543, 2, 2000, 1, 'Omor the Unscarred', 16712190, 0),
(1353, 543, 2, 3000, 2, 'Vazruden the Herald', 16712190, 0);
