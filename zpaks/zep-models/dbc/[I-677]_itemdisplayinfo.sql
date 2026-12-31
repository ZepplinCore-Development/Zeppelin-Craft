-- ACI-677: Overseer Veraj (display 27864, extra 18508) is the only user of this stock row.
-- Blizzard put the Robe_C_01 texture on the RaidWarlock_E_01 pads, whose UVs do not fit it. Use the
-- texture's own pads, the same set and colour as his shirt and trousers (Robe_C_01Black).
UPDATE `itemdisplayinfo` SET
  `left_model` = 'LShoulder_Robe_C_01.mdx',
  `right_model` = 'RShoulder_Robe_C_01.mdx'
WHERE `id` = 56290;

-- Same NPC, his helm (also the only user): the texture Helm_Robe_RaidWarlock_C_02Black was on the
-- RaidWarlock_D_01 hood, whose UVs do not fit it. Use the texture's own helm, as row 55167 does.
UPDATE `itemdisplayinfo` SET
  `left_model` = 'Helm_Robe_RaidWarlock_C_01.mdx'
WHERE `id` = 56289;
