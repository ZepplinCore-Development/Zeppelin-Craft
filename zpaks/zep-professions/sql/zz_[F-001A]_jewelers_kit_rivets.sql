-- F-001A: Rivets for the Jeweler's Kits (F-001J)
-- Blacksmiths make rivets, engineers drills, jewelcrafters fasteners and the kit itself.

DELETE FROM `item_template` WHERE `entry` IN (57009, 57010, 57011, 57012);
DELETE FROM `trainer_spell` WHERE `SpellId` IN (91252, 91253, 91254, 91255);

-- =====================================================
-- BS RIVET ITEMS (Trade Goods > Parts, stackable, no bind)
-- =====================================================

INSERT INTO `item_template` SET
    `entry` = 57009, `class` = 7, `subclass` = 1,
    `name` = 'Bronze Rivets', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154867, `Quality` = 2, `ItemLevel` = 10,
    `stackable` = 20, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57010, `class` = 7, `subclass` = 1,
    `name` = 'Truesilver Rivets', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 140159, `Quality` = 2, `ItemLevel` = 40,
    `stackable` = 20, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57011, `class` = 7, `subclass` = 1,
    `name` = 'Adamantite Rivets', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 140380, `Quality` = 2, `ItemLevel` = 60,
    `stackable` = 20, `bonding` = 0;

INSERT INTO `item_template` SET
    `entry` = 57012, `class` = 7, `subclass` = 1,
    `name` = 'Saronite Rivets', `description` = 'Used in Jewelcrafting kit assembly.',
    `displayid` = 154869, `Quality` = 2, `ItemLevel` = 75,
    `stackable` = 20, `bonding` = 0;

-- =====================================================
-- BS TRAINER SPELLS (Rivet recipes)
-- Trainers: 58, 59 (all tiers), 616, 617, 618 (lower tiers)
-- =====================================================

-- Copper Rivets (91252) - skill 75 - all BS trainers
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(58, 91252, 500, 164, 75), (59, 91252, 500, 164, 75),
(616, 91252, 500, 164, 75), (617, 91252, 500, 164, 75), (618, 91252, 500, 164, 75);

-- Truesilver Rivets (91253) - skill 225
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(58, 91253, 5000, 164, 225), (59, 91253, 5000, 164, 225), (618, 91253, 5000, 164, 225);

-- Adamantite Rivets (91254) - skill 300
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(58, 91254, 50000, 164, 300), (59, 91254, 50000, 164, 300);

-- Saronite Rivets (91255) - skill 375 - GM (Northrend) trainers only
-- [I-195] was also on 58 (Outland Master trainers) - Northrend-tier recipe leak
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`) VALUES
(59, 91255, 100000, 164, 375);
