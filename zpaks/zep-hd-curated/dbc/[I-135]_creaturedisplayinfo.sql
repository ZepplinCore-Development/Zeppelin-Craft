-- [I-135] kobold.m2 (model 26) displays that still wear the OLD kobold skin (koboldskin*) are built for the
-- 2-slot HD kobold (type 11 = skin, type 12 = candle hat): give them the hat in slot 2.
-- Rows on the Reforged 3-slot kobold (koboldmale_* body/hair/gear, type 12 = HAIR) are left alone (I-476):
-- forcing Kobold2_Hat01 there paints the hat texture onto the hair.
UPDATE creaturedisplayinfo SET texture_variation_2 = 'Kobold2_Hat01'
WHERE model_id = 26 AND texture_variation_1 LIKE 'koboldskin%';
