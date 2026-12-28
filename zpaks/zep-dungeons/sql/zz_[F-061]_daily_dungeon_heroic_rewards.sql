-- Adds Azerite Shards to the reward table for Outland Heroic Dungeon Daily quests.
UPDATE `quest_template` 
SET `RewardItem2` = 58302, 
    `RewardAmount2` = 4
WHERE `ID` IN (
    SELECT `entry` 
    FROM `pool_quest` 
    WHERE `pool_entry` = 356
);

-- Removes exclusivity for Outland Heroic Dungeon Daily quests.
UPDATE `quest_template_addon` 
SET `ExclusiveGroup` = 0
WHERE `ID` IN (
    SELECT `entry` 
    FROM `pool_quest` 
    WHERE `pool_entry` = 356
);

-- Azerite Shards for the stock daily dungeon quests: 3 on Normal, 4 on Heroic, on every continent.
-- Outland Normal (Nether-Stalker Mah'duun, pool 357)
UPDATE `quest_template`
SET `RewardItem2` = 58302,
    `RewardAmount2` = 3
WHERE `ID` IN (11364, 11371, 11376, 11383, 11385, 11387, 11389, 11500);

-- Northrend Normal (Timear Foresees ...)
UPDATE `quest_template`
SET `RewardItem2` = 58302,
    `RewardAmount2` = 3
WHERE `ID` IN (13240, 13241, 13243, 13244);

-- Northrend Heroic (Proof of Demise ..., pool 90000)
UPDATE `quest_template`
SET `RewardItem2` = 58302,
    `RewardAmount2` = 4
WHERE `ID` IN (13245, 13246, 13247, 13248, 13249, 13250, 13251, 13252, 13253, 13254, 13255, 13256, 14199);

-- Northrend Heroic (All Things in Good Time, Ahn'kahet; no other item reward)
UPDATE `quest_template`
SET `RewardItem1` = 58302,
    `RewardAmount1` = 4
WHERE `ID` = 13190;
