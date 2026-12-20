-- I-499, quest 14386 "Leader of the Pack" (Gilneas, ACF-242): Lord Godfrey gives the Mastiff Whistle
-- 85106. Blown within 40 yd of Dark Ranger Thyala 36312 (Walden house, -1949.9 2701.2), Crowley's men
-- "let loose our attack mastiffs to take her down".
--
-- 68682 Call Attack Mastiffs = DUMMY on 36312 (server-side script) + SEND_EVENT 22388 + SUMMON one
-- Attack Mastiff 36409 (Cata SpellEffect identical). The donor handled event 22388 in C++, which is
-- gone (Neltharion has no event_scripts table, TDB 4.3.4 no row). So the whistle called ONE level-7
-- mastiff (213 hp), which died to Thyala at about 80 % of her health (Track A, 2026-12-18).
-- The pack is the second mastiff entry, 36405 Attack Mastiff: nothing in the donor spawns or summons
-- it, yet its donor SmartAI is built for exactly this (generator, zz_[AUTO,F-242]_65):
--   36405: OOC every 200 ms ATTACK_START 36312 within 100 yd; DATA_SET 1 1 -> despawn;
--          JUST_SUMMONED -> set home.
--   36312 Thyala: on death -> SET_DATA 1 1 on every 36409 and 36405 within 120 yd (the pack leaves),
--          KILLED_MONSTER 36312 for players within 50 yd (credit even when the dogs land the kill).
-- Built here: event 22388 summons five 36405 in an arc 16 yd from Thyala on the landward side (the
-- side the player walks in from; ground heights from `zep world terrain height`). They charge her
-- with the 36409 from the spell. TEMPSUMMON_TIMED_OR_DEAD_DESPAWN 2 min (runs only out of combat).
-- Repeat use is already limited by the donor condition (no 36409 within 40 yd) and the item's
-- 3 min cooldown.
--
-- Live: event_scripts reload live (`.reload event_scripts`); 36405 is an existing template.

DELETE FROM event_scripts WHERE id = 22388;
INSERT INTO event_scripts (`id`, `delay`, `command`, `datalong`, `datalong2`, `dataint`, `x`, `y`, `z`, `o`) VALUES
(22388, 0, 10, 36405, 120000, 0, -1950.72, 2685.21, 1.05, 1.519),
(22388, 0, 10, 36405, 120000, 0, -1941.56, 2687.54, 1.71, 2.119),
(22388, 0, 10, 36405, 120000, 0, -1935.31, 2694.63, 2.44, 2.719),
(22388, 0, 10, 36405, 120000, 0, -1934.15, 2704.02, 2.16, 3.319),
(22388, 0, 10, 36405, 120000, 0, -1938.50, 2712.42, 1.67, 3.919);

-- One pack at a time. The donor condition (no 36409 within 40 yd) lets a second blow through
-- once the lone spell mastiff has died while the 36405 pack still fights (Track A after the
-- 14:55 boot: second whistle allowed with five 36405 alive). Also refuse while any 36405 is near.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 17 AND SourceEntry = 68682 AND ConditionTypeOrReference = 29 AND ConditionValue1 = 36405;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(17, 0, 68682, 0, 0, 29, 0, 36405, 40, 0, 1, 0, 0, '', 'Mastiff Whistle - not while the 36405 pack is out (I-499)');

-- Re-engage rows (Track A after the 14:55 boot). Donor rows on both mastiffs are 0-2; these are 10-17.
-- Seen: (a) Thyala's Knockback 68683 throws a dog ~20 yd and it stood idle for the rest of the fight;
-- (b) the pack runs past the two invincible Forsaken Footsoldiers 36236 6-7 yd east of her
-- (SET_INVINCIBILITY_HP 100 %), aggroes them and fights them forever (temp dogs per arc point
-- 15:50 UTC: the three southern ones stopped 10-12 yd from Thyala on the footsoldiers).
-- SmartAI::AttackStart does not re-chase a victim the dog already has, threat keeps a dog on the
-- footsoldier that hits it, and the donor OOC row repeats only every 10 s.
--   10 -> 15 -> 11: in combat, victim 8-100 yd away, every 2-3 s: STOP_MOTION (stop + expire the
--                   top movement generator), COMBAT_STOP, ATTACK_START the closest living 36312.
--   12 -> 16:       out of combat every 2-3 s: STOP_MOTION, ATTACK_START 36312.
--   14 -> 17:       in combat every 2-3 s: +100000 threat on 36312, ATTACK_START 36312 (pulls a
--                   dog off a footsoldier; no-op while it already fights her).
--   (REACT_PASSIVE on summon was tried: the dogs crawled at ~0.04 yd/s and never engaged.)
DELETE FROM smart_scripts WHERE entryorguid IN (36405, 36409) AND source_type = 0 AND id BETWEEN 10 AND 17;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(36405, 0, 10, 15, 9, 0, 100, 0, 2000, 2000, 2000, 3000, 8, 100, 212, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - victim 8-100 yd away (knocked back) -> stop the stuck motion (I-499)'),
(36405, 0, 15, 11, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 27, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - drop the stale attack (I-499)'),
(36405, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - re-attack Dark Ranger Thyala (I-499)'),
(36405, 0, 12, 16, 1, 0, 100, 0, 2000, 3000, 2000, 3000, 0, 0, 212, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - OOC every 2-3 s -> stop any stuck motion (I-499)'),
(36405, 0, 16, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - attack Dark Ranger Thyala (I-499)'),
(36405, 0, 14, 17, 0, 0, 100, 0, 1000, 1000, 2000, 3000, 0, 0, 123, 100000, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - in combat every 2-3 s -> Thyala on top of the threat list (I-499)'),
(36405, 0, 17, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff - switch onto Dark Ranger Thyala (I-499)'),
(36409, 0, 10, 15, 9, 0, 100, 0, 2000, 2000, 2000, 3000, 8, 100, 212, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - victim 8-100 yd away (knocked back) -> stop the stuck motion (I-499)'),
(36409, 0, 15, 11, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 27, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - drop the stale attack (I-499)'),
(36409, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - re-attack Dark Ranger Thyala (I-499)'),
(36409, 0, 12, 16, 1, 0, 100, 0, 2000, 3000, 2000, 3000, 0, 0, 212, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - OOC every 2-3 s -> stop any stuck motion (I-499)'),
(36409, 0, 16, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - attack Dark Ranger Thyala (I-499)'),
(36409, 0, 14, 17, 0, 0, 100, 0, 1000, 1000, 2000, 3000, 0, 0, 123, 100000, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - in combat every 2-3 s -> Thyala on top of the threat list (I-499)'),
(36409, 0, 17, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 36312, 100, 0, 0, 0, 0, 0, 0, 'Attack Mastiff (whistle) - switch onto Dark Ranger Thyala (I-499)');

-- ACI-578 (2026-12-20) "Thyala is way too easy ... no need to use the dogs". Besides the F-080 stats
-- (generator `_f080.FULL_ROLL`: DamageModifier 0.75 -> 2.2, HealthModifier 2.2), her kit was the gap:
-- on aggro she turns combat movement off (donor row 4) and her only ranged attack, donor row 1 Shoot
-- 6660 (5-35 yd, ~10 dmg), repeats every 9-12 s. A caster stood at 28 yd and took two shots in a 34 s
-- fight (Track A, temp spawn on Shimmering Flats: lowest HP 92 %). Row 10 is the ranged-shooter
-- cadence: Shoot every 2.5-3.5 s while her victim is 5-30 yd away (outside melee, e.g. after
-- Knockback 68683 throws a melee player out). Donor rows 0/1 are untouched (generator owns them).
DELETE FROM smart_scripts WHERE entryorguid = 36312 AND source_type = 0 AND id = 10;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(36312, 0, 10, 0, 9, 0, 100, 0, 500, 1500, 2500, 3500, 5, 30, 11, 6660, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Dark Ranger Thyala - victim 5-30 yd away -> Shoot every 2.5-3.5 s (I-578)');
