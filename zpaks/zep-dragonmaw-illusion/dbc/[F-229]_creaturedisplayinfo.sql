-- ACF-229: female Dragonmaw Illusion display on Spaceslam's female fel orc (model 900260).
-- The M2 hardcodes its skin, eyes and helmet textures (type 0), so no texture variations. Extra 900650
-- ([F-229]_creaturedisplayinfoextra.sql, can_equip 1) makes a morphed player wear her own helmet, shoulders
-- and cape on it. npc_sound_id copies the orc female display (1312 / 900572).
DELETE FROM creaturedisplayinfo WHERE id = 900650;
INSERT INTO creaturedisplayinfo SET
    id = 900650,
    model_id = 900260,
    sound_id = 0,
    extended_display_info_id = 900650,
    creature_model_scale = 1.0,
    creature_model_alpha = 255,
    texture_variation_1 = '',
    texture_variation_2 = '',
    texture_variation_3 = '',
    portrait_texture_name = '',
    blood_level = 1,
    blood_id = 0,
    npc_sound_id = 125,
    praticle_color_id = 0,
    creature_geoset_data = 0,
    obj_effect_package_id = 0;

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
