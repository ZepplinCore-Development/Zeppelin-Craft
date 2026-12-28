-- ACI-569: effect models of Sneed's Shredder's fight: our own flat ground pictures (ground_decals.json,
-- `zep build ground-decal`). Sizes are real yards in the models; scale = min = max = 1 keeps them there whatever
-- the caster's scale is. 90120 oil pool (4 yd), 90121 Overdrive saw ring (8 yd), 90122 burning pool (4 yd).
-- The spells need attributes_ex_5 0x40000000 (always show ground texture).
DELETE FROM spellvisualeffectname WHERE id IN (90120, 90121, 90122);
CREATE TEMPORARY TABLE _i569_evn SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn SET id = 90120, name = 'Oil Slick (I-569)', file_name = 'SPELLS\\Zep_OilSlick.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn;
UPDATE _i569_evn SET id = 90121, name = 'Overdrive Saw Ring (I-569)', file_name = 'SPELLS\\Zep_SawRing.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn;
UPDATE _i569_evn SET id = 90122, name = 'Burning Oil (I-569)', file_name = 'SPELLS\\Zep_OilFire.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn;
DROP TEMPORARY TABLE _i569_evn;
