-- ACI-569: 90211 = visual of 901100 Ground Smash (Rhahk'Zor, Mythic). Clone of stock 2643 (12734's
-- visual: no precast kit, so no warning) with its own precast and cast kits; impact kit 348
-- (knockdown + sound) is kept. The temp table copies every other column from stock.
DELETE FROM spellvisual WHERE id = 90211;
CREATE TEMPORARY TABLE _i569_vis SELECT * FROM spellvisual WHERE id = 2643;
UPDATE _i569_vis SET id = 90211, precast_kit = 90211, cast_kit = 90212;
INSERT INTO spellvisual SELECT * FROM _i569_vis;
DROP TEMPORARY TABLE _i569_vis;
