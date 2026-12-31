-- F-179 / F-008: random dungeon quest rewards, Azeroth Heroic + Mythic
--
-- First run of the day (90003 Heroic, 90005 Mythic): one satchel, plus currency and shards.
-- The satchel (58300 Heroic, 58301 Mythic; zz_[F-060]_satchel_classic_heroic_mythic.sql)
-- holds either the armor cache or the weapon cache, 50/50. A quest cannot give a random
-- item, so the satchel does the roll.
-- Later runs the same day (90004 Heroic, 90006 Mythic): shards only, no satchel or cache.
--
-- Caches (owned by F-074):
--   66200 Azeroth Heroic Armor Cache     66201 Azeroth Heroic Weapon Cache
--   66202 Azeroth Mythic Armor Cache     66203 Azeroth Mythic Weapon Cache
--
-- Quests per `lfg_dungeon_rewards`: dungeon 401 = 90003 / 90004, dungeon 406 = 90005 / 90006.
-- Azerite Shards (58302): Heroic 5 first, 3 on repeats; Mythic 8 first, 5 on repeats (ACF-061).

-- Heroic 1st-of-day
UPDATE `quest_template` SET
    `RewardItem1` = 58300, `RewardAmount1` = 1,
    `RewardItem2` = 58200, `RewardAmount2` = 2,
    `RewardItem3` = 58302, `RewardAmount3` = 5,
    `RewardItem4` = 0,     `RewardAmount4` = 0
WHERE `ID` = 90003;

-- Heroic Nth
UPDATE `quest_template` SET
    `RewardItem1` = 58302, `RewardAmount1` = 3,
    `RewardItem2` = 0,     `RewardAmount2` = 0,
    `RewardItem3` = 0,     `RewardAmount3` = 0,
    `RewardItem4` = 0,     `RewardAmount4` = 0
WHERE `ID` = 90004;

-- Mythic 1st-of-day
UPDATE `quest_template` SET
    `RewardItem1` = 58301, `RewardAmount1` = 1,
    `RewardItem2` = 58200, `RewardAmount2` = 3,
    `RewardItem3` = 58302, `RewardAmount3` = 8,
    `RewardItem4` = 0,     `RewardAmount4` = 0
WHERE `ID` = 90005;

-- Mythic Nth
UPDATE `quest_template` SET
    `RewardItem1` = 58302, `RewardAmount1` = 5,
    `RewardItem2` = 0,     `RewardAmount2` = 0,
    `RewardItem3` = 0,     `RewardAmount3` = 0,
    `RewardItem4` = 0,     `RewardAmount4` = 0
WHERE `ID` = 90006;
