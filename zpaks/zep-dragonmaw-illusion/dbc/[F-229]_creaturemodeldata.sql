-- ACF-229: female fel orc model for the female Dragonmaw Illusion (display 900650).
-- Spaceslam's FelOrcFemale (valsan-azerty-boi/WotLK3.3.5_New_HD_Patch_2025, branch ft/2.0.7), shipped in this
-- zpak under a Zep name so the stock mesh-only model 2298 (Character\FelOrc\Female\FelOrcFemale) stays stock.
-- Flags/footprints copy 2298; sound and collision copy the orc female (52): 2298's sound row 2284 is empty.
-- Geo box = the M2's own bounding box.
DELETE FROM creaturemodeldata WHERE id = 900260;
INSERT INTO creaturemodeldata SET
    id = 900260,
    flags = 4,
    model_path = 'Character\\FelOrc\\Female\\ZepFelOrcFemale.mdx',
    size_class = 1,
    model_scale = 1.0,
    blood_id = 1,
    footprint_texture_id = 1,
    footprint_texture_length = 12.0,
    footprint_texture_width = 11.0,
    footprint_particle_scale = 1.0,
    foley_material_id = 0,
    footstep_shake_size = 0,
    death_thud_shake_size = 0,
    sound_data = 52,
    collision_width = 0.4722,
    collision_height = 2.051,
    mount_height = 0.0,
    geo_box_min_x = -0.290247,
    geo_box_min_y = -0.452837,
    geo_box_min_z = -0.004490,
    geo_box_max_x = 0.248433,
    geo_box_max_y = 0.452836,
    geo_box_max_z = 2.084052,
    world_effect_scale = 1.0,
    attached_effect_scale = 1.0,
    missile_collision_radius = 0.0,
    missile_collision_push = 0.0,
    missile_collision_raise = 0.0;

-- ACF-229 / ACI-601: male Dragonmaw Illusion model.
-- Model 900261: the HD orc male (zep-hd-curated ORCMALE.M2) copied as ZepDragonmawOrcMale with the Dragonmaw Sky
-- Stalker look (stock display 21543, extra 14627: red orc skin 10, Dragonmaw mail, tabard 43950) hardcoded:
-- skin = its HD bake, skin extra = OrcMaleSkin00_101_Extra, hair = Hair00_04, outfit geosets fixed
-- (model_transforms recipe). Row copies stock orc male model 51 apart from the path.
DELETE FROM creaturemodeldata WHERE id = 900261;
INSERT INTO creaturemodeldata SET
    id = 900261,
    flags = 2052,
    model_path = 'Character\\Orc\\Male\\ZepDragonmawOrcMale.mdx',
    size_class = 1,
    model_scale = 1.0,
    blood_id = 1,
    footprint_texture_id = 1,
    footprint_texture_length = 14.0,
    footprint_texture_width = 14.0,
    footprint_particle_scale = 1.0,
    foley_material_id = 0,
    footstep_shake_size = 0,
    death_thud_shake_size = 0,
    sound_data = 51,
    collision_width = 0.6111,
    collision_height = 2.031,
    mount_height = 1.117047,
    geo_box_min_x = -0.725006,
    geo_box_min_y = -0.874448,
    geo_box_min_z = -0.006954,
    geo_box_max_x = 0.744109,
    geo_box_max_y = 0.853355,
    geo_box_max_z = 2.360109,
    world_effect_scale = 1.0,
    attached_effect_scale = 1.0,
    missile_collision_radius = 0.0,
    missile_collision_push = 0.0,
    missile_collision_raise = 0.0;
