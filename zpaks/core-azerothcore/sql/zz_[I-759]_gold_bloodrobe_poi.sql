-- ACI-759: quest 4783, one area per item over every spawn that drops it: Hatefury satyrs (6989) and Lesser Infernals in Mannoroc Coven (6990).
-- quest POIs: zep world quest poi-area 4783 --auto
-- WMA 101, 12 pts - 4783 obj 4 item 6989: 186 points round -83 818
-- WMA 101, 12 pts - 4783 obj 5 item 6990: 16 points round -1856 1842
DELETE FROM `quest_poi` WHERE `QuestID` IN (4783);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (4783);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(4783, 1, 4, 1, 101, 0, 0, 1, 0),
(4783, 3, 5, 1, 101, 0, 0, 1, 0),
(4783, 7, -1, 1, 11, 0, 0, 3, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(4783, 1, 0, -477, 757, 0),
(4783, 1, 1, -313, 656, 0),
(4783, 1, 2, -80, 573, 0),
(4783, 1, 3, -8, 583, 0),
(4783, 1, 4, 42, 634, 0),
(4783, 1, 5, 209, 899, 0),
(4783, 1, 6, 209, 956, 0),
(4783, 1, 7, 13, 1109, 0),
(4783, 1, 8, -15, 1121, 0),
(4783, 1, 9, -179, 1046, 0),
(4783, 1, 10, -340, 953, 0),
(4783, 1, 11, -477, 813, 0),
(4783, 3, 0, -2156, 1821, 0),
(4783, 3, 1, -2083, 1758, 0),
(4783, 3, 2, -1887, 1616, 0),
(4783, 3, 3, -1859, 1604, 0),
(4783, 3, 4, -1680, 1640, 0),
(4783, 3, 5, -1652, 1652, 0),
(4783, 3, 6, -1640, 1680, 0),
(4783, 3, 7, -1613, 1948, 0),
(4783, 3, 8, -1624, 1976, 0),
(4783, 3, 9, -1856, 2075, 0),
(4783, 3, 10, -1885, 2064, 0),
(4783, 3, 11, -2156, 1877, 0),
(4783, 7, 0, -783, -3711, 0);
