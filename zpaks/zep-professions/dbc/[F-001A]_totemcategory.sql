-- F-001A: Blacksmithing Hammers - tool categories

-- Smithing Hammers (tiered categories)
DELETE FROM `totemcategory` WHERE `id` = 192;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (192, 'Bronze Smithing Hammer', 16712190, 4, 3);
DELETE FROM `totemcategory` WHERE `id` = 193;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (193, 'Iron Smithing Hammer', 16712190, 4, 7);
DELETE FROM `totemcategory` WHERE `id` = 194;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (194, 'Mithril Smithing Hammer', 0, 0, 15);
DELETE FROM `totemcategory` WHERE `id` = 195;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (195, 'Thorium Smithing Hammer', 0, 0, 31);
DELETE FROM `totemcategory` WHERE `id` = 197;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (197, 'Felsteel Smithing Hammer', 0, 0, 63);
DELETE FROM `totemcategory` WHERE `id` = 198;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (198, 'Titanium Smithing Hammer', 0, 0, 127);

-- Basic Smithing Hammer: lowest of the hammers
UPDATE `totemcategory` SET `name_enus` = 'Basic Smithing Hammer', `category_type` = 4, `category_mask` = 1 WHERE `id` = 162;
