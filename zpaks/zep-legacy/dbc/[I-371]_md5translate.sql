-- ============================================================
-- I-371  Orgrimmar WMO minimap tiles - GEOMETRY-MATCHED to our WMO
-- ============================================================
-- The tile filename encodes a GROUP INDEX, and the index -> geometry mapping
-- differs between builds. Matching our stock 3.3.5 Ogrimmar_NNN.wmo MOGP
-- bounding boxes against Whitemane 15595's: 101 of 145 groups are offset by +1,
-- 22 are unchanged, 2 by +2 (matches within 0.03 yd). So naming a tile by our
-- index and taking Whitemane's file of the same name ships the WRONG ROOM's art
-- for ~103 groups - which is what put a misplaced patch on the minimap in the
-- Grommash Hold screenshot (our 110-114 = Whitemane 109-113).
--
-- These rows ship Whitemane's tile for the group whose BOUNDING BOX matches ours,
-- renamed to our index. Never match these tiles by filename.
--
-- BLPs: zep-legacy/mpq/source-assets/Textures/Minimap/kalimdor/ogrimmar/ (PATCH-Z).
-- Companion: [I-371]_wmoareatable.sql (flags 32 on the top-level row, I-012 route).
-- ============================================================

-- Rows beyond the stock trs: where a mapped source group has a tile our client's
-- trs never listed, the row is ADDED (the client keys on the src path it derives
-- from the group, so a new row renders - same as I-303 adding PygmyCave rows).
-- This is what covers Grommash Hold's second room (our group 114 = Whitemane 113).
--
-- No rows for KL_PvPBarracks (Hall of Legends, map 450): that building is Blizzard's own
-- 3.3.5a file, and its stock rows and tiles are right and brighter than the Cataclysm ones.

DELETE FROM `md5translate` WHERE `src` IN ('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_002_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_003_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_004_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_006_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_007_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_008_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_009_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_010_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_011_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_014_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_015_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_016_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_017_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_018_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_019_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_020_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_021_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_032_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_033_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_040_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_041_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_042_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_046_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_048_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_055_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_058_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_059_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_060_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_087_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_088_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_089_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_090_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_096_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_097_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_098_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_105_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_109_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_110_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_111_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_112_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_113_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_117_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_117_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_117_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_118_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_119_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_120_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_121_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_122_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_129_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_130_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_01_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_01_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_138_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_139_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_140_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_003_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_003_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_005_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_035_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_047_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_047_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_047_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_03.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_03.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_03.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_00.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_01.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_02.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_03.blp', 'WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_114_00_00.blp');
INSERT INTO `md5translate` (`src`, `dst`, `dir`) VALUES
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_002_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_002_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_003_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_003_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_004_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_004_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_006_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_006_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_007_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_007_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_008_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_008_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_009_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_009_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_010_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_010_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_011_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_011_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_012_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_012_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_012_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_012_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_012_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_013_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_014_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_014_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_015_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_015_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_016_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_016_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_017_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_017_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_018_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_018_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_019_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_019_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_020_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_020_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_021_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_021_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_032_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_032_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_033_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_033_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_040_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_040_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_041_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_041_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_042_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_042_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_046_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_046_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_048_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_048_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_055_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_055_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_058_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_058_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_059_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_059_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_060_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_060_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_087_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_087_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_088_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_088_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_089_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_089_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_090_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_090_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_096_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_096_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_097_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_097_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_098_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_098_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_105_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_105_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_109_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_109_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_110_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_110_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_111_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_111_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_112_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_112_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_113_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_113_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_117_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_117_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_117_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_117_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_117_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_117_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_118_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_118_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_119_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_119_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_120_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_120_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_121_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_121_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_122_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_122_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_123_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_123_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_123_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_123_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_123_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_129_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_129_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_130_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_130_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_132_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_00_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_132_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_132_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_132_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_132_01_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_132_01_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_133_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_00_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_133_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_133_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_133_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_133_01_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_133_01_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_138_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_138_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_139_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_139_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_140_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_140_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_003_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_003_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_003_00_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_003_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_005_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_005_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_013_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_013_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_013_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_013_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_035_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_035_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_047_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_047_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_047_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_047_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_047_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_047_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_00_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_00_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_00_03.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_00_03.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_01_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_01_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_01_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_01_03.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_01_03.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_02_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_02_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_02_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_02_03.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_02_03.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_03_00.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_01.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_03_01.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_02.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_03_02.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_054_03_03.blp', 'kalimdor\\ogrimmar\\ogrimmar_054_03_03.blp', 'WMO\\Kalimdor\\Ogrimmar'),
('WMO\\Kalimdor\\Ogrimmar\\Ogrimmar_114_00_00.blp', 'kalimdor\\ogrimmar\\ogrimmar_114_00_00.blp', 'WMO\\Kalimdor\\Ogrimmar');
