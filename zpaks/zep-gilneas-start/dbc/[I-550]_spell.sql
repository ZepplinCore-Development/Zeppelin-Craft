-- ACI-550, quest 14218 "By Blood and Ash": the Rebel Cannon 35317 (vehicle 470, seat 5206) aims like a
-- WotLK siege weapon (turn + pitch the barrel, green trajectory arc, fire) instead of clicking a ground point.
-- 67279 Rebel Cannon is a Cata port with spell_missile_id 0: the 3.3.5a client draws the aim arc from the
-- SpellMissile row, and without one it falls back to the ground reticle. Donor = the stock Wintergrasp Tower
-- Cannon chain 51421 Fire Cannon (missile 582: speed 90, gravity 30, pitch -30..90 deg, ~270 yd flat reach;
-- every Bloodfang Stalker is 30-220 yd from the cannons, 90% within the 150 yd spell range).
--   spell_missile_id 582, speed 10 = 51421's pair (the server times DEST_TRAJ hits from the client's speedXY,
--   not from spell.speed).
--   spell_visual_1 14260 -> 12925 (51421's: cannonball missile 5073, landing burst on impact_area_kit 13085).
--   14260/14262 are Cata ids that do not exist in the stock SpellVisual.dbc; any custom id in a missile
--   spell's visual chain replays the old landing burst on the next shot (I-248, ghost explosion).
-- 67278 Rebel Cannon Effect (the impact): visual 14262 -> stock 2519 (kit-light, unit-hit kit only; the impact
-- spell must keep a real visual so the client closes its missile record, and never carry area kits).
-- Vehicle/VehicleSeat: [I-550]_vehicle.sql, [I-550]_vehicleseat.sql. Client + server: PATCH-Z parse build +
-- worldserver restart.
UPDATE spell SET
  `spell_missile_id` = 582,
  `speed` = 10,
  `spell_visual_1` = 12925
WHERE id = 67279;  -- was missile 0, speed 225, visual 14260

UPDATE spell SET
  `spell_visual_1` = 2519
WHERE id = 67278;  -- was visual 14262
