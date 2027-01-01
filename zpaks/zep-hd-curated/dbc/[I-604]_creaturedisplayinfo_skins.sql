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

-- Displays no creature template uses (ACT-216): still on the stock skin name their HD mesh's folder does not have.
-- They take the pack's own row for the display; where the pack uses another mesh, the matching set of the mesh we ship.
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpMelee_haircolor' WHERE `id` = 42;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpMelee_haircolor' WHERE `id` = 1152;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpMelee_haircolor' WHERE `id` = 1153;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpMelee_haircolor' WHERE `id` = 1155;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinGreen_armorcolor', `texture_variation_2` = 'TrollSkinGreen_skincolor', `texture_variation_3` = 'TrollSkinGreen_haircolor' WHERE `id` = 194;
-- amanitrollmale
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullMelee_haircolor' WHERE `id` = 316;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullMelee_haircolor' WHERE `id` = 634;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullMelee_haircolor' WHERE `id` = 25702;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullCaster_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullCaster_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullCaster_haircolor' WHERE `id` = 317;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullCaster_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullCaster_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullCaster_haircolor' WHERE `id` = 692;
-- amanitrollmals
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullScout_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullScout_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullScout_haircolor' WHERE `id` = 337;
-- amanitrollmalb
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpBoss_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpBoss_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpBoss_haircolor' WHERE `id` = 591;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpBoss_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpBoss_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpBoss_haircolor' WHERE `id` = 693;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpBoss_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpBoss_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpBoss_haircolor' WHERE `id` = 1262;
-- amanitrollmalb
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullBoss_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullBoss_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullBoss_haircolor' WHERE `id` = 593;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullBoss_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullBoss_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullBoss_haircolor' WHERE `id` = 691;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeScout_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeScout_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeScout_haircolor' WHERE `id` = 605;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeScout_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeScout_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeScout_haircolor' WHERE `id` = 742;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeScout_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeScout_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeScout_haircolor' WHERE `id` = 743;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeScout_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeScout_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeScout_haircolor' WHERE `id` = 1031;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeScout_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeScout_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeScout_haircolor' WHERE `id` = 10316;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeScout_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeScout_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeScout_haircolor' WHERE `id` = 10319;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeMelee_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeMelee_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeMelee_haircolor' WHERE `id` = 636;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeMelee_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeMelee_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeMelee_haircolor' WHERE `id` = 23898;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeMelee_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeMelee_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeMelee_haircolor' WHERE `id` = 24042;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 661;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 1032;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 23871;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 24040;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 24156;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 24221;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeCaster_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeCaster_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeCaster_haircolor' WHERE `id` = 24396;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpScout_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpScout_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpScout_haircolor' WHERE `id` = 1110;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpScout_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpScout_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpScout_haircolor' WHERE `id` = 1114;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpScout_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpScout_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpScout_haircolor' WHERE `id` = 1144;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpScout_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpScout_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpScout_haircolor' WHERE `id` = 1151;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpScout_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpScout_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpScout_haircolor' WHERE `id` = 1154;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpCaster_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpCaster_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpCaster_haircolor' WHERE `id` = 1115;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpCaster_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpCaster_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpCaster_haircolor' WHERE `id` = 1142;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpCaster_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpCaster_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpCaster_haircolor' WHERE `id` = 1143;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleBloodScalpCaster_armorcolor', `texture_variation_2` = 'TrollSkinJungleBloodScalpCaster_skincolor', `texture_variation_3` = 'TrollSkinJungleBloodScalpCaster_haircolor' WHERE `id` = 1156;
-- NorthrendDragon
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'DragonSkin1Red', `texture_variation_2` = 'DragonSkin2Red', `texture_variation_3` = 'DragonSkin3Red' WHERE `id` = 1686;
-- RidingRaptor
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'RidingRaptorSkinTomato', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 6470;
-- PvPRidingRaptor
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'PvPRidingRaptorSkinBlack', `texture_variation_2` = 'SkinDarkBlack', `texture_variation_3` = 'SkinBlack1' WHERE `id` = 14340;
-- PvPRidingRaptor
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'PvPRidingRaptorSkinCrimson', `texture_variation_2` = 'SkinYellow', `texture_variation_3` = 'SkinCrimson1' WHERE `id` = 14341;
-- PvPRidingRaptor
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'PvPRidingRaptorSkinWhite', `texture_variation_2` = 'SkinDarkBlack', `texture_variation_3` = 'SkinWHite1' WHERE `id` = 14345;
-- UndeadHorseNew
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'UndeadHorseNew', `texture_variation_2` = 'UndeadHorseNew2', `texture_variation_3` = '' WHERE `id` = 16039;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'UndeadHorseNew', `texture_variation_2` = 'UndeadHorseNew2', `texture_variation_3` = '' WHERE `id` = 16045;
-- arcanegolem2
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_frost', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 16349;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_frost', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 17526;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_frost', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 19659;
-- arcanegolem2
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_purple', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 16953;
-- bogbeast2
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'bogbeast2_green', `texture_variation_2` = 'bogbeast2_plants_green', `texture_variation_3` = 'bogbeast2_hair_green' WHERE `id` = 18315;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'bogbeast2_green', `texture_variation_2` = 'bogbeast2_plants_green', `texture_variation_3` = 'bogbeast2_hair_green' WHERE `id` = 18317;
-- kodobeastpvpt2
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'BlackWarKodo_skin', `texture_variation_2` = 'BlackWarKodo_armor', `texture_variation_3` = '' WHERE `id` = 19027;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'BlackWarKodo_skin', `texture_variation_2` = 'BlackWarKodo_armor', `texture_variation_3` = '' WHERE `id` = 23484;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'BlackWarKodo_skin', `texture_variation_2` = 'BlackWarKodo_armor', `texture_variation_3` = '' WHERE `id` = 23997;
-- hawkstrider2_mount_noarmor
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'HawkStrider2_red_purple', `texture_variation_2` = 'HawkStrider2_armor_gold_red', `texture_variation_3` = '' WHERE `id` = 21147;
-- amanitrollmalb
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeBoss_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeBoss_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeBoss_haircolor' WHERE `id` = 24041;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeBoss_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeBoss_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeBoss_haircolor' WHERE `id` = 27455;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeBoss_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeBoss_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeBoss_haircolor' WHERE `id` = 27459;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeBoss_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeBoss_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeBoss_haircolor' WHERE `id` = 27461;
-- amanitrollmalc
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinJungleSplitSkullMelee_armorcolor', `texture_variation_2` = 'TrollSkinJungleSplitSkullMelee_skincolor', `texture_variation_3` = 'TrollSkinJungleSplitSkullMelee_haircolor' WHERE `id` = 24186;
-- arcanegolem2
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'arcanegolem2_black', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 25031;
-- DragonSpawnCaster2
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'dragonspawn2caster_body_bluenexus', `texture_variation_2` = 'dragonspawn2caster_armor_blue', `texture_variation_3` = '' WHERE `id` = 25246;
-- amanitrollmale
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'TrollSkinArcticFrostManeMelee_armorcolor', `texture_variation_2` = 'TrollSkinArcticFrostManeMelee_skincolor', `texture_variation_3` = 'TrollSkinArcticFrostManeMelee_haircolor' WHERE `id` = 25259;
-- revenant2_fire
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'revenant2_fire_body_yellow', `texture_variation_2` = 'revenant2_fire_glow_yellow', `texture_variation_3` = 'revenant2_fire_weapon_yellow' WHERE `id` = 25720;
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'revenant2_fire_body_yellow', `texture_variation_2` = 'revenant2_fire_glow_yellow', `texture_variation_3` = 'revenant2_fire_weapon_yellow' WHERE `id` = 25721;
-- skeletonmale
UPDATE `creaturedisplayinfo` SET `texture_variation_1` = 'skeleton2_bog', `texture_variation_2` = '', `texture_variation_3` = '' WHERE `id` = 27791;

-- Character displays whose CreatureDisplayInfoExtra row stock does not have (no body texture at all): the nearest
-- row of the same race and sex. 23886 and 29323 get their own row in zep-npc-wardrobe [I-604]_creaturedisplayinfoextra.sql
UPDATE `creaturedisplayinfo` SET `extended_display_info_id` = 14041 WHERE `id` = 20392;  -- orc woman, as 20391
UPDATE `creaturedisplayinfo` SET `extended_display_info_id` = 14943 WHERE `id` = 21951;  -- vrykul man in plain clothes
UPDATE `creaturedisplayinfo` SET `extended_display_info_id` = 15993 WHERE `id` = 23290;  -- blood elf man, as 23291
UPDATE `creaturedisplayinfo` SET `extended_display_info_id` = 15988 WHERE `id` = 23296;  -- draenei woman, as 23295
UPDATE `creaturedisplayinfo` SET `extended_display_info_id` = 16385 WHERE `id` = 23836;  -- troll man in plain clothes
