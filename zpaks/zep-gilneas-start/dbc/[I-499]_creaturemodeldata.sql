-- I-499, quest 24438 "Exodus" (zz_[I-499]_exodus.sql): CreatureModelData 3498 = CREATURE\GILNEASSTAGECOACH\GILNEASSTAGECOACH_CARRIAGE.M2 (retroported v272 -> v264, mpq/source-assets).
-- Ported from the Whitemane 4.3.4 client DBC. Server and client both read it: PATCH-Z parse build +
-- worldserver restart.
DELETE FROM creaturemodeldata WHERE id = 3498;
INSERT INTO creaturemodeldata SET
  `id` = 3498,
  `flags` = 12288,
  `model_path` = 'CREATURE\\GILNEASSTAGECOACH\\GILNEASSTAGECOACH_CARRIAGE.M2',
  `size_class` = 0,
  `model_scale` = 1,
  `blood_id` = 3,
  `footprint_texture_id` = 4,
  `footprint_texture_length` = 18,
  `footprint_texture_width` = 12,
  `footprint_particle_scale` = 1,
  `foley_material_id` = 0,
  `footstep_shake_size` = 0,
  `death_thud_shake_size` = 0,
  `sound_data` = 0,
  `collision_width` = 0.6112,
  `collision_height` = 2.031,
  `mount_height` = 0,
  `geo_box_min_x` = -5.544091,
  `geo_box_min_y` = -2.194525,
  `geo_box_min_z` = -0.092193,
  `geo_box_max_x` = 1.058861,
  `geo_box_max_y` = 2.194525,
  `geo_box_max_z` = 5.149026,
  `world_effect_scale` = 1,
  `attached_effect_scale` = 1,
  `missile_collision_radius` = 0,
  `missile_collision_push` = 0,
  `missile_collision_raise` = 0;

