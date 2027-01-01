-- [F-001O] Portable Anvil icons, one per tier (the BLPs ship with patch-custom-icons)
DELETE FROM `spellicon` WHERE `id` BETWEEN 5843 AND 5846;
INSERT INTO `spellicon` (`id`, `name`) VALUES
(5843, 'Interface\\Icons\\AO_CampSmithy_01'),
(5844, 'Interface\\Icons\\AO_CampSmithy_02'),
(5845, 'Interface\\Icons\\AO_CampSmithy_03'),
(5846, 'Interface\\Icons\\AO_CampSmithy_04');
