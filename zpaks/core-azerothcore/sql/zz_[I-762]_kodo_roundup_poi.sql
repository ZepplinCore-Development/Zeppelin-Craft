-- ACI-762 quest 5561 Kodo Roundup: the area covers all 22 kodo spawns of the Kodo Graveyard with their wander range (the stock area ended at the outer spawns)
-- Left out: the three kodo patrols (the Kodo Kombobulator does not work on them), a lone kodo at -1678 1636 and four kodos 1100 yd east (-130 2213)
-- quest POIs: zep world quest poi-area 5561 --objective 0 --entry 4700,4701,4702 --map 1 --box -1500 -1150 1700 2200
-- WMA 101, 12 pts - 5561 obj 0: 22 points round -1320 1928
DELETE FROM `quest_poi` WHERE `QuestID` IN (5561);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (5561);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(5561, 0, 0, 1, 101, 0, 0, 1, 0),
(5561, 1, -1, 1, 101, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(5561, 0, 0, -1484, 1793, 0),
(5561, 0, 1, -1454, 1702, 0),
(5561, 0, 2, -1426, 1690, 0),
(5561, 0, 3, -1265, 1734, 0),
(5561, 0, 4, -1219, 1793, 0),
(5561, 0, 5, -1190, 1898, 0),
(5561, 0, 6, -1175, 2025, 0),
(5561, 0, 7, -1187, 2053, 0),
(5561, 0, 8, -1284, 2149, 0),
(5561, 0, 9, -1366, 2183, 0),
(5561, 0, 10, -1395, 2172, 0),
(5561, 0, 11, -1406, 2143, 0),
(5561, 1, 0, -1402, 1497, 0);

