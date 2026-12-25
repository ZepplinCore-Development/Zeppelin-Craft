-- [F-016] zep-professions: Warbanner spell icon (the BLP ships with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` = 5834;
INSERT INTO `spellicon` (`id`, `name`) VALUES (5834, 'Interface\\Icons\\AO_ChampionsBanner');
