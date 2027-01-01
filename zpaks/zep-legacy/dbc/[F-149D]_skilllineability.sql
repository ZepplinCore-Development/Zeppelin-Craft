-- [F-149D] Basilisk pet skill line 903 = Spider's line 203 without Web: Tamed Pet Passive 17219, Bite (11 ranks)
-- and Dash 61684 (acquire_method 0: learned with a talent point), plus Petrifying Gaze 901013-901018
-- ([F-149D]_spell.sql), learned at pet level 1/16/32/48/64/80. Growl and Cower come from skill line 270.
-- spell_parent_id = next rank, as in the stock rows. Ids 34200-34249 reserved for this.
DELETE FROM `skilllineability` WHERE `id` BETWEEN 34200 AND 34249;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
  (34200, 903, 17219, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34201, 903, 17253, 0, 0, 0, 0, 1, 17255, 2, 0, 0, 0, 0),
  (34202, 903, 17255, 0, 0, 0, 0, 1, 17256, 2, 0, 0, 0, 0),
  (34203, 903, 17256, 0, 0, 0, 0, 1, 17257, 2, 0, 0, 0, 0),
  (34204, 903, 17257, 0, 0, 0, 0, 1, 17258, 2, 0, 0, 0, 0),
  (34205, 903, 17258, 0, 0, 0, 0, 1, 17259, 2, 0, 0, 0, 0),
  (34206, 903, 17259, 0, 0, 0, 0, 1, 17260, 2, 0, 0, 0, 0),
  (34207, 903, 17260, 0, 0, 0, 0, 1, 17261, 2, 0, 0, 0, 0),
  (34208, 903, 17261, 0, 0, 0, 0, 1, 27050, 2, 0, 0, 0, 0),
  (34209, 903, 27050, 0, 0, 0, 0, 1, 52473, 2, 0, 0, 0, 0),
  (34210, 903, 52473, 0, 0, 0, 0, 1, 52474, 2, 0, 0, 0, 0),
  (34211, 903, 52474, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34212, 903, 61684, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
  (34213, 903, 901013, 0, 0, 0, 0, 1, 901014, 2, 0, 0, 0, 0),
  (34214, 903, 901014, 0, 0, 0, 0, 1, 901015, 2, 0, 0, 0, 0),
  (34215, 903, 901015, 0, 0, 0, 0, 1, 901016, 2, 0, 0, 0, 0),
  (34216, 903, 901016, 0, 0, 0, 0, 1, 901017, 2, 0, 0, 0, 0),
  (34217, 903, 901017, 0, 0, 0, 0, 1, 901018, 2, 0, 0, 0, 0),
  (34218, 903, 901018, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0);
