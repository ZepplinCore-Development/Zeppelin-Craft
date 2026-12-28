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
--   * SmartGameObjectAI on the door row; Data10 cleared (no dead cast). Both values
--     come from the generator (cli/commands/goblin_gen/gameobjects.py, ACI-529).
--   * Event 64 GOSSIP_HELLO with param1 = 1 fires once from GameObject::Use (not
--     again from CMSG_GAMEOBJ_REPORT_USE). Row 0 summons the citizen at the door
--     (summon type 3 TIMED_DESPAWN, 30 s as a safety net); her own just-summoned
--     actionlist 3498100 (below) runs her off. Row 1 pays the credit to
--     the opener (action 33 CALL_KILLEDMONSTER 34981, target 7 action invoker) -
--     Neltharion paid it from custom spell 151111, which no client has either.
--   * Both rows gated on 14098 in the quest log (conditions 22, quest taken).

DELETE FROM smart_scripts WHERE source_type = 1 AND entryorguid = 195327;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (195327, 1, 0, 0, 64, 0, 100, 0, 1, 0, 0, 0, 12, 34981, 3, 30000, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Merchant Square Door - On Use - Summon Frightened Citizen (I-499)'),
  (195327, 1, 1, 0, 64, 0, 100, 0, 1, 0, 0, 0, 33, 34981, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Merchant Square Door - On Use - Quest credit Frightened Citizen (I-499)');

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 195327 AND SourceId = 1;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (22, 1, 195327, 1, 0, 9, 0, 14098, 0, 0, 0, 0, 0, '', 'I-499 door summon only while Evacuate the Merchant Square active'),
  (22, 2, 195327, 1, 0, 9, 0, 14098, 0, 0, 0, 0, 0, '', 'I-499 door credit only while Evacuate the Merchant Square active');

-- The citizen herself (ACI-529). The generated list 3498100 ran her on the ONE-point
-- escort path 34981 with a 1 s despawn at its end; AC ends such an escort ~4 yd in
-- (ACI-531), so she vanished in the open after ~1.5 s. It also talked from a text
-- group that did not exist (summon-only creature, no creature_text port).
--   * Replaces the whole generated list: speak at once, stand 1 s (a summon that moves
--     in its first tick glides), then run to the donor's point in the middle of the
--     square (40 to 126 yd from the doors, 5-16 s).
--   * MOVE_TO_POS point 34981 informs once, on arrival (MOVEMENTINFORM 8/34981):
--     she despawns there. Her JUST_SUMMONED row 0 stays generated.
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid = 3498100;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 34981 AND id = 1;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (3498100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Frightened Citizen - Passive (ACI-529)'),
  (3498100, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 21, 50, 0, 0, 0, 0, 0, 0, 0, 'Frightened Citizen - Say a random line (ACI-529)'),
  (3498100, 9, 2, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Frightened Citizen - Run (ACI-529)'),
  (3498100, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 69, 34981, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -1470.78, 1404.91, 35.556, 0, 'Frightened Citizen - Flee into the square (ACI-529)'),
  (34981, 0, 1, 0, 34, 0, 100, 0, 8, 34981, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Frightened Citizen - Reached the square - Despawn (ACI-529)');

-- Her lines from the 4.3.4 reference dump (tdb434), broadcast_text ids included.
DELETE FROM creature_text WHERE CreatureID = 34981;
INSERT INTO creature_text (`CreatureID`, `GroupID`, `ID`, `Text`, `Type`, `Language`, `Probability`, `Emote`, `Duration`, `Sound`, `BroadcastTextId`, `TextRange`, `comment`) VALUES
  (34981, 0, 0, 'What in the world?  Let''s get out of here!', 12, 0, 100, 1, 0, 0, 35235, 0, 'Frightened Citizen to Player'),
  (34981, 0, 1, 'Let''s go!', 12, 0, 100, 1, 0, 0, 35236, 0, 'Frightened Citizen to Player'),
  (34981, 0, 2, 'No time to waste!', 12, 0, 100, 1, 0, 0, 35237, 0, 'Frightened Citizen to Player'),
  (34981, 0, 3, 'Worgen!  Worgen everywhere!', 12, 0, 100, 1, 0, 0, 35238, 0, 'Frightened Citizen to Player'),
  (34981, 0, 4, 'Flee!  They''re everywhere!', 12, 0, 100, 1, 0, 0, 35240, 0, 'Frightened Citizen to Player'),
  (34981, 0, 5, 'This place isn''t safe.  Let''s leave!', 12, 0, 100, 1, 0, 0, 35239, 0, 'Frightened Citizen to Player'),
  (34981, 0, 6, 'Protect me, please!', 12, 0, 100, 1, 0, 0, 35234, 0, 'Frightened Citizen to Player');
