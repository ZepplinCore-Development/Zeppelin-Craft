-- [I-499] 24904 The Battle for Gilneas City - the battle itself (ACI-544)
--
-- Before: Krennan Aranas 38553's gossip (530026, "Let us take back our city!") ran the generated
-- actionlist 3855300: fade to black, credit 38854, teleport beside Lorna 38611 at the cathedral
-- square. The donor never had a battle (Neltharion's Krennan line 1 reads "Currently, the script
-- does not exist."; Prince Liam 38218 / Gilnean Militia 38221 were unported C++ scripts).
--
-- Now: the gossip summons Prince Liam Greymane 38218 (battle entry, personal to the player, the
-- player is his summoner) beside the player. Liam gives the donor speech (lines 0-6), summons a
-- personal squad of 6 Gilnean Militia 382210 that follow the player, and leads the assault on
-- foot along waypoint_data 3821800 (48 points, navmesh-pathed legs <= 22 yd, smoothTransition 0):
--   Krennan's gate (-1395,1246) -> Merchant Square Forsaken Infantry (stop A pt 6, B pt 14)
--   -> down to the Vile Abomination field (stop C pt 21) -> Damaged Catapults (D pt 29)
--   -> Forsaken Crossbowmen (E pt 37) -> cathedral square beside Lorna 38611 (pt 48).
-- He is DEFENSIVE (fights what attacks him, path resumes after each fight from his last point),
-- invincible below 10 % health, +300 % damage (75169) with Cleave and Whirlwind 15577 (the squad has 75169 too: all
-- of them are level 10 against level 12-13 Forsaken, and the square holds ~45 of them), and waits (MOVEMENT_PAUSE) whenever no player is within 30 yd,
-- so a player who falls behind or dies is waited for. On reaching point 48 (WAYPOINT_REACHED 48,
-- WAYPOINT_ENDED as a backup; the list refuses a second start) he yells, King Genn Greymane 38470
-- yells line 2, Liam sends the player to Lorna, runs back down the street and is gone 15.5 s after
-- his yell: the showdown has its own Liam 38474, who dies there. Being near Sylvanas starts the showdown (zz_[I-544]_battle_showdown.sql), and that
-- pays credit 38854 to everyone in the square. The march pays none: the showdown starts only for
-- players without the credit, so a march credit would skip it.
-- Stall nets: Liam and the militia are 15 min timed summons.
--
-- Owners: Krennan 38553 rows 0 and 10 (row 0 in smartai_exclude; generated actionlist 3855300
-- stays as dead code), Liam 38218 all rows (donor speech-timer rows 0-8 in smartai_exclude), actionlists
-- 3821800/3821801, militia 382210 rows 10-11 + actionlists 3822100-3822103 + the
-- conditions that split row 0 (Genn's wave: non-player summoner) from rows 10-11 (player summoner),
-- waypoint_data 3821800, creature_text 38218 (the gen text scope misses extra_creatures).
-- The 38218 creature_template comes from the generator (profile extra_creatures + AI_NAME_PORTS).
--
-- Load: new template 38218 = worldserver restart. The rest reloads live:
-- `.reload smart_scripts`, `.reload conditions`, `.reload creature_text`, `.reload waypoint_data`.

-- ============================================================
-- 1. Krennan Aranas 38553: the gossip starts the battle instead of skipping it
-- ============================================================
-- PreferUnit summons need the event's invoker as the summoner, and a timed actionlist runs its
-- rows with no invoker unit (the summon is silently skipped), so the summon is a LINK of the
-- gossip row itself (id 10). 3855301 is deleted for good (an earlier draft of this file).
DELETE FROM smart_scripts WHERE (entryorguid = 38553 AND source_type = 0 AND id IN (0, 10))
                             OR (entryorguid = 3855301 AND source_type = 9);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(38553, 0, 0, 10, 62, 0, 100, 0, 530026, 0, 0, 0, 0, 0, 72, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Krennan Aranas - gossip "Let us take back our city!" - close gossip, start the battle (I-499)'),
(38553, 0, 10, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 38218, 3, 900000, 0, 0, 3, 7, 0, 0, 0, 0, 2, -2, 0, 0, 'Krennan Aranas - linked - summon Prince Liam Greymane (battle) beside the player (player = summoner, personal, 15 min)');

-- ============================================================
-- 2. Prince Liam Greymane 38218: speech, squad, march
-- ============================================================
-- Stop rows use MOVEMENTINFORM (34, type 2 = WAYPOINT_MOTION_TYPE, point, path), not
-- WAYPOINT_REACHED (108): AC raises 108 twice per node (SmartAI::MovementInform and
-- SmartAI::WaypointReached both process it), so every stop line played twice.
DELETE FROM smart_scripts WHERE (entryorguid = 38218 AND source_type = 0)
                             OR (entryorguid IN (3821800, 3821801) AND source_type = 9);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(38218, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 80, 3821800, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - summoned - speech, then lead the assault'),
(38218, 0, 1, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 42, 0, 10, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - summoned - never drops below 10 % health'),
(38218, 0, 17, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 75, 75169, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - summoned - +300 % damage (75169 Boon of the Loa, no visual; level 10 against the level 12-13 Forsaken)'),
(38218, 0, 18, 0, 0, 0, 100, 0, 3000, 5000, 5000, 7000, 0, 0, 11, 15284, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - in combat - Cleave'),
(38218, 0, 19, 0, 0, 0, 100, 0, 4000, 6000, 7000, 9000, 0, 0, 11, 15577, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - in combat - Whirlwind (weapon +200, 8 yd: clears the Forsaken packs he is mobbed by)'),
(38218, 0, 20, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 44, 1024, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - summoned - phase 1024 only (he inherits the summoner''s 1026 at Krennan and would fight the phase-2 Rampaging Worgen 34884 in Merchant Square)'),
(38218, 0, 21, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 235, 3000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 14 - hold 3 s'),
(38218, 0, 22, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 235, 6000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 21 - hold 6 s'),
(38218, 0, 23, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 235, 3000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 37 - hold 3 s'),
(38218, 0, 2, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 382210, 3, 900000, 0, 0, 3, 1, 0, 0, 0, 0, -2, -3, 0, 0, 'Prince Liam Greymane - summoned - Gilnean Militia for the player (personal)'),
(38218, 0, 3, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 382210, 3, 900000, 0, 0, 3, 1, 0, 0, 0, 0, 2, -3, 0, 0, 'Prince Liam Greymane - summoned - Gilnean Militia for the player (personal)'),
(38218, 0, 4, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 382210, 3, 900000, 0, 0, 3, 1, 0, 0, 0, 0, -3, 0, 0, 0, 'Prince Liam Greymane - summoned - Gilnean Militia for the player (personal)'),
(38218, 0, 5, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 382210, 3, 900000, 0, 0, 3, 1, 0, 0, 0, 0, 3, 0, 0, 0, 'Prince Liam Greymane - summoned - Gilnean Militia for the player (personal)'),
(38218, 0, 6, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 382210, 3, 900000, 0, 0, 3, 1, 0, 0, 0, 0, -1, -5, 0, 0, 'Prince Liam Greymane - summoned - Gilnean Militia for the player (personal)'),
(38218, 0, 7, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 12, 382210, 3, 900000, 0, 0, 3, 1, 0, 0, 0, 0, 1, -5, 0, 0, 'Prince Liam Greymane - summoned - Gilnean Militia for the player (personal)'),
(38218, 0, 8, 0, 102, 1, 100, 0, 1, 30, 5000, 2500, 2500, 0, 235, 3000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - no player within 30 yd - hold the march (phase 1: not while he leaves the square)'),
(38218, 0, 9, 0, 34, 0, 100, 0, 2, 6, 3821800, 0, 0, 0, 1, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 6 (Merchant Square) - "Attack!"'),
(38218, 0, 10, 21, 34, 0, 100, 0, 2, 14, 3821800, 0, 0, 0, 1, 12, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 14 - "Push them back!"'),
(38218, 0, 11, 12, 34, 0, 100, 0, 2, 21, 3821800, 0, 0, 0, 1, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 21 - abominations ahead'),
(38218, 0, 12, 22, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 1, 13, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 21 - whisper the player'),
(38218, 0, 13, 0, 34, 0, 100, 0, 2, 29, 3821800, 0, 0, 0, 1, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 29 (catapults) - battle cry'),
(38218, 0, 14, 23, 34, 0, 100, 0, 2, 37, 3821800, 0, 0, 0, 1, 11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - point 37 - "Crowley''s troops are up ahead!"'),
(38218, 0, 15, 0, 34, 0, 100, 0, 2, 48, 3821800, 0, 0, 0, 80, 3821801, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - last point (cathedral square) - victory'),
(38218, 0, 16, 0, 109, 0, 100, 0, 0, 3821800, 0, 0, 0, 0, 80, 3821801, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - path ended - victory (backup for row 15; refused while it runs)'),
-- 3821800: the speech (donor lines 0-6), then the march
(3821800, 9, 0, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - speech 0'),
(3821800, 9, 1, 0, 0, 0, 100, 0, 7000, 7000, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - speech 1'),
(3821800, 9, 2, 0, 0, 0, 100, 0, 8000, 8000, 0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - speech 2'),
(3821800, 9, 3, 0, 0, 0, 100, 0, 9000, 9000, 0, 0, 0, 0, 1, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - speech 3'),
(3821800, 9, 4, 0, 0, 0, 100, 0, 8000, 8000, 0, 0, 0, 0, 1, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - speech 4'),
(3821800, 9, 5, 0, 0, 0, 100, 0, 8000, 8000, 0, 0, 0, 0, 1, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - speech 5 "NEVER SURRENDER"'),
(3821800, 9, 6, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 0, 1, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "FOR GILNEAS!!!"'),
(3821800, 9, 7, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 0, 8, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - defensive: fights what attacks him, keeps marching'),
(3821800, 9, 8, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 211, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - keeps the script phase through every evade'),
(3821800, 9, 9, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - phase 1: row 8 holds the march for the player'),
(3821800, 9, 10, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 232, 3821800, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - lead the assault (waypoint_data 3821800, run)'),
-- 3821801: victory at the cathedral square
(3821801, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 22, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - phase 0: row 8 no longer stops him'),
(3821801, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 117, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - no evade (a passive creature evades home when its combat ends)'),
(3821801, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - passive: he no longer chases the Forsaken (a chase kept the rest of this list from the player)'),
(3821801, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 1, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "The square is ours!"'),
(3821801, 9, 4, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 19, 38470, 200, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - King Genn Greymane 38470 yells "Block their retreat, Liam!"'),
(3821801, 9, 5, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 0, 0, 1, 15, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - whisper the player to report to Lorna, before the showdown kills Liam 38474'),
(3821801, 9, 6, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 0, 0, 232, 3821801, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - runs off to block the retreat (waypoint_data 3821801)'),
(3821801, 9, 7, 0, 0, 0, 100, 0, 8500, 8500, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - despawn about 80 yd down the street, before Liam 38474 runs in (I-544)');

-- ============================================================
-- 3. Gilnean Militia 382210: Genn's wave vs Liam's squad
--    Row 0 (generated: JUST_SUMMONED -> escort 382210 to Sylvanas) only for a non-player
--    summoner (Genn 38470). Liam summons his squad with PreferUnit, so their summoner is the
--    player: rows 10-11 make them follow the player at one of four angles and stay up.
-- ============================================================
DELETE FROM smart_scripts WHERE (entryorguid = 382210 AND source_type = 0 AND id IN (10, 11, 12, 13))
                             OR (entryorguid BETWEEN 3822100 AND 3822103 AND source_type = 9);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(382210, 0, 10, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 87, 3822100, 3822101, 3822102, 3822103, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - summoned for a player (Liam''s squad) - follow the player'),
(382210, 0, 11, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 42, 0, 10, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - summoned for a player (Liam''s squad) - never drops below 10 % health'),
(382210, 0, 12, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 75, 75169, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - summoned for a player (Liam''s squad) - +300 % damage (75169)'),
(382210, 0, 13, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 44, 1024, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - summoned for a player (Liam''s squad) - phase 1024 only'),
(3822100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 29, 3, 45, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - follow the player (left front)'),
(3822101, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 29, 3, 135, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - follow the player (left rear)'),
(3822102, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 29, 3, 225, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - follow the player (right rear)'),
(3822103, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 29, 3, 315, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Militia - follow the player (right front)');

-- One battle per player at a time: the gossip option hides while a battle Liam is within 40 yd
-- (an earlier run's Liam still waiting at the start for that player). The quest-taken row on
-- this option (type 9) is generated; this row is ours.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 15 AND SourceGroup = 530026 AND SourceEntry = 0 AND ConditionTypeOrReference = 29 AND ConditionValue1 = 38218;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(15, 530026, 0, 0, 0, 29, 0, 38218, 40, 0, 1, 0, 0, '', 'Krennan Aranas gossip "Let us take back our city!" - no battle Liam within 40 yd (I-499)');

DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceEntry = 382210 AND SourceId = 0 AND SourceGroup IN (1, 11, 12, 13, 14);
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(22, 1, 382210, 0, 0, 31, 0, 4, 0, 0, 1, 0, 0, '', 'Gilnean Militia 382210 SAI id 0 (Genn''s wave escort) - summoner is not a player'),
(22, 11, 382210, 0, 0, 31, 0, 4, 0, 0, 0, 0, 0, '', 'Gilnean Militia 382210 SAI id 10 - summoner is a player (Liam''s squad)'),
(22, 12, 382210, 0, 0, 31, 0, 4, 0, 0, 0, 0, 0, '', 'Gilnean Militia 382210 SAI id 11 - summoner is a player (Liam''s squad)'),
(22, 13, 382210, 0, 0, 31, 0, 4, 0, 0, 0, 0, 0, '', 'Gilnean Militia 382210 SAI id 12 - summoner is a player (Liam''s squad)'),
(22, 14, 382210, 0, 0, 31, 0, 4, 0, 0, 0, 0, 0, '', 'Gilnean Militia 382210 SAI id 13 - summoner is a player (Liam''s squad)');

-- ============================================================
-- 4. Liam's route: waypoint_data 3821800 (run, navmesh-pathed legs; stops B/C/E pause 3/6/3 s)
-- ============================================================
DELETE FROM waypoint_data WHERE id IN (3821800, 3821801);
INSERT INTO waypoint_data (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`, `velocity`, `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES
(3821800, 1, -1401.80, 1263.24, 37.11, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 2, -1408.00, 1280.00, 36.56, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 3, -1415.00, 1295.20, 36.83, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 4, -1422.00, 1310.40, 36.83, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 5, -1429.00, 1325.60, 35.02, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 6, -1436.00, 1340.80, 35.50, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop A
(3821800, 7, -1441.07, 1353.87, 36.03, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 8, -1453.74, 1358.27, 35.96, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 9, -1466.40, 1362.67, 36.03, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 10, -1480.27, 1362.13, 36.03, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 11, -1495.74, 1362.13, 36.00, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 12, -1511.20, 1362.13, 36.01, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 13, -1526.67, 1362.13, 36.03, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 14, -1544.50, 1362.67, 36.03, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop B
(3821800, 15, -1555.62, 1349.34, 35.76, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 16, -1566.75, 1336.00, 35.50, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 17, -1577.87, 1322.67, 36.30, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 18, -1591.74, 1321.60, 26.36, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 19, -1604.80, 1321.07, 18.52, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 20, -1611.20, 1321.07, 19.85, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 21, -1621.33, 1320.27, 21.72, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop C
(3821800, 22, -1639.47, 1330.67, 20.38, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 23, -1654.93, 1337.00, 20.05, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 24, -1670.40, 1343.34, 21.21, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 25, -1685.87, 1349.67, 19.38, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 26, -1701.33, 1356.00, 19.05, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 27, -1715.89, 1369.00, 19.85, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 28, -1730.44, 1382.00, 20.33, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 29, -1745.00, 1395.00, 20.70, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop D
(3821800, 30, -1755.03, 1407.10, 20.01, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 31, -1765.07, 1419.20, 19.85, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 32, -1769.20, 1432.00, 20.57, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 33, -1773.33, 1444.80, 20.65, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 34, -1786.93, 1452.13, 19.70, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 35, -1797.60, 1457.60, 19.85, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 36, -1798.13, 1472.91, 20.35, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 37, -1798.40, 1487.70, 21.72, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop E
(3821800, 38, -1799.47, 1504.80, 19.85, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 39, -1794.93, 1516.27, 19.85, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 40, -1790.93, 1533.33, 21.18, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 41, -1768.53, 1541.69, 19.38, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 42, -1748.27, 1548.44, 18.69, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 43, -1728.00, 1555.20, 17.45, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop F
(3821800, 44, -1706.67, 1557.33, 18.51, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 45, -1692.93, 1559.60, 20.31, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 46, -1679.20, 1561.87, 21.72, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 47, -1672.00, 1568.00, 20.65, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821800, 48, -1664.00, 1578.67, 20.92, NULL, 0, 0, 0, 1, 0, 100, 0), -- stop end
-- 3821801: after the victory he leaves the way he came (points 47-41 of the march)
(3821801, 1, -1672.00, 1568.00, 20.65, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821801, 2, -1679.20, 1561.87, 21.72, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821801, 3, -1692.93, 1559.60, 20.31, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821801, 4, -1706.67, 1557.33, 18.51, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821801, 5, -1728.00, 1555.20, 17.45, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821801, 6, -1748.27, 1548.44, 18.69, NULL, 0, 0, 0, 1, 0, 100, 0),
(3821801, 7, -1768.53, 1541.69, 19.38, NULL, 0, 0, 0, 1, 0, 100, 0);

-- ============================================================
-- 5. Lines: Prince Liam Greymane 38218 (Neltharion creature_text, French/duplicate variants
--    dropped, lines 13-15 written for this route; sound 0, broadcast 0)
-- ============================================================
DELETE FROM creature_text WHERE CreatureID = 38218;
INSERT INTO creature_text (`CreatureID`, `GroupID`, `ID`, `Text`, `Type`, `Language`, `Probability`, `Emote`, `Duration`, `Sound`, `BroadcastTextId`, `TextRange`, `comment`) VALUES
(38218, 0, 0, 'The Forsaken think we''re weak. A broken people. They think we''ll roll over like a scared dog.', 14, 0, 100, 1, 0, 0, 0, 0, 'Prince Liam Greymane - speech 0'),
(38218, 1, 0, 'How wrong they are. We will fight them in the fields until the last trench collapses and the last cannon is silenced.', 14, 0, 100, 1, 0, 0, 0, 0, 'Prince Liam Greymane - speech 1'),
(38218, 2, 0, 'We will fight them on the streets until the last shot is fired. And when there''s no more ammunition, we''ll crush their skulls with the stones that pave our city.', 14, 0, 100, 1, 0, 0, 0, 0, 'Prince Liam Greymane - speech 2'),
(38218, 3, 0, 'We will fight them in the alleys, until our knuckles are skinned and bloody and our rapiers lay on the ground shattered.', 14, 0, 100, 1, 0, 0, 0, 0, 'Prince Liam Greymane - speech 3'),
(38218, 4, 0, 'And if we find ourselves surrounded and disarmed... wounded and without hope... we will lift our heads in defiance and spit in their faces.', 14, 0, 100, 1, 0, 0, 0, 0, 'Prince Liam Greymane - speech 4'),
(38218, 5, 0, 'But we will... NEVER SURRENDER!!!!!', 14, 0, 100, 5, 0, 0, 0, 0, 'Prince Liam Greymane - speech 5'),
(38218, 6, 0, 'FOR GILNEAS!!!', 14, 0, 100, 15, 0, 0, 0, 0, 'Prince Liam Greymane - charge'),
(38218, 7, 0, 'Attack!', 14, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - battle cry'),
(38218, 7, 1, 'Gilneas will prevail!', 14, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - battle cry'),
(38218, 7, 2, 'Gilneas will triumph!', 14, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - battle cry'),
(38218, 9, 0, 'Abominations are blocking the way towards the military district! This won''t be easy.', 14, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - abominations'),
(38218, 11, 0, 'Crowley''s troops are up ahead! Press on!', 14, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - crossbowmen'),
(38218, 12, 0, 'Push them back!', 14, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - Merchant Square'),
(38218, 13, 0, 'Stay with the militia, $N. Lift that rapier and keep them standing - they''ll keep you standing.', 42, 0, 100, 0, 0, 0, 0, 0, 'Prince Liam Greymane - whisper at the abominations'),
(38218, 14, 0, 'The square is ours! Push them back to the cathedral!', 14, 0, 100, 15, 0, 0, 0, 0, 'Prince Liam Greymane - victory'),
(38218, 15, 0, 'Well fought, $N. Report to Lorna - she holds the square.', 15, 0, 100, 1, 0, 0, 0, 0, 'Prince Liam Greymane - send the player to Lorna');
