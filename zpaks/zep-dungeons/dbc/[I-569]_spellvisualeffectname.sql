-- ACI-569: effect models of Sneed's Shredder's fight, clones of stock rows with another scale.
-- 90120 oil slick: AcidBurn_Black is a flat 25 yd pool at scale 1; 0.42 = about 5 yd radius with soft edges (4 yd slow).
-- 90121 Overdrive saw ring: Whirlwind Base is about 3 yd at scale 1; 2.25 = about 7 yd (8 yd damage).
DELETE FROM spellvisualeffectname WHERE id IN (90120, 90121);
CREATE TEMPORARY TABLE _i569_evn SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn SET id = 90120, name = 'Oil Slick 0.42 (I-569)', scale = 0.42;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn;
DROP TEMPORARY TABLE _i569_evn;
CREATE TEMPORARY TABLE _i569_evn2 SELECT * FROM spellvisualeffectname WHERE id = 361;
UPDATE _i569_evn2 SET id = 90121, name = 'Overdrive Saw Ring 2.25 (I-569)', scale = 2.25;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn2;
DROP TEMPORARY TABLE _i569_evn2;
