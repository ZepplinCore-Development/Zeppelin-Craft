-- [F-149E] Stag pet skill line 904 = Boar's line 211 without Gore: Tamed Pet Passive 7000, Bite (11 ranks)
-- and Charge 61685 (acquire_method 0: learned with a talent point, as for every Tenacity pet). Growl comes from
-- skill line 270. Nature's Grace 901081-901086 ([F-149E]_spell.sql) is learned at pet level 1/16/32/48/64/80.
-- spell_parent_id = next rank, as in the stock rows. Ids 34100-34149 reserved for this.
DELETE FROM `skilllineability` WHERE `id` BETWEEN 34100 AND 34149;
INSERT INTO `skilllineability` (`id`, `skill_line`, `spell_id`, `required_races`, `required_classes`, `excluded_races`, `excluded_classes`, `min_skill_value`, `spell_parent_id`, `acquire_method`, `skill_grey_level`, `skill_yellow_level`, `character_points_1`, `character_points_2`) VALUES
  (34100, 904, 7000, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34101, 904, 17253, 0, 0, 0, 0, 1, 17255, 2, 0, 0, 0, 0),
  (34102, 904, 17255, 0, 0, 0, 0, 1, 17256, 2, 0, 0, 0, 0),
  (34103, 904, 17256, 0, 0, 0, 0, 1, 17257, 2, 0, 0, 0, 0),
  (34104, 904, 17257, 0, 0, 0, 0, 1, 17258, 2, 0, 0, 0, 0),
  (34105, 904, 17258, 0, 0, 0, 0, 1, 17259, 2, 0, 0, 0, 0),
  (34106, 904, 17259, 0, 0, 0, 0, 1, 17260, 2, 0, 0, 0, 0),
  (34107, 904, 17260, 0, 0, 0, 0, 1, 17261, 2, 0, 0, 0, 0),
  (34108, 904, 17261, 0, 0, 0, 0, 1, 27050, 2, 0, 0, 0, 0),
  (34109, 904, 27050, 0, 0, 0, 0, 1, 52473, 2, 0, 0, 0, 0),
  (34110, 904, 52473, 0, 0, 0, 0, 1, 52474, 2, 0, 0, 0, 0),
  (34111, 904, 52474, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0),
  (34112, 904, 61685, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
  (34113, 904, 901081, 0, 0, 0, 0, 1, 901082, 2, 0, 0, 0, 0),
  (34114, 904, 901082, 0, 0, 0, 0, 1, 901083, 2, 0, 0, 0, 0),
  (34115, 904, 901083, 0, 0, 0, 0, 1, 901084, 2, 0, 0, 0, 0),
  (34116, 904, 901084, 0, 0, 0, 0, 1, 901085, 2, 0, 0, 0, 0),
  (34117, 904, 901085, 0, 0, 0, 0, 1, 901086, 2, 0, 0, 0, 0),
  (34118, 904, 901086, 0, 0, 0, 0, 1, 0, 2, 0, 0, 0, 0);
