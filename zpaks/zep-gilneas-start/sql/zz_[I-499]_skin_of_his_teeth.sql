-- ACI-499 / ACI-530 / quest 14154 "By the Skin of His Teeth": hold the Gilneas City Prison roof for 2 minutes.
-- The donor row (Crowley 35077 id 1, a dummy cast 98914) stood in for C++ and is dropped by
-- cli/data/gilneas/fixtures/smartai_exclude.json. Replacement: on accept Crowley summons a per-player
-- timer 935077 with the PLAYER as its summoner (SUMMON flag 2 PreferUnit), so the timer reaches its
-- player through OWNER_OR_SUMMONER (23) and QUEST_ABANDONED onlyOwnSummon only matches that player.
-- 120 s later the timer credits the event (SpecialFlags 2), despawns its worgen and itself.
--
-- Pacing (ACI-530, 2026-12-20, user: "spawns too many worgen too fast ... I died to like 30+ worgens"):
-- the old timer ran a random 6-worgen wave every 10 s from 7 s plus two runts at 0/2 s = 74 worgen in
-- 120 s, summoned TIMED_OR_CORPSE_DESPAWN 60 s, whose timer RESETS while in combat - so nothing left
-- until it died and 30-40 piled up. Now: 4 waves 30 s apart (3, 33, 63, 93 s) of 2 worgen (2 Runts, then
-- Alpha + Runt x3), 8 in all (at 3 per wave a level 4 warrior bot died at ~105-110 s in 3 of 4 runs), summoned TIMED_DESPAWN (3) for @LIFE. 30 s cadence and a hard 58 s
-- life mean at most 2 waves are ever up: <= 4 live worgen per player (cap by construction).
-- The event ends (all of this timer's summons despawn, target 204) on: 120 s success; quest abandoned
-- (own player only); the player killed by a roof worgen (14154 is failed by QUEST_FLAGS_STAY_ALIVE on any
-- death); no non-GM player within 50 yd (released to the graveyard, ran off) -> also FailQuest on the
-- summoner; logout -> no credit, Crowley row 13 restarts it on return. A failed quest is abandoned and
-- re-accepted from Crowley (3.3.5 cannot re-take a failed quest in place).
-- Two players at once = two timers = two independent wave sets (each <= 6), visible to both.
SET @LIFE := 58000;

DELETE FROM creature_template WHERE entry = 935077;
INSERT INTO creature_template SET
  entry = 935077,
  name = 'Prison Roof Timer',
  subname = '',
  minlevel = 1,
  maxlevel = 1,
  faction = 35,
  unit_class = 1,
  unit_flags = 33554434,
  flags_extra = 128,
  type = 10,
  AIName = 'SmartAI';

DELETE FROM creature_template_model WHERE CreatureID = 935077;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (935077, 0, 11686, 1, 1, 0);

-- Crowley: ids 10 and 13 (donor ids 0, 2, 3 stay AUTO-owned; ids 11-12, the old store/send-target pair, are gone).
-- 13 restarts the event for a player who still has 14154 incomplete but no timer (logged out or the server
-- restarted mid-event): walking up to Crowley starts the waves again, no abandon needed.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35077 AND id IN (10, 11, 12, 13);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35077, 0, 10, 0, 19, 0, 100, 0, 14154, 0, 0, 0, 0, 12, 935077, 3, 125000, 0, 0, 2, 7, 0, 0, 0, 0, 0, 0, 0, 'Crowley - On quest 14154 accepted - Player summons prison roof timer at the player (I-530)'),
  (35077, 0, 13, 0, 10, 0, 100, 0, 1, 30, 3000, 3000, 1, 12, 935077, 3, 125000, 0, 0, 2, 7, 0, 0, 0, 0, 0, 0, 0, 'Crowley - Player in LOS with 14154 incomplete and no roof timer near (relog / restart mid-event) - Restart the event (I-530)');
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 14 AND SourceEntry = 35077 AND SourceId = 0;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (22, 14, 35077, 0, 0, 9, 0, 14154, 0, 0, 0, 0, 0, '', 'Crowley restart row 13 - player has 14154 incomplete (I-530)'),
  (22, 14, 35077, 0, 0, 29, 0, 935077, 80, 0, 1, 0, 0, '', 'Crowley restart row 13 - no Prison Roof Timer within 80 yd of the player (I-530)');

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 935077;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (935077, 0, 0, 1, 63, 0, 100, 0, 0, 0, 0, 0, 0, 67, 1, 120000, 120000, 0, 0, 100, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - On created - Timed event 1 in 120 s (I-530)'),
  (935077, 0, 1, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 80, 93507700, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Start the 4 roof waves (I-530)'),
  (935077, 0, 2, 3, 59, 0, 100, 0, 1, 0, 0, 0, 0, 15, 14154, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - On timed event 1 - Credit quest 14154 to summoner player (I-530)'),
  (935077, 0, 3, 4, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 204, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn my worgen (I-530)'),
  (935077, 0, 4, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn (I-530)'),
  (935077, 0, 5, 6, 111, 0, 100, 0, 14154, 1, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 204, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - My player abandoned 14154 - Despawn my worgen (I-530)'),
  (935077, 0, 6, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn (I-530)'),
  (935077, 0, 7, 8, 102, 0, 100, 0, 1, 50, 10000, 5000, 5000, 6, 14154, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - No player within 50 yd (released, ran off) - Fail 14154 for my player (I-530)'),
  (935077, 0, 8, 9, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 204, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn my worgen (I-530)'),
  (935077, 0, 9, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn (I-530)'),
  (935077, 0, 10, 11, 38, 0, 100, 0, 1, 1, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 204, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Data 1 = 1 (my player was killed, quest failed) - Despawn my worgen (I-530)'),
  (935077, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn (I-530)');

-- Roof waves. Donor: its dev-range controller 3871204 ran 6-worgen actionlists 1415400-1415402 (dropped
-- by the generator's e < 1000000 filter). One fixed list now; delays count from the previous row.
-- The worgen templates/SAI/path 3516700 come from the generator (profile extra_creatures).
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (93507700, 93507701, 93507702);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (93507700, 9, 0, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 12, 35188, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave 1 (t=3 s) - Summon Worgen Runt (east) (I-530)'),
  (93507700, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 12, 35456, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave 1 (t=3 s) - Summon Worgen Runt (west) (I-530)'),
  (93507700, 9, 2, 0, 0, 0, 100, 0, 30000, 30000, 0, 0, 0, 12, 35170, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1632.93, 1481.41, 71.31, 4.1, 'Roof wave 2 (t=33 s) - Summon Worgen Alpha (east) (I-530)'),
  (93507700, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 12, 35456, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave 2 (t=33 s) - Summon Worgen Runt (west) (I-530)'),
  (93507700, 9, 4, 0, 0, 0, 100, 0, 30000, 30000, 0, 0, 0, 12, 35167, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1523.52, 55.91, 4.73, 'Roof wave 3 (t=63 s) - Summon Worgen Alpha (west) (I-530)'),
  (93507700, 9, 5, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 12, 35188, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave 3 (t=63 s) - Summon Worgen Runt (east) (I-530)'),
  (93507700, 9, 6, 0, 0, 0, 100, 0, 30000, 30000, 0, 0, 0, 12, 35170, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1632.93, 1481.41, 71.31, 4.1, 'Roof wave 4 (t=93 s) - Summon Worgen Alpha (east) (I-530)'),
  (93507700, 9, 7, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 12, 35456, 3, @LIFE, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave 4 (t=93 s) - Summon Worgen Runt (west) (I-530)');

-- Dying fails the quest (user, 2026-12-20: "if we die, fail the quest so we can retake it"). Stock AC:
-- QUEST_FLAGS_STAY_ALIVE (0x1) -> Player::FailQuestsOnDeath on ANY death while 14154 is in progress.
-- quest_template 14154 is AUTO-owned (donor Flags 12); this is the one override.
UPDATE quest_template SET Flags = Flags | 1 WHERE ID = 14154;

-- A roof worgen that kills a player on 14154 tells its summoner (that player's timer) to end the event:
-- all its worgen despawn at once. The quest is already failed by then (FailQuestsOnDeath runs before
-- the killer's KILL event), so the condition takes "in progress OR failed" (QUESTSTATE mask 8|32).
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (35167, 35170, 35188, 35456) AND id IN (22, 23);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, event_param5, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35167, 0, 22, 0, 5, 0, 100, 0, 0, 0, 1, 0, 0, 45, 1, 1, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Worgen Alpha - Killed a player on 14154 - Tell my roof timer to end the event (I-530)'),
  (35170, 0, 22, 0, 5, 0, 100, 0, 0, 0, 1, 0, 0, 45, 1, 1, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Worgen Alpha - Killed a player on 14154 - Tell my roof timer to end the event (I-530)'),
  (35188, 0, 22, 0, 5, 0, 100, 0, 0, 0, 1, 0, 0, 45, 1, 1, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Worgen Runt - Killed a player on 14154 - Tell my roof timer to end the event (I-530)'),
  (35456, 0, 22, 0, 5, 0, 100, 0, 0, 0, 1, 0, 0, 45, 1, 1, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Worgen Runt - Killed a player on 14154 - Tell my roof timer to end the event (I-530)');
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 23 AND SourceEntry IN (35167, 35170, 35188, 35456) AND SourceId = 0;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (22, 23, 35167, 0, 0, 47, 0, 14154, 40, 0, 0, 0, 0, '', 'Worgen Alpha kill row 22 - victim has 14154 in progress or failed (I-530)'),
  (22, 23, 35170, 0, 0, 47, 0, 14154, 40, 0, 0, 0, 0, '', 'Worgen Alpha kill row 22 - victim has 14154 in progress or failed (I-530)'),
  (22, 23, 35188, 0, 0, 47, 0, 14154, 40, 0, 0, 0, 0, '', 'Worgen Runt kill row 22 - victim has 14154 in progress or failed (I-530)'),
  (22, 23, 35456, 0, 0, 47, 0, 14154, 40, 0, 0, 0, 0, '', 'Worgen Runt kill row 22 - victim has 14154 in progress or failed (I-530)');

-- Worgen leave the roof (I-499, proved in ACF-219 Track A 2026-12-14: the waves spawned every 10 s but
-- every worgen stayed on the roof, ~60 yd above Crowley, and never attacked).
-- 1) JUMP_TO_POS (97) with target 8 (POSITION) is a no-op in AC: GetTargets() returns nothing for
--    target 8 and the action breaks on an empty list (upstream master is the same). Target SELF (1)
--    with selfJump 0 jumps the creature to target_x/y/z. Rows below come from the AUTO port.
UPDATE smart_scripts SET target_type = 1
 WHERE source_type = 9 AND entryorguid IN (3517000, 3517001, 3517002) AND id = 0 AND action_type = 97;
--    3517001 id 1 (AUTO row, overridden here; ACI-530): the walk-in MOVE_TO_POS ran 1 s after the jump
--    with action_param3 (controlled) = 1, i.e. in the CONTROLLED motion slot - the same slot as
--    MoveJump. The jump to (-1701.67, 1473.38) is ~67-69 yd at speed 20 = ~3.4 s, so the move replaced
--    it mid-air ~20 yd out, and the path built from that mid-air spot (-1652, 1479, z ~66) snapped to
--    the courtyard below: those 35170s dropped to (-1657, 1462, z 28). 3517000/02 already use the
--    ACTIVE slot (0), which waits under the jump until it lands. Same here, and wait out the jump.
UPDATE smart_scripts SET event_param1 = 4000, event_param2 = 4000, action_param3 = 0
 WHERE source_type = 9 AND entryorguid = 3517001 AND id = 1 AND action_type = 69;
-- 2) 35170 Worgen Alpha / 35188 Worgen Runt only leave the roof through DATA_SET 1 = 1/2/3 ->
--    actionlists 3517000-02 (jump down beside Crowley, walk in, attack). The donor's C++ controller
--    sent that data; nothing does here. Run one of the three at random as soon as they are summoned.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (35170, 35188) AND id = 20;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35170, 0, 20, 0, 54, 0, 100, 0, 0, 0, 0, 0, 88, 3517000, 3517002, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Alpha - On summoned - Random roof jump actionlist (I-499)'),
  (35188, 0, 20, 0, 54, 0, 100, 0, 0, 0, 0, 0, 88, 3517000, 3517002, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Runt - On summoned - Random roof jump actionlist (I-499)');

-- 3) 35167 / 35456 Worgen Alpha / Runt (west roof): ESCORT_START path 3516700 (one point, the roof
--    edge), then the jump on a fixed 2.5 s timer and the attack at 5 s. The timer jump fired mid-path:
--    some landed on a ledge at z 60, the rest walked back to the edge, and the attack at 5 s found
--    nobody reachable (35456 also targeted Tobias 35124, not a player). Jump when the escort ends
--    at the edge (target SELF, see 1); attack on landing (EFFECT_MOTION_TYPE 16 inform), turning
--    them aggressive (ESCORT_START reactState 0 left them passive).
--    ACI-531: path 3516700 has ONE point, and AC ends a one-point WP_START ~4 yd into the run
--    (pathfound MoveTo, every 4 yd smooth node informs ESCORT), so ESCORT_ENDED fired the jump
--    ~4 yd from the spawn, 32 yd short of the edge. The run is a MOVE_TO_POS instead: id 3 sets
--    the donor escort's react state (passive) and links 24 run -> 25 MOVE_TO_POS point 3516700
--    (the edge); id 4 jumps on that point's MOVEMENTINFORM (type 8 POINT, id 3516700), which
--    fires once, on arrival.
UPDATE smart_scripts SET link = 24, action_type = 8, action_param1 = 0, action_param2 = 0
 WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 3 AND action_type = 53;
UPDATE smart_scripts SET event_type = 34, event_param1 = 8, event_param2 = 3516700, event_param3 = 0, event_param4 = 0, target_type = 1
 WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 4;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id IN (24, 25);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35167, 0, 24, 25, 61, 0, 100, 0, 0, 0, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Alpha - Linked - Run (the donor escort ran) (ACI-531)'),
  (35167, 0, 25, 0, 61, 0, 100, 0, 0, 0, 0, 0, 69, 3516700, 0, 0, 0, 0, 0, 8, 0, 0, 0, -1718.06, 1490.52, 56.6453, 0, 'Worgen Alpha - Linked - Move to the roof edge, point 3516700 (was one-point escort 3516700) (ACI-531)'),
  (35456, 0, 24, 25, 61, 0, 100, 0, 0, 0, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Runt - Linked - Run (the donor escort ran) (ACI-531)'),
  (35456, 0, 25, 0, 61, 0, 100, 0, 0, 0, 0, 0, 69, 3516700, 0, 0, 0, 0, 0, 8, 0, 0, 0, -1718.06, 1490.52, 56.6453, 0, 'Worgen Runt - Linked - Move to the roof edge, point 3516700 (was one-point escort 3516700) (ACI-531)');
UPDATE smart_scripts SET link = 21, event_type = 34, event_param1 = 16, event_param2 = 0, event_param3 = 0, event_param4 = 0, target_type = 21, target_param1 = 70, target_param2 = 0
 WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 6;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 21;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35167, 0, 21, 0, 61, 0, 100, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Alpha - Linked - Aggressive (I-499)'),
  (35456, 0, 21, 0, 61, 0, 100, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Runt - Linked - Aggressive (I-499)');
