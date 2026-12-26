-- =====================================================================
-- F-182 Itemize Frostmourne (33475) as the best weapon on the server.
-- Stock 33475 is the ICC cinematic prop: 0 weapon damage, filler stats
-- and one meta socket.
-- Frostmourne has no proc, so its steady stats and damage must cover
-- Shadowmourne's (49623, ilvl 284) three red sockets, its +8 Strength
-- socket bonus and its proc (71903: about 200 Strength and 70-105 damage
-- per second on average). The comparison is in the ACF-182 note.
-- Equip spell 43827 ("Frostmourne") is cosmetic and left intact.
-- This edits a STOCK item, so UPDATE SET is the correct pattern.
-- =====================================================================

UPDATE `item_template` SET
    `dmg_min1`    = 1160,     -- 430.0 DPS (Shadowmourne 344.1)
    `dmg_max1`    = 1936,
    `dmg_type1`   = 0,        -- physical
    `delay`       = 3600,
    `stat_type1`  = 4,   `stat_value1` = 460,   -- Strength
    `stat_type2`  = 7,   `stat_value2` = 320,   -- Stamina
    `stat_type3`  = 32,  `stat_value3` = 180,   -- Critical Strike rating
    `stat_type4`  = 44,  `stat_value4` = 180,   -- Armor Penetration rating
    `stat_type5`  = 0,   `stat_value5` = 0,
    `socketColor_1` = 2,      -- three red sockets, as on Shadowmourne
    `socketColor_2` = 2,
    `socketColor_3` = 2,
    `socketBonus`   = 3312    -- +8 Strength
WHERE `entry` = 33475;
