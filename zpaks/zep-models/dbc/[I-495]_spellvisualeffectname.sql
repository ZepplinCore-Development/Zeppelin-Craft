-- ACI-495: purple combat blood spurts (UnitBlood row 5). Same slots as the green set
-- 183/184/535/537; the models are recipe-built in zep-models (model_transforms.json).

DELETE FROM spellvisualeffectname WHERE id IN (90112, 90113, 90114, 90115);
INSERT INTO spellvisualeffectname (id, name, file_name, area_effect_size, scale, min_allowed_scale, max_allowed_scale) VALUES
    (90112, 'Combat Blood Spurt Front Small Purple (I-495)', 'Particles\\BloodSpurts\\BloodSpurtPurple.mdl', 1.0, 1.0, 0.01, 100.0),
    (90113, 'Combat Blood Spurt Front Large Purple (I-495)', 'Particles\\BloodSpurts\\BloodSpurtPurpleLarge.mdl', 1.0, 1.0, 0.01, 100.0),
    (90114, 'Combat Blood Spurt Back Small Purple (I-495)', 'Particles\\BloodSpurts\\BloodSpurtPurple.mdx', 1.0, 1.0, 0.01, 100.0),
    (90115, 'Combat Blood Spurt Back Large Purple (I-495)', 'Particles\\BloodSpurts\\BloodSpurtPurpleLarge.mdx', 1.0, 1.0, 0.01, 100.0);
