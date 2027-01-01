-- F-001H: Tinkering Tools (Engineering) - tool categories

-- Tinkering Tools
DELETE FROM `totemcategory` WHERE `id` = 220;
INSERT INTO `totemcategory` (`id`, `name_enus`, `name_flags`, `category_type`, `category_mask`) VALUES (220, 'Tinkering Tools', 0, 24, 7);

-- Gnomish Army Knife: also a grinder, kit and tinkering tools
UPDATE `totemcategory` SET `category_mask` = 2684354623 WHERE `id` = 161;
