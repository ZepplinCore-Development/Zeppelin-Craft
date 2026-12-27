-- ACI-569: 90211 = visual of 901100 Ground Smash (Rhahk'Zor, Mythic). Clone of stock 2643 (12734's
-- visual: no precast kit, so no warning) with its own precast and cast kits; impact kit 348
-- (knockdown + sound) is kept. The temp table copies every other column from stock.
DELETE FROM spellvisual WHERE id = 90211;
CREATE TEMPORARY TABLE _i569_vis SELECT * FROM spellvisual WHERE id = 2643;
UPDATE _i569_vis SET id = 90211, precast_kit = 90211, cast_kit = 90212;
INSERT INTO spellvisual SELECT * FROM _i569_vis;
DROP TEMPORARY TABLE _i569_vis;

-- == Sneed's Shredder + Sneed, Heroic + Mythic ==
-- Clones of stock 8182 (17207 Whirlwind: only a state kit). 90212 Overdrive, 90213 Oil Slick, 90214 Burning Oil.
DELETE FROM spellvisual WHERE id IN (90212, 90213, 90214);
CREATE TEMPORARY TABLE _i569_vis2 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis2 SET id = 90212, precast_kit = 90213, state_kit = 90214;
INSERT INTO spellvisual SELECT * FROM _i569_vis2;
UPDATE _i569_vis2 SET id = 90213, precast_kit = 0, state_kit = 90215;
INSERT INTO spellvisual SELECT * FROM _i569_vis2;
UPDATE _i569_vis2 SET id = 90214, precast_kit = 0, state_kit = 90216;
INSERT INTO spellvisual SELECT * FROM _i569_vis2;
DROP TEMPORARY TABLE _i569_vis2;
