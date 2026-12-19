-- ACI-504 own pet skill lines for the Dog (52) and Fox (50) families, so each family learns its own
-- signature ability (CreatureFamily.skill_line_1 points here; skill_line_2 stays 270 Pet - Generic Hunter).
DELETE FROM `skillline` WHERE `id` IN (901, 902);
INSERT INTO `skillline` (`id`, `category`, `cost`, `name_enus`, `name_flags`, `desc_enus`, `desc_flags`, `icon_id`, `verb_enus`, `verb_flags`, `can_link`) VALUES
  (901, 7, 0, 'Pet - Dog', 16712190, '', 16712188, 1, '', 16712172, 0),
  (902, 7, 0, 'Pet - Fox', 16712190, '', 16712188, 1, '', 16712172, 0);
