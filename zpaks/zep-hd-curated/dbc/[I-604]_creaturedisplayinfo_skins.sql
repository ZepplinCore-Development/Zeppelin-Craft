-- [I-604] displays whose curated mesh read a skin name no patch ships (drew untextured white).
-- Hand-written, applies after [F-216] and [I-604]_creaturedisplayinfo.sql (filename order).
-- The BLPs come from the source packs as a curate_manifest.json delta (ACI-604).

-- Forest Troll Berserker, on the pack's amanitrollmalc mesh: the pack's own three-part skin
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkin_armorcolor', `texture_variation_2` = 'TrollSkin_skincolor', `texture_variation_3` = 'TrollSkin_haircolor' WHERE `id` = 167;

-- Golden Gryphon: slot 2 (wings) blank; siblings 17694 / 17696 name Gryphon_Skin02Black / White
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'GRYPHON_SKIN02' WHERE `id` = 17697;

-- Arcane golems with stock AG_Model_Mesh_Broken2 (gold): the pack's gold skin for the arcanegolem2 mesh
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_gold' WHERE `id` = 18238;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_gold' WHERE `id` = 19201;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_gold' WHERE `id` = 21460;

-- Aeonus, Aeonus Image, Infinite Timebreaker: picked onto the pack's dragon2fixed.m2, which the pack
-- names on model 203. Our 203 is NorthrendDragon, so they go back to their stock model 2519, which
-- [I-604]_creaturemodeldata.sql points at dragon2fixed (one skin slot).
UPDATE `creaturedisplayinfo` SET `model_id` = 2519 WHERE `id` = 20510;
UPDATE `creaturedisplayinfo` SET `model_id` = 2519 WHERE `id` = 22424;
UPDATE `creaturedisplayinfo` SET `model_id` = 2519 WHERE `id` = 27813;
