-- [F-164H] Spirit Communion - world-side support (split from F-164 zz_[F-164]_shaman_guardian_spells.sql).
-- spell_linked_spell: casting the active (900185) consumes the Spirited buff (900184);
-- conditions: the on-kill passive (900183, given with skill 374 by skilllineability 200084)
-- procs only for a player who knows the active (900185).

-- Consume Spirited buff when active is cast
DELETE FROM `spell_linked_spell` WHERE `spell_trigger` = 900185 AND `spell_effect` = -900184;
INSERT INTO `spell_linked_spell` (`spell_trigger`, `spell_effect`, `type`, `comment`) VALUES
(900185, -900184, 0, 'Spirit Communion: remove Spirited buff on cast');

-- Type 2 links auras, it never teaches a spell: old row removed
DELETE FROM `spell_linked_spell` WHERE `spell_trigger` = 900185 AND `spell_effect` = 900183 AND `type` = 2;

-- Passive procs only once the active is known (24 = spell proc, 25 = player knows spell)
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 24 AND `SourceEntry` = 900183;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(24, 0, 900183, 0, 0, 25, 0, 900185, 0, 0, 0, 0, 0, '', 'Spirited State: proc only if the player knows Spirit Communion');
