-- ACI-550, quest 14218 "By Blood and Ash": Vehicle 470 = Rebel Cannon 35317 (only user). Cata row -> the stock
-- rooted-cannon aim set of Wintergrasp Tower Cannon vehicle 244 (51421 Fire Cannon's vehicle): flags
-- 0x473c9677 (rooted turret, not the driveable demolisher 158 set), pitch -30..60 deg (missile 582's floor;
-- downhill shots need the depression), turn/pitch speed, mouse-look and camera offsets, facing limits +-100 deg.
-- Impact marker radii from SotA cannon 160 (15 / 10, texture 15): 67278 Rebel Cannon Effect hits 15 yd.
-- Client + server: PATCH-Z parse build + worldserver restart.
UPDATE vehicle SET
  `flags` = 1195153015,
  `turn_speed` = 2.094,
  `pitch_speed` = 1.047,
  `pitch_min` = -0.5236,
  `pitch_max` = 1.047,
  `mouse_look_offset_pitch` = 0.610865,
  `camera_pitch_offset` = 0.296706,
  `facing_limit_right` = 1.745329,
  `facing_limit_left` = 1.745329,
  `camera_yaw_offset` = 0.069813,
  `mssl_trgt_arc_speed` = 2,
  `mssl_trgt_impact_radius_1` = 15,
  `mssl_trgt_impact_radius_2` = 10,
  `mssl_trgt_impact_tex_radius` = 15
WHERE id = 470;  -- was flags 0x47240657, pitch -0.6109..0.4363, pitch_speed 3.1416, mouse 0.349, cam pitch 0, yaw 0.1745, facing 1.658, arc 3, radii 6/0/6
