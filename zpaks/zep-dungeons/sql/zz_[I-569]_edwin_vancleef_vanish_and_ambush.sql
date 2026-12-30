-- ACI-569 Deadmines, Edwin VanCleef (639): Vanish and Ambush, Mythic only. Logic: core script boss_edwin_vancleef.
-- Every 20 s, halfway between two Fans of Knives, he disappears; 1 s later a 5 yd mark appears under a random player, and 2 s
-- after that he comes back behind the mark and hits every player who is still on it (spells 901161-901164).
-- 9109021: an invisible creature he summons. It carries the mark (901162) and plays the smoke where he disappears and returns.
DELETE FROM creature_template WHERE entry = 9109021;
INSERT INTO creature_template SET
  entry = 9109021,
  name = 'Ambush Mark',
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
DELETE FROM creature_template_model WHERE CreatureID = 9109021;
INSERT INTO creature_template_model SET
  CreatureID = 9109021,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
DELETE FROM creature_text WHERE CreatureID = 639 AND GroupID = 7;
INSERT INTO creature_text SET
  CreatureID = 639,
  GroupID = 7,
  ID = 0,
  Text = '%s vanishes! Get off the mark, or he stabs you from behind!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Edwin VanCleef EMOTE Vanish and Ambush (Mythic)';
