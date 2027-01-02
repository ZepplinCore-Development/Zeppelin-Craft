-- [I-694] Kael'thas (Tempest Keep): Nether Vapor clouds. Data half of upstream azerothcore #28905 (c29bcb9a04);
-- the script half is in Zeppelin-Core boss_kaelthas.cpp. Can go once the core is synced past that commit.
DELETE FROM `spell_script_names` WHERE `spell_id` IN (35861, 35862, 35863, 35864, 35880, 45960);
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(35861, 'spell_kaelthas_summon_nether_vapor_effect'),
(35862, 'spell_kaelthas_summon_nether_vapor_effect'),
(35863, 'spell_kaelthas_summon_nether_vapor_effect'),
(35864, 'spell_kaelthas_summon_nether_vapor_effect'),
(35880, 'spell_kaelthas_nether_vapor_target_player'),
(45960, 'spell_kaelthas_nether_vapor_lightning');

-- 35858 damage every 2 sec, 35879 picks a player to drift to, 45960 lightning inside the cloud
UPDATE `creature_template_addon` SET `auras` = '35858 35879 45960' WHERE `entry` = 21002;

-- unit_flags 33554432 = not selectable; flags_extra 536870912 = ignore pathfinding (else it is routed along the floor)
UPDATE `creature_template` SET
  `AIName` = '',
  `ScriptName` = 'npc_kaelthas_nether_vapor',
  `unit_flags` = `unit_flags` | 33554432,
  `flags_extra` = `flags_extra` | 536870912
WHERE `entry` = 21002;

DELETE FROM `creature_template_movement` WHERE `CreatureId` = 21002;
INSERT INTO `creature_template_movement` (`CreatureId`, `Ground`, `Swim`, `Flight`, `Rooted`, `Chase`, `Random`, `InteractionPauseTimer`) VALUES
(21002, 1, 0, 1, 0, 0, 0, NULL);
