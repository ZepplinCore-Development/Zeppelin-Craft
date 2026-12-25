-- ACI-635: gossip that opens after a boss kill asked for the boss's corpse (condition 29, dead creature nearby).
-- With Rate.Corpse.Decay.Looted = 0.01 a looted corpse is gone in seconds, so neither text nor option matched
-- and the NPC showed only the default greeting. Use the saved boss state instead:
-- condition 13 (INSTANCE_INFO), value1 = boss, value2 = 3 (DONE), value3 = 2 (boss state).

-- Lakka (18956), Sethekk Halls: boss 0 = Darkweaver Syth
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` IN (14, 15) AND `SourceGroup` = 7868;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(14, 7868, 9635, 0, 0, 13, 1, 0, 3, 2, 1, 0, 0, '', 'Lakka - text 9635 if Darkweaver Syth is not done'),
(14, 7868, 9636, 0, 0, 13, 1, 0, 3, 2, 0, 0, 0, '', 'Lakka - text 9636 if Darkweaver Syth is done'),
(15, 7868, 0, 0, 0, 13, 1, 0, 3, 2, 0, 0, 0, '', 'Lakka - option 0 if Darkweaver Syth is done');

-- Arygos (15380), Caelestrasz (15379), Merithra (15378), Temple of Ahn'Qiraj: boss 9 = C'Thun
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 14 AND `SourceGroup` IN (6793, 6794, 6795);
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(14, 6793, 8080, 0, 0, 13, 0, 9, 3, 2, 1, 0, 0, '', 'Arygos - text 8080 if C''Thun is not done'),
(14, 6793, 8111, 0, 0, 13, 0, 9, 3, 2, 0, 0, 0, '', 'Arygos - text 8111 if C''Thun is done'),
(14, 6794, 8078, 0, 0, 13, 0, 9, 3, 2, 1, 0, 0, '', 'Caelestrasz - text 8078 if C''Thun is not done'),
(14, 6794, 8112, 0, 0, 13, 0, 9, 3, 2, 0, 0, 0, '', 'Caelestrasz - text 8112 if C''Thun is done'),
(14, 6795, 8079, 0, 0, 13, 0, 9, 3, 2, 1, 0, 0, '', 'Merithra - text 8079 if C''Thun is not done'),
(14, 6795, 8113, 0, 0, 13, 0, 9, 3, 2, 0, 0, 0, '', 'Merithra - text 8113 if C''Thun is done');
