-- ACF-082: alchemy crafts with no mastery bonus row in stock AzerothCore, at the normal rates of their mastery.
-- 28675 Potion Mastery, 28677 Elixir Mastery, 28672 Transmutation Mastery.
-- Go live with: .reload skill_extra_item_template
DELETE FROM `skill_extra_item_template` WHERE `spellId` IN (2330, 17553, 17556, 17579, 28551, 54020, 63732);
INSERT INTO `skill_extra_item_template` (`spellId`, `requiredSpecialization`, `additionalCreateChance`, `additionalMaxNum`) VALUES
(2330,  28675, 14, 4), -- Minor Healing Potion
(17553, 28675, 14, 4), -- Superior Mana Potion
(17556, 28675, 14, 4), -- Major Healing Potion
(17579, 28675, 14, 4), -- Greater Holy Protection Potion
(28551, 28675, 14, 4), -- Super Healing Potion (same values as stock)
(63732, 28677, 14, 4), -- Elixir of Minor Accuracy
(54020, 28672, 16, 3); -- Transmute: Eternal Might
