-- ACI-569 Deadmines, Cookie (645): Rotten Ingredients, Mythic only. Logic: core script boss_cookie. Every 25 s he throws a
-- sack of spoiled food at a marked spot under a random player (spells 901143-901147, 5 yd). It leaves a heap that players have
-- 8 s to destroy; otherwise three rats come, eat it for 5 s and join the fight. Never while there are dishes on the deck.
-- 9109014: the marker, an invisible creature at the spot. It carries the ring, then the puddle, and plays the effects.
-- 9109015: the heap. Health as one of his dishes; the boss curve of AutoBalance, because he summons it himself.
-- 9109016: the rat. Trash curve (AutoBalance.ForceTrashID): about 3,100 health and 180 a hit with 5 players. No loot, no XP.
DELETE FROM creature_template WHERE entry BETWEEN 9109014 AND 9109016;
INSERT INTO creature_template SET
  entry = 9109014,
  name = 'Rotten Mark',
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
  entry = 9109015,
  name = 'Rotten Ingredients',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 17,
  speed_walk = 1,
  speed_run = 1,
  detection_range = 20,
  DamageModifier = 1,
  BaseAttackTime = 2000,
  RangeAttackTime = 2000,
  unit_class = 1,
  unit_flags = 4,
  unit_flags2 = 2048,
  type = 10,
  AIName = 'NullCreatureAI',
  MovementType = 0,
  HealthModifier = 0.3,
  ManaModifier = 1,
  ArmorModifier = 0.2,
  RegenHealth = 0,
  flags_extra = 8388694,
  VerifiedBuild = 0;
INSERT INTO creature_template SET
  entry = 9109016,
  name = 'Galley Rat',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 17,
  speed_walk = 1,
  speed_run = 1.14286,
  detection_range = 20,
  DamageModifier = 1.8,
  BaseAttackTime = 1500,
  RangeAttackTime = 2000,
  unit_class = 1,
  unit_flags = 0,
  unit_flags2 = 2048,
  type = 1,
  AIName = '',
  MovementType = 0,
  HealthModifier = 0.8,
  ManaModifier = 1,
  ArmorModifier = 0.5,
  RegenHealth = 1,
  flags_extra = 64,
  ScriptName = 'npc_galley_rat',
  VerifiedBuild = 0;
DELETE FROM creature_template_model WHERE CreatureID BETWEEN 9109014 AND 9109016;
INSERT INTO creature_template_model SET
  CreatureID = 9109014,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
INSERT INTO creature_template_model SET
  CreatureID = 9109015,
  Idx = 0,
  CreatureDisplayID = 900795,
  DisplayScale = 2.8,
  Probability = 1,
  VerifiedBuild = 0;
INSERT INTO creature_template_model SET
  CreatureID = 9109016,
  Idx = 0,
  CreatureDisplayID = 900796,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
DELETE FROM creature_model_info WHERE DisplayID IN (900795, 900796);
INSERT INTO creature_model_info SET
  DisplayID = 900795,
  BoundingRadius = 0.3,
  CombatReach = 0.5,
  Gender = 2,
  DisplayID_Other_Gender = 0,
  VerifiedBuild = 0;
INSERT INTO creature_model_info SET
  DisplayID = 900796,
  BoundingRadius = 0.4,
  CombatReach = 1,
  Gender = 2,
  DisplayID_Other_Gender = 0,
  VerifiedBuild = 0;
-- 901143 counts as positive, so the core drops his target while he casts and he keeps facing the mark.
DELETE FROM spell_custom_attr WHERE spell_id = 901143;
INSERT INTO spell_custom_attr SET
  spell_id = 901143,
  attributes = 33554432;
DELETE FROM creature_text WHERE CreatureID = 645 AND GroupID IN (2, 3);
INSERT INTO creature_text SET
  CreatureID = 645,
  GroupID = 2,
  ID = 0,
  Text = '%s throws out the rotten ingredients! Get off the mark, then destroy the heap before the rats smell it!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Cookie EMOTE Rotten Ingredients (Mythic)';
INSERT INTO creature_text SET
  CreatureID = 645,
  GroupID = 3,
  ID = 0,
  Text = 'Rats come running for the rotten food!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Cookie EMOTE rats (Mythic)';
