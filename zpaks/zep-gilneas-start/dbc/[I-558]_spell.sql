-- ACI-558, quest 14382 "Two By Sea": 68659 Launch (bar spell of the Forsaken Catapult 36283,
-- vehicle 516) is a Cata clone of the Isle of Conquest catapult Launch 66218 - same visual 14101,
-- attributes, targets (89 DEST_TRAJ + FORCE_CAST on passenger 0), and vehicle 516 is a copy of
-- the IoC catapult vehicle 438. The port left spell_missile_id 0, so the 3.3.5a client has no
-- ballistic record to draw the aim arc from (ground reticle fallback). Donor = 66218's own
-- missile 1824 (speed 60, gravity 19.4; vehicle pitch 0..80 deg -> 0..185 yd), speed stays 0 as
-- on 66218. Client-only field: PATCH-Z parse build.
UPDATE spell SET
  `spell_missile_id` = 1824
WHERE id = 68659;  -- was 0
