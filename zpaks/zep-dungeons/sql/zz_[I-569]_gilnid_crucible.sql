-- ACI-569 Deadmines, Gilnid (1763): Pour the Crucible, Mythic only (event_flags 0x08).
-- The basin on the pillar in his room is gameobject 9109002 (model from `zep build crucible`, all difficulties: the
-- stock doodad no longer has it). Every 15 s Gilnid pours it over the corner nearest to a random player. The lane from
-- the pillar to the wall is marked for 3 s, then burns for 20 s (creature 9109002, summoned by him so that AutoBalance
-- uses the boss curve). Lane choice, summon and animation: core script spell_zep_pour_crucible (Custom/zeppelin_deadmines.cpp).

DELETE FROM gameobject_template WHERE entry = 9109002;
INSERT INTO gameobject_template SET
  entry = 9109002,
  type = 5,
  displayId = 10521,
  name = 'Crucible',
  IconName = '',
  castBarCaption = '',
  unk1 = '',
  size = 1,
  AIName = '',
  ScriptName = '',
  VerifiedBuild = 0;

-- Doodad position + 9 yd (the model's origin is above the basin), turned like the building (89 degrees)
DELETE FROM gameobject WHERE guid = 9109002;
INSERT INTO gameobject SET
  guid = 9109002,
  id = 9109002,
  map = 36,
  zoneId = 0,
  areaId = 0,
  spawnMask = 7,
  phaseMask = 1,
  position_x = -205.74,
  position_y = -578.99,
  position_z = 36.8,
  orientation = 1.55334,
  rotation0 = 0,
  rotation1 = 0,
  rotation2 = 0.700909,
  rotation3 = 0.71325,
  spawntimesecs = 300,
  animprogress = 255,
  state = 1,
  ScriptName = '',
  VerifiedBuild = 0,
  Comment = 'Deadmines - crucible in Gilnid''s room';

-- The lane: an invisible trigger at the pillar. DisplayScale 1.5 = combat reach 1.5, half of the lane's half width.
DELETE FROM creature_template WHERE entry = 9109002;
INSERT INTO creature_template SET
  entry = 9109002,
  name = 'Molten Metal',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 17,
  speed_walk = 1,
  speed_run = 1,
  detection_range = 20,
  BaseAttackTime = 2000,
  RangeAttackTime = 2000,
  unit_class = 1,
  unit_flags = 33554432,
  unit_flags2 = 2048,
  type = 10,
  AIName = 'SmartAI',
  MovementType = 0,
  HealthModifier = 1,
  ManaModifier = 1,
  ArmorModifier = 1,
  RegenHealth = 1,
  flags_extra = 66,
  VerifiedBuild = 0;
DELETE FROM creature_template_model WHERE CreatureID = 9109002;
INSERT INTO creature_template_model SET
  CreatureID = 9109002,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1.5,
  Probability = 1,
  VerifiedBuild = 0;

-- 901124: the "cone" is a line in front of it.
DELETE FROM spell_custom_attr WHERE spell_id = 901124;
INSERT INTO spell_custom_attr SET
  spell_id = 901124,
  attributes = 0x00000004;

DELETE FROM spell_script_names WHERE spell_id = 901121;
INSERT INTO spell_script_names SET
  spell_id = 901121,
  ScriptName = 'spell_zep_pour_crucible';

DELETE FROM creature_text WHERE CreatureID = 1763 AND GroupID = 3;
INSERT INTO creature_text SET
  CreatureID = 1763,
  GroupID = 3,
  ID = 0,
  Text = '%s tips the crucible! Get out of the path of the molten metal!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Gilnid - Pour the Crucible (Mythic)';

DELETE FROM smart_scripts WHERE entryorguid = 9109002 AND source_type = 0;
INSERT INTO smart_scripts SET
  entryorguid = 9109002,
  source_type = 0,
  id = 0,
  link = 1,
  event_type = 54,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 8,
  target_type = 1,
  comment = 'Molten Metal - On Just Summoned - Set Reactstate Passive';
INSERT INTO smart_scripts SET
  entryorguid = 9109002,
  source_type = 0,
  id = 1,
  link = 2,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 117,
  target_type = 1,
  action_param1 = 1,
  comment = 'Molten Metal - On Just Summoned - Disable Evade';
INSERT INTO smart_scripts SET
  entryorguid = 9109002,
  source_type = 0,
  id = 2,
  link = 3,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 103,
  target_type = 1,
  action_param1 = 1,
  comment = 'Molten Metal - On Just Summoned - Set Rooted';
INSERT INTO smart_scripts SET
  entryorguid = 9109002,
  source_type = 0,
  id = 3,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  action_type = 11,
  target_type = 1,
  action_param1 = 901122,
  action_param2 = 2,
  comment = 'Molten Metal - On Just Summoned - Cast Marked Lane';

-- Gilnid: rows 0-2 are stock, 3-9 are in zz_[I-569]_gilnid_quench.sql.
DELETE FROM smart_scripts WHERE entryorguid = 1763 AND source_type = 0 AND id BETWEEN 10 AND 13;
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 10,
  link = 11,
  event_type = 0,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  action_type = 11,
  target_type = 1,
  event_param1 = 8000,
  event_param2 = 10000,
  event_param3 = 15000,
  event_param4 = 15000,
  action_param1 = 901121,
  comment = 'Gilnid - In Combat - Cast Pour the Crucible (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 11,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  action_type = 1,
  target_type = 1,
  action_param1 = 3,
  comment = 'Gilnid - In Combat - Pour the Crucible Emote Warning (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 12,
  link = 0,
  event_type = 6,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  action_type = 41,
  target_type = 11,
  target_param1 = 9109002,
  target_param2 = 200,
  comment = 'Gilnid - On Just Died - Despawn Molten Metal (Mythic)';
INSERT INTO smart_scripts SET
  entryorguid = 1763,
  source_type = 0,
  id = 13,
  link = 0,
  event_type = 7,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 8,
  action_type = 41,
  target_type = 11,
  target_param1 = 9109002,
  target_param2 = 200,
  comment = 'Gilnid - On Evade - Despawn Molten Metal (Mythic)';
