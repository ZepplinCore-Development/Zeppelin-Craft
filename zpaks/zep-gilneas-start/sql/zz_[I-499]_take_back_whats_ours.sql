-- I-499, quest 24646 "Take Back What's Ours" (Gilneas, ACF-242): Tobias Mistmantle 38051 sends the
-- player to the Woods' End Cabin, where ten Veteran Dark Rangers 38022 guard the Worn Coffer 201939
-- (Mysterious Artifact 85119). Blowing the Horn of Tal'doren 85120 (spell 71061) calls Tobias and his
-- Tal'doren Trackers to engage the rangers, so the player can loot the coffer.
--
-- 71061 is SEND_EVENT 23338 only (Cata SpellEffect too). The donor handled the event in C++, which is
-- gone (Neltharion has no event_scripts table, TDB 4.3.4 no row), so the horn did nothing and the
-- player met all ten rangers: SAI-invincible against NPCs, aggressive to players within 15 yd.
-- The rest of the scene is donor SmartAI, ported by the generator once 38027/38029 are in scope
-- (profile extra_creatures, zz_[AUTO,F-242]_10/12/65/70):
--   38027 Tal'doren Tracker / 38029 Tobias: JUST_SUMMONED -> invincible 100 %, aggressive;
--     OOC every 1 s ATTACK_START the closest 38022 within 5 yd. Tobias yells line 0 to his summoner
--     after 2 s (actionlist 3802900).
--   Worn Coffer 201939 looted -> SET_DATA 2 2 on Tobias -> yell line 1, SET_DATA 1 1 on every
--     tracker within 100 yd, all despawn after 4 s (3802901; 151111 = unported donor visual).
--   Horn condition (donor): no 38029 within 40 yd (one band per fight).
-- Built here:
--   1. event_scripts 23338: summon Tobias + 9 trackers, one 2 yd from each ranger spawn (on the
--      side away from the other rangers, so its closest 38022 is its own and inside the donor's
--      5 yd ATTACK_START range). Summoner = the player (Spell::EffectSendEvent source = caster),
--      TEMPSUMMON_TIMED_OR_DEAD_DESPAWN: the 5 min timer only runs out of combat.
--   2. The horn only works near the rangers (alive 38022 within 50 yd), else "You can't use that
--      here." (SPELL_FAILED_NOT_HERE 60); a horn blown elsewhere summoned the band at the cabin out
--      of the player's sight.
--   3. creature_text for 38029: the generator's text scope misses extra_creatures templates
--      (same gap as 38507 in zz_[I-499]_hunt_for_sylvanas.sql). Neltharion lines, sound 0.
--   4. One band at a time (13:55 boot test: a second horn stacked a second Tobias + 9 trackers):
--      the donor's "no 38029 within 40 yd of the caster" missed a Tobias at the coffer while the
--      player stood 40-55 yd out (still inside the 50 yd ranger gate) -> widened to 100 yd.
--   5. Every Tobias leaves: the coffer's SET_DATA 2 2 went to the CLOSEST 38029 only (target 19),
--      so a second Tobias stayed, invincible and in combat for good (TIMED_OR_DEAD summons only
--      count down out of combat). Coffer row -> target 11 CREATURE_DISTANCE (38029, maxDist 100
--      in target_param2). Plus a 3 min FORCE_DESPAWN on JUST_SUMMONED for Tobias and every
--      tracker (ids 5; donor ids 0-4 are frozen), so an unlooted scene always clears.
--   6. The band covers the retreat 12 s after "Fall back!" (donor 4 s): with 4 s the rangers turned on
--      a player still at the coffer, and a bot that left ~9 s after looting died on the way out
--      (14:55 boot test).
--
-- Live: conditions / creature_text reload live; event_scripts and the new 38027/38029
-- creature_template rows load at boot (.reload event_scripts drops rows whose creature the running
-- server does not know). `.reload smart_scripts` reaches new summons; the coffer GO keeps the rows it
-- booted with until a restart.

-- ============================================================
-- 1. Horn of Tal'doren event 23338: Tobias + trackers at the rangers
-- ============================================================
DELETE FROM event_scripts WHERE id = 23338;
INSERT INTO event_scripts (`id`, `delay`, `command`, `datalong`, `datalong2`, `dataint`, `x`, `y`, `z`, `o`) VALUES
(23338, 0, 10, 38029, 300000, 0, -2124.91, 1627.14, -41.65, 4.378),   -- Tobias, ranger by the coffer
(23338, 0, 10, 38027, 300000, 0, -2110.78, 1620.02, -42.54, 3.705),
(23338, 0, 10, 38027, 300000, 0, -2141.80, 1632.13, -41.97, 4.524),
(23338, 0, 10, 38027, 300000, 0, -2151.36, 1632.98, -41.80, 5.850),
(23338, 0, 10, 38027, 300000, 0, -2115.84, 1613.50, -42.84, 1.684),
(23338, 0, 10, 38027, 300000, 0, -2130.80, 1605.03, -43.00, 1.150),
(23338, 0, 10, 38027, 300000, 0, -2132.28, 1619.40, -42.56, 5.434),
(23338, 0, 10, 38027, 300000, 0, -2121.91, 1609.15, -43.00, 2.331),
(23338, 0, 10, 38027, 300000, 0, -2141.59, 1620.75, -42.92, 0.158),
(23338, 0, 10, 38027, 300000, 0, -2127.83, 1613.03, -43.00, 2.044);

-- ============================================================
-- 2. Horn usable only at the cabin
-- ============================================================
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 17 AND SourceEntry = 71061 AND ConditionTypeOrReference = 29 AND ConditionValue1 = 38022;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(17, 0, 71061, 0, 0, 29, 0, 38022, 50, 0, 0, 60, 0, '', 'Horn of Tal''doren - only near the Veteran Dark Rangers (I-499)');

-- ============================================================
-- 3. Tobias Mistmantle 38029 lines (Neltharion creature_text; sound 0, broadcast 0)
-- ============================================================
DELETE FROM creature_text WHERE CreatureID = 38029;
INSERT INTO creature_text (`CreatureID`, `GroupID`, `ID`, `Text`, `Type`, `Language`, `Probability`, `Emote`, `Duration`, `Sound`, `BroadcastTextId`, `TextRange`, `comment`) VALUES
(38029, 0, 0, 'Keep them occupied, my brothers! Allow $n to retrieve the scythe!', 14, 0, 100, 0, 0, 0, 0, 0, 'Tobias Mistmantle - 24646 horn'),
(38029, 1, 0, 'Fall back! Retreat into the woods!', 14, 0, 100, 0, 0, 0, 0, 0, 'Tobias Mistmantle - 24646 coffer looted');

-- ============================================================
-- 4. One band at a time: no Tobias within 100 yd of the horn (donor row emitted with 40)
-- ============================================================
UPDATE conditions SET ConditionValue2 = 100, Comment = 'Horn of Tal''doren - no Tobias 38029 within 100 yd (one band at a time, I-499)'
WHERE SourceTypeOrReferenceId = 17 AND SourceGroup = 0 AND SourceEntry = 71061 AND ConditionTypeOrReference = 29 AND ConditionValue1 = 38029;

-- ============================================================
-- 5. Every Tobias leaves on "Fall back!", and the whole band after 3 min
-- ============================================================
UPDATE smart_scripts SET target_type = 11, target_param1 = 38029, target_param2 = 100, target_param3 = 0
WHERE entryorguid = 201939 AND source_type = 1 AND id = 0;

DELETE FROM smart_scripts WHERE entryorguid IN (38027, 38029) AND source_type = 0 AND id = 5;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (38027, 0, 5, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 41, 180000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Tal''doren Tracker - just summoned: despawn after 3 min (I-499)'),
  (38029, 0, 5, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 41, 180000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Tobias Mistmantle - just summoned: despawn after 3 min (I-499)');

-- ============================================================
-- 6. "Fall back!": the band holds the rangers 12 s (donor 4 s) so the player can get out
-- ============================================================
UPDATE smart_scripts SET action_param1 = 12000 WHERE entryorguid = 38027 AND source_type = 0 AND id = 4 AND action_type = 41;
UPDATE smart_scripts SET action_param1 = 12000 WHERE entryorguid = 3802901 AND source_type = 9 AND id = 3 AND action_type = 41;
