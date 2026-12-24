-- ============================================================
-- I-382  Lost Isles terrain-phase minimap tiles (F-196)
-- ============================================================
-- The terrain swap (WarcraftXL Phasing.cpp) serves phase ADTs from
-- World\Maps\LostIslesPhase1|2 while the client stays on Kalimdor, so the
-- minimap kept resolving "Kalimdor\mapX_YY" and drew the pre-destruction
-- island. Phasing.cpp now detours the minimap's tile-path builder (0x7F5240):
-- for a tile the active phase has, it looks up "<phaseDir>\mapX_YY.blp" in
-- this table instead. Tiles with no row here keep the base art.
--
-- Art: Whitemane 15595 art.MPQ World\Minimaps\LostIslesPhase1|2\mapX_Y.blp,
-- re-indexed from map-648 to map-1 tiles with the F-011 offset (+24, +1).
-- Proven from pixels: Cata base LostIsles\map28_29 correlates 0.88 with OA
-- KALIMDOR_52_30 (<=0.33 for every neighbour).
-- dst = md5(lower src).blp: the client cuts names over 39 characters and draws
-- the tile green (ACI-595). zep-legacy's
-- [I-595]_minimap_md5translate.sql holds the same rows: keep the names equal, or
-- applying this file on its own puts the green tiles back. The BLPs ship from zep-legacy mpq/source-assets/Textures/Minimap/ (PATCH-Z).

DELETE FROM `md5translate` WHERE `src` IN (
  'LostIslesPhase1\\map51_29.blp',
  'LostIslesPhase1\\map51_30.blp',
  'LostIslesPhase1\\map51_31.blp',
  'LostIslesPhase1\\map52_29.blp',
  'LostIslesPhase1\\map52_30.blp',
  'LostIslesPhase1\\map52_31.blp',
  'LostIslesPhase1\\map53_29.blp',
  'LostIslesPhase1\\map53_30.blp',
  'LostIslesPhase1\\map53_31.blp',
  'LostIslesPhase1\\map54_29.blp',
  'LostIslesPhase1\\map54_30.blp',
  'LostIslesPhase1\\map54_31.blp',
  'LostIslesPhase2\\map51_31.blp'
);
INSERT INTO `md5translate` (`src`, `dst`, `dir`) VALUES
('LostIslesPhase1\\map51_29.blp', '910d24ed2e86a7379803df9ff2505ec7.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map51_30.blp', '2c51ad8c895434ede43a287c0a31d159.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map51_31.blp', '8a3506e6eb7731c20e9f500eeb09278b.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map52_29.blp', 'b8203304cf20470ac170192551277653.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map52_30.blp', 'f0ddc8e8959597168904ea5f330f85da.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map52_31.blp', 'cd4b577c4220d8cb88e4c50e869e2057.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map53_29.blp', 'd5aa973e8677e4d8a8b2eb8d819e36ef.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map53_30.blp', '0c0f76aed0250885dcda4da292e5e591.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map53_31.blp', '4b374ba84b86ee5ca5b438c6926e4026.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map54_29.blp', '342d8b10d785d67d20026824713ae634.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map54_30.blp', '9acb3d51d6611976d0427cdd12d93166.blp', 'LostIslesPhase1'),
('LostIslesPhase1\\map54_31.blp', '734fd222b7f97ad86096640097e8557b.blp', 'LostIslesPhase1'),
('LostIslesPhase2\\map51_31.blp', '9b4441ba507dd6a3fb0cc2f99ccae105.blp', 'LostIslesPhase2');
