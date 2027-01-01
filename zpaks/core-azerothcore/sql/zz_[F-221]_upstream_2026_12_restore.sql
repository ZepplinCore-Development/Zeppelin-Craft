-- [F-221] Rows of ours that the upstream updates to 993749501 overwrite, put back after them.
-- Put this file in zpaks/core-azerothcore/sql/ in the same step as the core update, not before.
-- Source of the values: mod-individual-progression (its SQL is not replayed by `zep world sql changed`)
-- and F-073 for the gold row.

-- Levels set by mod-individual-progression; upstream 2026_11_19_04 set WotLK Classic sniff levels.
UPDATE `creature_template` SET `minlevel` = 57, `maxlevel` = 57 WHERE `entry` = 4624; -- Booty Bay Bruiser (upstream 67-67)
UPDATE `creature_template` SET `minlevel` = 58, `maxlevel` = 59 WHERE `entry` = 11284; -- Dark Shade (upstream 58-60)
UPDATE `creature_template` SET `minlevel` = 59, `maxlevel` = 60 WHERE `entry` = 12380; -- Unliving Resident (upstream 69-70)
UPDATE `creature_template` SET `minlevel` = 20, `maxlevel` = 20 WHERE `entry` = 24736; -- Sulan Dunadaire (upstream 18-21)
UPDATE `creature_template` SET `minlevel` = 60, `maxlevel` = 60 WHERE `entry` = 25889; -- Blade's Edge Flame Warden (upstream 65-65)
UPDATE `creature_template` SET `minlevel` = 61, `maxlevel` = 64 WHERE `entry` = 26222; -- Twilight Cryomancer (upstream 63-64)
UPDATE `creature_template` SET `minlevel` = 62, `maxlevel` = 64 WHERE `entry` = 26223; -- Twilight Frostblade (upstream 63-64)
UPDATE `creature_template` SET `minlevel` = 53, `maxlevel` = 53 WHERE `entry` = 28060; -- Nyuni (upstream 52-53)
UPDATE `creature_template` SET `minlevel` = 55, `maxlevel` = 55 WHERE `entry` = 31431; -- Overlord Runthak (upstream 60-60)
UPDATE `creature_template` SET `minlevel` = 55, `maxlevel` = 55 WHERE `entry` = 32834; -- Knight-Lieutenant Moonstrike (upstream 75-75)
UPDATE `creature_template` SET `minlevel` = 55, `maxlevel` = 55 WHERE `entry` = 37671; -- Crown Supply Guard (upstream 80-80)

-- Damage is tuned by the progression module for these levels; upstream moves only the level.
UPDATE `creature_template` SET `minlevel` = 62, `maxlevel` = 62 WHERE `entry` = 12786; -- Guard Quine (upstream 75)
UPDATE `creature_template` SET `minlevel` = 62, `maxlevel` = 62 WHERE `entry` = 12787; -- Guard Hammon (upstream 75)
UPDATE `creature_template` SET `minlevel` = 62, `maxlevel` = 62 WHERE `entry` = 12797; -- Grunt Korf (upstream 75)
UPDATE `creature_template` SET `minlevel` = 62, `maxlevel` = 62 WHERE `entry` = 12798; -- Grunt Bek'rah (upstream 75)
UPDATE `creature_template` SET `minlevel` = 60, `maxlevel` = 60 WHERE `entry` = 15961; -- Lunar Festival Sentinel (upstream 80)

-- F-073 no money drops: upstream's new gold is over that file's 10000 limit, so it misses this one.
UPDATE `creature_template` SET `mingold` = 0, `maxgold` = 0 WHERE `entry` = 28836; -- Stormforged Runeshaper

-- Land Walker and Cliff Giant keep the progression module's combat abilities (Boulder, War Stomp), with
-- upstream 2026_12_08_11's fix on the Transmogrify row (action_param2 0: the zap keeps the creature's level).
DELETE FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` IN (5357, 5358);
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(5357, 0, 0, 0, 9, 0, 100, 0, 0, 0, 4000, 4000, 30, 60, 21, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Land Walker - Outside 30 Range - Start Combat Movement'),
(5357, 0, 1, 0, 9, 0, 100, 0, 0, 0, 4000, 4000, 5, 30, 21, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Land Walker - Within 5-30 Range - Stop Combat Movement'),
(5357, 0, 2, 0, 9, 0, 100, 0, 0, 0, 4000, 4000, 0, 5, 21, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Land Walker - Within 0-5 Range - Start Combat Movement'),
(5357, 0, 3, 0, 9, 0, 100, 0, 0, 0, 2000, 4000, 5, 30, 11, 23391, 64, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Land Walker - Within 5-30 Range - Cast Boulder'),
(5357, 0, 4, 0, 8, 0, 100, 512, 23359, 0, 0, 0, 0, 0, 36, 14604, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Land Walker - On Spellhit ''Transmogrify!'' - Update Template To Zapped Land Walker'),
(5357, 0, 5, 0, 8, 0, 100, 0, 23359, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Land Walker - On Spellhit ''Transmogrify!'' - Starts an attack'),
(5358, 0, 0, 0, 8, 0, 100, 512, 23359, 0, 0, 0, 0, 0, 36, 14640, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Cliff Giant - On Spellhit ''Transmogrify!'' - Update Template To ''Zapped Cliff Giant'''),
(5358, 0, 1, 0, 8, 0, 100, 0, 23359, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Cliff Giant - On Spellhit ''Transmogrify!'' - Starts an attack'),
(5358, 0, 2, 0, 9, 0, 100, 0, 0, 0, 9000, 13000, 0, 5, 11, 45, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Cliff Giant - Within 0-5 Range - Cast War Stomp');
