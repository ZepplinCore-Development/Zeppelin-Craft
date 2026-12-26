-- ACF-074 Dungeon Finder group for the Outland Mythic dungeons.
DELETE FROM `lfgdungeongroup` WHERE `id` = 14;
INSERT INTO `lfgdungeongroup` (`id`, `name_enus`, `name_flags`, `order`, `parent`, `type`) VALUES (14, 'Outland Mythic', 16712190, 8, 0, 5);
