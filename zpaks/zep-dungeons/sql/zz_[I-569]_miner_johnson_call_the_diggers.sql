-- ACI-569 Deadmines, Miner Johnson (3586): Call the Diggers, Heroic + Mythic (event_flags 0x0C).
-- Once per pull, at 50% health: a boss emote, 2 s later 2 Defias Miners (598) run in from the
-- mine tunnel, 5 s after them 2 more.
-- Rows live on the Normal entry: the Heroic / Mythic clones read its script.
-- A summoned 598 attacks at once and gives no loot or experience (its rows 2 and 3 are in
-- zz_[I-569]_rhahk_zor_shift_whistle.sql). 598 is in AutoBalance.ForceTrashID.

DELETE FROM creature_text WHERE CreatureID = 3586 AND GroupID = 0;
INSERT INTO creature_text SET
  CreatureID = 3586,
  GroupID = 0,
  ID = 0,
  Text = '%s calls the diggers! Miners rush in from the tunnel!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 22,
  Duration = 0,
  Sound = 3782,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Miner Johnson - Call the Diggers (Heroic, Mythic)';

-- Stock rows 0-1 are not touched. Row 2: event flag 13 = once per pull + Heroic + Mythic; the
-- list runs in combat only. Row 3: a reset swaps the list for a short one, or the miners
-- still to come would arrive at the start of the next pull.
DELETE FROM smart_scripts WHERE entryorguid = 3586 AND source_type = 0 AND id IN (2, 3);
INSERT INTO smart_scripts SET
  entryorguid = 3586,
  source_type = 0,
  id = 2,
  link = 0,
  event_type = 2,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 13,
  event_param1 = 0,
  event_param2 = 50,
  action_type = 80,
  action_param1 = 358600,
  action_param2 = 1,
  target_type = 1,
  comment = 'Miner Johnson - Between 0-50% Health - Run Script Call the Diggers (No Repeat, Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 3586,
  source_type = 0,
  id = 3,
  link = 0,
  event_type = 7,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 80,
  action_param1 = 358601,
  action_param2 = 2,
  action_param3 = 1,
  target_type = 1,
  comment = 'Miner Johnson - On Evade - Run Script Stop Calling the Diggers (Heroic, Mythic)';

-- Timed actionlist 358600 (delays are measured from the previous row).
-- The spots are round the bend of the tunnel, out of sight of his chamber.
DELETE FROM smart_scripts WHERE entryorguid IN (358600, 358601) AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 358600,
  source_type = 9,
  id = 0,
  event_type = 0,
  event_chance = 100,
  event_param1 = 0,
  event_param2 = 0,
  action_type = 1,
  action_param1 = 0,
  target_type = 1,
  comment = 'Miner Johnson - Call the Diggers - Emote Warning';
INSERT INTO smart_scripts SET
  entryorguid = 358600,
  source_type = 9,
  id = 1,
  event_type = 0,
  event_chance = 100,
  event_param1 = 2000,
  event_param2 = 2000,
  action_type = 12,
  action_param1 = 598,
  action_param2 = 4,
  action_param3 = 10000,
  target_type = 8,
  target_x = -186,
  target_y = -505,
  target_z = 53.3,
  target_o = 0,
  comment = 'Miner Johnson - Call the Diggers - Summon Defias Miner 1';
INSERT INTO smart_scripts SET
  entryorguid = 358600,
  source_type = 9,
  id = 2,
  event_type = 0,
  event_chance = 100,
  event_param1 = 0,
  event_param2 = 0,
  action_type = 12,
  action_param1 = 598,
  action_param2 = 4,
  action_param3 = 10000,
  target_type = 8,
  target_x = -184,
  target_y = -502,
  target_z = 53.5,
  target_o = 0,
  comment = 'Miner Johnson - Call the Diggers - Summon Defias Miner 2';
INSERT INTO smart_scripts SET
  entryorguid = 358600,
  source_type = 9,
  id = 3,
  event_type = 0,
  event_chance = 100,
  event_param1 = 5000,
  event_param2 = 5000,
  action_type = 12,
  action_param1 = 598,
  action_param2 = 4,
  action_param3 = 10000,
  target_type = 8,
  target_x = -186,
  target_y = -505,
  target_z = 53.3,
  target_o = 0,
  comment = 'Miner Johnson - Call the Diggers - Summon Defias Miner 3';
INSERT INTO smart_scripts SET
  entryorguid = 358600,
  source_type = 9,
  id = 4,
  event_type = 0,
  event_chance = 100,
  event_param1 = 0,
  event_param2 = 0,
  action_type = 12,
  action_param1 = 598,
  action_param2 = 4,
  action_param3 = 10000,
  target_type = 8,
  target_x = -184,
  target_y = -502,
  target_z = 53.5,
  target_o = 0,
  comment = 'Miner Johnson - Call the Diggers - Summon Defias Miner 4';

-- Timed actionlist 358601: its start ends list 358600, then his miners go
INSERT INTO smart_scripts SET
  entryorguid = 358601,
  source_type = 9,
  id = 0,
  event_type = 0,
  event_chance = 100,
  event_param1 = 0,
  event_param2 = 0,
  action_type = 41,
  action_param1 = 0,
  target_type = 204,
  target_param1 = 598,
  comment = 'Miner Johnson - Stop Calling the Diggers - Despawn Summoned Defias Miners';
