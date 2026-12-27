-- ACI-535 - 24681 We Have Allies: every Launch Glaive that hits an enemy damages it.
-- 84874 Glaive (triggered by 70735 Launch Glaive) knocks back within 10 yd of the impact
-- (effect 1, radius index 13) but did its damage only within 5 yd (effect 3, index 8). An enemy
-- 5-10 yd off, usually one still walking back from the last hit, flew without losing health.
-- Same radius for both. 70738 (Glaive Barrage, three glaives a cast) is left as it is.
UPDATE spell SET `effect_radius_index_3` = 13 WHERE id = 84874;
