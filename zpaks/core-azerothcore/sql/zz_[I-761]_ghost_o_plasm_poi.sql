-- ACI-761 quest 6134 Ghost-o-plasm Round Up: area inside the Valley of Bones, centred on the magnet spot (focus 177748, usable within 30 yd)
-- pad 125, not the 55 yd the ghosts need: a smaller area hides under the map's numbered icon, as stock's 86 yd one did
-- quest POIs: zep world quest poi-area 6134 --objective 5 --point -2294.5 1378.3 --map 1 --pad 125
-- WMA 101, 9 pts - 6134 obj 5 point: 1 points round -2294 1378
DELETE FROM `quest_poi` WHERE `QuestID` IN (6134);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (6134);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(6134, 0, 5, 1, 101, 0, 0, 1, 0),
(6134, 1, -1, 1, 101, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(6134, 0, 0, -2156, 1378, 0),
(6134, 0, 1, -2192, 1464, 0),
(6134, 0, 2, -2273, 1499, 0),
(6134, 0, 3, -2346, 1467, 0),
(6134, 0, 4, -2412, 1421, 0),
(6134, 0, 5, -2441, 1325, 0),
(6134, 0, 6, -2356, 1272, 0),
(6134, 0, 7, -2277, 1282, 0),
(6134, 0, 8, -2198, 1297, 0),
(6134, 1, 0, -1401, 2083, 0);
