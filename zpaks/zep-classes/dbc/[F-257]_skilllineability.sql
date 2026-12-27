-- [F-257] New race and class combos: racial abilities per class.

-- Orc Mage: Blood Fury 33702 (spell power) is warlock only in stock (class mask 256); add mage (128).
UPDATE `skilllineability` SET `required_classes` = 384 WHERE `id` = 15034;
