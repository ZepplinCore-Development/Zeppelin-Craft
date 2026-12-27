-- ACI-569 Deadmines, Rhahk'Zor (644): Ground Smash, Mythic only (event_flags 0x08).
-- 15-18 s after the pull, then every 20-25 s: boss emote + 2.5 s cast of 901100 (10 yd, damage + 2 s
-- stun). Run out of it.
-- Event phases keep it fair: his Slam (6304) stuns the tank for 3 s, so a hit puts him in phase 2 for
-- 3.5 s, where the Ground Smash timer stands still. Phase 1 = free to smash. Evading resets the phase.
-- Rows live on the Normal entry: the Mythic clone reads its script. Rows 0-3 are stock, 4-5 are in
-- zz_[I-569]_rhahk_zor_shift_whistle.sql.

DELETE FROM creature_text WHERE CreatureID = 644 AND GroupID = 2;
INSERT INTO creature_text SET
  CreatureID = 644,
  GroupID = 2,
  ID = 0,
  Text = '%s swings his hammer to smash the ground! Get away from him!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Rhahk''Zor - Ground Smash (Mythic)';

DELETE FROM smart_scripts WHERE entryorguid = 644 AND source_type = 0 AND id IN (6, 7, 8, 9, 10);
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 6,
  link = 0,
  event_type = 4,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  action_type = 22,
  action_param1 = 1,
  target_type = 1,
  comment = 'Rhahk Zor - On Aggro - Set Event Phase 1 (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 7,
  link = 0,
  event_type = 31,
  event_phase_mask = 1,
  event_chance = 100,
  event_flags = 8,
  event_param1 = 6304,
  action_type = 22,
  action_param1 = 2,
  target_type = 1,
  comment = 'Rhahk Zor - On Slam Hit - Set Event Phase 2, Ground Smash Waits (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 8,
  link = 0,
  event_type = 0,
  event_phase_mask = 2,
  event_chance = 100,
  event_flags = 8,
  event_param1 = 3500,
  event_param2 = 3500,
  event_param3 = 3500,
  event_param4 = 3500,
  action_type = 22,
  action_param1 = 1,
  target_type = 1,
  comment = 'Rhahk Zor - In Combat - Set Event Phase 1 After The Slam Stun (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 9,
  link = 10,
  event_type = 0,
  event_phase_mask = 1,
  event_chance = 100,
  event_flags = 8,
  event_param1 = 15000,
  event_param2 = 18000,
  event_param3 = 20000,
  event_param4 = 25000,
  action_type = 11,
  action_param1 = 901100,
  target_type = 1,
  comment = 'Rhahk Zor - In Combat - Cast Ground Smash (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 10,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  action_type = 1,
  action_param1 = 2,
  target_type = 1,
  comment = 'Rhahk Zor - In Combat - Ground Smash Emote Warning (Mythic)';
