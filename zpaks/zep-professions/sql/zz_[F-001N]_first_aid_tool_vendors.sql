-- =====================================================
-- BANDAGE SHEARS: REPLACEMENT VENDORS (F-001N, First Aid)
-- A quest gives its shears only once, so the First Aid suppliers sell each tier
-- again to players who have done ANY quest of that tier (shared rule in F-001).
-- Prices (1g / 5g / 10g / 20g) are in zz_[F-001N]_bandage_shears.sql.
-- Quests: zz_[F-001N]_bandage_shears_quests.sql
-- =====================================================

DELETE FROM `npc_vendor` WHERE `item` IN (58000, 58001, 58002, 58003);
INSERT INTO `npc_vendor` (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`) VALUES
(18990, 0, 58000, 0, 0, 0), -- Burko (Temple of Telhamat, Hellfire; Alliance): Journeyman
(18990, 0, 58001, 0, 0, 0), -- Burko (Temple of Telhamat, Hellfire; Alliance): Artisan
(18990, 0, 58002, 0, 0, 0), -- Burko (Temple of Telhamat, Hellfire; Alliance): Master
(18990, 0, 58003, 0, 0, 0), -- Burko (Temple of Telhamat, Hellfire; Alliance): Grand Master
(18991, 0, 58000, 0, 0, 0), -- Aresella (Falcon Watch, Hellfire; Horde): Journeyman
(18991, 0, 58001, 0, 0, 0), -- Aresella (Falcon Watch, Hellfire; Horde): Artisan
(18991, 0, 58002, 0, 0, 0), -- Aresella (Falcon Watch, Hellfire; Horde): Master
(18991, 0, 58003, 0, 0, 0), -- Aresella (Falcon Watch, Hellfire; Horde): Grand Master
(29628, 0, 58000, 0, 0, 0), -- Angelique Butler (Dalaran): Journeyman
(29628, 0, 58001, 0, 0, 0), -- Angelique Butler (Dalaran): Artisan
(29628, 0, 58002, 0, 0, 0), -- Angelique Butler (Dalaran): Master
(29628, 0, 58003, 0, 0, 0); -- Angelique Butler (Dalaran): Grand Master

-- Source type 23 = vendor item, condition 8 = quest rewarded; one ElseGroup per quest (OR)
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18990 AND `SourceEntry` = 58000;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18990 AND `SourceEntry` = 58001;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18990 AND `SourceEntry` = 58002;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18990 AND `SourceEntry` = 58003;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18991 AND `SourceEntry` = 58000;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18991 AND `SourceEntry` = 58001;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18991 AND `SourceEntry` = 58002;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 18991 AND `SourceEntry` = 58003;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 29628 AND `SourceEntry` = 58000;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 29628 AND `SourceEntry` = 58001;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 29628 AND `SourceEntry` = 58002;
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 23 AND `SourceGroup` = 29628 AND `SourceEntry` = 58003;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
(23, 18990, 58000, 0, 0, 8, 0, 90184, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90184'),
(23, 18990, 58000, 0, 1, 8, 0, 90185, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90185'),
(23, 18990, 58000, 0, 2, 8, 0, 90186, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90186'),
(23, 18990, 58000, 0, 3, 8, 0, 90187, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90187'),
(23, 18990, 58000, 0, 4, 8, 0, 90188, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90188'),
(23, 18990, 58000, 0, 5, 8, 0, 90189, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90189'),
(23, 18990, 58000, 0, 6, 8, 0, 90190, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90190'),
(23, 18990, 58000, 0, 7, 8, 0, 90191, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90191'),
(23, 18990, 58001, 0, 0, 8, 0, 90192, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90192'),
(23, 18990, 58001, 0, 1, 8, 0, 90193, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90193'),
(23, 18990, 58001, 0, 2, 8, 0, 90194, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90194'),
(23, 18990, 58001, 0, 3, 8, 0, 90195, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90195'),
(23, 18990, 58001, 0, 4, 8, 0, 90196, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90196'),
(23, 18990, 58001, 0, 5, 8, 0, 90197, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90197'),
(23, 18990, 58001, 0, 6, 8, 0, 90198, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90198'),
(23, 18990, 58001, 0, 7, 8, 0, 90199, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90199'),
(23, 18990, 58002, 0, 0, 8, 0, 90200, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90200'),
(23, 18990, 58002, 0, 1, 8, 0, 90201, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90201'),
(23, 18990, 58002, 0, 2, 8, 0, 90202, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90202'),
(23, 18990, 58003, 0, 0, 8, 0, 90203, 0, 0, 0, 0, 0, '', 'F-001N Grand Master Bandage Shears - Quest 90203'),
(23, 18991, 58000, 0, 0, 8, 0, 90184, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90184'),
(23, 18991, 58000, 0, 1, 8, 0, 90185, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90185'),
(23, 18991, 58000, 0, 2, 8, 0, 90186, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90186'),
(23, 18991, 58000, 0, 3, 8, 0, 90187, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90187'),
(23, 18991, 58000, 0, 4, 8, 0, 90188, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90188'),
(23, 18991, 58000, 0, 5, 8, 0, 90189, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90189'),
(23, 18991, 58000, 0, 6, 8, 0, 90190, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90190'),
(23, 18991, 58000, 0, 7, 8, 0, 90191, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90191'),
(23, 18991, 58001, 0, 0, 8, 0, 90192, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90192'),
(23, 18991, 58001, 0, 1, 8, 0, 90193, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90193'),
(23, 18991, 58001, 0, 2, 8, 0, 90194, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90194'),
(23, 18991, 58001, 0, 3, 8, 0, 90195, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90195'),
(23, 18991, 58001, 0, 4, 8, 0, 90196, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90196'),
(23, 18991, 58001, 0, 5, 8, 0, 90197, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90197'),
(23, 18991, 58001, 0, 6, 8, 0, 90198, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90198'),
(23, 18991, 58001, 0, 7, 8, 0, 90199, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90199'),
(23, 18991, 58002, 0, 0, 8, 0, 90200, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90200'),
(23, 18991, 58002, 0, 1, 8, 0, 90201, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90201'),
(23, 18991, 58002, 0, 2, 8, 0, 90202, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90202'),
(23, 18991, 58003, 0, 0, 8, 0, 90203, 0, 0, 0, 0, 0, '', 'F-001N Grand Master Bandage Shears - Quest 90203'),
(23, 29628, 58000, 0, 0, 8, 0, 90184, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90184'),
(23, 29628, 58000, 0, 1, 8, 0, 90185, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90185'),
(23, 29628, 58000, 0, 2, 8, 0, 90186, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90186'),
(23, 29628, 58000, 0, 3, 8, 0, 90187, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90187'),
(23, 29628, 58000, 0, 4, 8, 0, 90188, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90188'),
(23, 29628, 58000, 0, 5, 8, 0, 90189, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90189'),
(23, 29628, 58000, 0, 6, 8, 0, 90190, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90190'),
(23, 29628, 58000, 0, 7, 8, 0, 90191, 0, 0, 0, 0, 0, '', 'F-001N Journeyman Bandage Shears - Quest 90191'),
(23, 29628, 58001, 0, 0, 8, 0, 90192, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90192'),
(23, 29628, 58001, 0, 1, 8, 0, 90193, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90193'),
(23, 29628, 58001, 0, 2, 8, 0, 90194, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90194'),
(23, 29628, 58001, 0, 3, 8, 0, 90195, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90195'),
(23, 29628, 58001, 0, 4, 8, 0, 90196, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90196'),
(23, 29628, 58001, 0, 5, 8, 0, 90197, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90197'),
(23, 29628, 58001, 0, 6, 8, 0, 90198, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90198'),
(23, 29628, 58001, 0, 7, 8, 0, 90199, 0, 0, 0, 0, 0, '', 'F-001N Artisan Bandage Shears - Quest 90199'),
(23, 29628, 58002, 0, 0, 8, 0, 90200, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90200'),
(23, 29628, 58002, 0, 1, 8, 0, 90201, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90201'),
(23, 29628, 58002, 0, 2, 8, 0, 90202, 0, 0, 0, 0, 0, '', 'F-001N Master Bandage Shears - Quest 90202'),
(23, 29628, 58003, 0, 0, 8, 0, 90203, 0, 0, 0, 0, 0, '', 'F-001N Grand Master Bandage Shears - Quest 90203');
