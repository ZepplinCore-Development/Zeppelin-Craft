-- [F-149F] Goat pet skill line 905 = Ravager's line 767 without Ravage: Tamed Pet Passive 35257, Bite (11 ranks)
-- and Dash 61684 (acquire_method 0: learned with a talent point). Growl and Cower come from skill line 270.
-- spell_parent_id = next rank, as in the stock rows. Ids 34300-34349 reserved for this.
DELETE FROM `skilllineability` WHERE `id` BETWEEN 34300 AND 34349;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
  (34300, 905, 35257, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34301, 905, 17253, 0, 0, 0, 0, 1, 17255, 2, 0, 0, 0, 0),
  (34302, 905, 17255, 0, 0, 0, 0, 1, 17256, 2, 0, 0, 0, 0),
  (34303, 905, 17256, 0, 0, 0, 0, 1, 17257, 2, 0, 0, 0, 0),
  (34304, 905, 17257, 0, 0, 0, 0, 1, 17258, 2, 0, 0, 0, 0),
  (34305, 905, 17258, 0, 0, 0, 0, 1, 17259, 2, 0, 0, 0, 0),
  (34306, 905, 17259, 0, 0, 0, 0, 1, 17260, 2, 0, 0, 0, 0),
  (34307, 905, 17260, 0, 0, 0, 0, 1, 17261, 2, 0, 0, 0, 0),
  (34308, 905, 17261, 0, 0, 0, 0, 1, 27050, 2, 0, 0, 0, 0),
  (34309, 905, 27050, 0, 0, 0, 0, 1, 52473, 2, 0, 0, 0, 0),
  (34310, 905, 52473, 0, 0, 0, 0, 1, 52474, 2, 0, 0, 0, 0),
  (34311, 905, 52474, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34312, 905, 61684, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0);
