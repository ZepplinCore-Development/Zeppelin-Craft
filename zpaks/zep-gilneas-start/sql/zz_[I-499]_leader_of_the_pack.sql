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
