-- ACI-569 Deadmines, Captain Greenskin (647): Powder Keg Fuse, Heroic + Mythic. Logic: core script boss_captain_greenskin, which
-- also casts his Cleave and Poisoned Harpoon (the stock smart_scripts rows, removed here). Every 30 s he lights a fuse to a keg
-- of powder up to 17 yd away. It burns for 12 s, then the keg explodes, unless players destroy it (spells 901148-901153).
-- The keg 9109004 and the marker 9109005 are Mr. Smite's (zz_[I-569]_mr_smite_plunder.sql): boss curve of AutoBalance, about
-- 2,100 health with 5 players, 570 solo. 9109017 a piece of fuse, 9109018 the spark that runs along it: both invisible
-- creatures that carry a picture.
UPDATE creature_template SET AIName = '', ScriptName = 'boss_captain_greenskin' WHERE entry = 647;
DELETE FROM smart_scripts WHERE entryorguid = 647 AND source_type = 0;

DELETE FROM creature_template WHERE entry IN (9109017, 9109018);
INSERT INTO creature_template SET
  entry = 9109017,
  name = 'Fuse',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 35,
  speed_walk = 1,
  speed_run = 1,
  detection_range = 20,
  DamageModifier = 1,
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
INSERT INTO creature_template SET
  entry = 9109018,
  name = 'Burning Fuse',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 35,
  speed_walk = 1,
  speed_run = 1,
  detection_range = 20,
  DamageModifier = 1,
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
DELETE FROM creature_template_model WHERE CreatureID IN (9109017, 9109018);
INSERT INTO creature_template_model SET
  CreatureID = 9109017,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
INSERT INTO creature_template_model SET
  CreatureID = 9109018,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
-- They count as positive, so the core drops his target while he casts and he keeps facing the keg.
DELETE FROM spell_custom_attr WHERE spell_id IN (901148, 901149);
INSERT INTO spell_custom_attr (spell_id, attributes) VALUES (901148, 33554432), (901149, 33554432);
DELETE FROM creature_text WHERE CreatureID = 647 AND GroupID = 0;
INSERT INTO creature_text SET
  CreatureID = 647,
  GroupID = 0,
  ID = 0,
  Text = '%s lights a fuse! Destroy the Keg of Powder before the fire reaches it!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Captain Greenskin EMOTE Powder Keg Fuse (Heroic, Mythic)';
