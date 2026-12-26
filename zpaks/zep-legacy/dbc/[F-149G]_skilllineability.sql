-- [F-149G] Monkey pet skill line 906 = Serpent's line 768 without Poison Spit: Tamed Pet Passive 35386, Bite (11 ranks)
-- and Dash 61684 (acquire_method 0: learned with a talent point). Growl and Cower come from skill line 270.
-- spell_parent_id = next rank, as in the stock rows. Ids 34350-34399 reserved for this.
DELETE FROM `skilllineability` WHERE `id` BETWEEN 34350 AND 34399;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
  (34350, 906, 35386, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34351, 906, 17253, 0, 0, 0, 0, 1, 17255, 2, 0, 0, 0, 0),
  (34352, 906, 17255, 0, 0, 0, 0, 1, 17256, 2, 0, 0, 0, 0),
  (34353, 906, 17256, 0, 0, 0, 0, 1, 17257, 2, 0, 0, 0, 0),
  (34354, 906, 17257, 0, 0, 0, 0, 1, 17258, 2, 0, 0, 0, 0),
  (34355, 906, 17258, 0, 0, 0, 0, 1, 17259, 2, 0, 0, 0, 0),
  (34356, 906, 17259, 0, 0, 0, 0, 1, 17260, 2, 0, 0, 0, 0),
  (34357, 906, 17260, 0, 0, 0, 0, 1, 17261, 2, 0, 0, 0, 0),
  (34358, 906, 17261, 0, 0, 0, 0, 1, 27050, 2, 0, 0, 0, 0),
  (34359, 906, 27050, 0, 0, 0, 0, 1, 52473, 2, 0, 0, 0, 0),
  (34360, 906, 52473, 0, 0, 0, 0, 1, 52474, 2, 0, 0, 0, 0),
  (34361, 906, 52474, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34362, 906, 61684, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0);
