-- ACI-690: turning in quest 11020 "A Slow Death" takes every Fel Gland (32502) the player still has.
-- The quest itself removes only ItemDropQuantity3 = 12: the core's "take them all" branch skips repeatable quests,
-- and AoE looting can put more than 12 in the bags. ItemDropQuantity is also the drop cap, so it stays 12.
-- Yarzill the Merc (23141) already runs SmartAI; his stock row is id 0.
DELETE FROM smart_scripts WHERE entryorguid = 23141 AND source_type = 0 AND id = 1;
INSERT INTO smart_scripts SET
  entryorguid = 23141,
  source_type = 0,
  id = 1,
  link = 0,
  event_type = 20,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 512,
  event_param1 = 11020,
  action_type = 57,
  action_param1 = 32502,
  action_param2 = 9999,
  target_type = 7,
  comment = 'Yarzill the Merc - On Quest ''A Slow Death'' Rewarded - Remove All Fel Glands';
