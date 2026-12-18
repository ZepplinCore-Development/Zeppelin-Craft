-- ============================================================
-- ACI-562  Gilneas Duskhaven flood terrain-phase minimap tiles (ACF-223L)
-- ============================================================
-- ZepTerrainPhase serves World\Maps\GilneasPhase1|2 tiles over OA Azeroth (map 0, offset 0)
-- and the minimap looks up "<phaseDir>\mapX_YY.blp" here for a tile the phase has (I-382).
-- Art: Whitemane 15595 art.MPQ World\Minimaps\GilneasPhase1|2\mapX_Y.blp, same indices (offset 0).
-- BLPs ship from this zpak (PATCH-T) under Textures/Minimap/gilneasphase1|2/; the .trs is
-- generated into PATCH-Z from the md5translate table.

DELETE FROM `md5translate` WHERE `dir` IN ('GilneasPhase1', 'GilneasPhase2');
INSERT INTO `md5translate` (`src`, `dst`, `dir`) VALUES
('GilneasPhase1\\map26_35.blp', 'gilneasphase1\\gilneasphase1_26_35.blp', 'GilneasPhase1'),
('GilneasPhase1\\map26_36.blp', 'gilneasphase1\\gilneasphase1_26_36.blp', 'GilneasPhase1'),
('GilneasPhase1\\map27_35.blp', 'gilneasphase1\\gilneasphase1_27_35.blp', 'GilneasPhase1'),
('GilneasPhase1\\map27_36.blp', 'gilneasphase1\\gilneasphase1_27_36.blp', 'GilneasPhase1'),
('GilneasPhase2\\map26_35.blp', 'gilneasphase2\\gilneasphase2_26_35.blp', 'GilneasPhase2'),
('GilneasPhase2\\map26_36.blp', 'gilneasphase2\\gilneasphase2_26_36.blp', 'GilneasPhase2'),
('GilneasPhase2\\map27_35.blp', 'gilneasphase2\\gilneasphase2_27_35.blp', 'GilneasPhase2'),
('GilneasPhase2\\map27_36.blp', 'gilneasphase2\\gilneasphase2_27_36.blp', 'GilneasPhase2');
