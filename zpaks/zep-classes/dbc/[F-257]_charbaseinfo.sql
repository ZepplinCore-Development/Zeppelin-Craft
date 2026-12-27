-- [F-257] New race and class combos: which class buttons the character creator enables per race.
-- One DELETE + INSERT pair per combo.

-- Orc Mage
DELETE FROM `charbaseinfo` WHERE `race` = 2 AND `class` = 8;
INSERT INTO `charbaseinfo` (`race`, `class`) VALUES (2, 8);
