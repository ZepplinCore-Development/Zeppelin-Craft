-- ACF-242: gangplank of the Gilnean ship at Rut'theran (GO 900983, sql/zz_[F-242]_rutheran_ship_crew.sql).
-- The model is built from stock ShipRamp01 by model_transforms.json.
DELETE FROM gameobjectdisplayinfo WHERE id = 10520;
INSERT INTO gameobjectdisplayinfo SET
  `id` = 10520,
  `model_name` = 'World\\Generic\\PassiveDoodads\\Ships\\ShipRamps\\ShipRamp01_Level.mdx',
  `geo_box_min_x` = -8.33,
  `geo_box_min_y` = -1.47,
  `geo_box_min_z` = -0.61,
  `geo_box_max_x` = 0.08,
  `geo_box_max_y` = 1.46,
  `geo_box_max_z` = 0.74;
