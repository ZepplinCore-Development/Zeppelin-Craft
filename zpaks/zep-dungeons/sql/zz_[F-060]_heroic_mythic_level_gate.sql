-- ACF-060: classic Heroic (1) and Mythic (2) dungeons need level 60 to enter.
-- Same level as min_level of LFG dungeons 295-323 and 350-378. No item level requirement.
-- Normal rows (difficulty 0) are stock + zz_[I-106]_dungeon_classic_levels.sql.
-- `id` is a tinyint, and the core reads it as uint8: never go above 255.

SET @min_level = 60;

DELETE FROM `dungeon_access_template` WHERE `id` BETWEEN 124 AND 161;
INSERT INTO `dungeon_access_template` (`id`, `map_id`, `difficulty`, `min_level`, `max_level`, `min_avg_item_level`, `comment`) VALUES
(124, 33, 1, @min_level, 0, 0, 'Shadowfang Keep - Heroic'),
(125, 34, 1, @min_level, 0, 0, 'Stormwind Stockades - Heroic'),
(126, 36, 1, @min_level, 0, 0, 'Deadmines - Heroic'),
(127, 43, 1, @min_level, 0, 0, 'Wailing Caverns - Heroic'),
(128, 47, 1, @min_level, 0, 0, 'Razorfen Kraul - Heroic'),
(129, 48, 1, @min_level, 0, 0, 'Blackfathom Deeps - Heroic'),
(130, 70, 1, @min_level, 0, 0, 'Uldaman - Heroic'),
(131, 90, 1, @min_level, 0, 0, 'Gnomeregan - Heroic'),
(132, 109, 1, @min_level, 0, 0, 'Sunken Temple - Heroic'),
(133, 129, 1, @min_level, 0, 0, 'Razorfen Downs - Heroic'),
(134, 189, 1, @min_level, 0, 0, 'Scarlet Monastery - Heroic'),
(135, 209, 1, @min_level, 0, 0, 'Zul''Farrak - Heroic'),
(136, 229, 1, @min_level, 0, 0, 'Blackrock Spire - Heroic'),
(137, 230, 1, @min_level, 0, 0, 'Blackrock Depths - Heroic'),
(138, 289, 1, @min_level, 0, 0, 'Scholomance - Heroic'),
(139, 329, 1, @min_level, 0, 0, 'Stratholme - Heroic'),
(140, 349, 1, @min_level, 0, 0, 'Maraudon - Heroic'),
(141, 389, 1, @min_level, 0, 0, 'Ragefire Chasm - Heroic'),
(142, 429, 1, @min_level, 0, 0, 'Dire Maul - Heroic'),
(143, 33, 2, @min_level, 0, 0, 'Shadowfang Keep - Mythic'),
(144, 34, 2, @min_level, 0, 0, 'Stormwind Stockades - Mythic'),
(145, 36, 2, @min_level, 0, 0, 'Deadmines - Mythic'),
(146, 43, 2, @min_level, 0, 0, 'Wailing Caverns - Mythic'),
(147, 47, 2, @min_level, 0, 0, 'Razorfen Kraul - Mythic'),
(148, 48, 2, @min_level, 0, 0, 'Blackfathom Deeps - Mythic'),
(149, 70, 2, @min_level, 0, 0, 'Uldaman - Mythic'),
(150, 90, 2, @min_level, 0, 0, 'Gnomeregan - Mythic'),
(151, 109, 2, @min_level, 0, 0, 'Sunken Temple - Mythic'),
(152, 129, 2, @min_level, 0, 0, 'Razorfen Downs - Mythic'),
(153, 189, 2, @min_level, 0, 0, 'Scarlet Monastery - Mythic'),
(154, 209, 2, @min_level, 0, 0, 'Zul''Farrak - Mythic'),
(155, 229, 2, @min_level, 0, 0, 'Blackrock Spire - Mythic'),
(156, 230, 2, @min_level, 0, 0, 'Blackrock Depths - Mythic'),
(157, 289, 2, @min_level, 0, 0, 'Scholomance - Mythic'),
(158, 329, 2, @min_level, 0, 0, 'Stratholme - Mythic'),
(159, 349, 2, @min_level, 0, 0, 'Maraudon - Mythic'),
(160, 389, 2, @min_level, 0, 0, 'Ragefire Chasm - Mythic'),
(161, 429, 2, @min_level, 0, 0, 'Dire Maul - Mythic');
