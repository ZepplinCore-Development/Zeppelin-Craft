-- ACI-569 Deadmines, Cookie (645): Soup's On, Heroic + Mythic. Logic: core script boss_cookie. Every 15 s he pours a pool of
-- hot soup at his feet (spells 901136-901142). It stays for the fight (6 at most, then the oldest goes), burns players
-- within 5 yd and heals him while he stands in it.
-- 9109013: the pool, an invisible creature that cannot be selected; it only carries the picture (901138).
DELETE FROM creature_template WHERE entry = 9109013;
INSERT INTO creature_template SET
  entry = 9109013,
  name = 'Hot Soup',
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
DELETE FROM creature_template_model WHERE CreatureID = 9109013;
INSERT INTO creature_template_model SET
  CreatureID = 9109013,
  Idx = 0,
  CreatureDisplayID = 11686,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
DELETE FROM creature_text WHERE CreatureID = 645 AND GroupID = 1;
INSERT INTO creature_text SET
  CreatureID = 645,
  GroupID = 1,
  ID = 0,
  Text = '%s pours hot soup on the floor! Get out of it, and pull him out of it too!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Cookie EMOTE Soup''s On (Heroic, Mythic)';
