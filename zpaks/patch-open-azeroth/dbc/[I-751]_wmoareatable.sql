-- [I-751] Opened Silvermoon City (map 0, silvermoon_city_01.wmo, WMO id 4490, name set 0):
-- the archways between the city areas count as outdoors, so a mounted player stays mounted.
-- The model marks these groups as interior (no MOGP flag 0x8). WMOAreaTable flag 4 = always
-- outdoors, read by the client (World::QueryOutdoors) and the server
-- (Map::GetFullTerrainStatusForPosition). Area, sound and name stay 0: the terrain's are used,
-- as without a row. Six archways of two halves each, plus the open flight hall on the west wall.
-- 22174 is also the group id of the mages' portal room, which therefore allows mounts too.
-- Shops, inns, halls and the gate towers keep no row: indoors.
-- DBC order (wmo_id, name_set_id, wmo_group_id) is made by the export.
DELETE FROM wmoareatable WHERE id BETWEEN 92420 AND 92432;
INSERT INTO wmoareatable (id, wmo_id, name_set_id, wmo_group_id, flags, area_table_id, name_enus, name_flags) VALUES
(92420, 4490, 0, 20784, 4, 0, '', 16712190), -- ToScar
(92421, 4490, 0, 21761, 4, 0, '', 16712190), -- ToBazaar
(92422, 4490, 0, 21209, 4, 0, '', 16712190), -- AviarytoBank
(92423, 4490, 0, 21210, 4, 0, '', 16712190), -- BanktoAviary
(92424, 4490, 0, 21211, 4, 0, '', 16712190), -- BankPaladin
(92425, 4490, 0, 21212, 4, 0, '', 16712190), -- PaladinBank
(92426, 4490, 0, 21267, 4, 0, '', 16712190), -- AviarytoAlley
(92427, 4490, 0, 21268, 4, 0, '', 16712190), -- AlleytoAviary
(92428, 4490, 0, 21288, 4, 0, '', 16712190), -- Aviaryto2AH
(92429, 4490, 0, 21289, 4, 0, '', 16712190), -- 2AHtoAviary
(92430, 4490, 0, 21366, 4, 0, '', 16712190), -- AviShepard
(92431, 4490, 0, 21367, 4, 0, '', 16712190), -- ShepardAvi
(92432, 4490, 0, 22174, 4, 0, '', 16712190); -- FlightPathRoom + portalroom
