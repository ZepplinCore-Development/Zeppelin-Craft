-- [F-090] zep-professions: level 60 drum buff icons (the BLPs ship with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` IN (5835, 5838, 5839, 5840, 5841);
INSERT INTO `spellicon` (`id`, `name`) VALUES
(5835, 'Interface\\Icons\\AO_PlayingTheDrum'), -- Battle
(5838, 'Interface\\Icons\\AO_Drum'), -- War
(5839, 'Interface\\Icons\\AO_Buff_Swiftness'), -- Speed
(5840, 'Interface\\Icons\\AO_Drums'), -- Restoration
(5841, 'Interface\\Icons\\AO_NecromancerFear'); -- Panic
