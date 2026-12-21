-- ACI-560: Stormglen Village mailbox (Gilneas, ACF-242).
-- Neither donor (Neltharion 4.3.4, tdb434) spawns a mailbox in Stormglen (area 4731): Gilneas has
-- only the Merchant Square (202591) and Duskhaven (196846) boxes, so the generator had nothing to port.
-- Stormglen has the innkeeper (Willa Arnes 38792) and banker (Mary Oxworth 50252), so it gets a box:
-- the Duskhaven mailbox template 196846, on the open square by the inn's south-east corner
-- (GroundZ = FloorZ 16.79, outdoors, checked with .gps). phaseMask 65535 per the ACI-560 rule
-- (utility objects are seen in every phase). Hand band guid; own Comment so the AUTO wipe never takes it.
-- GO spawns load at boot: a worldserver restart puts it in the world.

DELETE FROM gameobject WHERE guid = 7590300;
INSERT INTO gameobject (guid, id, map, zoneId, areaId, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, ScriptName, VerifiedBuild, Comment) VALUES
  (7590300, 196846, 0, 0, 0, 1, 65535, -2444.0000, 1527.0000, 16.7931, 0, 0, 0, 0, 1, 120, 255, 1, '', 0, '[ACI-560] Gilneas - Stormglen Village mailbox');
