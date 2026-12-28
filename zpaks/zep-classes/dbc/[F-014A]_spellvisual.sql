-- [F-014A] Time Tree: spell visuals, built from stock kits
-- 90300 Mend Moment: arcane casting hands (Arcane Blast), gold flash on the target (Hourglass Sand)
DELETE FROM `spellvisual` WHERE `id` = 90300;
INSERT INTO `spellvisual` (`id`, `precast_kit`, `cast_kit`, `impact_kit`, `missile_dest_attachment`, `missile_attachment`) VALUES (90300, 7428, 730, 431, 1, 4294967295);
