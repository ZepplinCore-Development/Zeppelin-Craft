-- [F-090] zep-professions: level 60 drum buff icons (the BLPs ship with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` = 5835;
INSERT INTO `spellicon` (`id`, `name`) VALUES (5835, 'Interface\\Icons\\AO_PlayingTheDrum');
