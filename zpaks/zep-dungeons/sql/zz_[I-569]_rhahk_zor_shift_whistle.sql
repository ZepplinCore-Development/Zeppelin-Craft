-- ACI-569 Deadmines, Rhahk'Zor (644): Shift Whistle, Heroic + Mythic (event_flags 0x0C).
-- Every ~30 s he blows a whistle (emote + sound), 2 s later the Factory Door (GO guid 30533)
-- opens and 2 Defias Miners (598) run in; the door shuts behind them 4 s later.
-- Rows live on the Normal entry: the Heroic / Mythic clones read its script.
-- Miner stats: 598 is in AutoBalance.ForceTrashID, or a boss's summons get the boss curve.

DELETE FROM creature_text WHERE CreatureID = 644 AND GroupID = 1;
INSERT INTO creature_text SET
  CreatureID = 644,
  GroupID = 1,
  ID = 0,
  Text = '%s blows the shift whistle! Workers rush in from the factory!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 22,
  Duration = 0,
  Sound = 15266,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Rhahk''Zor - Shift Whistle (Heroic, Mythic)';

-- Rhahk'Zor. Stock rows 0-3 are not touched.
-- Row 5: dying while the door stands open must leave it open. The stock death row toggles the
-- door, so it would shut an open one; this row runs after it and sets the final state.
DELETE FROM smart_scripts WHERE entryorguid = 644 AND source_type = 0 AND id IN (4, 5);
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 4,
  link = 0,
  event_type = 0,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  event_param1 = 12000,
  event_param2 = 15000,
  event_param3 = 30000,
  event_param4 = 32000,
  action_type = 80,
  action_param1 = 64400,
  action_param2 = 2,
  target_type = 1,
  comment = 'Rhahk Zor - In Combat - Run Script Shift Whistle (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 644,
  source_type = 0,
  id = 5,
  link = 0,
  event_type = 6,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 524,
  action_type = 118,
  action_param1 = 0,
  target_type = 14,
  target_param1 = 30533,
  target_param2 = 13965,
  comment = 'Rhahk Zor - On Just Died - Factory Door Stays Open (Heroic, Mythic)';

-- Timed actionlist 64400 (delays are measured from the previous row)
DELETE FROM smart_scripts WHERE entryorguid = 64400 AND source_type = 9;
INSERT INTO smart_scripts SET
  entryorguid = 64400,
  source_type = 9,
  id = 0,
  event_type = 0,
  event_chance = 100,
  event_param1 = 0,
  event_param2 = 0,
  action_type = 1,
  action_param1 = 1,
  target_type = 1,
  comment = 'Rhahk Zor - Shift Whistle - Emote Warning';
INSERT INTO smart_scripts SET
  entryorguid = 64400,
  source_type = 9,
  id = 1,
  event_type = 0,
  event_chance = 100,
  event_param1 = 2000,
  event_param2 = 2000,
  action_type = 118,
  action_param1 = 0,
  target_type = 14,
  target_param1 = 30533,
  target_param2 = 13965,
  comment = 'Rhahk Zor - Shift Whistle - Open Factory Door';
INSERT INTO smart_scripts SET
  entryorguid = 64400,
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
  target_x = -192.5,
  target_y = -468,
  target_z = 54.3,
  target_o = 1.57,
  comment = 'Rhahk Zor - Shift Whistle - Summon Defias Miner (Left)';
INSERT INTO smart_scripts SET
  entryorguid = 64400,
  source_type = 9,
  id = 3,
  event_type = 0,
  event_chance = 100,
  event_param1 = 0,
  event_param2 = 0,
  action_type = 12,
  action_param1 = 598,
  action_param2 = 4,
  action_param3 = 10000,
  target_type = 8,
  target_x = -189,
  target_y = -468,
  target_z = 54.3,
  target_o = 1.57,
  comment = 'Rhahk Zor - Shift Whistle - Summon Defias Miner (Right)';
INSERT INTO smart_scripts SET
  entryorguid = 64400,
  source_type = 9,
  id = 4,
  event_type = 0,
  event_chance = 100,
  event_param1 = 4000,
  event_param2 = 4000,
  action_type = 118,
  action_param1 = 1,
  target_type = 14,
  target_param1 = 30533,
  target_param2 = 13965,
  comment = 'Rhahk Zor - Shift Whistle - Close Factory Door';

-- Defias Miner: only a summoned one runs these. It attacks at once, and gives no loot or
-- experience, because the whistle never stops. Stock rows 0-1 are not touched.
DELETE FROM smart_scripts WHERE entryorguid = 598 AND source_type = 0 AND id IN (2, 3);
INSERT INTO smart_scripts SET
  entryorguid = 598,
  source_type = 0,
  id = 2,
  link = 3,
  event_type = 54,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 238,
  action_param1 = 1,
  action_param2 = 1,
  target_type = 1,
  comment = 'Defias Miner - On Just Summoned - Disable Reputation and Loot Reward';
INSERT INTO smart_scripts SET
  entryorguid = 598,
  source_type = 0,
  id = 3,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 38,
  target_type = 1,
  comment = 'Defias Miner - On Just Summoned - Set In Combat With Zone';
