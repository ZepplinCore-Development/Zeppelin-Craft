-- [F-001O] Portable Forge icon (the BLP ships with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` = 5836;
INSERT INTO `spellicon` (`id`, `name`) VALUES (5836, 'Interface\\Icons\\AO_StoveSmith');
