-- Show these chests on the minimap with Find Treasure (2481).
-- The client shows a chest only when its lock (Data0) has LockType 6 (Treasure).
-- Their stock locks do not: 43 = LockType 13 only, 93 = LockType 12 only.
-- Lock 57 (LockType 5 Open + 6 Treasure) is the one ordinary treasure chests use.
-- Do not edit locks 43 / 93 themselves: hundreds of other chests share them.

-- Blood of Heroes, A Dusty Tome (both entries)
UPDATE `gameobject_template` SET `Data0` = 57 WHERE `entry` IN (176213, 179547, 179548);
