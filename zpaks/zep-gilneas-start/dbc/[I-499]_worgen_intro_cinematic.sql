-- [I-499] Worgen character-creation intro cinematic
--
-- Race 12 (Worgen) carried the stock 3.3.5a ChrRaces value cinematic_sequence_id = 61,
-- the NIGHT ELF flythrough (CinematicCamera 122, Cameras\FlybyNightElf.mdx, origin at
-- Teldrassil 10474,813). mod-worgoblin's [BASE,F-030]_chrraces.sql carries it forward.
-- The worgen now start in Gilneas on map 0, so the client flew the Teldrassil camera over
-- empty map-0 coordinates: a grey sky for the whole intro.
--
-- Cata 4.3.4 authentic chain (whitemane-15595 DBFilesClient):
--   ChrRaces 22 -> CinematicSequences 170 -> CinematicCamera 253
--   camera model  Cameras\FlyByWorgen.m2 (v272 -> v264 by `zep model camera-downport`,
--                 shipped in PATCH-Z; server copy in data/Cameras/FlyByWorgen.m2)
--   narration     SoundEntries 23105 -> Sound\CinematicVoices\WorgenNarration.mp3
--
-- Origin is Cata map 654, which the F-242 port maps onto map 0 with offset 0, so the
-- coordinates are used as-is. Replayed flight ends at (-1457.1, 1401.6, 38.4), ~6 yd from
-- the worgen playercreateinfo (-1451.5, 1403.4, 35.8), over Gilneas City throughout.

-- Narration: stock WotLK race-narration convention (as GoblinFlyByNarration 23106, I-280).
DELETE FROM `soundentries` WHERE `id` = 23105;
INSERT INTO `soundentries` SET
  `id` = 23105,
  `sound_type` = 31,
  `name` = 'WorgenFlyByNarration',
  `file_1` = 'WorgenNarration.mp3',
  `frequency_1` = 1,
  `base_dir` = 'Sound\\CinematicVoices',
  `volume` = 0.6899999976158142,
  `flags` = 0,
  `min_distance` = 8.0,
  `distance_cutoff` = 45.0,
  `eax_def` = 0,
  `advanced_id` = 0;

DELETE FROM `cinematiccamera` WHERE `id` = 253;
INSERT INTO `cinematiccamera` SET
  `id` = 253,
  `model` = 'Cameras\\FlyByWorgen.mdx',
  `sound_id` = 23105,
  `origin_x` = -1435.52001953125,
  `origin_y` = 1671.1300048828125,
  `origin_z` = 0.14964300394058228,
  `origin_facing` = 3.106689929962158;

DELETE FROM `cinematicsequences` WHERE `id` = 170;
INSERT INTO `cinematicsequences` SET
  `id` = 170,
  `sound_id` = 0,
  `camera_1` = 253,
  `camera_2` = 0,
  `camera_3` = 0,
  `camera_4` = 0,
  `camera_5` = 0,
  `camera_6` = 0,
  `camera_7` = 0,
  `camera_8` = 0;

-- Stock row: single consolidated UPDATE. Overrides mod-worgoblin [BASE,F-030]_chrraces.sql
-- (priority 40) from zep-gilneas-start (priority 371), which applies later.
UPDATE `chrraces` SET `cinematic_sequence_id` = 170 WHERE `id` = 12;
