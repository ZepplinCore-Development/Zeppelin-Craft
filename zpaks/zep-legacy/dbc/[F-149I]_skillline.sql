-- [F-149I] Kodo pet skill line (CreatureFamily 61 skill_line_1).
DELETE FROM `skillline` WHERE `id` = 908;
INSERT INTO `skillline` (`id`, `category`, `cost`, `name_enus`, `name_flags`, `desc_enus`, `desc_flags`, `icon_id`, `verb_enus`, `verb_flags`, `can_link`) VALUES
  (908, 7, 0, 'Pet - Kodo', 16712190, '', 16712188, 1, '', 16712172, 0);
