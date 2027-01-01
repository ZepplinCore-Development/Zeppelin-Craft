-- [F-257] New race and class combos: character creation rows and class quests.
-- Starting weapon skills live in zz_[AUTO,F-022]_starting_weapon_skills.sql (from cli/data/Race and
-- Class Masks.xlsx) and starting food and drink in zz_[F-022]_starting_items.sql (both zep-legacy).
-- playercreateinfo* is read at boot: a new combo needs a worldserver restart.

-- ============================================================================
-- Orc Mage (race 2, class 8): starts in the Valley of Trials like every orc
-- ============================================================================
DELETE FROM `playercreateinfo` WHERE `raceMask` = 2 AND `classMask` = 128;
INSERT INTO `playercreateinfo` SET
  `raceMask` = 2,
  `classMask` = 128,
  `map` = 1,
  `zone` = 14,
  `position_x` = -618.518,
  `position_y` = -4251.67,
  `position_z` = 38.718,
  `orientation` = 0;

-- Fireball, Frost Armor, Blood Fury (spell power version)
DELETE FROM `playercreateinfo_action` WHERE `raceMask` = 2 AND `classMask` = 128;
INSERT INTO `playercreateinfo_action` (`raceMask`, `classMask`, `button`, `action`, `type`) VALUES
(2, 128, 0, 133, 0),
(2, 128, 1, 168, 0),
(2, 128, 2, 33702, 0);

-- Glyphic Tablet (Gornek -> Mai'ah, Valley of Trials): was troll only (128), now orc + troll
UPDATE `quest_template` SET `AllowableRaces` = 130 WHERE `ID` = 3086;

-- Quest gear for the Orc Mage (also serves the other cloth wearers): Durotar had no cloth gloves, no
-- cloth legs after level 5 and no wand. Each item is a stock quest reward of the same quality and about
-- the same item level as the choices already there, added in the first free choice slot.
-- Need for a Cure: Newly Weaved Pants (cloth legs, white)
UPDATE `quest_template` SET `RewardChoiceItemID3` = 24444, `RewardChoiceItemQuantity3` = 1 WHERE `ID` = 812;
-- Zalazane: Battle Worn Handguards (cloth gloves, white)
UPDATE `quest_template` SET `RewardChoiceItemID3` = 24144, `RewardChoiceItemQuantity3` = 1 WHERE `ID` = 826;
-- Skull Rock: Hoodoo Wand (wand, green)
UPDATE `quest_template` SET `RewardChoiceItemID4` = 22971, `RewardChoiceItemQuantity4` = 1 WHERE `ID` = 827;
