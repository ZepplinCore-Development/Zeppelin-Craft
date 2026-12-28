-- ACI-535 - 24681 We Have Allies: every Launch Glaive that hits an enemy damages it.
-- 84874 Glaive (triggered by 70735 Launch Glaive) knocks back within 10 yd of the impact
-- (effect 1, radius index 13) but did its damage only within 5 yd (effect 3, index 8). An enemy
-- 5-10 yd off, usually one still walking back from the last hit, flew without losing health.
-- Same radius for both. 70738 (Glaive Barrage, three glaives a cast) is left as it is.
UPDATE spell SET `effect_radius_index_3` = 13 WHERE id = 84874;

-- 70732 Glaive Barrage (Glaive Thrower 37927): 6 s cooldown, so the player has to use Launch
-- Glaive (70735) in between. Own recovery time only: both spells share category 1152, so a
-- category cooldown would lock Launch Glaive as well.
UPDATE spell SET `recovery_time` = 6000, `category_recovery_time` = 0 WHERE id = 70732;
