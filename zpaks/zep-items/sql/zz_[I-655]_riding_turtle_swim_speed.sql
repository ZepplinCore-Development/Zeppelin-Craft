-- ACI-655: Riding Turtle (30174) swims as fast as it walks, riding crop and other mount bonuses included.
-- Script: Zeppelin-Core src/server/scripts/Custom/zeppelin_mounts.cpp
DELETE FROM `spell_script_names` WHERE `spell_id` = 30174 AND `ScriptName` = 'spell_zep_riding_turtle_aura';
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
(30174, 'spell_zep_riding_turtle_aura');
