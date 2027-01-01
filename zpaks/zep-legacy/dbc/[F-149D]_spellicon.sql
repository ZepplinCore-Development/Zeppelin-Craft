-- [F-149D] Stone stun of Petrifying Gaze: stone head (the BLP ships with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` = 5842;
INSERT INTO `spellicon` (`id`, `name`) VALUES (5842, 'Interface\\Icons\\AO_StoneStatue');
