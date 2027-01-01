-- ACF-230J: the female goblin Ear Shape row offers three meshes instead of seven (CharCustomizations.txt,
-- facial_split.py): geosets 205, 208, 209 and 210 were copies of 202, 203, 203 and 204. A stored value is the choice's
-- position + 1; every character keeps its look.
--   customization 11 (ears): 4 (205) -> 1 (202); 5 (208) and 6 (209) -> 2 (203); 7 (210) -> 3 (204)
-- Once per character (zep_f230j_goblin_ears_done), guid <= the highest one when the patch shipped. Must sort after
-- zz_[F-230]_facial_split_migration.sql, which writes the old positions.
CREATE TABLE IF NOT EXISTS zep_f230j_goblin_ears_done (guid INT UNSIGNED NOT NULL PRIMARY KEY);
DROP TEMPORARY TABLE IF EXISTS zep_tmp_goblin_todo;
CREATE TEMPORARY TABLE zep_tmp_goblin_todo (guid INT UNSIGNED NOT NULL PRIMARY KEY);
INSERT INTO zep_tmp_goblin_todo (guid)
SELECT guid FROM characters WHERE race = 9 AND gender = 1 AND guid <= 128399
AND guid NOT IN (SELECT guid FROM zep_f230j_goblin_ears_done);
UPDATE character_customizations AS cc JOIN zep_tmp_goblin_todo AS t ON t.guid = cc.guid
SET cc.choice = CASE cc.choice WHEN 4 THEN 1 WHEN 5 THEN 2 WHEN 6 THEN 2 ELSE 3 END
WHERE cc.customization = 11 AND cc.choice BETWEEN 4 AND 7;
INSERT IGNORE INTO zep_f230j_goblin_ears_done (guid) SELECT guid FROM zep_tmp_goblin_todo;
DROP TEMPORARY TABLE zep_tmp_goblin_todo;
