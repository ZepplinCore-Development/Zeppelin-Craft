-- ============================================================
-- AUTO-GENERATED FILE -- DO NOT EDIT BY HAND.
-- Produced by `zep goblin gen` (F-011 translation layer).
-- Any manual edit here is overwritten the next time gen runs.
--   * To change this output: edit the gen emitter or a fixture.
--   * For a one-off manual fix: add a separate zz_[I-xxx]_*.sql file
--     (it loads after these rows and overrides the ones it needs).
-- ============================================================

-- F-011 zonemusic (one file per table; rows carry final state)

-- 593 Zone-Kezan
DELETE FROM zonemusic WHERE id = 593;
INSERT INTO zonemusic SET
  `id` = 593,
  `name` = 'Zone-Kezan',
  `silence_min_day` = 180000,
  `silence_min_night` = 180000,
  `silence_max_day` = 300000,
  `silence_max_night` = 300000,
  `day_music` = 22254,
  `night_music` = 22254;

-- 814 Zone-FrazzlecrazMotherlode
DELETE FROM zonemusic WHERE id = 814;
INSERT INTO zonemusic SET
  `id` = 814,
  `name` = 'Zone-FrazzlecrazMotherlode',
  `silence_min_day` = 180000,
  `silence_min_night` = 180000,
  `silence_max_day` = 300000,
  `silence_max_night` = 300000,
  `day_music` = 22841,
  `night_music` = 22841;

-- 861 Zone-AzsharaGoblin
DELETE FROM zonemusic WHERE id = 861;
INSERT INTO zonemusic SET
  `id` = 861,
  `name` = 'Zone-AzsharaGoblin',
  `silence_min_day` = 180000,
  `silence_min_night` = 180000,
  `silence_max_day` = 300000,
  `silence_max_night` = 300000,
  `day_music` = 22970,
  `night_music` = 22970;

-- 866 Zone-SecretLab
DELETE FROM zonemusic WHERE id = 866;
INSERT INTO zonemusic SET
  `id` = 866,
  `name` = 'Zone-SecretLab',
  `silence_min_day` = 180000,
  `silence_min_night` = 180000,
  `silence_max_day` = 300000,
  `silence_max_night` = 300000,
  `day_music` = 22987,
  `night_music` = 22987;

