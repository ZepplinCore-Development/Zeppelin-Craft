-- [F-221] Dreadsteed of Xoroth (quest 7631): make the core ritual scripts (upstream 2026_12_05_01) work on our data.
-- mod-individual-progression (dungeon_dire_maul.sql) was written for the old event scripts and clashes with them in two places.

-- 1. The core script lights three database spawns that are hidden until their timer runs (negative spawntimesecs).
-- The module deletes them, so upstream's UPDATE found nothing. Positions are upstream's.
DELETE FROM `gameobject` WHERE `guid` IN (99785, 99786, 99787);
INSERT INTO `gameobject` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`, `orientation`, `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecs`, `animprogress`, `state`) VALUES
(99785, 179673, 429, 7, 1, -43.4643, 800.206, -29.5358, 0.698132, 0, 0, 0.34202, 0.939693, -900, 0, 1), -- Doomsday Candle
(99786, 179672, 429, 7, 1, -46.7888, 822.351, -29.5358, 5.427974, 0, 0, -0.414693, 0.909961, -900, 0, 1), -- Wheel of the Black March
(99787, 179674, 429, 7, 1, -26.4932, 814.841, -29.5358, 0.59341, 0, 0, 0.292371, 0.956305, -900, 0, 1); -- Bell of Dethmoora

-- 2. The glyphs (spell 23152) asked for a helper creature that only the old event script summoned. The core spell
-- script now checks that the ritual was finished.
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 17 AND `SourceGroup` = 0 AND `SourceEntry` = 23152 AND `ConditionTypeOrReference` = 29 AND `ConditionValue1` = 23837;

-- 3. The old event scripts stay out, also after a full rebuild that replays the module's file.
DELETE FROM `event_scripts` WHERE `id` IN (8420, 8428);
