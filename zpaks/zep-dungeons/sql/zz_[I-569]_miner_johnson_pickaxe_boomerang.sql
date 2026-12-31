-- ACI-569 Deadmines, Miner Johnson (3586): Pickaxe Boomerang, Mythic only (event_flags 0x08).
-- 10 s after the pull, then every 20 s, he summons 9109022: its core script (npc_zep_pickaxe_boomerang in
-- Custom/zeppelin_deadmines.cpp) turns him to a random player, marks a 25 x 5 yd lane, lets him wind up for 2.5 s and sends the
-- pick down the lane and, after 1 s in the wall, back. Stunned while he takes aim, he starts again. Spells 901165-901170.
-- 9109023: invisible, carries the lane; a second one hangs where the pick turns and throws it back. No gravity, or the client
-- drops it to the floor.
DELETE FROM creature_template WHERE entry IN (9109022, 9109023);
INSERT INTO creature_template SET
  entry = 9109022,
  name = 'Pickaxe Boomerang',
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
  unit_flags = 33554432,
  unit_flags2 = 2048,
  type = 10,
  AIName = '',
  MovementType = 0,
  HealthModifier = 1,
  ManaModifier = 1,
  ArmorModifier = 1,
  RegenHealth = 0,
  flags_extra = 130,
  ScriptName = 'npc_zep_pickaxe_boomerang',
  VerifiedBuild = 0;
INSERT INTO creature_template SET
  entry = 9109023,
  name = 'Pickaxe Mark',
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
  unit_flags = 33554432,
  unit_flags2 = 2048,
  type = 10,
  AIName = 'NullCreatureAI',
  MovementType = 0,
  HealthModifier = 1,
  ManaModifier = 1,
  ArmorModifier = 1,
  RegenHealth = 0,
  flags_extra = 130,
  VerifiedBuild = 0;
DELETE FROM creature_template_movement WHERE CreatureId = 9109023;
INSERT INTO creature_template_movement SET
  CreatureId = 9109023,
  Ground = 0,
  Swim = 0,
  Flight = 1,
  Rooted = 0,
  Chase = 0,
  Random = 0;
DELETE FROM creature_template_model WHERE CreatureID IN (9109022, 9109023);
INSERT INTO creature_template_model SET
  CreatureID = 9109022,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
INSERT INTO creature_template_model SET
  CreatureID = 9109023,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;

DELETE FROM creature_text WHERE CreatureID = 3586 AND GroupID = 1;
INSERT INTO creature_text SET
  CreatureID = 3586,
  GroupID = 1,
  ID = 0,
  Text = '%s takes aim with his pickaxe! It flies down the line and comes back!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Miner Johnson EMOTE Pickaxe Boomerang (Mythic)';

-- 901165 counts as positive, so the core drops his target while he casts and he cannot turn.
DELETE FROM spell_custom_attr WHERE spell_id = 901165;
INSERT INTO spell_custom_attr SET
  spell_id = 901165,
  attributes = 33554432;
-- 901165: no pick in his hand while it flies
DELETE FROM spell_script_names WHERE spell_id = 901165;
INSERT INTO spell_script_names SET
  spell_id = 901165,
  ScriptName = 'spell_zep_pickaxe_boomerang';

-- Stock rows 0-1 are not touched, rows 2-3 are in zz_[I-569]_miner_johnson_call_the_diggers.sql.
DELETE FROM smart_scripts WHERE entryorguid = 3586 AND source_type = 0 AND id = 4;
INSERT INTO smart_scripts SET
  entryorguid = 3586,
  source_type = 0,
  id = 4,
  link = 0,
  event_type = 0,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  event_param1 = 10000,
  event_param2 = 10000,
  event_param3 = 20000,
  event_param4 = 20000,
  action_type = 12,
  action_param1 = 9109022,
  action_param2 = 3,
  action_param3 = 20000,
  target_type = 1,
  comment = 'Miner Johnson - In Combat - Summon Pickaxe Boomerang (Mythic)';
