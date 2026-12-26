-- [F-149E] Stag pet skill line (CreatureFamily 58 skill_line_1).
DELETE FROM `skillline` WHERE `id` = 904;
INSERT INTO `skillline` (`id`, `category`, `cost`, `name_enus`, `name_flags`, `desc_enus`, `desc_flags`, `icon_id`, `verb_enus`, `verb_flags`, `can_link`) VALUES
  (904, 7, 0, 'Pet - Stag', 16712190, '', 16712188, 1, '', 16712172, 0);
