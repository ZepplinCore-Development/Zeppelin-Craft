-- ACI-572 Blackrock Depths: more rows flagged SMART_EVENT_FLAG_DIFFICULTY_0
-- (0x02, Normal dungeon only). Ring of Law beasts cast nothing on Heroic and
-- Mythic, and four of The Seven never repeated their zone pull there. Clear
-- the difficulty bits (0x02..0x10), keep the others (0x01 NOT_REPEATABLE).

-- Ring of Law: Dredge Worm, Deep Stinger, Dark Screecher, Burrowing
-- Thundersnout, Borer Beetle, Cave Creeper
UPDATE smart_scripts SET event_flags = event_flags & ~0x1E,
  comment = REPLACE(comment, ' (Normal Dungeon)', '')
WHERE source_type = 0 AND entryorguid IN (8925, 8926, 8927, 8928, 8932, 8933);

-- The Seven: Hate'rel, Vile'rel, Seeth'rel, Dope'rel zone pull
UPDATE smart_scripts SET event_flags = event_flags & ~0x1E,
  comment = REPLACE(comment, ' (Normal Dungeon)', '')
WHERE source_type = 0 AND action_type = 38
  AND ((entryorguid IN (9034, 9036) AND id = 4)
    OR (entryorguid = 9038 AND id = 5)
    OR (entryorguid = 9040 AND id = 6));
