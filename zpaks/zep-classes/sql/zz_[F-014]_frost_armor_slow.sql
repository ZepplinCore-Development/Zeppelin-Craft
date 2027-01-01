-- F-014: Glyph of Ice Armor slows the mage by 10% while Frost Armor is up.
-- Each Frost Armor rank carries the hidden slow 91310 (amount 0, made -10 by the glyph 56384).
-- Type 2 puts it on and takes it off with the armor. Type 1 casts it again on every Frost Armor
-- cast, because type 2 does nothing on a recast of the same rank, so a glyph change would not count.
DELETE FROM `spell_linked_spell` WHERE `spell_effect` = 91310;
INSERT INTO `spell_linked_spell` (`spell_trigger`, `spell_effect`, `type`, `comment`) VALUES
(168, 91310, 1, 'Frost Armor rank 1: refresh the slow on every cast'),
(7300, 91310, 1, 'Frost Armor rank 2: refresh the slow on every cast'),
(7301, 91310, 1, 'Frost Armor rank 3: refresh the slow on every cast'),
(7302, 91310, 1, 'Frost Armor rank 4: refresh the slow on every cast'),
(7320, 91310, 1, 'Frost Armor rank 5: refresh the slow on every cast'),
(10219, 91310, 1, 'Frost Armor rank 6: refresh the slow on every cast'),
(10220, 91310, 1, 'Frost Armor rank 7: refresh the slow on every cast'),
(27124, 91310, 1, 'Frost Armor rank 8: refresh the slow on every cast'),
(43008, 91310, 1, 'Frost Armor rank 9: refresh the slow on every cast'),
(168, 91310, 2, 'Frost Armor rank 1: slow lasts as long as the armor'),
(7300, 91310, 2, 'Frost Armor rank 2: slow lasts as long as the armor'),
(7301, 91310, 2, 'Frost Armor rank 3: slow lasts as long as the armor'),
(7302, 91310, 2, 'Frost Armor rank 4: slow lasts as long as the armor'),
(7320, 91310, 2, 'Frost Armor rank 5: slow lasts as long as the armor'),
(10219, 91310, 2, 'Frost Armor rank 6: slow lasts as long as the armor'),
(10220, 91310, 2, 'Frost Armor rank 7: slow lasts as long as the armor'),
(27124, 91310, 2, 'Frost Armor rank 8: slow lasts as long as the armor'),
(43008, 91310, 2, 'Frost Armor rank 9: slow lasts as long as the armor');

-- 0x1000000 = SPELL_ATTR0_CU_AURA_CANNOT_BE_SAVED: at login Frost Armor puts the slow back itself.
DELETE FROM `spell_custom_attr` WHERE `spell_id` = 91310;
INSERT INTO `spell_custom_attr` (`spell_id`, `attributes`) VALUES (91310, 16777216);
