-- ACI-572 Blackrock Depths: Bael'Gar (9016), Golem Lord Argelmach (8983) and
-- Anger'rel (9035) ability rows were flagged SMART_EVENT_FLAG_DIFFICULTY_0
-- (0x02, Normal dungeon only), so Heroic and Mythic cast nothing / never
-- zone-pulled. Clear the difficulty bits (0x02..0x10) and keep every other
-- flag (0x01 NOT_REPEATABLE stays). Unflagged rows run on every difficulty.
UPDATE smart_scripts SET event_flags = event_flags & ~0x1E
WHERE source_type = 0 AND entryorguid = 9016 AND id IN (0, 1, 2, 3, 4);

UPDATE smart_scripts SET event_flags = event_flags & ~0x1E
WHERE source_type = 0 AND entryorguid = 8983 AND id IN (0, 1, 2);

UPDATE smart_scripts SET event_flags = event_flags & ~0x1E,
  comment = 'Anger''rel - In Combat - In Combat with Zone'
WHERE source_type = 0 AND entryorguid = 9035 AND id = 4;
