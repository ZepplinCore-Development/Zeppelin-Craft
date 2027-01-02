-- ACI-756: the Unending Breath buff (5697) also names its swim speed when the caster has Glyph of Unending Breath (58079).
-- $?e2 is a condition of our own x64 client: "effect 2 of this buff has an amount other than 0". It follows the amount
-- the server sends for the buff, so it is right for any caster and any viewer ($?s58079 would test the viewer's glyph).
-- A client without it takes the second branch, the stock text. Stock row -> single UPDATE.
UPDATE `spell` SET `spell_tooltip_enus` = 'Underwater Breathing.$?e2[ Swim speed increased by $s2%.][]' WHERE `id` = 5697;
