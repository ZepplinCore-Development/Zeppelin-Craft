-- [I-611] Warlock Demon Skin and Demon Armor are one spell with 10 ranks.
-- The eight Demon Armor spells become Demon Skin ranks 3-10. The server chain is
-- in sql/zz_[I-611]_demon_skin_ranks.sql.

-- Ranks 1-2: Demonic Aegis targets mask_2 bit 32, which only the Demon Armor and
-- Fel Armor spells carried. mask_3 = 16 stays (the core's warlock armor check).
UPDATE `spell` SET `spell_class_mask_2` = 32 WHERE `id` = 687;
UPDATE `spell` SET `spell_class_mask_2` = 32 WHERE `id` = 696;

UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 3' WHERE `id` = 706;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 4' WHERE `id` = 1086;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 5' WHERE `id` = 11733;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 6' WHERE `id` = 11734;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 7' WHERE `id` = 11735;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 8' WHERE `id` = 27260;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 9' WHERE `id` = 47793;
UPDATE `spell` SET `spell_name_enus` = 'Demon Skin', `spell_subtext_enus` = 'Rank 10' WHERE `id` = 47889;

-- Demonic Aegis talent text
UPDATE `spell` SET `spell_desc_enus` = 'Increases the effectiveness of your Demon Skin and Fel Armor spells by $s1%.' WHERE `id` = 30143;
UPDATE `spell` SET `spell_desc_enus` = 'Increases the effectiveness of your Demon Skin and Fel Armor spells by $s1%.' WHERE `id` = 30144;
UPDATE `spell` SET `spell_desc_enus` = 'Increases the effectiveness of your Demon Skin and Fel Armor spells by $s1%.' WHERE `id` = 30145;
