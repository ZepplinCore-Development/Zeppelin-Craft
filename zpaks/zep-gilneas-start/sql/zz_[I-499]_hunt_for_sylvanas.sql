-- I-499, quest 24902 "The Hunt For Sylvanas" (Gilneas City, ACF-242): Lorna Crowley 38611 sends
-- the player after Tobias Mistmantle 38507, who sneaks through the Cathedral District to the
-- pool by Light's Dawn Cathedral. The player hides in the water and overhears Sylvanas 38530,
-- General Warhowl 38533 and High Executor Crenshaw 38537. Credit = 38530 x1, paid by Tobias.
--
-- The donor scene is SmartAI (no C++; Neltharion gilneas.cpp has nothing for it), and most of
-- it is already ported by the generator (zz_[AUTO,F-242]_65_smart_scripts.sql):
--   Tobias 38507: JUST_SUMMONED -> lines + escort 3850700 -> 3850701 -> 3850702 (jumps, the
--     Forsaken General 38617 yell, "Quick, hide in the water!", jumps into the pool);
--     DATA_SET 1 -> KILL_CREDIT 38530 to his summoner, strip root 42716 + swim 37744, despawn.
--   Trigger 75137 (in the pool, LOS 8 yd, conditions 22): player beside Tobias (not in the
--     water dropped for the first arrival, 3b) -> SET_DATA 2 on Tobias, Fade to Black 89147, teleport into the pool, root, swim.
--   Sylvanas/Warhowl/Crenshaw: walk in, the conversation (actionlist 3853000), walk out.
-- What did not come across, and is built here:
--   * Lorna's accept cast server-only 151189 (despawn the caller's old Tobias) and 151190
--     (summon Tobias); Tobias's DATA_SET 2 cast server-only 151191 (summon the three actors).
--     The donor spell_dbc has only their attribute words, so the generator dropped all three
--     rows and Lorna kept no AIName. Replaced by SAI summons:
--       - Lorna ACCEPTED_QUEST 24902 -> SUMMON_CREATURE 38507 with flags PreferUnit|PersonalSpawn
--         (3): the PLAYER is the summoner, so Tobias's target 23 (talk, credit, aura strip) is
--         the player, and only that player sees him. Target 7 + offset, because the target-8
--         (POSITION) branch of SMART_ACTION_SUMMON_CREATURE ignores PersonalSpawn.
--       - Tobias DATA_SET 2 2 -> summon the three actors at the cathedral door, where their
--         exit paths (3853000/3853300/3853700) end. Summoner = Tobias (as the donor's 151191);
--         they are not personal (anyone in phase 2048 there sees the scene).
--     151189's clean-up is not reproduced: Tobias is a 10 min timed summon.
--   * creature_text for 38507/38530/38533/38537: the generator's text scope (spawns + summon
--     closure) misses the extra_creatures templates. Lines from Neltharion (typos fixed);
--     Sound 0 (the Cata VO SoundEntries 20492-20495/22620-22622/20917-20918 are not in our
--     DBC), BroadcastTextId 0. Tobias's "Follow Tobias..." prompt (donor type 41 boss emote,
--     heard by everyone near) is a boss whisper (42) to the player.
--   * Sylvanas's final SET_DATA 1 on Tobias uses target 11 CREATURE_DISTANCE (38507, 45, 0) =
--     (entry, maxDist, livingState) in AC: correct as generated, left alone. (Target 9
--     CREATURE_RANGE is the one with min/max.)
--
-- Live: creature_text and smart_scripts reload live (`.reload creature_text`,
-- `.reload smart_scripts`). Lorna's AIName (creature_template) needs a worldserver restart.
-- Paths are the ported `waypoints` rows (SmartWaypointMgr, read at boot).

-- ============================================================
-- 1. Lorna Crowley 38611: SmartAI, summon Tobias for the accepting player
-- ============================================================
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 38611;

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 38611;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(38611, 0, 0, 0, 19, 0, 100, 0, 24902, 0, 0, 0, 12, 38507, 3, 600000, 0, 0, 3, 7, 0, 0, 0, 0, 1.5, 2.5, 0, 0, 'Lorna Crowley - On Quest 24902 Accepted - Summon Tobias Mistmantle (player = summoner, personal, 10 min)');

-- ============================================================
-- 1b. Lorna Crowley 38611: Genn's charge (after 24904)
--    24904 is a battle skip (Krennan 3855300: fade, credit, teleport beside Lorna). King Genn
--    Greymane 38470 (phase 1024) waits for DATA_SET 0 1 to run to Sylvanas 38469, leap beside
--    her and yell (generated rows 1/28-30). The donor never sent it. Lorna stands 11 yd from
--    the landing point and is never in combat, so she sends it:
--    OOC_LOS (any hostility, 30 yd, players only, 60 s cooldown) -> SET_DATA 0 1 on the
--    closest live 38470 within 150 yd. Conditions 22/2/38611: the player has 24904 complete
--    (else group 1: rewarded; else group 2: in progress, ACI-544) AND is in phase 1024 (type 26).
--    ACI-544: Genn's leap now starts Sylvanas's showdown, which ends with credit 38854 to the
--    players in the square (zz_[I-544]_battle_showdown.sql), so a player who reaches the square
--    without Prince Liam's march (e.g. on a Damaged Catapult) gets the scene and the credit.
--    A catapult passenger gets the LOS event too: Vehicle::RelocatePassengers moves each
--    passenger through UpdatePosition, and conditions are checked before the cooldown starts. Genn's reset is his id 31 in
--    zz_[I-499]_genn_jump.sql. Not triggered from Krennan (his cell stops updating once the
--    player is teleported away) or from Sylvanas (hostile, engaged as soon as the player nears).
-- ============================================================
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 38611 AND id = 1;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(38611, 0, 1, 0, 10, 0, 100, 0, 2, 30, 60000, 60000, 1, 45, 0, 1, 0, 0, 0, 0, 19, 38470, 150, 0, 0, 0, 0, 0, 0, 'Lorna Crowley - player after 24904 in sight: start King Genn Greymane''s charge at Sylvanas');

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 2 AND SourceEntry = 38611 AND SourceId = 0;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(22, 2, 38611, 0, 0, 28, 0, 24904, 0, 0, 0, 0, 0, '', 'Lorna 38611 SAI id 1 - invoker has 24904 complete'),
(22, 2, 38611, 0, 0, 26, 0, 1024, 0, 0, 0, 0, 0, '', 'Lorna 38611 SAI id 1 - invoker in phase 1024'),
(22, 2, 38611, 0, 1, 8, 0, 24904, 0, 0, 0, 0, 0, '', 'Lorna 38611 SAI id 1 - or invoker has 24904 rewarded'),
(22, 2, 38611, 0, 1, 26, 0, 1024, 0, 0, 0, 0, 0, '', 'Lorna 38611 SAI id 1 - invoker in phase 1024'),
(22, 2, 38611, 0, 2, 9, 0, 24904, 0, 0, 0, 0, 0, '', 'Lorna 38611 SAI id 1 - or invoker has 24904 in progress (ACI-544: the showdown gives the credit)'),
(22, 2, 38611, 0, 2, 26, 0, 1024, 0, 0, 0, 0, 0, '', 'Lorna 38611 SAI id 1 - invoker in phase 1024');

-- ============================================================
-- 2. Tobias Mistmantle 38507: DATA_SET 2 (from trigger 75137) -> summon the actors
-- ============================================================
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 38507 AND id IN (11, 12, 13);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(38507, 0, 11, 12, 38, 0, 100, 1, 2, 2, 0, 0, 12, 38530, 3, 300000, 0, 0, 0, 8, 0, 0, 0, 0, -1570.88, 1546.15, 29.2, 3.8, 'Tobias Mistmantle - On Data 2 Set - Summon Lady Sylvanas Windrunner (was 151191)'),
(38507, 0, 12, 13, 61, 0, 100, 0, 0, 0, 0, 0, 12, 38533, 3, 300000, 0, 0, 0, 8, 0, 0, 0, 0, -1568.6, 1548.2, 29.2, 3.8, 'Tobias Mistmantle - Linked - Summon General Warhowl'),
(38507, 0, 13, 0, 61, 0, 100, 0, 0, 0, 0, 0, 12, 38537, 3, 300000, 0, 0, 0, 8, 0, 0, 0, 0, -1569.5, 1543.6, 29.2, 3.8, 'Tobias Mistmantle - Linked - Summon High Executor Crenshaw');

-- ============================================================
-- 3. Sylvanas's conversation -> Tobias: no change. Actionlist 3853000 row 11 targets
--    11 CREATURE_DISTANCE = (entry, maxDist, livingState) in AC: the generated (38507, 45, 0)
--    is already right. (An earlier draft swapped it to (38507, 0, 45) = 0 yd; reverted.)
-- ============================================================

-- ============================================================
-- 3b. Trigger 75137 first-arrival row: drop "not in water" (conditions 22/1/75137, type 40)
--    The trigger sits in the pool at z 23.25; the pool rim (z 29.2) blocks its LOS to a player
--    standing on the edge, so OOC_LOS only fires once the player is over the water - and once
--    he is IN it, "not in water" failed forever (bot stood 6 min at the rim, nothing). The
--    missing root 42716 already stops a repeat. Row 2 (re-hide, Warhowl present) keeps it.
-- ============================================================
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 1 AND SourceEntry = 75137
  AND SourceId = 0 AND ConditionTypeOrReference = 40;

-- ============================================================
-- 4. Lines (Neltharion creature_text; sound 0, broadcast 0)
-- ============================================================
DELETE FROM creature_text WHERE CreatureID IN (38507, 38530, 38533, 38537);
INSERT INTO creature_text (`CreatureID`, `GroupID`, `ID`, `Text`, `Type`, `Language`, `Probability`, `Emote`, `Duration`, `Sound`, `BroadcastTextId`, `TextRange`, `comment`) VALUES
(38507, 0, 0, 'Follow Tobias Mistmantle into the Cathedral District.', 42, 0, 100, 0, 0, 0, 0, 0, 'Tobias Mistmantle - 24902 prompt'),
(38507, 1, 0, 'Let us go at once. We will track Sylvanas down. For Gilneas!', 12, 0, 100, 1, 0, 0, 0, 0, 'Tobias Mistmantle - 24902 start'),
(38507, 2, 0, 'Let''s do our best not to be seen, $N.', 12, 0, 100, 1, 0, 0, 0, 0, 'Tobias Mistmantle - 24902 sneak'),
(38507, 3, 0, 'Did you hear that, $n? Sylvanas is headed to the cathedral. Let''s hurry!', 12, 0, 100, 1, 0, 0, 0, 0, 'Tobias Mistmantle - 24902 after the general'),
(38507, 4, 0, 'Quick, hide in the water!', 12, 0, 100, 1, 0, 0, 0, 0, 'Tobias Mistmantle - 24902 at the pool'),
(38530, 0, 0, 'You can assure Garrosh that this is a minor setback. Our victory in Gilneas will be absolute.', 12, 0, 100, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - 24902'),
(38530, 1, 0, 'You''d do well to watch your tone, General. Neither you nor Garrosh have anything to worry about. We''ve ceased all production of the Plague, as he ordered. We''d never deploy it without his permission.', 12, 0, 100, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - 24902'),
(38530, 2, 0, 'Go with honor, General.', 12, 0, 100, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - 24902'),
(38530, 3, 0, 'What kind of question is that? Of course we''re deploying the Plague as planned! Let the Gilneans enjoy their small victory. Not even their bones will remain by tomorrow.', 12, 0, 100, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - 24902'),
(38533, 0, 0, 'It appears you''re losing control of Gilneas, Sylvanas. Garrosh fears he''s going to have to carry out this invasion himself.', 12, 0, 100, 0, 0, 0, 0, 0, 'General Warhowl - 24902'),
(38533, 1, 0, 'You sound very confident, your Majesty. I sincerely hope you do not plan to use the Plague. Garrosh has explicitly forbidden it.', 12, 0, 100, 0, 0, 0, 0, 0, 'General Warhowl - 24902'),
(38533, 2, 0, 'I will deliver my report to our leader, then. By your leave, my lady.', 12, 0, 100, 0, 0, 0, 0, 0, 'General Warhowl - 24902'),
(38537, 0, 0, 'My lady! Should I order my men to stop the deployment of the Plague? Or are we to continue as planned?', 12, 0, 100, 0, 0, 0, 0, 0, 'High Executor Crenshaw - 24902'),
(38537, 1, 0, 'As you wish!', 12, 0, 100, 0, 0, 0, 0, 0, 'High Executor Crenshaw - 24902');

-- ============================================================
-- 5. Actor paths: one-point `waypoints` paths never move in the cathedral (ACI-547, 2026-12-19)
--    User report: Sylvanas spoke but was never seen. She is summoned at the cathedral door
--    (-1570.88, 1546.15) and her walk-in path 38530 has ONE point, her mark among the pews.
--    SmartAI::StartPath sends a 2-entry spline (own position + 1 point) through
--    EscortMovementGenerator's "simple case" init.MoveTo(.., generatePath = true); the
--    cathedral floor gives no usable mmap path, the spline ends where it starts, ESCORT_REACHED 1
--    fires at once and she ran the whole conversation (3853000) from the door, 44 yd away and
--    behind the walls of the pool (F-219 2026-12-19: temp 38530 at the door stood at
--    (-1574.05, 1543.70) talking; Track A run 4 also first saw her at the door).
--    Warhowl 38533 and Crenshaw 38537 walk in because their paths have 2 points: 3+ spline
--    entries go through MovebyPath, straight legs with no pathfinding.
--    The exit paths 3853000/3853300/3853700 (one point, the door) had the same fault: each
--    actor "arrived" at once and vanished on the spot (SET_VISIBILITY 0 + despawn).
--    Fix: a second point 0.5 yd beyond the first along the walk, so every path is a straight
--    multi-point spline. Point 1 (the one the ESCORT_REACHED rows key on) is unchanged.
--    The other one-point ported paths (34981, 35118, 35907, 36461, 382210, 3529200, 3847000)
--    path fine outdoors and are left alone.
--    `waypoints` (SmartWaypointMgr) has no reload: live after a worldserver restart.
-- ============================================================
DELETE FROM waypoints WHERE entry IN (38530, 3853000, 3853300, 3853700);
INSERT INTO waypoints (`entry`, `pointid`, `position_x`, `position_y`, `position_z`, `orientation`, `delay`, `point_comment`) VALUES
  (38530, 1, -1605.52, 1519.36, 29.24, NULL, 0, 'I-499 24902 Sylvanas mark (donor point)'),
  (38530, 2, -1605.92, 1519.05, 29.24, NULL, 0, 'I-499 24902 0.5 yd on: 2+ points = straight legs'),
  (3853000, 1, -1570.88, 1546.15, 29.2, NULL, 0, 'I-499 24902 Sylvanas exit, door (donor point)'),
  (3853000, 2, -1570.49, 1546.46, 29.2, NULL, 0, 'I-499 24902 0.5 yd on: 2+ points = straight legs'),
  (3853300, 1, -1570.88, 1546.15, 29.2, NULL, 0, 'I-499 24902 Warhowl exit, door (donor point)'),
  (3853300, 2, -1570.49, 1546.46, 29.2, NULL, 0, 'I-499 24902 0.5 yd on: 2+ points = straight legs'),
  (3853700, 1, -1570.88, 1546.15, 29.2, NULL, 0, 'I-499 24902 Crenshaw exit, door (donor point)'),
  (3853700, 2, -1570.49, 1546.46, 29.2, NULL, 0, 'I-499 24902 0.5 yd on: 2+ points = straight legs');
