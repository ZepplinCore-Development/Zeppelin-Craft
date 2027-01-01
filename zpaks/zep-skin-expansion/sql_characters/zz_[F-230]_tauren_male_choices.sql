-- ACF-230F: two male tauren choices left the creator (CharCustomizations.txt, facial_split.py): Beard geoset 107
-- (= beard 108 + the braids of hair 202) and Nose Ring geoset 309 (= ring 302). A stored value is the choice's
-- position + 1, so the later beards move down one. Every character keeps its look.
--   customization 10 (beard): 6 (107) -> 6 (now 108) + hair 202 when the hair is none; 7..11 -> 6..10
--   customization 11 (hair):  1 (none) -> 2 (202), only with that beard
--   customization 12 (ring):  5 (309) -> 2 (302)
-- Once per character (zep_f230f_tauren_choices_done), guid <= the highest one when the patch shipped. No character
-- held one of these values then. Must sort after zz_[F-230]_facial_split_migration.sql, which writes legacy look 6.
CREATE TABLE IF NOT EXISTS zep_f230f_tauren_choices_done (guid INT UNSIGNED NOT NULL PRIMARY KEY);
DROP TEMPORARY TABLE IF EXISTS zep_tmp_tauren_todo;
CREATE TEMPORARY TABLE zep_tmp_tauren_todo (guid INT UNSIGNED NOT NULL PRIMARY KEY, braids TINYINT UNSIGNED NOT NULL);
INSERT INTO zep_tmp_tauren_todo (guid, braids)
SELECT c.guid, COALESCE(b.choice, 0) = 6 FROM characters AS c
LEFT JOIN character_customizations AS b ON b.guid = c.guid AND b.customization = 10
WHERE c.race = 6 AND c.gender = 0 AND c.guid <= 128399
AND c.guid NOT IN (SELECT guid FROM zep_f230f_tauren_choices_done);
INSERT INTO character_customizations (guid, customization, choice)
SELECT guid, 11, 2 FROM zep_tmp_tauren_todo WHERE braids = 1
ON DUPLICATE KEY UPDATE choice = IF(choice <= 1, 2, choice);
UPDATE character_customizations AS cc JOIN zep_tmp_tauren_todo AS t ON t.guid = cc.guid
SET cc.choice = cc.choice - 1 WHERE cc.customization = 10 AND cc.choice BETWEEN 7 AND 11;
UPDATE character_customizations AS cc JOIN zep_tmp_tauren_todo AS t ON t.guid = cc.guid
SET cc.choice = 2 WHERE cc.customization = 12 AND cc.choice = 5;
INSERT IGNORE INTO zep_f230f_tauren_choices_done (guid) SELECT guid FROM zep_tmp_tauren_todo;
DROP TEMPORARY TABLE zep_tmp_tauren_todo;
