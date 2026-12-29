-- ACI-569: 10521 = the crucible of Gilnid's room (Deadmines) that can tip and pour (`zep build crucible`).
DELETE FROM gameobjectdisplayinfo WHERE id = 10521;
INSERT INTO gameobjectdisplayinfo SET
  `id` = 10521,
  `model_name` = 'World\\Azeroth\\Deadmines\\PassiveDoodads\\GoblinMeltingPot\\Zep_Crucible.mdx',
  `geo_box_min_x` = -18,
  `geo_box_min_y` = -18,
  `geo_box_min_z` = -16,
  `geo_box_max_x` = 18,
  `geo_box_max_y` = 18,
  `geo_box_max_z` = 6;
