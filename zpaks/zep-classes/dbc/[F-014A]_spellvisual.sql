-- [F-014A] Time Tree: spell visuals, built from stock kits
-- 90300 Mend Moment: arcane casting hands (Arcane Blast), gold flash on the target (Hourglass Sand)
-- 90301 Restore the Hour: the same hands, Greater Heal's golden glow around the target
DELETE FROM `spellvisual` WHERE `id` IN (90300, 90301);
INSERT INTO `spellvisual` (`id`, `precast_kit`, `cast_kit`, `impact_kit`, `missile_dest_attachment`, `missile_attachment`) VALUES
(90300, 7428, 730, 431, 1, 4294967295),
(90301, 7428, 730, 98, 1, 4294967295);
