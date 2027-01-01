-- [BASE,F-044] zep-legacy: totemcategory
-- Imported by zep dbc import-module
-- F-001 entries extracted to zep-professions [F-001A], [F-001B], [F-001H] and [F-001J]_totemcategory.sql

-- totemcategory: 1 insert
DELETE FROM `totemcategory` WHERE `id` = 210;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (210, 'Riding Crop', 0, 0, 0);
