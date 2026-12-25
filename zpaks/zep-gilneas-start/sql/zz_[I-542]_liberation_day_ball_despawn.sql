-- ACI-542 Liberation Day (24575): a Ball and Chain pays once per villager.
-- 201775 is a consumable goober (Data5 1), but Data3 (autoCloseTime, ms) is 0 in the Cata
-- data. AC sets GO_FLAG_IN_USE and the activated loot state only when Data3 is not 0, so the
-- ball never despawned and one ball gave all five credits with no villager beside it.
-- 1000 ms: in use at once, gone about a second later.
UPDATE gameobject_template SET Data3 = 1000 WHERE entry = 201775;

-- The ball must not come back before its villager. Villager 37694 leaves about 4 s after the
-- key is used and respawns 300 s later (plus up to 5 s for the respawn check); the ball leaves
-- after 1 s, so 315 s puts it back a few seconds after the villager. It was 100 s.
UPDATE gameobject SET spawntimesecs = 315 WHERE id = 201775;
