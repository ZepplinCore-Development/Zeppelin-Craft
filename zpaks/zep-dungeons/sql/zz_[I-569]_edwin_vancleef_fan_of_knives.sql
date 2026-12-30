-- ACI-569 Deadmines, Edwin VanCleef (639): Fan of Knives, Heroic + Mythic. Logic: core script boss_edwin_vancleef, which also has
-- his lines, VanCleef's Allies and Thrash (the stock smart_scripts rows, removed here). Every 20 s he turns to the tank, marks a
-- cone in front of him (15 yd, 120 degrees) and winds up for 2.5 s; whoever is still in it is hit (spells 901156-901160).
UPDATE creature_template SET AIName = '', ScriptName = 'boss_edwin_vancleef' WHERE entry = 639;
DELETE FROM smart_scripts WHERE entryorguid = 639 AND source_type = 0;
-- They count as positive, so the core drops his target while he casts and he does not turn.
DELETE FROM spell_custom_attr WHERE spell_id IN (901156, 901157);
INSERT INTO spell_custom_attr (spell_id, attributes) VALUES (901156, 33554432), (901157, 33554432);
DELETE FROM creature_text WHERE CreatureID = 639 AND GroupID = 6;
INSERT INTO creature_text SET
  CreatureID = 639,
  GroupID = 6,
  ID = 0,
  Text = '%s readies a fan of knives! Get out from in front of him!',
  Type = 41,
  Language = 0,
  Probability = 100,
  Emote = 0,
  Duration = 0,
  Sound = 0,
  BroadcastTextId = 0,
  TextRange = 0,
  comment = 'Edwin VanCleef EMOTE Fan of Knives (Heroic, Mythic)';
