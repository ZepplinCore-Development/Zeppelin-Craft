-- quest 1151 POI 0: hull of creature 4499 spawns + path (179 points), padded 40 yd, 12 vertices (zep world quest poi-area)
DELETE FROM `quest_poi_points` WHERE `QuestID` = 1151 AND `Idx1` = 0;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
  (1151, 0, 0, -5574, -1918, 0),
  (1151, 0, 1, -5456, -2067, 0),
  (1151, 0, 2, -5298, -2095, 0),
  (1151, 0, 3, -5197, -2054, 0),
  (1151, 0, 4, -4783, -1694, 0),
  (1151, 0, 5, -4515, -1051, 0),
  (1151, 0, 6, -4502, -1003, 0),
  (1151, 0, 7, -4552, -828, 0),
  (1151, 0, 8, -4626, -822, 0),
  (1151, 0, 9, -4975, -1064, 0),
  (1151, 0, 10, -5091, -1156, 0),
  (1151, 0, 11, -5494, -1701, 0);
