-- ACI-763 quest 5501 Bone Collector: the area covers all 15 Kodo Bones objects (stock left out 31369 in the north and ran through the edge ones)
-- quest POIs: zep world quest poi-area 5501 --objective 4 --go 176751,176752 --map 1
-- WMA 101, 12 pts - 5501 obj 4: 15 points round -1336 1917
DELETE FROM `quest_poi` WHERE `QuestID` IN (5501);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (5501);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(5501, 0, 4, 1, 101, 0, 0, 1, 0),
(5501, 1, -1, 1, 101, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(5501, 0, 0, -1501, 1786, 0),
(5501, 0, 1, -1490, 1758, 0),
(5501, 0, 2, -1461, 1746, 0),
(5501, 0, 3, -1358, 1747, 0),
(5501, 0, 4, -1262, 1782, 0),
(5501, 0, 5, -1219, 1857, 0),
(5501, 0, 6, -1219, 2000, 0),
(5501, 0, 7, -1237, 2102, 0),
(5501, 0, 8, -1249, 2130, 0),
(5501, 0, 9, -1387, 2197, 0),
(5501, 0, 10, -1415, 2186, 0),
(5501, 0, 11, -1427, 2157, 0),
(5501, 1, 0, -716, 1432, 0);
