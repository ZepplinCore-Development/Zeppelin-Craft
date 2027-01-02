-- ACI-761 quest 6134 Ghost-o-plasm Round Up: the area covers the whole magnet spot (focus 177748, 30 yd) plus the ghosts' spawn ring (25 yd)
-- quest POIs: zep world quest poi-area 6134 --objective 5 --point -2294.5 1378.3 --map 1 --pad 75
-- WMA 101, 9 pts - 6134 obj 5 point: 1 points round -2294 1378
DELETE FROM `quest_poi` WHERE `QuestID` IN (6134);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (6134);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(6134, 0, 5, 1, 101, 0, 0, 1, 0),
(6134, 1, -1, 1, 101, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(6134, 0, 0, -2211, 1378, 0),
(6134, 0, 1, -2233, 1430, 0),
(6134, 0, 2, -2282, 1451, 0),
(6134, 0, 3, -2325, 1431, 0),
(6134, 0, 4, -2365, 1404, 0),
(6134, 0, 5, -2382, 1346, 0),
(6134, 0, 6, -2331, 1315, 0),
(6134, 0, 7, -2284, 1320, 0),
(6134, 0, 8, -2236, 1330, 0),
(6134, 1, 0, -1401, 2083, 0);
