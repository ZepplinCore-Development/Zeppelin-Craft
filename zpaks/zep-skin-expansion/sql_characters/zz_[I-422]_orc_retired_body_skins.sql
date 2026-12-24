-- I-422: male orcs still on a retired skin colour that baked in a body marking move to its base colour (19, Blackrock)
-- plus the nearest body marking the Blackrock sub-race offers (character_customizations 3 = CharSections base_section 7).
-- The baked designs themselves were retired (F-230), so orc_body_split.json's marking numbers do not apply.
--   38 scars and tusk piercings  -> 19 + 11 Ghost war paint (red): slashes over chest and back
--   43 orange runes              -> 19 + 15 Beast war paint (red): chest, arms and thighs
-- Idempotent: keyed by the retired colour. The marking is stored first, then the colour moves.
-- Must sort after zz_[F-230]_markings_regroup.sql: that file renumbers customizations 2-4 of any character with
-- guid <= 3536 not in its done table, so the characters moved here are added to that table.
INSERT IGNORE INTO zep_f230_markings_regroup_done (guid)
SELECT guid FROM characters WHERE race = 2 AND gender = 0 AND skin IN (38, 43);
INSERT INTO character_customizations (guid, customization, choice)
SELECT guid, 3, IF(skin = 38, 11, 15) FROM characters WHERE race = 2 AND gender = 0 AND skin IN (38, 43)
ON DUPLICATE KEY UPDATE choice = VALUES(choice);
UPDATE characters SET skin = 19 WHERE race = 2 AND gender = 0 AND skin IN (38, 43);
