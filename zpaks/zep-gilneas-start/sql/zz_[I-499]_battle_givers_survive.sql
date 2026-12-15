-- I-499: the two King Genn Greymanes stand in the worgen fighting (35550 at the Merchant
-- Square barricade, 36332 in Duskhaven) as level-10 non-elites with health modifier 1, so
-- the Rampaging Worgen kill them. While one is dead his quests can be neither taken nor
-- handed in: the fleet's intermittent "cannot reach giver c35550 / c36332" (runs 14 and
-- 17; reproduced 2026-12-13 on the f242 bot: Genn's spawn 13000768 had a pending respawn
-- with the bot standing on it, in his phase). Retail Genn does not die there.
--
-- SET_INVINCIBILITY_HP_LEVEL (42) param2 = percent: SmartAI::DamageTaken clips damage at
-- 1% HP, so he keeps fighting but never drops. RESPAWN (11) fires on the first spawn
-- (SmartAI init) and on every respawn; the floor is kept on the AI until it is rebuilt.
-- New ids beside the generated rows (35550 0-1, 36332 1-6).
DELETE FROM smart_scripts WHERE source_type = 0 AND ((entryorguid = 35550 AND id = 2) OR (entryorguid = 36332 AND id = 7));
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (35550, 0, 2, 0, 11, 0, 100, 0, 0, 0, 0, 0, 42, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - never dies at the barricade (quest giver/ender) (I-499)'),
  (36332, 0, 7, 0, 11, 0, 100, 0, 0, 0, 0, 0, 42, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - never dies in Duskhaven (quest giver/ender) (I-499)');
