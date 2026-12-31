-- ACF-149I Hunter Pet Family - Kodo: tameable creatures (CreatureFamily 61; type_flags 0x1 = tameable, not exotic).
-- Family 61 is in zpaks/zep-legacy/dbc/[F-149I]_creaturefamily.sql. Templates load at boot: worldserver restart.
-- Elites, mounts, pack kodos and the quest kodo Tamed Kodo 11627 are left out.
UPDATE `creature_template` SET `family` = 61, `type_flags` = `type_flags` | 1 WHERE `entry` IN (
  2972, 2973, 2974,                                  -- Mulgore (7-12)
  3234, 3235, 3236, 3237,                            -- The Barrens (14-26)
  4700, 4701, 4702,                                  -- Desolace (34-37)
  17132, 17133, 18205,                               -- Nagrand (64-67)
  22105,                                             -- Terokkar Forest (64-65)
  22287                                              -- Blade's Edge Mountains (71-72)
);

-- A stun or knockback breaks the 20 sec Tame Beast channel, so these beasts hold that spell back while they are being tamed.
-- Condition on the creature's SmartAI row (type 22: SourceGroup = row id + 1): it does not carry Tame Beast 1515.
-- While the condition fails a timed or health row is tried again every 5 sec, so the spell comes back in an ordinary fight.
-- Stomp 12612 is a knockback, the others are stuns. Hoof Stomp comes at 20-80% health, so only after the hunter hurt the beast.
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 22 AND `SourceId` = 0 AND (`SourceEntry`, `SourceGroup`) IN (
  (3234, 2), (3236, 1), (17132, 1), (17133, 1), (18205, 1), (22105, 1)
);
INSERT INTO `conditions`
  (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`)
VALUES
  (22, 2, 3234, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Lost Barrens Kodo - Kodo Stomp 6266 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 3236, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Barrens Kodo - Kodo Stomp 6266 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 17132, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Clefthoof Bull - Hoof Stomp 32023 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 17133, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Aged Clefthoof - Rushing Charge 32021 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 18205, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Clefthoof - Hoof Stomp 32023 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 22105, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Decrepit Clefthoof - Stomp 12612 only while not being tamed (Tame Beast 1515)');
