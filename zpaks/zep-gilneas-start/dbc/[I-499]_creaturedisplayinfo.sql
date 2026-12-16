-- I-499, quest 24438 "Exodus" (zz_[I-499]_exodus.sql): CreatureDisplayInfo 33315 = Stagecoach Carriage (38756, 43337); ObjectEffectPackage 495 is Cata-only -> 0.
-- Ported from the Whitemane 4.3.4 client DBC. Server and client both read it: PATCH-Z parse build +
-- worldserver restart.
DELETE FROM creaturedisplayinfo WHERE id = 33315;
INSERT INTO creaturedisplayinfo SET
  `id` = 33315,
  `model_id` = 3498,
  `sound_id` = 0,
  `extended_display_info_id` = 0,
  `creature_model_scale` = 1,
  `creature_model_alpha` = 255,
  `texture_variation_1` = '',
  `texture_variation_2` = '',
  `texture_variation_3` = '',
  `portrait_texture_name` = '',
  `blood_level` = 0,
  `blood_id` = 0,
  `npc_sound_id` = 0,
  `praticle_color_id` = 0,
  `creature_geoset_data` = 0,
  `obj_effect_package_id` = 0;

