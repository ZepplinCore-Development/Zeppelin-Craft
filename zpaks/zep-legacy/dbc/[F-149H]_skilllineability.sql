-- [F-149H] Thunder Lizard pet skill line 907 = Crocolisk's line 212 without Ankle Crack 6580: Tamed Pet Passive 17212,
-- Bite (11 ranks) and Charge 61685 (acquire_method 0: learned with a talent point, as for every Tenacity pet),
-- plus Storm Chain 901075-901080 ([F-149H]_spell.sql), learned at pet level 1/16/32/48/64/80.
-- Growl comes from skill line 270. spell_parent_id = next rank, as in the stock rows. Ids 34400-34449 reserved for this.
DELETE FROM `skilllineability` WHERE `id` BETWEEN 34400 AND 34449;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
  (34400, 907, 17212, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34401, 907, 17253, 0, 0, 0, 0, 1, 17255, 2, 0, 0, 0, 0),
  (34402, 907, 17255, 0, 0, 0, 0, 1, 17256, 2, 0, 0, 0, 0),
  (34403, 907, 17256, 0, 0, 0, 0, 1, 17257, 2, 0, 0, 0, 0),
  (34404, 907, 17257, 0, 0, 0, 0, 1, 17258, 2, 0, 0, 0, 0),
  (34405, 907, 17258, 0, 0, 0, 0, 1, 17259, 2, 0, 0, 0, 0),
  (34406, 907, 17259, 0, 0, 0, 0, 1, 17260, 2, 0, 0, 0, 0),
  (34407, 907, 17260, 0, 0, 0, 0, 1, 17261, 2, 0, 0, 0, 0),
  (34408, 907, 17261, 0, 0, 0, 0, 1, 27050, 2, 0, 0, 0, 0),
  (34409, 907, 27050, 0, 0, 0, 0, 1, 52473, 2, 0, 0, 0, 0),
  (34410, 907, 52473, 0, 0, 0, 0, 1, 52474, 2, 0, 0, 0, 0),
  (34411, 907, 52474, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34412, 907, 61685, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
  (34413, 907, 901075, 0, 0, 0, 0, 1, 901076, 2, 0, 0, 0, 0),
  (34414, 907, 901076, 0, 0, 0, 0, 1, 901077, 2, 0, 0, 0, 0),
  (34415, 907, 901077, 0, 0, 0, 0, 1, 901078, 2, 0, 0, 0, 0),
  (34416, 907, 901078, 0, 0, 0, 0, 1, 901079, 2, 0, 0, 0, 0),
  (34417, 907, 901079, 0, 0, 0, 0, 1, 901080, 2, 0, 0, 0, 0),
  (34418, 907, 901080, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0);
