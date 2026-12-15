-- ACI-499 / quest 14204 "From the Shadows": kill 6 Bloodfang Lurkers 35463, which stand stealthed
-- (5916). The Gilnean Mastiff Collar 85104 casts 67807, summoning Gilnean Mastiff 35631 as a
-- guardian (SummonProperties 2161); in both donors the mastiff's lurker hunt was C++ (it cast
-- 67805, a spell no client has, and the lurker's SPELLHIT row on it was dropped). Replacement:
-- the mastiff follows its owner and, out of combat, strips the stealth from the nearest lurker
-- within 30 yd and attacks it. The lurker's own aggro row then fights; the owner takes the kill.
-- The lurker's headless link row (35463 id 8) is dropped by cli/data/gilneas/fixtures/smartai_exclude.json.

-- 35631 is AUTO-owned; it shipped without an AI
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 35631;

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35631;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35631, 0, 0, 0, 63, 0, 100, 0, 0, 0, 0, 0, 29, 2, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - On created - Follow owner (I-499)'),
  (35631, 0, 1, 2, 1, 0, 100, 0, 1000, 1000, 2000, 2000, 28, 5916, 0, 0, 0, 0, 0, 19, 35463, 30, 0, 0, 0, 0, 0, 'Gilnean Mastiff - OOC - Strip stealth from nearest Bloodfang Lurker (I-499)'),
  (35631, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 35463, 30, 0, 0, 0, 0, 0, 'Gilnean Mastiff - Linked - Attack it (I-499)'),
  (35631, 0, 3, 0, 7, 0, 100, 0, 0, 0, 0, 0, 29, 2, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - On evade - Follow owner again (I-499)'),
  -- Retail mastiffs fight alongside the player, not only unmask lurkers. SmartAI has no
  -- owner-assist hook, so the dog picks up any visible hostile within 15 yd (the owner's fights).
  (35631, 0, 4, 0, 1, 0, 100, 0, 1500, 1500, 1500, 1500, 49, 0, 0, 0, 0, 0, 0, 25, 15, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - OOC - Attack nearest visible enemy (I-499)');
