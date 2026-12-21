-- [I-189] Upper Blackrock Spire top floor missing from the dungeon map.
--
-- Open Azeroth ships the Cataclysm Blackrock Spire map art, 7 floors
-- (Interface/WorldMap/BlackrockSpire/BlackrockSpire1..7_*.blp), but the DBC still
-- carries the 3.3.5 set: 6 DungeonMap floors for map 229 (202, 207-211) and 54
-- DungeonMapChunk rows. Floor 7 (Cata id 212, "Blackrock Stadium") and its 21
-- WMO-group chunks are absent, so the client has no floor for the UBRS upper
-- halls (WMO groups 13065-13081, 13086, 13117-13124) and the map stays blank there.
--
-- Source: Whitemane 4.3.4 build 15595 DungeonMap.dbc / DungeonMapChunk.dbc.
-- Floors 1-6 and their 54 chunks are byte-identical between 3.3.5 and 4.3.4;
-- only floor 7 is new. Bounds are the same rectangle as floors 1-6.
-- TRAP (see [I-330]_dungeonmap.sql): column labels do not match 3.3.5 field
-- order; positionally min_x=MinX, min_y=MaxX, max_x=MinY, max_y=MaxY.
-- Floor name: DUNGEON_FLOOR_BLACKROCKSPIRE7 in zep-options ZepDungeonFloors.lua.

DELETE FROM dungeonmap WHERE id = 212;
INSERT INTO dungeonmap SET
  id = 212,
  map_id = 229,
  floor_index = 7,
  min_x = '-876.2520141601562',
  min_y = '10.586999893188477',
  max_x = '-286.8280029296875',
  max_y = '304.39801025390625',
  parent_world_map_id = 29;
