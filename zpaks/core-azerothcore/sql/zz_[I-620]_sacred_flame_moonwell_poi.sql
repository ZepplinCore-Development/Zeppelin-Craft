-- ACI-620 quest 1195 The Sacred Flame: the moonwell POI (id 2) sat on ObjectiveIndex 5 (RequiredItemId2, which
-- this quest does not have), so the client never drew it. 5868 Filled Etched Phial is RequiredItemId1 = index 4.
-- id 1 (index 10 = ItemDrop1, Etched Phial, dryads) shows until the phial is in the bags. Both are open before
-- that: the client puts the quest icon on the lowest Priority, so dryads 0, moonwell 1.
-- Area of id 2: zep world quest poi-area 1195 --idx 2 --go 20806 --box 1800 1950 -1850 -1700 (Ashenvale Moonwell)
DELETE FROM `quest_poi` WHERE `QuestID` = 1195;
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(1195, 0, -1, 1, 9, 0, 0, 1, 0),
(1195, 1, 10, 1, 43, 0, 0, 1, 0),
(1195, 2, 4, 1, 43, 0, 1, 3, 0);
DELETE FROM `quest_poi_points` WHERE `QuestID` = 1195;
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(1195, 0, 0, -1208, -57, 0),
(1195, 1, 0, 2781, -1886, 0),
(1195, 1, 1, 2780, -1816, 0),
(1195, 1, 2, 2578, -1682, 0),
(1195, 1, 3, 2519, -1650, 0),
(1195, 1, 4, 2419, -1647, 0),
(1195, 1, 5, 2383, -1682, 0),
(1195, 1, 6, 2517, -1783, 0),
(1195, 1, 7, 2656, -1852, 0),
(1195, 2, 0, 1915, -1772, 0),
(1195, 2, 1, 1900, -1746, 0),
(1195, 2, 2, 1876, -1741, 0),
(1195, 2, 3, 1850, -1736, 0),
(1195, 2, 4, 1824, -1755, 0),
(1195, 2, 5, 1835, -1785, 0),
(1195, 2, 6, 1854, -1800, 0),
(1195, 2, 7, 1877, -1811, 0),
(1195, 2, 8, 1903, -1799, 0);
