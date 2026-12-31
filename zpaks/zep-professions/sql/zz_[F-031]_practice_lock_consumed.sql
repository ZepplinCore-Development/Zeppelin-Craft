-- [F-031] Picking a practice lock uses it up (core script in zeppelin_professions.cpp).
-- The locks hold no loot, so they cannot be opened afterwards the way a lockbox can.
DELETE FROM `spell_script_names` WHERE `spell_id` = 1804 AND `ScriptName` = 'spell_zep_pick_practice_lock';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES (1804, 'spell_zep_pick_practice_lock');
