-- [F-149I] Kodo pet skill line 908 = Rhino's line 786 without Stampede: Tamed Pet Passive 56634, Smack (11 ranks)
-- and Charge 61685 (acquire_method 0: learned with a talent point, as for every Tenacity pet). Growl comes from
-- skill line 270. spell_parent_id = next rank, as in the stock rows. Ids 34150-34199 reserved for this.
DELETE FROM `skilllineability` WHERE `id` BETWEEN 34150 AND 34199;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
  (34150, 908, 56634, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34151, 908, 49966, 0, 0, 0, 0, 1, 49967, 2, 0, 0, 0, 0),
  (34152, 908, 49967, 0, 0, 0, 0, 1, 49968, 2, 0, 0, 0, 0),
  (34153, 908, 49968, 0, 0, 0, 0, 1, 49969, 2, 0, 0, 0, 0),
  (34154, 908, 49969, 0, 0, 0, 0, 1, 49970, 2, 0, 0, 0, 0),
  (34155, 908, 49970, 0, 0, 0, 0, 1, 49971, 2, 0, 0, 0, 0),
  (34156, 908, 49971, 0, 0, 0, 0, 1, 49972, 2, 0, 0, 0, 0),
  (34157, 908, 49972, 0, 0, 0, 0, 1, 49973, 2, 0, 0, 0, 0),
  (34158, 908, 49973, 0, 0, 0, 0, 1, 49974, 2, 0, 0, 0, 0),
  (34159, 908, 49974, 0, 0, 0, 0, 1, 52475, 2, 0, 0, 0, 0),
  (34160, 908, 52475, 0, 0, 0, 0, 1, 52476, 2, 0, 0, 0, 0),
  (34161, 908, 52476, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34162, 908, 61685, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0);
