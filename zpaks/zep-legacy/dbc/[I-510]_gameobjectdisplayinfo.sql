-- ACI-510: Explorers' League camp, Windbreak Canyon (Thousand Needles).
-- ExcavationBannerStand02 (green dwarven shield-banner) is a stock model in the
-- base MPQs with no GameObjectDisplayInfo row. The geo box is the M2's own
-- bounding box (header 0xA0). 10501/10502 are re-deleted by I-286; 10510 is free.
DELETE FROM `gameobjectdisplayinfo` WHERE `id` = 10510;
INSERT INTO `gameobjectdisplayinfo` SET
  `id` = 10510,
  `model_name` = 'World\\Generic\\Dwarf\\Passive Doodads\\ExcavationBannerStands\\ExcavationBannerStand02.mdx',
  `sound_1` = 0, `sound_2` = 0, `sound_3` = 0, `sound_4` = 0, `sound_5` = 0,
  `sound_6` = 0, `sound_7` = 0, `sound_8` = 0, `sound_9` = 0, `sound_10` = 0,
  `geo_box_min_x` = -0.364, `geo_box_min_y` = -1.063, `geo_box_min_z` = -0.278,
  `geo_box_max_x` = 0.439, `geo_box_max_y` = 1.054, `geo_box_max_z` = 4.136,
  `object_effect_package_id` = 0;
