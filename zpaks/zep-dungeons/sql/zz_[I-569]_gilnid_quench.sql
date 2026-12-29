-- ACI-569 Deadmines, Gilnid (1763): Quench, Heroic + Mythic (event_flags 0x0C). Rows live on the Normal entry: the
-- Heroic / Mythic clones read its script.
-- He gains a stack of Overheat (901119, +10% damage dealt) every 4 s. On the pull 3 Water Barrels (gameobject 9109001)
-- appear in three corners of the room. A player who clicks one while Gilnid is within 10 yd of it throws the water on
-- him (Quench 901120: all stacks gone) and the barrel is used up. With Gilnid further away the click only shows a
-- hint, so no barrel is wasted. Barrels go when he dies or evades; the next pull brings 3 new ones.
-- The client refuses every click on an object whose creator is hostile to the player, so Gilnid must not summon the
-- barrels himself: he summons 3 invisible friendly helpers (creature 9109001) and each of them places its own barrel.
-- A barrel goes when its helper goes.

DELETE FROM gameobject_template WHERE entry = 9109001;
INSERT INTO gameobject_template SET
  entry = 9109001,
  type = 10,
  displayId = 7483,
  name = 'Water Barrel',
  IconName = '',
  castBarCaption = '',
  unk1 = '',
  size = 1,
  AIName = 'SmartGameObjectAI',
  ScriptName = '',
  VerifiedBuild = 0;

DELETE FROM creature_template WHERE entry = 9109001;
INSERT INTO creature_template SET
  entry = 9109001,
  name = 'Water Barrel Helper',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 35,
  speed_walk = 1,
  speed_run = 1,
  detection_range = 20,
  BaseAttackTime = 2000,
  RangeAttackTime = 2000,
  unit_class = 1,
  unit_flags = 33555202,
  unit_flags2 = 2048,
  type = 10,
  AIName = 'SmartAI',
  MovementType = 0,
  HealthModifier = 1,
  ManaModifier = 1,
  ArmorModifier = 1,
  RegenHealth = 1,
  flags_extra = 130,
  VerifiedBuild = 0;
DELETE FROM creature_template_model WHERE CreatureID = 9109001;
INSERT INTO creature_template_model SET
  CreatureID = 9109001,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;

DELETE FROM smart_scripts WHERE entryorguid = 9109001 AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 9109001,
  source_type = 0,
  id = 0,
  link = 0,
  event_type = 54,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 50,
  action_param1 = 9109001,
  action_param2 = 0,
  target_type = 1,
  comment = 'Water Barrel Helper - On Just Summoned - Summon Water Barrel';

DELETE FROM creature_text WHERE CreatureID = 1763 AND GroupID IN (1, 2);
INSERT INTO creature_text SET
  CreatureID = 1763,
  GroupID = 1,
  ID = 0,
  Text = '%s starts to overheat! Drag him to a water barrel and douse him!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Gilnid - Overheat (Heroic, Mythic)';
INSERT INTO creature_text SET
  CreatureID = 1763,
  GroupID = 2,
  ID = 0,
  Text = '%s is too far away! Drag him to the barrel first.',
  Type = 42,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Gilnid - Water Barrel clicked too far from him (Heroic, Mythic)';

-- Gilnid. Stock rows 0-2 are not touched.
DELETE FROM smart_scripts WHERE entryorguid = 1763 AND source_type = 0 AND id BETWEEN 3 AND 9;
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 3,
  link = 4,
  event_type = 4,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 1,
  action_param1 = 1,
  target_type = 1,
  comment = 'Gilnid - On Aggro - Overheat Emote Warning (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 4,
  link = 5,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 12,
  action_param1 = 9109001,
  action_param2 = 8,
  target_type = 8,
  target_x = -176,
  target_y = -587,
  target_z = 19.32,
  target_o = 1.57,
  comment = 'Gilnid - On Aggro - Summon Water Barrel Helper South East (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 5,
  link = 6,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 12,
  action_param1 = 9109001,
  action_param2 = 8,
  target_type = 8,
  target_x = -207,
  target_y = -552,
  target_z = 19.31,
  target_o = 4.71,
  comment = 'Gilnid - On Aggro - Summon Water Barrel Helper North (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 6,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 12,
  action_param1 = 9109001,
  action_param2 = 8,
  target_type = 8,
  target_x = -235.5,
  target_y = -580,
  target_z = 19.31,
  target_o = 0,
  comment = 'Gilnid - On Aggro - Summon Water Barrel Helper West (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 7,
  link = 0,
  event_type = 0,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  event_param1 = 4000,
  event_param2 = 4000,
  event_param3 = 4000,
  event_param4 = 4000,
  action_type = 11,
  action_param1 = 901119,
  action_param2 = 2,
  target_type = 1,
  comment = 'Gilnid - In Combat - Cast Overheat (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 8,
  link = 0,
  event_type = 6,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 41,
  target_type = 11,
  target_param1 = 9109001,
  target_param2 = 200,
  comment = 'Gilnid - On Just Died - Despawn Water Barrel Helpers (Heroic, Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 9,
  link = 0,
  event_type = 7,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 12,
  action_type = 41,
  target_type = 11,
  target_param1 = 9109001,
  target_param2 = 200,
  comment = 'Gilnid - On Evade - Despawn Water Barrel Helpers (Heroic, Mythic)';

-- Water Barrel. Rows 0 and 2 are two answers to the same click, chosen by the conditions below.
DELETE FROM smart_scripts WHERE entryorguid = 9109001 AND source_type = 1;
INSERT INTO smart_scripts SET
  entryorguid = 9109001,
  source_type = 1,
  id = 0,
  link = 1,
  event_type = 64,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  event_param1 = 1,
  action_type = 134,
  action_param1 = 901120,
  action_param2 = 2,
  target_type = 19,
  target_param1 = 1763,
  target_param2 = 15,
  comment = 'Water Barrel - On Gossip Hello - Invoker Cast Quench On Gilnid';
INSERT INTO smart_scripts SET
  entryorguid = 9109001,
  source_type = 1,
  id = 1,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 41,
  target_type = 1,
  comment = 'Water Barrel - On Gossip Hello - Despawn';
INSERT INTO smart_scripts SET
  entryorguid = 9109001,
  source_type = 1,
  id = 2,
  link = 0,
  event_type = 64,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  event_param1 = 1,
  action_type = 1,
  action_param1 = 2,
  target_type = 19,
  target_param1 = 1763,
  target_param2 = 200,
  comment = 'Water Barrel - On Gossip Hello - Whisper That Gilnid Is Too Far Away';

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 9109001 AND SourceId = 1;
INSERT INTO conditions SET
  SourceTypeOrReferenceId = 22,
  SourceGroup = 1,
  SourceEntry = 9109001,
  SourceId = 1,
  ElseGroup = 0,
  ConditionTypeOrReference = 29,
  ConditionTarget = 1,
  ConditionValue1 = 1763,
  ConditionValue2 = 10,
  ConditionValue3 = 0,
  NegativeCondition = 0,
  ErrorType = 0,
  ErrorTextId = 0,
  ScriptName = '',
  Comment = 'Water Barrel - usable with Gilnid within 10 yd';
INSERT INTO conditions SET
  SourceTypeOrReferenceId = 22,
  SourceGroup = 3,
  SourceEntry = 9109001,
  SourceId = 1,
  ElseGroup = 0,
  ConditionTypeOrReference = 29,
  ConditionTarget = 1,
  ConditionValue1 = 1763,
  ConditionValue2 = 10,
  ConditionValue3 = 0,
  NegativeCondition = 1,
  ErrorType = 0,
  ErrorTextId = 0,
  ScriptName = '',
  Comment = 'Water Barrel - hint when Gilnid is not within 10 yd';
