-- ACI-495: voidwalkers bleed purple. Model 162 (Creature\VoidWalker\VoidWalker.mdx) was
-- blood_id 2 (green); its displays 1130/1131/1132/14428/16575 all have display blood_id 0,
-- so they fall back to the model value. Outland voidwalkers (model 2318) keep black (3).

UPDATE creaturemodeldata SET blood_id = 5 WHERE id = 162;
