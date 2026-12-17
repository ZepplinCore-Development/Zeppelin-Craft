-- ACI-499 / quest 14395 "Gasping for Breath": bring 4 Drowning Watchmen 36440 out of the water to
-- Prince Liam / King Greymane 36451 (credit 36450). In the donors the rescue was C++: the click
-- (spellclick 56685) turned the player into a vehicle via 68735, a spell no 3.3.5a client has.
-- Replacement: the click makes the watchman follow the clicker and drop his spellclick flag; once
-- he is within 8 yd of a 36451 he pays the stored clicker the credit, stops drowning and despawns
-- (normal respawn). Stays in phase 4 like the rest of the beach.
-- Event phases (ACI-549): the click sets phase 1 and only phase 1 pays, and paying sets phase 2. Without
-- them the 1 s OOC check paid the clicker every second for the 4 s until the despawn (fleet run
-- 2026-12-16: one watchman took the count from 2/4 to 4/4), and fired on unclicked ones near Greymane.

-- 36440 is AUTO-owned; it shipped without an AI
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 36440;

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36440;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (36440, 0, 0, 1, 8, 0, 100, 0, 56685, 0, 0, 0, 64, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - On clicked - Store clicker (I-499)'),
  (36440, 0, 1, 2, 61, 0, 100, 0, 0, 0, 0, 0, 29, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - Linked - Follow clicker (I-499)'),
  (36440, 0, 2, 7, 61, 0, 100, 0, 0, 0, 0, 0, 81, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - Linked - Drop spellclick flag (I-499)'),
  (36440, 0, 7, 0, 61, 0, 100, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - Linked - Event phase 1 (led, I-549)'),
  (36440, 0, 3, 4, 1, 1, 100, 0, 1000, 1000, 1000, 1000, 33, 36450, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - OOC near Greymane 36451 - Credit stored clicker (I-499)'),
  (36440, 0, 4, 5, 61, 0, 100, 0, 0, 0, 0, 0, 28, 68730, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - Linked - Stop drowning (I-499)'),
  (36440, 0, 5, 6, 61, 0, 100, 0, 0, 0, 0, 0, 41, 4000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - Linked - Despawn (I-499)'),
  (36440, 0, 6, 0, 61, 0, 100, 0, 0, 0, 0, 0, 22, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Drowning Watchman - Linked - Event phase 2 (paid once, I-549)');

-- event 3 fires only once a stored clicker exists and a 36451 is within 8 yd of the watchman
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 4 AND SourceEntry = 36440 AND SourceId = 0;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (22, 4, 36440, 0, 0, 29, 1, 36451, 8, 0, 0, 0, 0, '', 'Drowning Watchman - credit only beside Greymane 36451 (I-499)');
