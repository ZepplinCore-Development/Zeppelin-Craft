-- ACI-495: UnitBlood row 5 = purple blood (void creatures). Spurts 90112-90115
-- ([I-495]_spellvisualeffectname.sql); ground decals BloodSplatPurple01-04 (zep-models).
-- Reached via UnitBloodLevels row 5 from CreatureModelData/CreatureDisplayInfo blood_id.

DELETE FROM unitblood WHERE id = 5;
INSERT INTO unitblood SET
    id = 5,
    combat_blood_spurt_front_1 = 90112,
    combat_blood_spurt_front_2 = 90113,
    combat_blood_spurt_back_1 = 90114,
    combat_blood_spurt_back_2 = 90115,
    ground_blood_1 = 'textures\\BloodSplats\\BloodSplatPurple01',
    ground_blood_2 = 'textures\\BloodSplats\\BloodSplatPurple02',
    ground_blood_3 = 'textures\\BloodSplats\\BloodSplatPurple03',
    ground_blood_4 = 'textures\\BloodSplats\\BloodSplatPurple04',
    ground_blood_5 = '';
