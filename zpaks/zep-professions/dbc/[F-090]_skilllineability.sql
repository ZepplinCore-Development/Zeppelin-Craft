-- [F-090] zep-professions: level 60 drum crafts, Leatherworking (165)
-- 69386 (Battle) and 69388 (Speed) are stock Northrend crafts with their own rows (21315, 21316: yellow 440 /
-- grey 470). Our second rows for the same spells (31574, 31573) are dropped, so each recipe has one set of colours.
DELETE FROM `skilllineability` WHERE `id` IN (31573, 31574);
UPDATE `skilllineability` SET `skill_yellow_level` = 310, `skill_grey_level` = 330 WHERE `id` = 21315;
UPDATE `skilllineability` SET `skill_yellow_level` = 310, `skill_grey_level` = 330 WHERE `id` = 21316;
