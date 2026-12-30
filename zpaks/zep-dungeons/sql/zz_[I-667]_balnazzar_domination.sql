-- [I-667] Balnazzar (Stratholme) really takes control of a player
--
-- Row 14 of Grand Crusader Dathrohan 10812 (his script also runs the Balnazzar phase) cast 15690 'Mind Control',
-- a dummy aura on himself that nothing reads. He now casts 17405 'Domination' (single-target charm, 15 sec).
--
-- Solo-safe, as Naberius [I-217]: a charm on the only player leaves nobody on his threat list and he resets.
--   * target 6 = random player who is not his current victim (target_param2 1 = players only, never a pet)
--   * event 101 NEAR_PLAYERS = only with 2 or more living, non-GM players within 30 yd. Target 6 alone is not
--     enough: a solo hunter or warlock whose pet tanks is "not the current victim" and would be charmed.
--     The condition is checked per player and leaves dead party members out of the count.
-- Timing unchanged: first after 18 sec, then every 25-30 sec.

UPDATE `smart_scripts` SET
  `event_type` = 101,
  `event_param1` = 2,
  `event_param2` = 30,
  `event_param3` = 18000,
  `event_param4` = 25000,
  `event_param5` = 30000,
  `action_param1` = 17405,
  `target_type` = 6,
  `target_param1` = 20,
  `target_param2` = 1,
  `comment` = 'Grand Crusader Dathrohan - 2+ Players Within 30 yd (Phase 2) - Cast Domination on a random non-tank player'
WHERE `entryorguid` = 10812 AND `source_type` = 0 AND `id` = 14;

DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 22 AND `SourceGroup` = 15 AND `SourceEntry` = 10812 AND `SourceId` = 0;
INSERT INTO `conditions` SET
  `SourceTypeOrReferenceId` = 22,
  `SourceGroup` = 15,
  `SourceEntry` = 10812,
  `SourceId` = 0,
  `ElseGroup` = 0,
  `ConditionTypeOrReference` = 36,
  `ConditionTarget` = 0,
  `ConditionValue1` = 0,
  `ConditionValue2` = 0,
  `ConditionValue3` = 0,
  `NegativeCondition` = 0,
  `ErrorType` = 0,
  `ErrorTextId` = 0,
  `ScriptName` = '',
  `Comment` = 'Balnazzar Domination - count only living players';
