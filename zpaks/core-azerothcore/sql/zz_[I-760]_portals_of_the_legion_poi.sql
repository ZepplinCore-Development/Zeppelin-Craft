-- ACI-760 quest 5581 Portals of the Legion: the area covers all 10 Demon Portals (stock left out 177398 and the edge ones)
-- quest POIs: zep world quest poi-area 5581 --objective 0 --go 177243,177365,177366,177367,177368,177369,177397,177398,177399,177400 --map 1
-- WMA 101, 12 pts - 5581 obj 0: 10 points round -1886 1874
DELETE FROM `quest_poi` WHERE `QuestID` IN (5581);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (5581);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(5581, 0, 0, 1, 101, 0, 0, 1, 0),
(5581, 1, -1, 1, 101, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(5581, 0, 0, -2096, 1817, 0),
(5581, 0, 1, -1956, 1729, 0),
(5581, 0, 2, -1928, 1717, 0),
(5581, 0, 3, -1704, 1708, 0),
(5581, 0, 4, -1675, 1720, 0),
(5581, 0, 5, -1664, 1748, 0),
(5581, 0, 6, -1630, 1956, 0),
(5581, 0, 7, -1642, 1985, 0),
(5581, 0, 8, -1670, 1996, 0),
(5581, 0, 9, -1865, 2030, 0),
(5581, 0, 10, -2014, 1973, 0),
(5581, 0, 11, -2096, 1873, 0),
(5581, 1, 0, -1593, 3073, 0);
