-- I-109 Stormwind: spawns sunk under Open Azeroth's street terrain (city-wide, 2026-11-12).
-- Stock Stormwind streets are STORMWIND.WMO outdoor floors with the ADT terrain ~35 yd below (z 59.46).
-- Open Azeroth raised the terrain to be the visible cobblestone street, and in places it sits 0.05-0.6 yd above
-- the old WMO floor every stock spawn stands on. I-426's map-wide sweep only flagged spawns on STOCK terrain, so
-- it skipped every WMO-floor spawn here by design.
-- Rule: spawn standing on an OUTDOOR group floor (MOGI 0x8, not 0x2000) of OA STORMWIND.WMO (uid 310974,
-- yaw = rot.y - 180) within 0.3 yd; OA ground (client triangulation, PATCH-O ADT) 0.05-1.5 above that floor.
-- new z = old z + (OA ground - WMO floor). Indoor groups are skipped (interior culling hides the terrain).
-- Edge-of-city spawns on plain terrain: I-426 rule (old z + OA ground - stock ground) for shifts 0.1-0.3 it missed.
-- Signpost pointer GOs (display 26) move with their post doodad (zep-models STORMWIND.WMO wmo.doodad.lift recipe).
-- Supersedes zep-legacy zz_[I-109]_trade_district_z_fix.sql (radius UPDATEs): those guids are recomputed from stock z.
-- Absolute values: re-applying is safe. Generator: Zeppelin-Craft/Scripts/oa_sweep/ (sw_sweep, classify, build_spawn_fix, gen_sql).

-- Stormwind City Guard (creature 190, entry 68) 96.653 -> 97.028: WMO floor 96.651 -> OA ground 97.026
UPDATE `creature` SET `position_z` = 97.0275 WHERE `guid` = 190;
-- Lillian Singh (creature 12526, entry 8118) 94.229 -> 94.450: stock z 94.2291 on WMO floor 94.229 -> OA ground 94.449 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.4499 WHERE `guid` = 12526;
-- Argent Recruiter (creature 12863, entry 16241) 94.810 -> 95.214: WMO floor 94.727 -> OA ground 95.131
UPDATE `creature` SET `position_z` = 95.2140 WHERE `guid` = 12863;
-- Argent Emissary (creature 12864, entry 16285) 94.528 -> 94.992: WMO floor 94.445 -> OA ground 94.909
UPDATE `creature` SET `position_z` = 94.9920 WHERE `guid` = 12864;
-- Shoni the Shilent (creature 41677, entry 6579) 94.890 -> 95.164: WMO floor 94.807 -> OA ground 95.081
UPDATE `creature` SET `position_z` = 95.1640 WHERE `guid` = 41677;
-- Stormwind City Guard (creature 79669, entry 68) 92.534 -> 92.807: WMO floor 92.488 -> OA ground 92.761
UPDATE `creature` SET `position_z` = 92.8069 WHERE `guid` = 79669;
-- Stormwind City Guard (creature 79674, entry 68) 92.736 -> 92.991: WMO floor 92.636 -> OA ground 92.891
UPDATE `creature` SET `position_z` = 92.9906 WHERE `guid` = 79674;
-- Stormwind City Guard (creature 79689, entry 68) 94.616 -> 94.972: stock z 94.6159 on WMO floor 94.516 -> OA ground 94.872 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.9723 WHERE `guid` = 79689;
-- Justine Demalier (creature 79693, entry 12481) 94.227 -> 94.396: stock z 94.2269 on WMO floor 94.144 -> OA ground 94.313 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.3963 WHERE `guid` = 79693;
-- Melris Malagan (creature 79694, entry 12480) 94.101 -> 94.490: stock z 94.1006 on WMO floor 94.017 -> OA ground 94.407 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.4902 WHERE `guid` = 79694;
-- Thomas Miller (creature 79723, entry 3518) 96.854 -> 96.913: WMO floor 96.854 -> OA ground 96.913
UPDATE `creature` SET `position_z` = 96.9128 WHERE `guid` = 79723;
-- Lenny "Fingers" McCoy (creature 79740, entry 2795) 99.754 -> 99.889: WMO floor 99.671 -> OA ground 99.806
UPDATE `creature` SET `position_z` = 99.8889 WHERE `guid` = 79740;
-- Dashel Stonefist (creature 79741, entry 4961) 99.240 -> 99.394: WMO floor 99.209 -> OA ground 99.363
UPDATE `creature` SET `position_z` = 99.3945 WHERE `guid` = 79741;
-- Rat (creature 79742, entry 4075) 99.660 -> 99.731: WMO floor 99.660 -> OA ground 99.731
UPDATE `creature` SET `position_z` = 99.7312 WHERE `guid` = 79742;
-- Jenn Langston (creature 79746, entry 3626) 101.370 -> 102.005: WMO floor 101.355 -> OA ground 101.990
UPDATE `creature` SET `position_z` = 102.0050 WHERE `guid` = 79746;
-- Rat (creature 79793, entry 4075) 94.615 -> 94.846: WMO floor 94.565 -> OA ground 94.796
UPDATE `creature` SET `position_z` = 94.8462 WHERE `guid` = 79793;
-- Stormwind Orphan (creature 79805, entry 14496) 96.875 -> 97.110: WMO floor 96.775 -> OA ground 97.010
UPDATE `creature` SET `position_z` = 97.1098 WHERE `guid` = 79805;
-- Stormwind City Patroller (creature 79814, entry 1976) 96.651 -> 97.040: WMO floor 96.651 -> OA ground 97.040
UPDATE `creature` SET `position_z` = 97.0397 WHERE `guid` = 79814;
-- Tannysa (creature 79825, entry 5566) 95.974 -> 96.330: WMO floor 95.892 -> OA ground 96.248
UPDATE `creature` SET `position_z` = 96.3304 WHERE `guid` = 79825;
-- Squirrel (creature 86153, entry 1412) 106.162 -> 106.244: WMO floor 106.145 -> OA ground 106.227
UPDATE `creature` SET `position_z` = 106.2440 WHERE `guid` = 86153;
-- Khole Jinglepocket (creature 86166, entry 13435) 94.312 -> 94.634: stock z 94.312 on WMO floor 94.229 -> OA ground 94.551 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.6338 WHERE `guid` = 86166;
-- Guchie Jinglepocket (creature 86167, entry 13436) 94.312 -> 94.546: stock z 94.312 on WMO floor 94.229 -> OA ground 94.463 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.5465 WHERE `guid` = 86167;
-- Squirrel (creature 86560, entry 1412) 117.361 -> 117.658: WMO floor 117.344 -> OA ground 117.641
UPDATE `creature` SET `position_z` = 117.6580 WHERE `guid` = 86560;
-- Janey Anship (creature 86596, entry 1413) 105.647 -> 105.753: WMO floor 105.645 -> OA ground 105.751
UPDATE `creature` SET `position_z` = 105.7530 WHERE `guid` = 86596;
-- Lisan Pierce (creature 86597, entry 1414) 105.706 -> 105.930: WMO floor 105.606 -> OA ground 105.830
UPDATE `creature` SET `position_z` = 105.9300 WHERE `guid` = 86597;
-- Suzanne (creature 89294, entry 1415) 105.775 -> 105.880: WMO floor 105.774 -> OA ground 105.879
UPDATE `creature` SET `position_z` = 105.8800 WHERE `guid` = 89294;
-- [DND] TAR Pedestal - Weapons (creature 96027, entry 26745) 94.742 -> 95.048: stock z 94.7415 on WMO floor 94.658 -> OA ground 94.965 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 95.0479 WHERE `guid` = 96027;
-- [DND] TAR Pedestal - Trainer, Priest (creature 96028, entry 26755) 94.312 -> 94.569: stock z 94.312 on WMO floor 94.229 -> OA ground 94.486 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.5692 WHERE `guid` = 96028;
-- [DND] TAR Pedestal - Trainer, Rogue (creature 96040, entry 26756) 94.312 -> 94.531: stock z 94.312 on WMO floor 94.229 -> OA ground 94.448 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.5315 WHERE `guid` = 96040;
-- [DND] TAR Pedestal - Fight Promoter (creature 96053, entry 26765) 94.160 -> 94.470: stock z 94.1602 on WMO floor 94.077 -> OA ground 94.387 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.4701 WHERE `guid` = 96053;
-- [DND] TAR Pedestal - Arena Organizer (creature 96058, entry 26747) 93.889 -> 94.385: stock z 93.8889 on WMO floor 93.806 -> OA ground 94.301 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.3847 WHERE `guid` = 96058;
-- Stormwind City Guard (creature 120692, entry 68) 94.437 -> 94.695: stock z 94.4371 on WMO floor 94.337 -> OA ground 94.595 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.6950 WHERE `guid` = 120692;
-- Squirrel (creature 120766, entry 1412) 117.440 -> 117.638: WMO floor 117.340 -> OA ground 117.538
UPDATE `creature` SET `position_z` = 117.6380 WHERE `guid` = 120766;
-- Travis Coomingham (creature 120784, entry 29093) 94.312 -> 94.507: stock z 94.312 on WMO floor 94.229 -> OA ground 94.424 (was set by I-109 radius fix)
UPDATE `creature` SET `position_z` = 94.5072 WHERE `guid` = 120784;
-- Argent Dawn Paladin (creature 153322, entry 16395) 95.253 -> 95.545: WMO floor 95.171 -> OA ground 95.463
UPDATE `creature` SET `position_z` = 95.5452 WHERE `guid` = 153322;
-- Argent Dawn Crusader (creature 153329, entry 16433) 95.253 -> 95.545: WMO floor 95.171 -> OA ground 95.463
UPDATE `creature` SET `position_z` = 95.5452 WHERE `guid` = 153329;
-- Argent Dawn Champion (creature 153336, entry 16434) 95.253 -> 95.545: WMO floor 95.171 -> OA ground 95.463
UPDATE `creature` SET `position_z` = 95.5452 WHERE `guid` = 153336;
-- Elwynn Pink Elekk (creature 207105, entry 23507) 97.569 -> 97.568: stock ground 97.68 -> OA ground 97.679
UPDATE `creature` SET `position_z` = 97.5680 WHERE `guid` = 207105;
-- Lieutenant Jocryn Heldric (creature 244502, entry 16005) 95.106 -> 95.208: WMO floor 95.107 -> OA ground 95.209
UPDATE `creature` SET `position_z` = 95.2084 WHERE `guid` = 244502;
-- Aristan Mottar (creature 244503, entry 16105) 95.862 -> 95.928: WMO floor 95.861 -> OA ground 95.927
UPDATE `creature` SET `position_z` = 95.9278 WHERE `guid` = 244503;
-- Colara Dean (creature 244505, entry 16002) 96.109 -> 96.186: WMO floor 96.109 -> OA ground 96.186
UPDATE `creature` SET `position_z` = 96.1863 WHERE `guid` = 244505;
-- Sewer Beast (creature 300493, entry 3581) 85.894 -> 86.306: WMO floor 85.819 -> OA ground 86.231
UPDATE `creature` SET `position_z` = 86.3060 WHERE `guid` = 300493;
-- Stormwind Reveler (creature 420000, entry 15694) 94.335 -> 94.693: WMO floor 94.252 -> OA ground 94.610
UPDATE `creature` SET `position_z` = 94.6931 WHERE `guid` = 420000;
-- Stormwind Reveler (creature 420001, entry 15694) 94.411 -> 94.650: WMO floor 94.327 -> OA ground 94.566
UPDATE `creature` SET `position_z` = 94.6499 WHERE `guid` = 420001;
-- Stormwind Reveler (creature 420002, entry 15694) 94.316 -> 94.608: WMO floor 94.233 -> OA ground 94.525
UPDATE `creature` SET `position_z` = 94.6082 WHERE `guid` = 420002;
-- Stormwind Reveler (creature 420003, entry 15694) 94.456 -> 94.762: WMO floor 94.373 -> OA ground 94.679
UPDATE `creature` SET `position_z` = 94.7622 WHERE `guid` = 420003;
-- Stormwind Reveler (creature 420009, entry 15694) 72.804 -> 73.119: stock ground 72.72 -> OA ground 73.035
UPDATE `creature` SET `position_z` = 73.1191 WHERE `guid` = 420009;
-- Argent Recruiter (creature 660204, entry 616241) 94.810 -> 95.214: WMO floor 94.727 -> OA ground 95.131
UPDATE `creature` SET `position_z` = 95.2140 WHERE `guid` = 660204;
-- Argent Emissary (creature 660213, entry 616285) 94.528 -> 94.992: WMO floor 94.445 -> OA ground 94.909
UPDATE `creature` SET `position_z` = 94.9920 WHERE `guid` = 660213;
-- Sewer Beast (entry 3581, stock pool 86300, one of 6 up at a time): 5 of its 6 spawns stood on the old WMO canal floor
-- (z 85.9), 6.6-7.4 yd under Open Azeroth's canal bed. Moved up onto the bed: z = server GroundZ + 0.05 (water surface 95.37).
-- 300493 is in open water at the right height and stays stock.
-- Sewer Beast (creature 86300) 85.992 -> 92.757: OA canal bed 92.707
UPDATE `creature` SET `position_z` = 92.7571 WHERE `guid` = 86300;
-- Sewer Beast (creature 86301) 85.992 -> 92.691: OA canal bed 92.641
UPDATE `creature` SET `position_z` = 92.6914 WHERE `guid` = 86301;
-- Sewer Beast (creature 300492) 85.894 -> 92.527: OA canal bed 92.477
UPDATE `creature` SET `position_z` = 92.5265 WHERE `guid` = 300492;
-- Sewer Beast (creature 300494) -8860.17 965.54 85.893 -> -8855.09 956.15 93.051: its stock x/y is under a dock and a rowboat,
-- so it moves 10.7 yd out into the open canal, short of the boulder at -8853 954; OA canal bed 93.001
UPDATE `creature` SET `position_x` = -8855.09, `position_y` = 956.15, `position_z` = 93.0506 WHERE `guid` = 300494;
-- Sewer Beast (creature 300495) 85.892 -> 92.733: OA canal bed 92.683
UPDATE `creature` SET `position_z` = 92.7331 WHERE `guid` = 300495;
-- Christmas Tree (Medium) (gameobject 298, entry 178667) 117.238 -> 117.599: WMO floor 117.238 -> OA ground 117.599
UPDATE `gameobject` SET `position_z` = 117.5990 WHERE `guid` = 298;
-- Argent Dawn Buffer Tent (gameobject 2169, entry 181254) 94.479 -> 94.745: WMO floor 94.479 -> OA ground 94.745
UPDATE `gameobject` SET `position_z` = 94.7450 WHERE `guid` = 2169;
-- Argent Dawn Buffer Crate (gameobject 2171, entry 181255) 94.384 -> 94.685: WMO floor 94.384 -> OA ground 94.685
UPDATE `gameobject` SET `position_z` = 94.6853 WHERE `guid` = 2171;
-- Argent Dawn Banner (gameobject 2173, entry 181256) 94.380 -> 94.769: WMO floor 94.381 -> OA ground 94.770
UPDATE `gameobject` SET `position_z` = 94.7694 WHERE `guid` = 2173;
-- Stone Bench (gameobject 13864, entry 24465) 96.879 -> 97.057: WMO floor 96.871 -> OA ground 97.049
UPDATE `gameobject` SET `position_z` = 97.0569 WHERE `guid` = 13864;
-- Mage Quarter (gameobject 26297, entry 2124) 93.562 -> 93.679: signpost pointer, lifted with its post doodad
UPDATE `gameobject` SET `position_z` = 93.6789 WHERE `guid` = 26297;
-- Stormwind Gate (gameobject 26309, entry 28035) 93.038 -> 93.155: signpost pointer, lifted with its post doodad
UPDATE `gameobject` SET `position_z` = 93.1548 WHERE `guid` = 26309;
-- Old Town (gameobject 26312, entry 2112) 93.562 -> 93.679: signpost pointer, lifted with its post doodad
UPDATE `gameobject` SET `position_z` = 93.6789 WHERE `guid` = 26312;
-- Champions' Hall (gameobject 26551, entry 179726) 96.401 -> 96.554: signpost pointer, lifted with its post doodad
UPDATE `gameobject` SET `position_z` = 96.5540 WHERE `guid` = 26551;
-- SI:7 (gameobject 26552, entry 179734) 97.300 -> 97.453: signpost pointer, lifted with its post doodad
UPDATE `gameobject` SET `position_z` = 97.4532 WHERE `guid` = 26552;
-- Meeting Stone (gameobject 26635, entry 179595) 98.183 -> 97.984: WMO floor 98.433 -> OA ground 98.234
UPDATE `gameobject` SET `position_z` = 97.9839 WHERE `guid` = 26635;
-- Banner (gameobject 31174, entry 180773) 93.381 -> 93.458: WMO floor 93.430 -> OA ground 93.507
UPDATE `gameobject` SET `position_z` = 93.4580 WHERE `guid` = 31174;
-- Brewfest Banner (gameobject 31626, entry 186717) 82.317 -> 82.315: stock ground 82.43 -> OA ground 82.428
UPDATE `gameobject` SET `position_z` = 82.3149 WHERE `guid` = 31626;
-- G_Pumpkin_03 (gameobject 37042, entry 180407) 92.520 -> 92.717: WMO floor 92.520 -> OA ground 92.717
UPDATE `gameobject` SET `position_z` = 92.7174 WHERE `guid` = 37042;
-- XMasGift01 (gameobject 40922, entry 178428) 94.229 -> 94.415: WMO floor 94.229 -> OA ground 94.415
UPDATE `gameobject` SET `position_z` = 94.4147 WHERE `guid` = 40922;
-- XMasGift04 (gameobject 40924, entry 178431) 94.229 -> 94.406: WMO floor 94.229 -> OA ground 94.406
UPDATE `gameobject` SET `position_z` = 94.4057 WHERE `guid` = 40924;
-- XMasGift05 (gameobject 40925, entry 178432) 94.229 -> 94.618: WMO floor 94.229 -> OA ground 94.618
UPDATE `gameobject` SET `position_z` = 94.6177 WHERE `guid` = 40925;
-- XMasGift01 (gameobject 40926, entry 178428) 94.270 -> 94.643: WMO floor 94.269 -> OA ground 94.642
UPDATE `gameobject` SET `position_z` = 94.6428 WHERE `guid` = 40926;
-- XMasGift04 (gameobject 40927, entry 178431) 94.269 -> 94.666: WMO floor 94.269 -> OA ground 94.666
UPDATE `gameobject` SET `position_z` = 94.6664 WHERE `guid` = 40927;
-- XMasGift01 (gameobject 40928, entry 178428) 94.229 -> 94.640: WMO floor 94.229 -> OA ground 94.640
UPDATE `gameobject` SET `position_z` = 94.6397 WHERE `guid` = 40928;
-- XMasGift06 (gameobject 40930, entry 178433) 94.301 -> 94.670: WMO floor 94.301 -> OA ground 94.670
UPDATE `gameobject` SET `position_z` = 94.6697 WHERE `guid` = 40930;
-- XMasGift05 (gameobject 40931, entry 178432) 94.229 -> 94.437: WMO floor 94.229 -> OA ground 94.437
UPDATE `gameobject` SET `position_z` = 94.4367 WHERE `guid` = 40931;
-- XMasGift06 (gameobject 40932, entry 178433) 94.229 -> 94.431: WMO floor 94.229 -> OA ground 94.431
UPDATE `gameobject` SET `position_z` = 94.4307 WHERE `guid` = 40932;
-- XMasGift04 (gameobject 40936, entry 178431) 94.229 -> 94.435: WMO floor 94.229 -> OA ground 94.435
UPDATE `gameobject` SET `position_z` = 94.4347 WHERE `guid` = 40936;
-- XMasGift05 (gameobject 40937, entry 178432) 94.229 -> 94.360: WMO floor 94.229 -> OA ground 94.360
UPDATE `gameobject` SET `position_z` = 94.3597 WHERE `guid` = 40937;
-- XMasGift04 (gameobject 40938, entry 178431) 94.229 -> 94.473: WMO floor 94.229 -> OA ground 94.473
UPDATE `gameobject` SET `position_z` = 94.4727 WHERE `guid` = 40938;
-- XMasGift02 (gameobject 41518, entry 178429) 94.229 -> 94.406: WMO floor 94.229 -> OA ground 94.406
UPDATE `gameobject` SET `position_z` = 94.4057 WHERE `guid` = 41518;
-- XMasGift03 (gameobject 41519, entry 178430) 94.229 -> 94.455: WMO floor 94.229 -> OA ground 94.455
UPDATE `gameobject` SET `position_z` = 94.4547 WHERE `guid` = 41519;
-- XMasGift03 (gameobject 41521, entry 178430) 94.229 -> 94.571: WMO floor 94.229 -> OA ground 94.571
UPDATE `gameobject` SET `position_z` = 94.5707 WHERE `guid` = 41521;
-- XMasGift02 (gameobject 41522, entry 178429) 94.232 -> 94.620: WMO floor 94.231 -> OA ground 94.619
UPDATE `gameobject` SET `position_z` = 94.6198 WHERE `guid` = 41522;
-- XMasGift02 (gameobject 41523, entry 178429) 94.229 -> 94.373: WMO floor 94.229 -> OA ground 94.373
UPDATE `gameobject` SET `position_z` = 94.3727 WHERE `guid` = 41523;
-- Holly Preserver (gameobject 41664, entry 180715) 94.285 -> 94.439: WMO floor 94.285 -> OA ground 94.439
UPDATE `gameobject` SET `position_z` = 94.4389 WHERE `guid` = 41664;
-- Smokywood Pastures (gameobject 41666, entry 178746) 94.229 -> 94.415: WMO floor 94.229 -> OA ground 94.415
UPDATE `gameobject` SET `position_z` = 94.4147 WHERE `guid` = 41666;
-- Standing, Large - MFF (gameobject 42275, entry 181300) 92.830 -> 93.167: WMO floor 92.829 -> OA ground 93.166
UPDATE `gameobject` SET `position_z` = 93.1668 WHERE `guid` = 42275;
-- Standing, Large - MFF (gameobject 42276, entry 181300) 92.809 -> 93.020: WMO floor 92.809 -> OA ground 93.020
UPDATE `gameobject` SET `position_z` = 93.0204 WHERE `guid` = 42276;
-- Alliance Bell (gameobject 42906, entry 176573) 105.596 -> 105.696: WMO floor 105.596 -> OA ground 105.696
UPDATE `gameobject` SET `position_z` = 105.6960 WHERE `guid` = 42906;
-- Standing, Exterior, Medium - MFF (gameobject 51380, entry 181355) 96.838 -> 96.910: WMO floor 96.838 -> OA ground 96.910
UPDATE `gameobject` SET `position_z` = 96.9097 WHERE `guid` = 51380;
-- Standing, Exterior, Medium - MFF (gameobject 51908, entry 181355) 96.985 -> 97.054: WMO floor 96.986 -> OA ground 97.055
UPDATE `gameobject` SET `position_z` = 97.0543 WHERE `guid` = 51908;
-- Camp Pavilion (gameobject 52469, entry 188021) 98.310 -> 98.131: WMO floor 98.560 -> OA ground 98.381
UPDATE `gameobject` SET `position_z` = 98.1309 WHERE `guid` = 52469;
-- Cheer Speaker (gameobject 64638, entry 180749) 93.547 -> 93.705: WMO floor 93.547 -> OA ground 93.705
UPDATE `gameobject` SET `position_z` = 93.7046 WHERE `guid` = 64638;
-- Standing, Exterior, Medium - Brewfest (gameobject 67382, entry 195256) 96.985 -> 97.054: WMO floor 96.986 -> OA ground 97.055
UPDATE `gameobject` SET `position_z` = 97.0543 WHERE `guid` = 67382;
-- Standing, Large - Brewfest (gameobject 80799, entry 195265) 92.830 -> 93.167: WMO floor 92.829 -> OA ground 93.166
UPDATE `gameobject` SET `position_z` = 93.1668 WHERE `guid` = 80799;
-- Standing, Large - Brewfest (gameobject 80800, entry 195265) 92.809 -> 93.020: WMO floor 92.809 -> OA ground 93.020
UPDATE `gameobject` SET `position_z` = 93.0204 WHERE `guid` = 80800;
-- Pumpkin (gameobject 240436, entry 195212) 93.341 -> 93.343: stock ground 93.46 -> OA ground 93.462
UPDATE `gameobject` SET `position_z` = 93.3427 WHERE `guid` = 240436;
-- Pilgrim's Bounty Cooking Fire (gameobject 240448, entry 195200) 93.567 -> 93.568: stock ground 93.73 -> OA ground 93.731
UPDATE `gameobject` SET `position_z` = 93.5683 WHERE `guid` = 240448;
-- Haystack 01 (gameobject 240709, entry 179968) 93.164 -> 93.167: stock ground 93.28 -> OA ground 93.283
UPDATE `gameobject` SET `position_z` = 93.1673 WHERE `guid` = 240709;
-- Standing, Exterior, Medium - Val (gameobject 241102, entry 181016) 96.838 -> 96.910: WMO floor 96.838 -> OA ground 96.910
UPDATE `gameobject` SET `position_z` = 96.9097 WHERE `guid` = 241102;
-- Standing, Large - Val (gameobject 241181, entry 181015) 92.809 -> 93.020: WMO floor 92.809 -> OA ground 93.020
UPDATE `gameobject` SET `position_z` = 93.0204 WHERE `guid` = 241181;
-- Standing, Large - Val (gameobject 241184, entry 181015) 92.830 -> 93.167: WMO floor 92.829 -> OA ground 93.166
UPDATE `gameobject` SET `position_z` = 93.1668 WHERE `guid` = 241184;
-- Standing, Exterior, Medium - Val (gameobject 241221, entry 181016) 96.985 -> 97.054: WMO floor 96.986 -> OA ground 97.055
UPDATE `gameobject` SET `position_z` = 97.0543 WHERE `guid` = 241221;
-- Standing, Large - Val (gameobject 242225, entry 181015) 95.787 -> 95.882: WMO floor 95.787 -> OA ground 95.882
UPDATE `gameobject` SET `position_z` = 95.8824 WHERE `guid` = 242225;
-- Standing, Large - Val (gameobject 242226, entry 181015) 95.787 -> 95.846: WMO floor 95.787 -> OA ground 95.846
UPDATE `gameobject` SET `position_z` = 95.8464 WHERE `guid` = 242226;
-- Standing, Large - Val (gameobject 242227, entry 181015) 95.787 -> 95.849: WMO floor 95.787 -> OA ground 95.849
UPDATE `gameobject` SET `position_z` = 95.8494 WHERE `guid` = 242227;
-- Standing, Large - Val (gameobject 242228, entry 181015) 95.787 -> 95.842: WMO floor 95.787 -> OA ground 95.842
UPDATE `gameobject` SET `position_z` = 95.8424 WHERE `guid` = 242228;
-- Valentine Arch (x2.00) (gameobject 242249, entry 201940) 95.787 -> 95.872: WMO floor 95.787 -> OA ground 95.872
UPDATE `gameobject` SET `position_z` = 95.8721 WHERE `guid` = 242249;
-- Party Table (gameobject 420024, entry 180698) 94.098 -> 94.329: WMO floor 94.098 -> OA ground 94.329
UPDATE `gameobject` SET `position_z` = 94.3292 WHERE `guid` = 420024;
-- Party Table (gameobject 420025, entry 180698) 94.339 -> 94.653: WMO floor 94.339 -> OA ground 94.653
UPDATE `gameobject` SET `position_z` = 94.6533 WHERE `guid` = 420025;
-- Party Table (gameobject 420026, entry 180698) 94.081 -> 94.379: WMO floor 94.081 -> OA ground 94.379
UPDATE `gameobject` SET `position_z` = 94.3785 WHERE `guid` = 420026;
-- Party Table (gameobject 420027, entry 180698) 96.021 -> 96.212: WMO floor 96.021 -> OA ground 96.212
UPDATE `gameobject` SET `position_z` = 96.2117 WHERE `guid` = 420027;
-- Party Table (gameobject 420028, entry 180698) 96.562 -> 96.696: WMO floor 96.563 -> OA ground 96.697
UPDATE `gameobject` SET `position_z` = 96.6964 WHERE `guid` = 420028;
-- Party Table (gameobject 420030, entry 180698) 97.332 -> 97.405: WMO floor 97.332 -> OA ground 97.405
UPDATE `gameobject` SET `position_z` = 97.4048 WHERE `guid` = 420030;
-- Party Table (gameobject 420031, entry 180698) 96.417 -> 96.497: WMO floor 96.416 -> OA ground 96.496
UPDATE `gameobject` SET `position_z` = 96.4967 WHERE `guid` = 420031;
-- Party Table (gameobject 420032, entry 180698) 93.083 -> 93.193: WMO floor 93.083 -> OA ground 93.193
UPDATE `gameobject` SET `position_z` = 93.1928 WHERE `guid` = 420032;
-- Festive Keg (gameobject 420154, entry 180699) 94.410 -> 94.478: WMO floor 94.411 -> OA ground 94.479
UPDATE `gameobject` SET `position_z` = 94.4785 WHERE `guid` = 420154;
-- Festive Keg (gameobject 420155, entry 180699) 94.510 -> 94.595: WMO floor 94.510 -> OA ground 94.595
UPDATE `gameobject` SET `position_z` = 94.5954 WHERE `guid` = 420155;
-- Festive Keg (gameobject 420156, entry 180699) 94.464 -> 94.632: WMO floor 94.464 -> OA ground 94.632
UPDATE `gameobject` SET `position_z` = 94.6317 WHERE `guid` = 420156;
-- Festive Keg (gameobject 420157, entry 180699) 94.471 -> 94.657: WMO floor 94.471 -> OA ground 94.657
UPDATE `gameobject` SET `position_z` = 94.6566 WHERE `guid` = 420157;
-- Festive Keg (gameobject 420158, entry 180699) 94.242 -> 94.334: WMO floor 94.242 -> OA ground 94.334
UPDATE `gameobject` SET `position_z` = 94.3344 WHERE `guid` = 420158;
-- Festive Keg (gameobject 420163, entry 180699) 97.064 -> 97.118: WMO floor 97.064 -> OA ground 97.118
UPDATE `gameobject` SET `position_z` = 97.1176 WHERE `guid` = 420163;
-- Hay Bale 1 (gameobject 420329, entry 180700) 72.987 -> 73.281: stock ground 72.83 -> OA ground 73.124
UPDATE `gameobject` SET `position_z` = 73.2814 WHERE `guid` = 420329;
-- Toasting Goblet (gameobject 420562, entry 180754) 97.348 -> 97.418: WMO floor 97.348 -> OA ground 97.418
UPDATE `gameobject` SET `position_z` = 97.4183 WHERE `guid` = 420562;
-- Argent Dawn Buffer Tent (gameobject 660039, entry 181254) 94.479 -> 94.745: WMO floor 94.479 -> OA ground 94.745
UPDATE `gameobject` SET `position_z` = 94.7450 WHERE `guid` = 660039;
-- Argent Dawn Buffer Crate (gameobject 660051, entry 181255) 94.384 -> 94.685: WMO floor 94.384 -> OA ground 94.685
UPDATE `gameobject` SET `position_z` = 94.6853 WHERE `guid` = 660051;
-- Argent Dawn Banner (gameobject 660067, entry 181256) 94.380 -> 94.769: WMO floor 94.381 -> OA ground 94.770
UPDATE `gameobject` SET `position_z` = 94.7694 WHERE `guid` = 660067;

-- Waypoint paths of the patrolling guards/citizens above: points on an outdoor floor get the same lift.
UPDATE `waypoint_data` SET `position_z` = 94.7864 WHERE `id` = 796890 AND `point` = 1; -- was 94.4664
UPDATE `waypoint_data` SET `position_z` = 96.9010 WHERE `id` = 796890 AND `point` = 2; -- was 96.7902
UPDATE `waypoint_data` SET `position_z` = 94.7634 WHERE `id` = 796890 AND `point` = 3; -- was 94.6948
UPDATE `waypoint_data` SET `position_z` = 96.7810 WHERE `id` = 796890 AND `point` = 4; -- was 96.6961
UPDATE `waypoint_data` SET `position_z` = 94.7997 WHERE `id` = 796890 AND `point` = 5; -- was 94.4475
UPDATE `waypoint_data` SET `position_z` = 96.9135 WHERE `id` = 797230 AND `point` = 1; -- was 96.8538
UPDATE `waypoint_data` SET `position_z` = 95.2123 WHERE `id` = 797230 AND `point` = 2; -- was 95.1343
UPDATE `waypoint_data` SET `position_z` = 94.3207 WHERE `id` = 797230 AND `point` = 3; -- was 94.1516
UPDATE `waypoint_data` SET `position_z` = 94.9939 WHERE `id` = 797230 AND `point` = 4; -- was 94.8673
UPDATE `waypoint_data` SET `position_z` = 97.5081 WHERE `id` = 797230 AND `point` = 5; -- was 97.2749
UPDATE `waypoint_data` SET `position_z` = 97.5075 WHERE `id` = 797230 AND `point` = 6; -- was 97.395
UPDATE `waypoint_data` SET `position_z` = 97.4341 WHERE `id` = 797230 AND `point` = 7; -- was 97.2416
UPDATE `waypoint_data` SET `position_z` = 99.4076 WHERE `id` = 797230 AND `point` = 8; -- was 99.1796
UPDATE `waypoint_data` SET `position_z` = 102.2820 WHERE `id` = 797230 AND `point` = 9; -- was 102.216
UPDATE `waypoint_data` SET `position_z` = 103.7847 WHERE `id` = 797230 AND `point` = 10; -- was 103.654
UPDATE `waypoint_data` SET `position_z` = 103.6653 WHERE `id` = 797230 AND `point` = 11; -- was 103.528
UPDATE `waypoint_data` SET `position_z` = 102.5193 WHERE `id` = 797230 AND `point` = 12; -- was 102.245
UPDATE `waypoint_data` SET `position_z` = 100.8413 WHERE `id` = 797230 AND `point` = 13; -- was 100.683
UPDATE `waypoint_data` SET `position_z` = 98.4147 WHERE `id` = 797230 AND `point` = 14; -- was 98.2183
UPDATE `waypoint_data` SET `position_z` = 98.4214 WHERE `id` = 797230 AND `point` = 15; -- was 98.3358
UPDATE `waypoint_data` SET `position_z` = 97.0510 WHERE `id` = 797230 AND `point` = 17; -- was 96.9603
UPDATE `waypoint_data` SET `position_z` = 95.7563 WHERE `id` = 797230 AND `point` = 18; -- was 95.1661
UPDATE `waypoint_data` SET `position_z` = 94.7341 WHERE `id` = 797230 AND `point` = 19; -- was 94.3203
UPDATE `waypoint_data` SET `position_z` = 94.5003 WHERE `id` = 797230 AND `point` = 20; -- was 94.2293
UPDATE `waypoint_data` SET `position_z` = 94.4604 WHERE `id` = 797230 AND `point` = 21; -- was 94.2293
UPDATE `waypoint_data` SET `position_z` = 94.3258 WHERE `id` = 797230 AND `point` = 22; -- was 94.1306
UPDATE `waypoint_data` SET `position_z` = 94.2860 WHERE `id` = 797230 AND `point` = 23; -- was 94.2332
UPDATE `waypoint_data` SET `position_z` = 93.0183 WHERE `id` = 797230 AND `point` = 24; -- was 92.6069
UPDATE `waypoint_data` SET `position_z` = 92.9726 WHERE `id` = 797230 AND `point` = 25; -- was 92.709
UPDATE `waypoint_data` SET `position_z` = 93.6045 WHERE `id` = 797230 AND `point` = 26; -- was 93.4734
UPDATE `waypoint_data` SET `position_z` = 93.0586 WHERE `id` = 797230 AND `point` = 27; -- was 92.8046
UPDATE `waypoint_data` SET `position_z` = 93.2787 WHERE `id` = 797230 AND `point` = 28; -- was 92.9168
UPDATE `waypoint_data` SET `position_z` = 93.5497 WHERE `id` = 797230 AND `point` = 29; -- was 93.3191
UPDATE `waypoint_data` SET `position_z` = 92.7871 WHERE `id` = 797230 AND `point` = 30; -- was 92.4409
UPDATE `waypoint_data` SET `position_z` = 92.5785 WHERE `id` = 797230 AND `point` = 31; -- was 92.161
UPDATE `waypoint_data` SET `position_z` = 92.8012 WHERE `id` = 797230 AND `point` = 32; -- was 92.6533
UPDATE `waypoint_data` SET `position_z` = 93.1705 WHERE `id` = 797230 AND `point` = 33; -- was 93.0252
UPDATE `waypoint_data` SET `position_z` = 93.4069 WHERE `id` = 797230 AND `point` = 34; -- was 93.3229
UPDATE `waypoint_data` SET `position_z` = 94.2371 WHERE `id` = 797230 AND `point` = 35; -- was 94.1001
UPDATE `waypoint_data` SET `position_z` = 96.4522 WHERE `id` = 797230 AND `point` = 36; -- was 96.2749
UPDATE `waypoint_data` SET `position_z` = 97.2692 WHERE `id` = 797230 AND `point` = 37; -- was 97.1852
UPDATE `waypoint_data` SET `position_z` = 94.3801 WHERE `id` = 797230 AND `point` = 38; -- was 94.1915
UPDATE `waypoint_data` SET `position_z` = 95.0332 WHERE `id` = 797230 AND `point` = 39; -- was 94.8851
UPDATE `waypoint_data` SET `position_z` = 96.2884 WHERE `id` = 797230 AND `point` = 40; -- was 96.194
UPDATE `waypoint_data` SET `position_z` = 100.2677 WHERE `id` = 797460 AND `point` = 1; -- was 99.8461
UPDATE `waypoint_data` SET `position_z` = 98.4494 WHERE `id` = 797460 AND `point` = 2; -- was 98.2215
UPDATE `waypoint_data` SET `position_z` = 97.8203 WHERE `id` = 797460 AND `point` = 3; -- was 97.652
UPDATE `waypoint_data` SET `position_z` = 97.7654 WHERE `id` = 797460 AND `point` = 4; -- was 97.527
UPDATE `waypoint_data` SET `position_z` = 98.1522 WHERE `id` = 797460 AND `point` = 5; -- was 97.8376
UPDATE `waypoint_data` SET `position_z` = 97.7229 WHERE `id` = 797460 AND `point` = 6; -- was 97.4688
UPDATE `waypoint_data` SET `position_z` = 97.1563 WHERE `id` = 797460 AND `point` = 7; -- was 97.0539
UPDATE `waypoint_data` SET `position_z` = 97.2480 WHERE `id` = 797460 AND `point` = 8; -- was 97.0791
UPDATE `waypoint_data` SET `position_z` = 96.4360 WHERE `id` = 797460 AND `point` = 9; -- was 96.0151
UPDATE `waypoint_data` SET `position_z` = 96.7738 WHERE `id` = 797460 AND `point` = 10; -- was 96.2082
UPDATE `waypoint_data` SET `position_z` = 98.1895 WHERE `id` = 797460 AND `point` = 11; -- was 97.9041
UPDATE `waypoint_data` SET `position_z` = 100.5038 WHERE `id` = 797460 AND `point` = 12; -- was 100.347
UPDATE `waypoint_data` SET `position_z` = 101.2161 WHERE `id` = 797460 AND `point` = 13; -- was 100.87
UPDATE `waypoint_data` SET `position_z` = 102.4520 WHERE `id` = 797460 AND `point` = 14; -- was 102.315
UPDATE `waypoint_data` SET `position_z` = 102.3345 WHERE `id` = 797460 AND `point` = 16; -- was 102.244
UPDATE `waypoint_data` SET `position_z` = 102.5883 WHERE `id` = 797460 AND `point` = 17; -- was 102.308
UPDATE `waypoint_data` SET `position_z` = 102.0089 WHERE `id` = 797460 AND `point` = 18; -- was 101.756
UPDATE `waypoint_data` SET `position_z` = 101.6887 WHERE `id` = 797460 AND `point` = 19; -- was 101.423
UPDATE `waypoint_data` SET `position_z` = 102.0339 WHERE `id` = 797460 AND `point` = 20; -- was 101.98
UPDATE `waypoint_data` SET `position_z` = 103.2681 WHERE `id` = 797460 AND `point` = 21; -- was 102.914
UPDATE `waypoint_data` SET `position_z` = 102.8646 WHERE `id` = 797460 AND `point` = 22; -- was 102.766
UPDATE `waypoint_data` SET `position_z` = 102.0055 WHERE `id` = 797460 AND `point` = 23; -- was 101.37
UPDATE `waypoint_data` SET `position_z` = 96.9919 WHERE `id` = 798050 AND `point` = 1; -- was 96.8322
UPDATE `waypoint_data` SET `position_z` = 97.0318 WHERE `id` = 798050 AND `point` = 2; -- was 96.8672
UPDATE `waypoint_data` SET `position_z` = 97.0150 WHERE `id` = 798050 AND `point` = 3; -- was 96.7595
UPDATE `waypoint_data` SET `position_z` = 97.0147 WHERE `id` = 798050 AND `point` = 23; -- was 96.7381
UPDATE `waypoint_data` SET `position_z` = 97.0241 WHERE `id` = 798050 AND `point` = 24; -- was 96.8317
UPDATE `waypoint_data` SET `position_z` = 96.9978 WHERE `id` = 798050 AND `point` = 25; -- was 96.8415
UPDATE `waypoint_data` SET `position_z` = 97.0002 WHERE `id` = 798050 AND `point` = 26; -- was 96.8014
UPDATE `waypoint_data` SET `position_z` = 97.0281 WHERE `id` = 798050 AND `point` = 27; -- was 96.7158
UPDATE `waypoint_data` SET `position_z` = 96.9824 WHERE `id` = 798050 AND `point` = 28; -- was 96.7741
UPDATE `waypoint_data` SET `position_z` = 96.9110 WHERE `id` = 798050 AND `point` = 29; -- was 96.6794
UPDATE `waypoint_data` SET `position_z` = 97.0102 WHERE `id` = 798050 AND `point` = 30; -- was 96.7744
UPDATE `waypoint_data` SET `position_z` = 96.7434 WHERE `id` = 798140 AND `point` = 15; -- was 96.6594
UPDATE `waypoint_data` SET `position_z` = 96.7444 WHERE `id` = 798140 AND `point` = 16; -- was 96.6362
UPDATE `waypoint_data` SET `position_z` = 96.8848 WHERE `id` = 798140 AND `point` = 17; -- was 96.526
UPDATE `waypoint_data` SET `position_z` = 96.8659 WHERE `id` = 798140 AND `point` = 18; -- was 96.6447
UPDATE `waypoint_data` SET `position_z` = 96.9860 WHERE `id` = 798140 AND `point` = 19; -- was 96.7193
UPDATE `waypoint_data` SET `position_z` = 96.9529 WHERE `id` = 798140 AND `point` = 20; -- was 96.652
UPDATE `waypoint_data` SET `position_z` = 96.8690 WHERE `id` = 798140 AND `point` = 21; -- was 96.7119
UPDATE `waypoint_data` SET `position_z` = 96.9258 WHERE `id` = 798140 AND `point` = 22; -- was 96.7194
UPDATE `waypoint_data` SET `position_z` = 96.9292 WHERE `id` = 798140 AND `point` = 23; -- was 96.7484
UPDATE `waypoint_data` SET `position_z` = 96.8581 WHERE `id` = 798140 AND `point` = 24; -- was 96.7718
UPDATE `waypoint_data` SET `position_z` = 96.8060 WHERE `id` = 798140 AND `point` = 25; -- was 96.6511
UPDATE `waypoint_data` SET `position_z` = 96.8526 WHERE `id` = 798140 AND `point` = 26; -- was 96.6511
