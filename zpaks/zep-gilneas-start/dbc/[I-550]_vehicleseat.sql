-- ACI-550, quest 14218 "By Blood and Ash": seat 5206 = the gunner of the Rebel Cannon 35317 (vehicle 470).
-- Cata flags 0x62100003 lacked CAN_CONTROL 0x800: the player never charmed the cannon, so it could not be
-- turned or pitched, and AC's Unit::Kill credits a vehicle's kill to GetCharmerOrOwnerPlayerOrPlayerItself()
-- (nobody, for an uncharmed cannon) - so cannon kills could not count for the 80 Bloodfang Stalkers.
-- -> stock rooted-cannon gunner seat (WG 2283 / SotA 2029 / IoC 5786): 0x6610080f, flags_b 0 (Cata flags_b is
-- noise on 3.3.5a), ui_skin 1. Rider position/anims (offset -2.3, ReadyRifle) stay.
-- Client + server: PATCH-Z parse build + worldserver restart.
UPDATE vehicleseat SET
  `flags` = 1712326671,
  `flags_b` = 0,
  `ui_skin` = 1
WHERE id = 5206;  -- was flags 1645217795 (0x62100003), flags_b 2048, ui_skin 0
