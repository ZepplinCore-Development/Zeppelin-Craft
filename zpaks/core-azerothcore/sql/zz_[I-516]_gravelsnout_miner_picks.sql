-- ACI-516: Gravelsnout kobolds mining without a pickaxe (Thousand Needles).
-- Stock spawns 21166/21172/21175 play emote 28 (work, weapon sheathed) holding a
-- dagger / fish / staff, so the mining swing is empty-handed. Give each a pick
-- (equip set 2, same item as the stock kobold miners) and the in-hand mining loop.

DELETE FROM creature_equip_template WHERE CreatureID IN (4112, 4114, 4116) AND ID = 2;
INSERT INTO creature_equip_template (CreatureID, ID, ItemID1, ItemID2, ItemID3, VerifiedBuild) VALUES
(4112, 2, 1910, 0, 0, 0),
(4114, 2, 1910, 0, 0, 0),
(4116, 2, 1910, 0, 0, 0);

UPDATE creature SET equipment_id = 2 WHERE guid IN (21166, 21172, 21175);
UPDATE creature_addon SET emote = 233 WHERE guid IN (21166, 21172, 21175);
