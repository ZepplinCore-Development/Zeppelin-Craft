-- [ACI-553] LightParams ported from Cata Classic (zep dbc edit light-port)
DELETE FROM `lightparams` WHERE `id` = 869;
INSERT INTO `lightparams` SET
  `id` = 869,
  `higlight_sky` = 1,
  `skybox_id` = 0,
  `cloud_type` = 0,
  `glow` = 0.69999998808,
  `water_shallow_alpha` = 0.5,
  `water_deep_alpha` = 1,
  `ocean_shallow_alpha` = 0.75,
  `ocean_deep_alpha` = 1;
