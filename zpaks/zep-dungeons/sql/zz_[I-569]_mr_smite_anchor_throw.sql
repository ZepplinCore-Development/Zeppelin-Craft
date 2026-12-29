-- ACI-569 Deadmines, Mr. Smite (646): Anchor Throw, Mythic only. Logic: core script boss_mr_smite.
-- Every 20 s he marks the ground under a random player (6 yd) and winds up for 3 s; then the anchor flies there, and
-- every player within the mark is dragged to him and hit. The only counter is to leave the mark in time.
-- 9109006: the mark, an invisible creature he summons at the spot. It carries the ring (901130) and plays the landing.
DELETE FROM creature_template WHERE entry = 9109006;
INSERT INTO creature_template SET
  entry = 9109006,
  name = 'Anchor Mark',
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
DELETE FROM creature_template_model WHERE CreatureID = 9109006;
INSERT INTO creature_template_model SET
  CreatureID = 9109006,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
-- 901129 counts as positive, so the core drops his target while he casts and he keeps facing the mark.
DELETE FROM spell_custom_attr WHERE spell_id = 901129;
INSERT INTO spell_custom_attr SET
  spell_id = 901129,
  attributes = 33554432;
DELETE FROM creature_text WHERE CreatureID = 646 AND GroupID = 6;
INSERT INTO creature_text SET
  CreatureID = 646,
  GroupID = 6,
  ID = 0,
  Text = '%s swings his anchor! Get off the mark, or he drags you in!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'smite EMOTE Anchor Throw (Mythic)';
