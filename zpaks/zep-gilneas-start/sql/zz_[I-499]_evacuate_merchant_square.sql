-- I-499 Gilneas start zone quest chain - 14098 "Evacuate the Merchant Square"
--
-- Objective: 3x Frightened Citizen (34981). Players open the Merchant Square Door
-- goobers (195327, 14 spawns, Data1 = quest 14098) and a citizen runs out.
--
-- In Neltharion the door's goober spell (Data10 = 151171) is an EMPTY custom
-- spell_dbc row: the summon and the credit were C++ in their core. 151171 exists
-- in no client, so the generated door did nothing and 34981 has no spawns at all
-- (the bot: "no spawn of c34981 in the area").
--
-- Replacement, same pattern as zep-goblin-start zz_[I-261]_bank_heist.sql:
--   * SmartGameObjectAI on the AUTO-owned door row; Data10 cleared (no dead cast).
--   * Event 64 GOSSIP_HELLO with param1 = 1 fires once from GameObject::Use (not
--     again from CMSG_GAMEOBJ_REPORT_USE). Row 0 summons the citizen at the door
--     (summon type 3 TIMED_DESPAWN, 15 s); her own just-summoned actionlist
--     3498100 (generated) walks her off and despawns her. Row 1 pays the credit to
--     the opener (action 33 CALL_KILLEDMONSTER 34981, target 7 action invoker) -
--     Neltharion paid it from custom spell 151111, which no client has either.
--   * Both rows gated on 14098 in the quest log (conditions 22, quest taken).
--
-- Overrides the generated zz_[AUTO,F-242]_20_gameobject_template.sql row for
-- AIName/Data10 only; filename sorts after it.

UPDATE gameobject_template SET AIName = 'SmartGameObjectAI', Data10 = 0 WHERE entry = 195327;

DELETE FROM smart_scripts WHERE source_type = 1 AND entryorguid = 195327;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (195327, 1, 0, 0, 64, 0, 100, 0, 1, 0, 0, 0, 12, 34981, 3, 15000, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Merchant Square Door - On Use - Summon Frightened Citizen (I-499)'),
  (195327, 1, 1, 0, 64, 0, 100, 0, 1, 0, 0, 0, 33, 34981, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Merchant Square Door - On Use - Quest credit Frightened Citizen (I-499)');

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 195327 AND SourceId = 1;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (22, 1, 195327, 1, 0, 9, 0, 14098, 0, 0, 0, 0, 0, '', 'I-499 door summon only while Evacuate the Merchant Square active'),
  (22, 2, 195327, 1, 0, 9, 0, 14098, 0, 0, 0, 0, 0, '', 'I-499 door credit only while Evacuate the Merchant Square active');
