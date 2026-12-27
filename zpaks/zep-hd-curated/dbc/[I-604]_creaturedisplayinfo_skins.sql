-- [I-604] displays whose curated mesh read a skin name no patch ships, or a stock-layout skin that does not fit it.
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

-- Nexus-King Salhadaar (white robe), Nexus-Prince Haramad and his Image (black robe): kept the stock-layout
-- EtherialSkinRobeB* on the retail robe mesh. The pack's skin set for the same stock skin, as on their siblings
-- (white: 17647, 19661, 20988 ...; black: 19657, 20987, 21021 ...)
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'ethereal2_m_6190263', `texture_variation_2` = 'ethereal2_m_6190258', `texture_variation_3` = 'ethereal2_m_6190253' WHERE `id` = 19633;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'ethereal2_m_6190257', `texture_variation_2` = 'ethereal2_m_6190259', `texture_variation_3` = 'ethereal2_m_6190251' WHERE `id` = 21019;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'ethereal2_m_6190257', `texture_variation_2` = 'ethereal2_m_6190259', `texture_variation_3` = 'ethereal2_m_6190251' WHERE `id` = 21020;

-- Riding dire wolves without armour in stock (slot 2 = fur with alpha): the HD mesh reads slot 2 as the
-- armour, so they take the plain colour name their siblings use (247 Brown, 207 Black, 1166 LightBlue ...)
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'ReddishBrown' WHERE `id` = 17408;
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'Brown' WHERE `id` = 18509;
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'Black' WHERE `id` = 19036;
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'LightBlue' WHERE `id` = 19040;
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'Brown' WHERE `id` = 21895;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'RidingDireWolfSkinLightBlue', `texture_variation_2` = 'LightBlue' WHERE `id` = 23581;

-- Ogres on the HD ogre mesh with the stock-layout 512 skin: the HD skin of the same colour
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'OgreSkinYellow' WHERE `id` = 6168;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'OgreSkinBlue' WHERE `id` = 11534;

-- PvP mechanostriders: the HD mesh reads slot 2 as the second body skin, stock as the headlight glow
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'PvPMechaStriderSkin_Metal1' WHERE `id` = 14581;
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'PvPMechaStriderSkin_RedBlack1' WHERE `id` = 31670;
UPDATE `creaturedisplayinfo` SET `texture_variation_2` = 'PvPMechaStriderSkin_BlueBlack1' WHERE `id` = 31692;

-- Burdened Vanguard Laborer: [F-216] filled the body slot with the texture of the sack he carries
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'HumanMalePeasantLightSkin' WHERE `id` = 27031;

-- TEST WOLF: the alpha skin only fits the stock wolf mesh
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'WolfSkinArctic' WHERE `id` = 868;

-- Dreadsteed Spirit: no silver skin exists for the gorgon101 mesh, so it takes the Dreadsteed's own (14552, 14554 ...)
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'HorseSkinEvilRed' WHERE `id` = 14553;
