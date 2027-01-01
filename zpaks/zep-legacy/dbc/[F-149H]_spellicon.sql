-- [F-149H] Storm Chain icon: reptile head with lightning (the BLP ships with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` = 5837;
INSERT INTO `spellicon` (`id`, `name`) VALUES (5837, 'Interface\\Icons\\AO_WandElectrosnake');
