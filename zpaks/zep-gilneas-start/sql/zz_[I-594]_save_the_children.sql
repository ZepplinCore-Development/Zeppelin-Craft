-- ============================================================================
-- ACI-594 14368 Save the Children! - a saved child leaves only for its saver
-- ============================================================================
-- Cynthia 36287 / Ashley 36288 / James 36289 stay in the world for everyone. On the spellclick (73)
-- the child speaks and gives its credit at once; 3-4 s later it is hidden from the players who have
-- that credit, and nobody else. Nothing on the child changes, so any number of players can save the
-- same child at the same time.
--
-- How the hide works (conditions type 30, object visibility). A player sees a child when:
--   ElseGroup 0: that child's objective is not done (48 negated) and 14368 is not rewarded (8 negated)
--   ElseGroup 1: or the player wears the child's 3 s timer aura, put on by the click
-- The timer auras are stock 3 s dummy auras without icon or visual ("Strip Detect Drakuru" 47122 /
-- 47308 / 47403). Each child needs its own: with one shared aura, clicking the next child would
-- bring the last one back for 3 s. The party gets it too, because nearby members share the credit.
-- 3.5 s after each click the child refreshes its own visibility (timed event 1 -> SET_VISIBILITY 1),
-- so it also leaves for a player who stands still.
-- Spellclick conditions (18): a done objective cannot be clicked again during those 3 s.
--
-- Replaces the generated rows (spellclick -> actionlist 36287xx with npcflag 0 and despawn); this
-- file sorts after [AUTO,F-242]. Live children keep their old script until they respawn.
-- ============================================================================

DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3628700, 3628800, 3628900);
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (36287, 36288, 36289);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_chance, event_param1, action_type, action_param1, action_param2, action_param3, target_type, comment) VALUES
(36287, 0, 0, 1, 73, 100, 0, 75, 47122, 0, 0, 16, 'Cynthia - On Spellclick - Add 3 s Timer Aura (Invoker Party)'),
(36287, 0, 1, 2, 61, 100, 0, 1, 0, 0, 0, 1, 'Cynthia - Linked - Say Line 0'),
(36287, 0, 2, 3, 61, 100, 0, 33, 36287, 0, 0, 7, 'Cynthia - Linked - Quest Credit 14368'),
(36287, 0, 3, 0, 61, 100, 0, 67, 1, 3500, 3500, 1, 'Cynthia - Linked - Create Timed Event 1 (3.5 s)'),
(36287, 0, 4, 0, 59, 100, 1, 47, 1, 0, 0, 1, 'Cynthia - On Timed Event 1 - Refresh Visibility'),
(36288, 0, 0, 1, 73, 100, 0, 75, 47308, 0, 0, 16, 'Ashley - On Spellclick - Add 3 s Timer Aura (Invoker Party)'),
(36288, 0, 1, 2, 61, 100, 0, 1, 0, 0, 0, 1, 'Ashley - Linked - Say Line 0'),
(36288, 0, 2, 3, 61, 100, 0, 33, 36288, 0, 0, 7, 'Ashley - Linked - Quest Credit 14368'),
(36288, 0, 3, 0, 61, 100, 0, 67, 1, 3500, 3500, 1, 'Ashley - Linked - Create Timed Event 1 (3.5 s)'),
(36288, 0, 4, 0, 59, 100, 1, 47, 1, 0, 0, 1, 'Ashley - On Timed Event 1 - Refresh Visibility'),
(36289, 0, 0, 1, 73, 100, 0, 75, 47403, 0, 0, 16, 'James - On Spellclick - Add 3 s Timer Aura (Invoker Party)'),
(36289, 0, 1, 2, 61, 100, 0, 1, 0, 0, 0, 1, 'James - Linked - Say Line 0'),
(36289, 0, 2, 3, 61, 100, 0, 33, 36289, 0, 0, 7, 'James - Linked - Quest Credit 14368'),
(36289, 0, 3, 0, 61, 100, 0, 67, 1, 3500, 3500, 1, 'James - Linked - Create Timed Event 1 (3.5 s)'),
(36289, 0, 4, 0, 59, 100, 1, 47, 1, 0, 0, 1, 'James - On Timed Event 1 - Refresh Visibility');

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 30 AND SourceGroup = 0 AND SourceEntry IN (36287, 36288, 36289);
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 18 AND SourceGroup IN (36287, 36288, 36289) AND ConditionTypeOrReference = 48;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, Comment) VALUES
(30, 0, 36287, 0, 0, 48, 0, 14368, 0, 1, 1, 'Cynthia - visible while the player has not saved this child (I-594)'),
(30, 0, 36287, 0, 0, 8, 0, 14368, 0, 0, 1, 'Cynthia - and 14368 is not rewarded (I-594)'),
(30, 0, 36287, 0, 1, 1, 0, 47122, 0, 0, 0, 'Cynthia - or for 3 s after the click (I-594)'),
(18, 36287, 68598, 0, 0, 48, 0, 14368, 0, 1, 1, 'Cynthia - clickable only until saved (I-594)'),
(30, 0, 36288, 0, 0, 48, 0, 14368, 1, 1, 1, 'Ashley - visible while the player has not saved this child (I-594)'),
(30, 0, 36288, 0, 0, 8, 0, 14368, 0, 0, 1, 'Ashley - and 14368 is not rewarded (I-594)'),
(30, 0, 36288, 0, 1, 1, 0, 47308, 0, 0, 0, 'Ashley - or for 3 s after the click (I-594)'),
(18, 36288, 68598, 0, 0, 48, 0, 14368, 1, 1, 1, 'Ashley - clickable only until saved (I-594)'),
(30, 0, 36289, 0, 0, 48, 0, 14368, 2, 1, 1, 'James - visible while the player has not saved this child (I-594)'),
(30, 0, 36289, 0, 0, 8, 0, 14368, 0, 0, 1, 'James - and 14368 is not rewarded (I-594)'),
(30, 0, 36289, 0, 1, 1, 0, 47403, 0, 0, 0, 'James - or for 3 s after the click (I-594)'),
(18, 36289, 68596, 0, 0, 48, 0, 14368, 2, 1, 1, 'James - clickable only until saved (I-594)');
