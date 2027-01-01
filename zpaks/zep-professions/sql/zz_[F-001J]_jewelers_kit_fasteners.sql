-- F-001J: Fasteners and kit recipes for the Jeweler's Kits (F-001J)
-- Blacksmiths make rivets, engineers drills, jewelcrafters fasteners and the kit itself.

DELETE FROM `item_template` WHERE `entry` IN (57508, 57509, 57510, 57511);
DELETE FROM `trainer_spell` WHERE `SpellId` IN (91256, 91257, 91258, 91259, 91267, 91268, 91269, 91270);

-- =====================================================
-- JC FASTENER ITEMS (Trade Goods > Parts, stackable, no bind)
-- =====================================================

INSERT INTO `item_template` SET
    `entry` = 57508, `class` = 7, `subclass` = 1,
    `name` = 'Bronze Fasteners', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154868, `Quality` = 2, `ItemLevel` = 10,
    `stackable` = 20, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57509, `class` = 7, `subclass` = 1,
    `name` = 'Truesilver Fasteners', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 137462, `Quality` = 2, `ItemLevel` = 40,
    `stackable` = 20, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57510, `class` = 7, `subclass` = 1,
    `name` = 'Adamantite Fasteners', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 135539, `Quality` = 2, `ItemLevel` = 60,
    `stackable` = 20, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57511, `class` = 7, `subclass` = 1,
    `name` = 'Saronite Fasteners', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154870, `Quality` = 2, `ItemLevel` = 75,
    `stackable` = 20, `bonding` = 0;

-- =====================================================
-- JC TRAINER SPELLS (Fastener + Assembly recipes)
-- Trainers: 111 (GM), 112 (Master), 113 (city), 6512 (Journeyman list of Jack
-- Derrington 50247, ACI-552: recipes to skill 150 only)
-- =====================================================

-- Copper Fasteners (91256) - skill 75 - all JC trainers
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91256, 500, 755, 75), (112, 91256, 500, 755, 75), (113, 91256, 500, 755, 75), (6512, 91256, 500, 755, 75);

-- Truesilver Fasteners (91257) - skill 225
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91257, 5000, 755, 225), (112, 91257, 5000, 755, 225), (113, 91257, 5000, 755, 225);

-- Adamantite Fasteners (91258) - skill 300
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91258, 50000, 755, 300), (112, 91258, 50000, 755, 300);

-- Saronite Fasteners (91259) - skill 375
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91259, 100000, 755, 375);

-- Journeyman Jeweler's Kit (91267) - skill 75 - all JC trainers
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91267, 1000, 755, 75), (112, 91267, 1000, 755, 75), (113, 91267, 1000, 755, 75), (6512, 91267, 1000, 755, 75);

-- Artisan Jeweler's Kit (91268) - skill 225
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91268, 10000, 755, 225), (112, 91268, 10000, 755, 225), (113, 91268, 10000, 755, 225);

-- Master Jeweler's Kit (91269) - skill 300
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91269, 100000, 755, 300), (112, 91269, 100000, 755, 300);

-- Grand Master Jeweler's Kit (91270) - skill 375
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(111, 91270, 200000, 755, 375);
