-- ACI-499 / quest 14154 "By the Skin of His Teeth": hold the Gilneas City Prison roof for 2 minutes.
-- The donor row (Crowley 35077 id 1, a dummy cast 98914) stood in for C++ and is dropped by
-- cli/data/gilneas/fixtures/smartai_exclude.json. Replacement: on accept Crowley remembers the
-- player, summons a per-player timer (935077) and hands it that player; 120 s later the timer
-- credits the event (SpecialFlags 2) and despawns. One timer per player, so overlapping players
-- never share a slot.

DELETE FROM creature_template WHERE entry = 935077;
INSERT INTO creature_template SET
  entry = 935077,
  name = 'Prison Roof Timer',
  subname = '',
  minlevel = 1,
  maxlevel = 1,
  faction = 35,
  unit_class = 1,
  unit_flags = 33554434,
  flags_extra = 128,
  type = 10,
  AIName = 'SmartAI';

DELETE FROM creature_template_model WHERE CreatureID = 935077;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (935077, 0, 11686, 1, 1, 0);

-- Crowley: ids 10-12 (donor ids 0, 2, 3 stay AUTO-owned)
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35077 AND id IN (10, 11, 12);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35077, 0, 10, 11, 19, 0, 100, 0, 14154, 0, 0, 0, 64, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Crowley - On quest 14154 accepted - Store invoker (I-499)'),
  (35077, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 12, 935077, 3, 125000, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Crowley - Linked - Summon prison roof timer (I-499)'),
  (35077, 0, 12, 0, 17, 0, 100, 0, 935077, 0, 0, 0, 100, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Crowley - On timer summoned - Send stored player to it (I-499)');

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 935077;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (935077, 0, 0, 0, 63, 0, 100, 0, 0, 0, 0, 0, 67, 1, 120000, 120000, 0, 0, 100, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - On created - Timed event 1 in 120 s (I-499)'),
  (935077, 0, 1, 2, 59, 0, 100, 0, 1, 0, 0, 0, 15, 14154, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - On timed event 1 - Credit quest 14154 to stored player (I-499)'),
  (935077, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn (I-499)');
