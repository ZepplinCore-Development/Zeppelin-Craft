-- ACI-520: multi-select minimap tracking retires Find Minerals and Herbs (91049).
-- Characters that know it get Find Herbs (2383) and Find Minerals (2580) instead.
-- Idempotent: INSERT IGNORE, then the 91049 rows go.
INSERT IGNORE INTO character_spell (guid, spell, specMask)
    SELECT guid, 2383, 255 FROM character_spell WHERE spell = 91049;
INSERT IGNORE INTO character_spell (guid, spell, specMask)
    SELECT guid, 2580, 255 FROM character_spell WHERE spell = 91049;
DELETE FROM character_aura WHERE spell = 91049;
DELETE FROM character_spell WHERE spell = 91049;
