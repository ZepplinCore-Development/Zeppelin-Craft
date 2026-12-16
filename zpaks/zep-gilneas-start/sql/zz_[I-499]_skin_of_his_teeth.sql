-- ACI-499 / quest 14154 "By the Skin of His Teeth": hold the Gilneas City Prison roof for 2 minutes.
-- The donor row (Crowley 35077 id 1, a dummy cast 98914) stood in for C++ and is dropped by
-- cli/data/gilneas/fixtures/smartai_exclude.json. Replacement: on accept Crowley remembers the
-- player, summons a per-player timer (935077) and hands it that player; 120 s later the timer
-- credits the event (SpecialFlags 2) and despawns. One timer per player, so overlapping players
-- never share a slot.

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

-- Crowley: ids 10-12 (donor ids 0, 2, 3 stay AUTO-owned)
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35077 AND id IN (10, 11, 12);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35077, 0, 10, 11, 19, 0, 100, 0, 14154, 0, 0, 0, 64, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Crowley - On quest 14154 accepted - Store invoker (I-499)'),
  (35077, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 12, 935077, 3, 125000, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Crowley - Linked - Summon prison roof timer (I-499)'),
  (35077, 0, 12, 0, 17, 0, 100, 0, 935077, 0, 0, 0, 100, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Crowley - On timer summoned - Send stored player to it (I-499)');

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 935077;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (935077, 0, 0, 0, 63, 0, 100, 0, 0, 0, 0, 0, 67, 1, 120000, 120000, 0, 0, 100, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - On created - Timed event 1 in 120 s (I-499)'),
  (935077, 0, 1, 2, 59, 0, 100, 0, 1, 0, 0, 0, 15, 14154, 0, 0, 0, 0, 0, 12, 1, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - On timed event 1 - Credit quest 14154 to stored player (I-499)'),
  (935077, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Linked - Despawn (I-499)'),
  (935077, 0, 3, 0, 60, 0, 100, 1, 0, 0, 0, 0, 12, 35188, 2, 30000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Prison Roof Timer - On start - Summon Worgen Runt (I-499)'),
  (935077, 0, 4, 0, 60, 0, 100, 1, 2000, 2000, 0, 0, 12, 35456, 2, 30000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Prison Roof Timer - 2 s - Summon Worgen Runt (I-499)'),
  (935077, 0, 5, 0, 60, 0, 100, 0, 7000, 7000, 10000, 10000, 88, 93507700, 93507702, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Prison Roof Timer - Every 10 s from 7 s - Random worgen wave (I-499)');

-- Worgen waves (I-499). Donor: its dev-range controller 3871204 ran these as actionlists
-- 1415400-1415402 (dropped by the generator's e < 1000000 filter, so 14154 had no attackers).
-- Same summons, renumbered under our timer. The worgen templates/SAI/path 3516700 come from
-- the generator (profile extra_creatures). Each wave lives 60 s (TIMED_OR_CORPSE_DESPAWN).
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (93507700, 93507701, 93507702);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (93507700, 9, 0, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35170, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1632.93, 1481.41, 71.31, 4.1, 'Roof wave A - Summon Worgen Alpha (I-499)'),
  (93507700, 9, 1, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35170, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1632.93, 1481.41, 71.31, 4.1, 'Roof wave A - Summon Worgen Alpha (I-499)'),
  (93507700, 9, 2, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35188, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave A - Summon Worgen Runt (I-499)'),
  (93507700, 9, 3, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35188, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave A - Summon Worgen Runt (I-499)'),
  (93507700, 9, 4, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35188, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave A - Summon Worgen Runt (I-499)'),
  (93507700, 9, 5, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35188, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave A - Summon Worgen Runt (I-499)'),
  (93507701, 9, 0, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35456, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave B - Summon Worgen Runt (I-499)'),
  (93507701, 9, 1, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35456, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave B - Summon Worgen Runt (I-499)'),
  (93507701, 9, 2, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35456, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave B - Summon Worgen Runt (I-499)'),
  (93507701, 9, 3, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35456, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave B - Summon Worgen Runt (I-499)'),
  (93507701, 9, 4, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35167, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1523.52, 55.91, 4.73, 'Roof wave B - Summon Worgen Alpha (I-499)'),
  (93507701, 9, 5, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35167, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1523.52, 55.91, 4.73, 'Roof wave B - Summon Worgen Alpha (I-499)'),
  (93507702, 9, 0, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35188, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave C - Summon Worgen Runt (I-499)'),
  (93507702, 9, 1, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35188, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1635.87, 1484.83, 71.83, 3.93, 'Roof wave C - Summon Worgen Runt (I-499)'),
  (93507702, 9, 2, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35456, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave C - Summon Worgen Runt (I-499)'),
  (93507702, 9, 3, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35456, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1526.52, 55.91, 4.73, 'Roof wave C - Summon Worgen Runt (I-499)'),
  (93507702, 9, 4, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35170, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1632.93, 1481.41, 71.31, 4.1, 'Roof wave C - Summon Worgen Alpha (I-499)'),
  (93507702, 9, 5, 0, 0, 0, 100, 0, 100, 100, 0, 0, 12, 35167, 2, 60000, 0, 0, 0, 8, 0, 0, 0, -1718.21, 1523.52, 55.91, 4.73, 'Roof wave C - Summon Worgen Alpha (I-499)');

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
UPDATE smart_scripts SET event_type = 58, event_param1 = 0, event_param2 = 3516700, event_param3 = 0, event_param4 = 0, target_type = 1
 WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 4;
UPDATE smart_scripts SET link = 21, event_type = 34, event_param1 = 16, event_param2 = 0, event_param3 = 0, event_param4 = 0, target_type = 21, target_param1 = 70, target_param2 = 0
 WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 6;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid IN (35167, 35456) AND id = 21;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35167, 0, 21, 0, 61, 0, 100, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Alpha - Linked - Aggressive (I-499)'),
  (35456, 0, 21, 0, 61, 0, 100, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Worgen Runt - Linked - Aggressive (I-499)');
