-- [F-149F] Goat pet skill line (CreatureFamily 57 skill_line_1).
DELETE FROM `skillline` WHERE `id` = 905;
INSERT INTO `skillline` (`id`, `category`, `cost`, `name_enus`, `name_flags`, `desc_enus`, `desc_flags`, `icon_id`, `verb_enus`, `verb_flags`, `can_link`) VALUES
  (905, 7, 0, 'Pet - Goat', 16712190, '', 16712188, 1, '', 16712172, 0);
