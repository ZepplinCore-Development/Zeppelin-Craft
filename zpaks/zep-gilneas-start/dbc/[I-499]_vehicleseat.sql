-- I-499, quest 14293 "Save Krennan Aranas": King Greymane's Horse 35905 (vehicle 494) is
-- an AI-driven ride (zz_[I-499]_krennan_rescue_ride.sql). Its driver seat 5548 carried
-- VEHICLE_SEAT_FLAG_CAN_CONTROL (0x800): a PLAYER in such a seat charms the vehicle
-- (Vehicle::AddPassenger) and SmartAI stops updating, so the escort path never moves.
-- Clear only that bit; CAN_CAST 0x20000000 stays (vehicle frame + Leave button in the stock
-- UI), and CAN_ENTER_OR_EXIT 0x2000000 stays, so the summon's Ride Vehicle seats the player
-- here. The vehicle's own PET_SPELLS bar does NOT work on an uncontrolled seat in the real
-- client: Rescue Krennan reaches the rider as an override bar instead
-- ([I-499]_overridespelldata.sql / [I-499]_spell.sql 900951).
-- Vehicle 494 is used by 35905 only. The server reads VehicleSeat.dbc too: PATCH-Z
-- parse build + worldserver restart.
UPDATE vehicleseat SET `flags` = 1645248523 WHERE id = 5548;  -- was 1645250571 (0x6210880b), -0x800

-- I-499, quest 14212 "Sacrifices": Crowley's Horse 35231 (vehicle 463) is an AI-driven
-- ride too (zz_[I-499]_sacrifices.sql); Lord Darius Crowley 35230 sits in seat 5107. The
-- player's seat 5106 had CAN_CONTROL 0x800: the rider would charm the horse and its
-- SmartAI path would never run. Same edit as 5548: clear only that bit. Throw Torch
-- reaches the rider as an override bar (OverrideSpellData 463, spell 900954).
-- Vehicle 463 is used by 35231 only. PATCH-Z parse build + worldserver restart.
UPDATE vehicleseat SET `flags` = 1611694091 WHERE id = 5106;  -- was 1611696139 (0x6010880b), -0x800
