-- ACF-229: extra for the female fel orc display 900650, so a female Dragonmaw Illusion shows the player's own
-- helmet, shoulders and cape (the client gate is CanEquipItemsInThisForm: player + CreatureModelData.flags & 4 +
-- extra flags (can_equip) & 1).
-- race 2 / gender 1 = orc female: picks the helmet model suffix (_OrF; the model is the HD orc female rig) and the
-- HelmetGeosetVisData race bit. With can_equip the client composites the player's own skin, face and hair on
-- this race; the M2 draws only its hardcoded type-0 textures, so that composite is never seen.
-- texture: an NPC with this display (creature 900962) needs a shipped bake or the client crashes (#132), so it
-- names the orc female bake this zpak already ships for 900572. The M2 has no type-1 texture to draw it on.
DELETE FROM creaturedisplayinfoextra WHERE id = 900650;
INSERT INTO creaturedisplayinfoextra SET
    id = 900650,
    race = 2,
    gender = 1,
    skin_color = 0,
    face_type = 0,
    hair_style = 0,
    hair_color = 0,
    facial_hair = 0,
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
    texture = 'CreatureDisplayExtra-900572_HD.blp';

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
