-- ACI-499: walking over the Gilneas City bridge (-1798, 1548) put the player in combat for a moment.
-- 174740 Target Trigger (3 spawns under the crow flocks) came over with monster faction 14 and no immune
-- flags: it aggroed the player at 18 yd, its SAI range event (9, needs a victim) fired and it despawned.
-- The crows (50260) take off on their own (OOC LOS -> action list 5026000); the trigger's set-data to them
-- has no handler. Friendly + immune: no aggro, no combat.
UPDATE creature_template SET faction = 35, unit_flags = unit_flags | 0x300 WHERE entry = 174740;
