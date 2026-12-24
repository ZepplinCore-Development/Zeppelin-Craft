-- [F-245] zep-legacy: zone pictures for the per-zone quest achievements (ACI-503).
-- Icon files are rendered by `zep build zone-icons`; ids and names must match cli/data/zone_icons.json.
DELETE FROM `spellicon` WHERE `id` BETWEEN 5829 AND 5833;
INSERT INTO `spellicon` (`id`, `name`) VALUES
  (5829, 'Interface\\Icons\\Zep_Zone_Kezan'),
  (5830, 'Interface\\Icons\\Zep_Zone_LostIsles'),
  (5831, 'Interface\\Icons\\Zep_Zone_Gilneas'),
  (5832, 'Interface\\Icons\\Zep_Zone_Tanaris'),
  (5833, 'Interface\\Icons\\Zep_Zone_Moonglade');
