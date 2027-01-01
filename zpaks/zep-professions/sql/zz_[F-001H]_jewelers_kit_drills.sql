-- F-001H: Drills for the Jeweler's Kits (F-001J)
-- Blacksmiths make rivets, engineers drills, jewelcrafters fasteners and the kit itself.
-- [I-195] Screwdrivers (57213-57215, spells 91260-91262) were removed, no kit used them: only their DELETEs stay.

DELETE FROM `item_template` WHERE `entry` IN (57213, 57214, 57215, 57216, 57217, 57218, 57219);
DELETE FROM `trainer_spell` WHERE `SpellId` IN (91260, 91261, 91262, 91263, 91264, 91265, 91266);

-- =====================================================
-- ENG DRILL ITEMS (Reagent > Tool, no bind)
-- =====================================================

INSERT INTO `item_template` SET
    `entry` = 57216, `class` = 5, `subclass` = 1,
    `name` = 'Bronze Drill', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154871, `Quality` = 2, `ItemLevel` = 10,
    `stackable` = 5, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57217, `class` = 5, `subclass` = 1,
    `name` = 'Gold Drill', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154872, `Quality` = 2, `ItemLevel` = 40,
    `stackable` = 5, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57218, `class` = 5, `subclass` = 1,
    `name` = 'Fel Iron Drill', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154873, `Quality` = 2, `ItemLevel` = 60,
    `stackable` = 5, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57219, `class` = 5, `subclass` = 1,
    `name` = 'Saronite Drill', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154874, `Quality` = 2, `ItemLevel` = 75,
    `stackable` = 5, `bonding` = 0;

-- =====================================================
-- ENG TRAINER SPELLS (Drill recipes)
-- Trainers: 626, 628, 92 (journeyman), 84-88, 90, 91 (artisan+), 89 (GM)
-- =====================================================

-- Copper Drill (91263) - skill 75 - all eng trainers
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(626, 91263, 500, 202, 75), (628, 91263, 500, 202, 75), (92, 91263, 500, 202, 75),
(84, 91263, 500, 202, 75), (85, 91263, 500, 202, 75), (86, 91263, 500, 202, 75),
(87, 91263, 500, 202, 75), (88, 91263, 500, 202, 75), (90, 91263, 500, 202, 75),
(91, 91263, 500, 202, 75), (89, 91263, 500, 202, 75);

-- Gold Drill (91264) - skill 225 - artisan+ trainers
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(628, 91264, 5000, 202, 225), (92, 91264, 5000, 202, 225),
(84, 91264, 5000, 202, 225), (85, 91264, 5000, 202, 225),
(86, 91264, 5000, 202, 225), (87, 91264, 5000, 202, 225), (88, 91264, 5000, 202, 225),
(90, 91264, 5000, 202, 225), (91, 91264, 5000, 202, 225), (89, 91264, 5000, 202, 225);

-- Fel Iron Drill (91265) - skill 300 - master+ trainers
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(84, 91265, 50000, 202, 300), (85, 91265, 50000, 202, 300), (86, 91265, 50000, 202, 300),
(87, 91265, 50000, 202, 300), (88, 91265, 50000, 202, 300), (90, 91265, 50000, 202, 300),
(91, 91265, 50000, 202, 300), (89, 91265, 50000, 202, 300);

-- Saronite Drill (91266) - skill 375 - GM trainer only
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(89, 91266, 100000, 202, 375);
