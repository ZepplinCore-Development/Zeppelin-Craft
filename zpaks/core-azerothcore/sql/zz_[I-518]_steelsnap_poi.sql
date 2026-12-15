-- quest 1131 POI 1: hull of creature 4548 spawns + path (95 points), padded 40 yd, 12 vertices (zep world quest poi-area)
DELETE FROM `quest_poi_points` WHERE `QuestID` = 1131 AND `Idx1` = 1;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
  (1131, 1, 0, -4938, -1112, 0),
  (1131, 1, 1, -4922, -1147, 0),
  (1131, 1, 2, -4848, -1228, 0),
  (1131, 1, 3, -4692, -1297, 0),
  (1131, 1, 4, -4528, -1250, 0),
  (1131, 1, 5, -4489, -1211, 0),
  (1131, 1, 6, -4470, -1131, 0),
  (1131, 1, 7, -4507, -959, 0),
  (1131, 1, 8, -4594, -895, 0),
  (1131, 1, 9, -4647, -885, 0),
  (1131, 1, 10, -4711, -911, 0),
  (1131, 1, 11, -4922, -1066, 0);
