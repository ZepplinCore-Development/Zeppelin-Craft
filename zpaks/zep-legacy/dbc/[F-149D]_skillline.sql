-- [F-149D] Basilisk pet skill line (CreatureFamily 54 skill_line_1).
DELETE FROM `skillline` WHERE `id` = 903;
INSERT INTO `skillline` (`id`, `category`, `cost`, `name_enus`, `name_flags`, `desc_enus`, `desc_flags`, `icon_id`, `verb_enus`, `verb_flags`, `can_link`) VALUES
  (903, 7, 0, 'Pet - Basilisk', 16712190, '', 16712188, 1, '', 16712172, 0);
