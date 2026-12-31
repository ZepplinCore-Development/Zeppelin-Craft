-- Primal Ooze merge, quest 4642 (ACF-097).
-- Item 12288 casts 16031 on a Primal Ooze (6557) and summons a Captured Felwood Ooze (10290) that has no lifetime of its own.
-- Both scripts belong together: stock update 2026_04_05_03 rewrote them as a pair, so replace both or neither.
-- The Primal Ooze that was hit calls the captured one, and it alone ends the scene (despawn, Gargantuan Ooze 9621), so
-- the two never wait on each other's timers and another Primal Ooze standing closer cannot take the captured one.

UPDATE `creature_template` SET `AIName` = 'SmartAI' WHERE `entry` IN (6557, 10290);

DELETE FROM `smart_scripts` WHERE `entryorguid` IN (6557, 10290) AND `source_type` = 0;

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 0,
    `event_type` = 8,
    `event_flags` = 512,
    `event_param1` = 16031,
    `action_type` = 22,
    `action_param1` = 2,
    `target_type` = 1,
    `comment` = 'Primal Ooze - On Spellhit ''Releasing Corrupt Ooze'' - Set Event Phase 2';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 1,
    `event_type` = 60,
    `event_phase_mask` = 2,
    `event_flags` = 512,
    `event_param1` = 250,
    `event_param2` = 250,
    `event_param3` = 1000,
    `event_param4` = 1000,
    `action_type` = 45,
    `action_param2` = 1,
    `target_type` = 19,
    `target_param1` = 10290,
    `target_param2` = 35,
    `comment` = 'Primal Ooze - On Update - Set Data 0 1 on Closest ''Captured Felwood Ooze'' (Phase 2)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 2,
    `event_type` = 60,
    `event_phase_mask` = 2,
    `event_flags` = 512,
    `event_param1` = 30000,
    `event_param2` = 30000,
    `event_param3` = 30000,
    `event_param4` = 30000,
    `action_type` = 22,
    `target_type` = 1,
    `comment` = 'Primal Ooze - After 30 s Without a Merge - Set Event Phase 0 (Phase 2)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 3,
    `link` = 4,
    `event_type` = 75,
    `event_phase_mask` = 2,
    `event_flags` = 513,
    `event_param2` = 10290,
    `event_param3` = 3,
    `event_param4` = 1000,
    `action_type` = 41,
    `target_type` = 19,
    `target_param1` = 10290,
    `target_param2` = 8,
    `comment` = 'Primal Ooze - ''Captured Felwood Ooze'' Within 3 yd - Despawn It (Phase 2) (No Repeat)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 4,
    `link` = 5,
    `event_type` = 61,
    `event_phase_mask` = 2,
    `event_flags` = 512,
    `action_type` = 47,
    `target_type` = 1,
    `comment` = 'Primal Ooze - On Merge - Set Visibility Off (Phase 2)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 5,
    `link` = 6,
    `event_type` = 61,
    `event_phase_mask` = 2,
    `event_flags` = 512,
    `action_type` = 12,
    `action_param1` = 9621,
    `action_param2` = 6,
    `action_param3` = 20000,
    `target_type` = 1,
    `comment` = 'Primal Ooze - On Merge - Summon Creature ''Gargantuan Ooze'' (Phase 2)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 6,
    `link` = 7,
    `event_type` = 61,
    `event_phase_mask` = 2,
    `event_flags` = 512,
    `action_type` = 11,
    `action_param1` = 16032,
    `action_param2` = 2,
    `target_type` = 19,
    `target_param1` = 9621,
    `target_param2` = 10,
    `comment` = 'Primal Ooze - On Merge - Cast ''Merging Oozes'' (Phase 2)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 7,
    `event_type` = 61,
    `event_phase_mask` = 2,
    `event_flags` = 512,
    `action_type` = 41,
    `action_param1` = 50,
    `target_type` = 1,
    `comment` = 'Primal Ooze - On Merge - Despawn In 50 ms (Phase 2)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 8,
    `event_type` = 8,
    `event_flags` = 513,
    `event_param1` = 15702,
    `action_type` = 41,
    `target_type` = 1,
    `comment` = 'Primal Ooze - On Spellhit ''Filling Empty Jar'' - Despawn';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 9,
    `event_type` = 2,
    `event_flags` = 1,
    `event_param2` = 30,
    `action_type` = 11,
    `action_param1` = 14146,
    `target_type` = 1,
    `comment` = 'Primal Ooze - Between 0-30% Health - Cast ''Clone'' (No Repeat)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 6557,
    `id` = 10,
    `event_type` = 2,
    `event_flags` = 1,
    `event_param2` = 30,
    `action_type` = 1,
    `target_type` = 1,
    `comment` = 'Primal Ooze - Between 0-30% Health - Say Line 0 (No Repeat)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 10290,
    `id` = 0,
    `event_type` = 38,
    `event_flags` = 513,
    `event_param2` = 1,
    `action_type` = 29,
    `target_type` = 7,
    `comment` = 'Captured Felwood Ooze - On Data Set 0 1 - Follow the Primal Ooze That Was Hit (No Repeat)';

INSERT INTO `smart_scripts` SET
    `entryorguid` = 10290,
    `id` = 1,
    `event_type` = 60,
    `event_flags` = 512,
    `event_param1` = 30000,
    `event_param2` = 30000,
    `event_param3` = 30000,
    `event_param4` = 30000,
    `action_type` = 41,
    `target_type` = 1,
    `comment` = 'Captured Felwood Ooze - After 30 s Without a Merge - Despawn';
