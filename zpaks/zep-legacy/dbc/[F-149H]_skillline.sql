-- [F-149H] Thunder Lizard pet skill line (CreatureFamily 60 skill_line_1).
DELETE FROM `skillline` WHERE `id` = 907;
INSERT INTO `skillline` (`id`, `category`, `cost`, `name_enus`, `name_flags`, `desc_enus`, `desc_flags`, `icon_id`, `verb_enus`, `verb_flags`, `can_link`) VALUES
  (907, 7, 0, 'Pet - Thunder Lizard', 16712190, '', 16712188, 1, '', 16712172, 0);
