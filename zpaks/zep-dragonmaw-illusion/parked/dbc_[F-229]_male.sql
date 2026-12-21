-- ACF-229 male disguise (ACI-601), PARKED until tested. On ship split into the three [F-229] dbc files.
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

-- Display 900651: male Dragonmaw Illusion (replaces 900571 on creature 23130). npc_sound 62 = orc male (900571).
DELETE FROM creaturedisplayinfo WHERE id = 900651;
INSERT INTO creaturedisplayinfo SET
    id = 900651,
    model_id = 900261,
    sound_id = 0,
    extended_display_info_id = 900651,
    creature_model_scale = 1.0,
    creature_model_alpha = 255,
    texture_variation_1 = '',
    texture_variation_2 = '',
    texture_variation_3 = '',
    portrait_texture_name = '',
    blood_level = 1,
    blood_id = 0,
    npc_sound_id = 62,
    praticle_color_id = 0,
    creature_geoset_data = 0,
    obj_effect_package_id = 0;

-- Extra 900651: can_equip 1 so a morphed player wears her own helm (attachment 11, _OrM models), shoulders, cloak
-- and weapons; her body armour textures land on the composite, which this model never draws. Appearance fields =
-- the Sky Stalker's (14627). texture = its shipped HD bake, so an NPC on this display renders (blank = #132).
DELETE FROM creaturedisplayinfoextra WHERE id = 900651;
INSERT INTO creaturedisplayinfoextra SET
    id = 900651,
    race = 2,
    gender = 0,
    skin_color = 10,
    face_type = 0,
    hair_style = 1,
    hair_color = 4,
    facial_hair = 3,
    helm_id = 0,
    shoulders_id = 0,
    shirt_id = 0,
    chest_id = 0,
    belt_id = 0,
    legs_id = 0,
    boots_id = 0,
    wrists_id = 0,
    gloves_id = 0,
    tabard_id = 0,
    cape_id = 0,
    can_equip = 1,
    texture = 'CreatureDisplayExtra-14627_HD.blp';
