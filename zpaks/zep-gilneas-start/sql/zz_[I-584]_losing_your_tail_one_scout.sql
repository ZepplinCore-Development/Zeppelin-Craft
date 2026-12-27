-- ACI-584 / quest 24616 Losing Your Tail: one Frost Trap and one Dark Scout per party.
-- Trigger bunny 75135 (OOC_LOS row 0, casts 70794 on the invoker) was gated only per player
-- (quest taken, no aura 95845), so every party member set off a trap and scout of their own.
-- Third gate, next to the two generated ones: no living Dark Scout 37953 within 60 yd of the bunny.
-- The scout despawns on evade and after 5 minutes, so the trigger cannot stay blocked.
-- ConditionTarget 1 = the bunny itself.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 1 AND SourceEntry = 75135 AND SourceId = 0 AND ConditionTypeOrReference = 29;
INSERT INTO conditions SET
  SourceTypeOrReferenceId = 22,
  SourceGroup = 1,
  SourceEntry = 75135,
  SourceId = 0,
  ElseGroup = 0,
  ConditionTypeOrReference = 29,
  ConditionTarget = 1,
  ConditionValue1 = 37953,
  ConditionValue2 = 60,
  ConditionValue3 = 0,
  NegativeCondition = 1,
  ErrorType = 0,
  ErrorTextId = 0,
  ScriptName = '',
  Comment = 'ACI-584 Dark Scout trigger - only while no living Dark Scout is near';
