-- ACI-569 Deadmines, Mr. Smite (646): Plunder, Heroic + Mythic. Logic: core script boss_mr_smite.
-- At each weapon swap he takes a keg out of his chest, and once he is armed he uses it (6 s cast): rum at 67% heals him,
-- powder at 34% hits everyone. Breaking the keg stops him. 9109003 rum, 9109004 powder, 9109005 invisible marker that
-- plays the break / explosion. He summons them himself, so AutoBalance scales their health on the boss curve
-- (about 2,000 with 5 players, 570 solo). flags_extra: no XP, civilian, and they cannot dodge, parry or block.
DELETE FROM creature_template WHERE entry BETWEEN 9109003 AND 9109005;
INSERT INTO creature_template SET
  entry = 9109003,
  name = 'Keg of Rum',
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
  unit_flags = 4,
  unit_flags2 = 2048,
  type = 9,
  AIName = 'NullCreatureAI',
  MovementType = 0,
  HealthModifier = 0.5,
  ManaModifier = 1,
  ArmorModifier = 0.2,
  RegenHealth = 0,
  flags_extra = 8388694,
  VerifiedBuild = 0;
INSERT INTO creature_template SET
  entry = 9109004,
  name = 'Keg of Powder',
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
  unit_flags = 4,
  unit_flags2 = 2048,
  type = 9,
  AIName = 'NullCreatureAI',
  MovementType = 0,
  HealthModifier = 0.5,
  ManaModifier = 1,
  ArmorModifier = 0.2,
  RegenHealth = 0,
  flags_extra = 8388694,
  VerifiedBuild = 0;
INSERT INTO creature_template SET
  entry = 9109005,
  name = 'Keg Marker',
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
DELETE FROM creature_template_model WHERE CreatureID BETWEEN 9109003 AND 9109005;
INSERT INTO creature_template_model SET
  CreatureID = 9109003,
  Idx = 0,
  CreatureDisplayID = 900790,
  DisplayScale = 1.3,
  Probability = 1,
  VerifiedBuild = 0;
INSERT INTO creature_template_model SET
  CreatureID = 9109004,
  Idx = 0,
  CreatureDisplayID = 900791,
  DisplayScale = 1.8,
  Probability = 1,
  VerifiedBuild = 0;
INSERT INTO creature_template_model SET
  CreatureID = 9109005,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
DELETE FROM creature_model_info WHERE DisplayID IN (900790, 900791);
INSERT INTO creature_model_info SET
  DisplayID = 900790,
  BoundingRadius = 0.7,
  CombatReach = 1,
  Gender = 2,
  DisplayID_Other_Gender = 0,
  VerifiedBuild = 0;
INSERT INTO creature_model_info SET
  DisplayID = 900791,
  BoundingRadius = 0.35,
  CombatReach = 1,
  Gender = 2,
  DisplayID_Other_Gender = 0,
  VerifiedBuild = 0;
DELETE FROM creature_text WHERE CreatureID = 646 AND GroupID IN (4, 5);
INSERT INTO creature_text SET
  CreatureID = 646,
  GroupID = 4,
  ID = 0,
  Text = '%s plunders a keg of rum! Break it before he drinks it!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'smite EMOTE Plunder Rum Keg (Heroic, Mythic)';
INSERT INTO creature_text SET
  CreatureID = 646,
  GroupID = 5,
  ID = 0,
  Text = '%s plunders a keg of powder! Break it before he blows it up!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'smite EMOTE Plunder Powder Keg (Heroic, Mythic)';
