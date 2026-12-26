-- [I-544] 24904 The Battle for Gilneas City - Rapier of the Gilnean Patriots (item 85124, spell 71388)
--
-- Both effects target 8 (TARGET_UNIT_DEST_AREA_ENTRY): without source type 13 conditions that check
-- takes EVERY unit in the area, so the Forsaken got the haste and health regeneration too. The donor
-- has no such rows. One ElseGroup per creature = OR. Group 3 = effects 1 and 2.
-- Only Gilneans who fight in the battle (phase 1024); a new ally in the battle needs a row here.
-- The donor's area gate (source type 17) stays in zz_[AUTO,F-242]_70_conditions.sql.
-- Live load: .reload conditions
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 13 AND `SourceEntry` = 71388;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (13, 3, 71388, 0, 0, 31, 0, 3, 382210, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - Gilnean Militia (squad and charge)'),
  (13, 3, 71388, 0, 1, 31, 0, 3, 37784, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - Gilnean Militia (spawned)'),
  (13, 3, 71388, 0, 2, 31, 0, 3, 38218, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - Prince Liam Greymane (march)'),
  (13, 3, 71388, 0, 3, 31, 0, 3, 38474, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - Prince Liam Greymane (showdown)'),
  (13, 3, 71388, 0, 4, 31, 0, 3, 38470, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - King Genn Greymane'),
  (13, 3, 71388, 0, 5, 31, 0, 3, 38611, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - Lorna Crowley'),
  (13, 3, 71388, 0, 6, 31, 0, 3, 38613, 0, 0, 0, 0, '', 'Rapier of the Gilnean Patriots - Worgen Warrior');
