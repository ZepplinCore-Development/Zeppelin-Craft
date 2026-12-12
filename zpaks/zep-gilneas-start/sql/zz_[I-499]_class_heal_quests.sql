-- I-499 Gilneas start zone quest chain - level-2 heal training quests
--   14279 Healing the Wounded (priest)  : heal 3 Wounded Guards (47091) with Flash Heal 2061
--   14283 A Rejuvenating Touch (druid)  : heal 2 Wounded Guards (47091) with Rejuvenation 774
--
-- Both quests are level 2. Cata gives priests Flash Heal and druids Rejuvenation at
-- level 1-3; in 3.3.5 Flash Heal is learned at 20 and Rejuvenation at 4, so a level-2
-- character cannot cast the spell the generated credit rows (47091 ids 1, 2) wait for.
-- Extra credit triggers for the heal each class has at level 1 in 3.3.5:
--   id 3: Lesser Heal 2050 (priest rank 1)  -> credit 47091
--   id 4: Healing Touch 5185 (druid rank 1) -> credit 47091
-- The generated rows stay: a higher-level character with the Cata spell still gets credit.
-- The guard is friendly, so no kill can stand in for the heal (the runner kills only
-- hostile spell-hit targets when it knows none of their spells).

DELETE FROM smart_scripts WHERE entryorguid = 47091 AND source_type = 0 AND id IN (3, 4);
INSERT INTO smart_scripts SET
  entryorguid = 47091,
  source_type = 0,
  id = 3,
  link = 0,
  event_type = 8,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  event_param1 = 2050,
  action_type = 33,
  action_param1 = 47091,
  target_type = 7,
  comment = 'I-499 - Wounded Guard - On Spell Hit Lesser Heal 2050 - Quest 14279 Credit 47091';
INSERT INTO smart_scripts SET
  entryorguid = 47091,
  source_type = 0,
  id = 4,
  link = 0,
  event_type = 8,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  event_param1 = 5185,
  action_type = 33,
  action_param1 = 47091,
  target_type = 7,
  comment = 'I-499 - Wounded Guard - On Spell Hit Healing Touch 5185 - Quest 14283 Credit 47091';
