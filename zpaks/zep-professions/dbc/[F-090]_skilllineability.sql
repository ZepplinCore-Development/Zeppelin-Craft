-- [F-090] zep-professions: level 60 drum crafts, Leatherworking (165)
-- 69386 is a stock Northrend craft with its own row (21315, yellow 440 / grey 470). Our second row for the
-- same spell (31574) is dropped, so the recipe has one set of colours.
DELETE FROM `skilllineability` WHERE `id` = 31574;
UPDATE `skilllineability` SET `skill_yellow_level` = 310, `skill_grey_level` = 330 WHERE `id` = 21315;
