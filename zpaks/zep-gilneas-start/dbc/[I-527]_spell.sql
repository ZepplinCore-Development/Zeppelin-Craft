-- ACI-527 quest 14348 You Can't Take 'Em Alone - Prince Liam's keg shot
-- 68559 Shoot (TRIGGER_MISSILE -> 68561, which the Horrid Abomination's SAI turns into the
-- explosion) flies at speed 30 from Liam 36140 to abominations up to ~115 yd away: up to 4 s of
-- dead air after the fuse. Its visual 14457 has no missile model in either client, so nothing
-- is seen travelling anyway - hit on the muzzle flash instead.
UPDATE spell SET speed = 0 WHERE id = 68559;
