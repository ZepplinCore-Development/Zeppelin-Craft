-- ACI-675: Zuluhed the Whacked (display 11996, extra 8569) is the only user of this stock row.
-- Blizzard named the set's glow mask as the pad texture (white outside the glowing parts); use the
-- standard colour, the same as the rest of his Corruptor armour.
UPDATE `itemdisplayinfo` SET
  `left_model_texture` = 'Shoulder_Robe_RaidWarlock_E_01',
  `right_model_texture` = 'Shoulder_Robe_RaidWarlock_E_01'
WHERE `id` = 44013;
