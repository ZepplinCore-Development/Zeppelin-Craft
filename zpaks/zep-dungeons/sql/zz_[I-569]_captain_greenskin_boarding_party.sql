-- ACI-569 Deadmines, Captain Greenskin (647): Boarding Party, Mythic only. Logic: core script boss_captain_greenskin. Every
-- 25 s a Defias Pirate swings onto the deck on a rope (spell 901154) and joins the fight, at most 5 alive.
-- 9109019: the pirate. The numbers of the Mythic Defias Pirates on the ship (9100237), but his own script (no parrot, no attack
-- while he hangs on the rope). Trash curve (AutoBalance.ForceTrashID). No loot, no XP: the captain never stops calling them.
-- The upper end of the rope is Mr. Smite's marker 9109005 (zz_[I-569]_mr_smite_plunder.sql).
DELETE FROM creature_template WHERE entry = 9109019;
INSERT INTO creature_template SET
  entry = 9109019,
  name = 'Defias Pirate',
  minlevel = 60,
  maxlevel = 60,
  exp = 0,
  faction = 17,
  speed_walk = 1,
  speed_run = 1.14286,
  detection_range = 20,
  `rank` = 1,
  DamageModifier = 2.99,
  BaseAttackTime = 2000,
  RangeAttackTime = 2000,
  unit_class = 1,
  unit_flags = 64,
  unit_flags2 = 2048,
  type = 7,
  AIName = '',
  MovementType = 0,
  HealthModifier = 3.83,
  ManaModifier = 1,
  ArmorModifier = 1,
  RegenHealth = 1,
  flags_extra = 64,
  ScriptName = 'npc_defias_boarder',
  VerifiedBuild = 0;
DELETE FROM creature_template_model WHERE CreatureID = 9109019;
INSERT INTO creature_template_model SET
  CreatureID = 9109019,
  Idx = 0,
  CreatureDisplayID = 2347,
  DisplayScale = 1,
  Probability = 1,
  VerifiedBuild = 0;
DELETE FROM creature_equip_template WHERE CreatureID = 9109019;
INSERT INTO creature_equip_template SET
  CreatureID = 9109019,
  ID = 1,
  ItemID1 = 1897,
  ItemID2 = 0,
  ItemID3 = 0,
  VerifiedBuild = 0;
DELETE FROM creature_text WHERE CreatureID = 647 AND GroupID = 1;
INSERT INTO creature_text SET
  CreatureID = 647,
  GroupID = 1,
  ID = 0,
  Text = 'A Defias Pirate swings onto the deck!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Captain Greenskin EMOTE Boarding Party (Mythic)';
