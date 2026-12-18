-- [I-499] Quest 14467 Alas, Gilneas! - telescope cinematic
--
-- Chain (ported by gen, server side already fires):
--   Greymane 36743 SAI REWARD_QUEST 14467 -> INVOKER_CAST 69258 "Forcecast Gilneas Telescope"
--   -> 69258 eff 1 FORCE_CAST 69257 "Gilneas Test Telescope"
--   -> 69257 eff 1 ACTIVATE_OBJECT on GO 197338 "Telescope" (type 13 CAMERA, Data1 = 167)
--   -> GameObject::Use CAMERA -> SMSG_TRIGGER_CINEMATIC 167
--
-- The client had no CinematicSequences 167 (3.3.5a stops below it), so the trigger was
-- dropped silently. Cata 4.3.4 authentic rows (whitemane-15595 DBFilesClient):
--   CinematicSequences 167 -> CinematicCamera 247 -> Cameras\FlyByGilneas_Telescope.mdx
--   camera model: v272 -> v264 by `zep model camera-downport`, shipped in PATCH-Z;
--   server copy data/Cameras/FlyByGilneas_Telescope.m2.
-- Origin is Cata map 654, which F-242 maps onto map 0 with offset 0: used as-is.
-- Music 23539 (MUS_GilneasDestructionOfDuskhaven) the two spells play is ported by gen
-- (npc_sounds domain, spell sounds) into [AUTO,F-242]_soundentries.sql.

DELETE FROM `cinematiccamera` WHERE `id` = 247;
INSERT INTO `cinematiccamera` SET
  `id` = 247,
  `model` = 'Cameras\\FlyByGilneas_Telescope.mdx',
  `sound_id` = 0,
  `origin_x` = -1585.1099853515625,
  `origin_y` = 2552.590087890625,
  `origin_z` = 127.38099670410156,
  `origin_facing` = 3.8397200107574463;

DELETE FROM `cinematicsequences` WHERE `id` = 167;
INSERT INTO `cinematicsequences` SET
  `id` = 167,
  `sound_id` = 0,
  `camera_1` = 247,
  `camera_2` = 0,
  `camera_3` = 0,
  `camera_4` = 0,
  `camera_5` = 0,
  `camera_6` = 0,
  `camera_7` = 0,
  `camera_8` = 0;
