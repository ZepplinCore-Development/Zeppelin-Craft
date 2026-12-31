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

-- == Sneed's Shredder + Sneed, Mythic only ==
-- 90123 stock saw blade, 4.2 yd wide in flight; 90124 saw lane (40 x 7 yd), 90125 bomb range ring (8 yd),
-- 90126 bomb with a 6 s countdown (`countdowns` in ground_decals.json).
DELETE FROM spellvisualeffectname WHERE id BETWEEN 90123 AND 90126;
CREATE TEMPORARY TABLE _i569_evn2 SELECT * FROM spellvisualeffectname WHERE id = 5100;
UPDATE _i569_evn2 SET id = 90123, name = 'Missile: Sawblade Launch (I-569)', scale = 1.7;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn2;
DROP TEMPORARY TABLE _i569_evn2;
CREATE TEMPORARY TABLE _i569_evn3 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn3 SET id = 90124, name = 'Sawblade Lane (I-569)', file_name = 'SPELLS\\Zep_SawLane.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn3;
UPDATE _i569_evn3 SET id = 90125, name = 'Sticky Bomb Ring (I-569)', file_name = 'SPELLS\\Zep_BombRing.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn3;
UPDATE _i569_evn3 SET id = 90126, name = 'Sticky Bomb Countdown (I-569)', file_name = 'SPELLS\\Zep_BombTimer6.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn3;
DROP TEMPORARY TABLE _i569_evn3;

-- == Gilnid, Mythic only ==
-- 90127 marked lane, 90128 molten metal (both 30 x 6 yd).
DELETE FROM spellvisualeffectname WHERE id IN (90127, 90128);
CREATE TEMPORARY TABLE _i569_evn4 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn4 SET id = 90127, name = 'Pour the Crucible Lane (I-569)', file_name = 'SPELLS\\Zep_PourLane.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn4;
UPDATE _i569_evn4 SET id = 90128, name = 'Molten Metal Lane (I-569)', file_name = 'SPELLS\\Zep_MoltenLane.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn4;
DROP TEMPORARY TABLE _i569_evn4;

-- == Mr. Smite, Mythic only ==
-- 90129 the mark (6 yd ring), 90130 the anchor in flight: the stock Deadmines anchor (6.45 yd high) at 0.45.
DELETE FROM spellvisualeffectname WHERE id IN (90129, 90130);
CREATE TEMPORARY TABLE _i569_evn5 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn5 SET id = 90129, name = 'Anchor Throw Mark (I-569)', file_name = 'SPELLS\\Zep_AnchorRing.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn5;
UPDATE _i569_evn5 SET id = 90130, name = 'Missile: Anchor Throw (I-569)', file_name = 'World\\Generic\\Human\\Passive Doodads\\Anchor\\DeadMineAnchor.mdx', scale = 0.45, min_allowed_scale = 0.45, max_allowed_scale = 0.45;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn5;
DROP TEMPORARY TABLE _i569_evn5;

-- == Cookie, Heroic + Mythic: Soup's On ==
-- 90131 the pool of soup (5 yd).
DELETE FROM spellvisualeffectname WHERE id = 90131;
CREATE TEMPORARY TABLE _i569_evn6 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn6 SET id = 90131, name = 'Soup Pool (I-569)', file_name = 'SPELLS\\Zep_SoupPool.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn6;
DROP TEMPORARY TABLE _i569_evn6;

-- == Cookie, Mythic only: Rotten Ingredients ==
-- 90132 the mark (5 yd ring), 90133 the sack in flight, 90134 the puddle under the heap (2.2 yd), 90135 the sack in his hand.
DELETE FROM spellvisualeffectname WHERE id BETWEEN 90132 AND 90135;
CREATE TEMPORARY TABLE _i569_evn7 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn7 SET id = 90132, name = 'Rotten Ingredients Mark (I-569)', file_name = 'SPELLS\\Zep_RotRing.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn7;
UPDATE _i569_evn7 SET id = 90134, name = 'Rotten Ingredients Puddle (I-569)', file_name = 'SPELLS\\Zep_RotPuddle.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn7;
UPDATE _i569_evn7 SET id = 90133, name = 'Missile: Rotten Ingredients (I-569)', file_name = 'World\\Expansion02\\Doodads\\Generic\\Vrykul\\Quest\\VR_Sack_03_Q.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn7;
UPDATE _i569_evn7 SET id = 90135, name = 'Item: Rotten Ingredients (I-569)', scale = 0.6, min_allowed_scale = 0.6, max_allowed_scale = 0.6;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn7;
DROP TEMPORARY TABLE _i569_evn7;

-- == Captain Greenskin, Heroic + Mythic: Powder Keg Fuse ==
-- 90136 a 2 yd piece of fuse, 90137 the fire that runs along it.
DELETE FROM spellvisualeffectname WHERE id IN (90136, 90137);
CREATE TEMPORARY TABLE _i569_evn8 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn8 SET id = 90136, name = 'Powder Keg Fuse (I-569)', file_name = 'SPELLS\\Zep_Fuse.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn8;
UPDATE _i569_evn8 SET id = 90137, name = 'Powder Keg Fuse Spark (I-569)', file_name = 'SPELLS\\Zep_FuseSpark.mdx';
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn8;
DROP TEMPORARY TABLE _i569_evn8;

-- == Edwin VanCleef, Heroic + Mythic: Fan of Knives ==
-- 90138 the cone on the ground (15 yd, 120 degrees).
DELETE FROM spellvisualeffectname WHERE id = 90138;
CREATE TEMPORARY TABLE _i569_evn9 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn9 SET id = 90138, name = 'Fan of Knives Cone (I-569)', file_name = 'SPELLS\\Zep_KnifeCone.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn9;
DROP TEMPORARY TABLE _i569_evn9;

-- == Edwin VanCleef, Mythic only: Vanish and Ambush ==
-- 90139 the mark on the ground (5 yd ring).
DELETE FROM spellvisualeffectname WHERE id = 90139;
CREATE TEMPORARY TABLE _i569_evn10 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn10 SET id = 90139, name = 'Ambush Mark (I-569)', file_name = 'SPELLS\\Zep_AmbushRing.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn10;
DROP TEMPORARY TABLE _i569_evn10;

-- == Miner Johnson, Mythic only: Pickaxe Boomerang ==
-- 90140 the lane (25 x 5 yd), 90141 the pick in flight: stock model of effect 171, the same pick as in his hand, about 2 yd long.
-- An item's own model has no texture as a missile; this one names its texture itself.
DELETE FROM spellvisualeffectname WHERE id IN (90140, 90141);
CREATE TEMPORARY TABLE _i569_evn11 SELECT * FROM spellvisualeffectname WHERE id = 3434;
UPDATE _i569_evn11 SET id = 90140, name = 'Pickaxe Boomerang Lane (I-569)', file_name = 'SPELLS\\Zep_PickLane.mdx', scale = 1, min_allowed_scale = 1, max_allowed_scale = 1;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn11;
UPDATE _i569_evn11 SET id = 90141, name = 'Missile: Pickaxe Boomerang (I-569)', file_name = 'Spells\\MiningPick_SpellObject.mdx', scale = 2.2, min_allowed_scale = 2.2, max_allowed_scale = 2.2;
INSERT INTO spellvisualeffectname SELECT * FROM _i569_evn11;
DROP TEMPORARY TABLE _i569_evn11;
