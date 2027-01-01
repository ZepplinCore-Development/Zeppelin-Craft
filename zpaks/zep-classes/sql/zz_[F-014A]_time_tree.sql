-- [F-014A] Time Tree: server scripts of the spells in dbc/[F-014A]_spell.sql
DELETE FROM `spell_script_names` WHERE `spell_id` = 901205;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES (901205, 'spell_mage_restore_the_hour');
