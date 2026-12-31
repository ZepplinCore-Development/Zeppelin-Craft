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

-- == Sneed's Shredder + Sneed, Mythic only ==
-- 90215 Sawblade Launch cast (lane + wind-up, then the throw), 90216 the blade itself: missile to the landing point.
--   90216 has no cast kit on purpose: with a kit animation the client holds the missile until that animation's event.
-- 90217 Sticky Bomb (clone of 148 Throw Dynamite), 90218 its explosion, once at the carrier (impact_area_kit 9318).
DELETE FROM spellvisual WHERE id BETWEEN 90215 AND 90218;
CREATE TEMPORARY TABLE _i569_vis3 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis3 SET id = 90215, precast_kit = 90217, cast_kit = 90218, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis3;
UPDATE _i569_vis3 SET id = 90218, precast_kit = 0, cast_kit = 0, impact_area_kit = 9318;
INSERT INTO spellvisual SELECT * FROM _i569_vis3;
DROP TEMPORARY TABLE _i569_vis3;
CREATE TEMPORARY TABLE _i569_vis4 SELECT * FROM spellvisual WHERE id = 8306;
UPDATE _i569_vis4 SET id = 90216, cast_kit = 0, missile_model = 90123, missile_impact_offset_z = 1;
INSERT INTO spellvisual SELECT * FROM _i569_vis4;
DROP TEMPORARY TABLE _i569_vis4;
CREATE TEMPORARY TABLE _i569_vis5 SELECT * FROM spellvisual WHERE id = 148;
UPDATE _i569_vis5 SET id = 90217, cast_kit = 90219, impact_kit = 0, state_kit = 90220, missile_model = 1863, impact_area_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis5;
DROP TEMPORARY TABLE _i569_vis5;

-- == Gilnid, Heroic + Mythic ==
-- 90219 Quench: clone of stock 9473 (Headless Horseman fire bucket: throw, bucket in flight, splash) with a big steam
--   cloud + hiss on the target (stock kit 9313). Overheat uses stock 4101 (burning) as it is.
DELETE FROM spellvisual WHERE id = 90219;
CREATE TEMPORARY TABLE _i569_vis6 SELECT * FROM spellvisual WHERE id = 9473;
UPDATE _i569_vis6 SET id = 90219, impact_kit = 9313;
INSERT INTO spellvisual SELECT * FROM _i569_vis6;
DROP TEMPORARY TABLE _i569_vis6;

-- == Gilnid, Mythic only ==
-- 90220 Pour the Crucible (his cast), 90221 the marked lane, 90222 the burning lane.
DELETE FROM spellvisual WHERE id BETWEEN 90220 AND 90222;
CREATE TEMPORARY TABLE _i569_vis7 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis7 SET id = 90220, precast_kit = 90221, cast_kit = 90222, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis7;
UPDATE _i569_vis7 SET id = 90221, precast_kit = 0, cast_kit = 0, state_kit = 90223;
INSERT INTO spellvisual SELECT * FROM _i569_vis7;
UPDATE _i569_vis7 SET id = 90222, state_kit = 90224;
INSERT INTO spellvisual SELECT * FROM _i569_vis7;
DROP TEMPORARY TABLE _i569_vis7;

-- == Mr. Smite, Heroic + Mythic ==
-- 90223 Swig of Rum: clone of stock 147 (Cookie's Cooking: food heal at the end) with a tankard in his hand while he drinks.
-- 90224 Light the Powder: he works at the keg, then fire on everyone hit.
DELETE FROM spellvisual WHERE id IN (90223, 90224);
CREATE TEMPORARY TABLE _i569_vis8 SELECT * FROM spellvisual WHERE id = 147;
UPDATE _i569_vis8 SET id = 90223, precast_kit = 90225, cast_kit = 90230;
INSERT INTO spellvisual SELECT * FROM _i569_vis8;
DROP TEMPORARY TABLE _i569_vis8;
CREATE TEMPORARY TABLE _i569_vis9 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis9 SET id = 90224, precast_kit = 90226, state_kit = 0, impact_kit = 608;
INSERT INTO spellvisual SELECT * FROM _i569_vis9;
DROP TEMPORARY TABLE _i569_vis9;

-- == Mr. Smite, Mythic only: Anchor Throw ==
-- 90225 his cast (wind-up, throw), 90226 the mark, 90227 the anchor in flight (no cast kit: with a kit animation the
-- client holds the missile until that animation's event), 90228 the hit: stock 11055 (Scourge Hook) without its throw
-- animation, which he has just done.
DELETE FROM spellvisual WHERE id BETWEEN 90225 AND 90228;
CREATE TEMPORARY TABLE _i569_vis10 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis10 SET id = 90225, precast_kit = 90231, cast_kit = 90232, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis10;
UPDATE _i569_vis10 SET id = 90226, precast_kit = 0, cast_kit = 0, state_kit = 90233;
INSERT INTO spellvisual SELECT * FROM _i569_vis10;
DROP TEMPORARY TABLE _i569_vis10;
CREATE TEMPORARY TABLE _i569_vis11 SELECT * FROM spellvisual WHERE id = 8306;
UPDATE _i569_vis11 SET id = 90227, cast_kit = 0, impact_kit = 0, missile_model = 90130, missile_cast_offset_z = 1.5;
INSERT INTO spellvisual SELECT * FROM _i569_vis11;
DROP TEMPORARY TABLE _i569_vis11;
CREATE TEMPORARY TABLE _i569_vis12 SELECT * FROM spellvisual WHERE id = 11055;
UPDATE _i569_vis12 SET id = 90228, cast_kit = 90235;
INSERT INTO spellvisual SELECT * FROM _i569_vis12;
DROP TEMPORARY TABLE _i569_vis12;

-- == Cookie, all difficulties ==
-- 90229 Feast Table: clone of stock 147 (Cookie's Cooking: food heal at the end), he eats a leg of meat.
DELETE FROM spellvisual WHERE id = 90229;
CREATE TEMPORARY TABLE _i569_vis13 SELECT * FROM spellvisual WHERE id = 147;
UPDATE _i569_vis13 SET id = 90229, precast_kit = 90236, cast_kit = 90237;
INSERT INTO spellvisual SELECT * FROM _i569_vis13;
DROP TEMPORARY TABLE _i569_vis13;

-- == Cookie, Heroic + Mythic: Soup's On ==
-- 90230 he pours it, 90231 the pool on the ground.
DELETE FROM spellvisual WHERE id IN (90230, 90231);
CREATE TEMPORARY TABLE _i569_vis14 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis14 SET id = 90230, precast_kit = 90238, cast_kit = 90239, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis14;
UPDATE _i569_vis14 SET id = 90231, precast_kit = 0, cast_kit = 0, state_kit = 90240;
INSERT INTO spellvisual SELECT * FROM _i569_vis14;
DROP TEMPORARY TABLE _i569_vis14;

-- == Cookie, Mythic only: Rotten Ingredients ==
-- 90232 his cast (wind-up, throw), 90233 the mark, 90235 the puddle, 90234 the sack in flight (missile motion 38: spins in
-- an arc; no cast kit, or the client holds the missile until that animation's event).
DELETE FROM spellvisual WHERE id BETWEEN 90232 AND 90235;
CREATE TEMPORARY TABLE _i569_vis15 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis15 SET id = 90232, precast_kit = 90241, cast_kit = 90242, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis15;
UPDATE _i569_vis15 SET id = 90233, precast_kit = 0, cast_kit = 0, state_kit = 90243;
INSERT INTO spellvisual SELECT * FROM _i569_vis15;
UPDATE _i569_vis15 SET id = 90235, state_kit = 90245;
INSERT INTO spellvisual SELECT * FROM _i569_vis15;
DROP TEMPORARY TABLE _i569_vis15;
CREATE TEMPORARY TABLE _i569_vis16 SELECT * FROM spellvisual WHERE id = 8306;
UPDATE _i569_vis16 SET id = 90234, cast_kit = 0, impact_kit = 0, missile_model = 90133, missile_motion = 38, missile_cast_offset_z = 1.5;
INSERT INTO spellvisual SELECT * FROM _i569_vis16;
DROP TEMPORARY TABLE _i569_vis16;

-- == Captain Greenskin, Heroic + Mythic: Powder Keg Fuse ==
-- 90236 he lights the fuse, 90237 a piece of fuse, 90238 the spark. The blast uses Mr. Smite's 90224.
DELETE FROM spellvisual WHERE id BETWEEN 90236 AND 90238;
CREATE TEMPORARY TABLE _i569_vis17 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis17 SET id = 90236, precast_kit = 90246, cast_kit = 0, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis17;
UPDATE _i569_vis17 SET id = 90237, precast_kit = 0, state_kit = 90247;
INSERT INTO spellvisual SELECT * FROM _i569_vis17;
UPDATE _i569_vis17 SET id = 90238, state_kit = 90248;
INSERT INTO spellvisual SELECT * FROM _i569_vis17;
DROP TEMPORARY TABLE _i569_vis17;

-- == Captain Greenskin, Mythic only: Boarding Party ==
-- 90239 the pirate's rope, from the stock Rope 69701. missile_attachment 4 = it starts at his right hand: the client reads
--   this field through its table s_effectAttachmentIds (4 = M2 attachment 22; 1 = attachment 34, the chest).
-- 90240 how he hangs on it: a STATE kit, because only a state kit's animation goes before the flying animation and moves
--   the whole body. A channel kit's 474 would only move his upper body, with swimming legs.
DELETE FROM spellvisual WHERE id IN (90239, 90240);
CREATE TEMPORARY TABLE _i569_vis18 SELECT * FROM spellvisual WHERE id = 14731;
UPDATE _i569_vis18 SET id = 90239, channel_kit = 90249, missile_attachment = 4;
INSERT INTO spellvisual SELECT * FROM _i569_vis18;
DROP TEMPORARY TABLE _i569_vis18;
CREATE TEMPORARY TABLE _i569_vis19 SELECT * FROM spellvisual WHERE id = 90237;
UPDATE _i569_vis19 SET id = 90240, state_kit = 90250;
INSERT INTO spellvisual SELECT * FROM _i569_vis19;
DROP TEMPORARY TABLE _i569_vis19;

-- == Edwin VanCleef, Heroic + Mythic: Fan of Knives ==
-- 90241 his cast (cone, throw), 90242 a knife in flight: stock 13008 of the rogue spell (no cast kit, or the client holds the
-- missile until that animation's event), 90243 the hit: impact of the rogue spell.
DELETE FROM spellvisual WHERE id BETWEEN 90241 AND 90243;
CREATE TEMPORARY TABLE _i569_vis20 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis20 SET id = 90241, precast_kit = 90251, cast_kit = 90252, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis20;
UPDATE _i569_vis20 SET id = 90243, precast_kit = 0, cast_kit = 0, impact_kit = 11408;
INSERT INTO spellvisual SELECT * FROM _i569_vis20;
DROP TEMPORARY TABLE _i569_vis20;
CREATE TEMPORARY TABLE _i569_vis21 SELECT * FROM spellvisual WHERE id = 13008;
UPDATE _i569_vis21 SET id = 90242;
INSERT INTO spellvisual SELECT * FROM _i569_vis21;
DROP TEMPORARY TABLE _i569_vis21;

-- == Edwin VanCleef, Mythic only: Vanish and Ambush ==
-- 90244 the mark, 90245 his stab: cast kit of the rogue's Ambush, 90246 the hit: impact kit of the rogue's Ambush.
DELETE FROM spellvisual WHERE id BETWEEN 90244 AND 90246;
CREATE TEMPORARY TABLE _i569_vis22 SELECT * FROM spellvisual WHERE id = 8182;
UPDATE _i569_vis22 SET id = 90244, precast_kit = 0, cast_kit = 0, state_kit = 90254;
INSERT INTO spellvisual SELECT * FROM _i569_vis22;
UPDATE _i569_vis22 SET id = 90245, cast_kit = 253, state_kit = 0;
INSERT INTO spellvisual SELECT * FROM _i569_vis22;
UPDATE _i569_vis22 SET id = 90246, cast_kit = 0, impact_kit = 410;
INSERT INTO spellvisual SELECT * FROM _i569_vis22;
DROP TEMPORARY TABLE _i569_vis22;

-- == Miner Johnson, Mythic only: Pickaxe Boomerang ==
-- 90247 his cast (wind-up, throw), 90248 the pick on its way out: from his right hand (missile_attachment 4), 90249 on its way
-- back: from an invisible creature that hangs 1.5 yd above the floor. Missile motion 701: spins end over end on a straight line; the stock
-- boomerang motions fly in a curve beside the lane. No cast kit on the missiles, or the client holds them until that animation's
-- event. 90250 the lane, 90251 the pick stuck in the wall. 90252 the hit: impact kit of Heroic Throw.
DELETE FROM spellvisual WHERE id BETWEEN 90247 AND 90252;
CREATE TEMPORARY TABLE _i569_vis23 SELECT * FROM spellvisual WHERE id = 90241;
UPDATE _i569_vis23 SET id = 90247, precast_kit = 90255, cast_kit = 90256;
INSERT INTO spellvisual SELECT * FROM _i569_vis23;
UPDATE _i569_vis23 SET id = 90250, precast_kit = 0, cast_kit = 0, state_kit = 90257;
INSERT INTO spellvisual SELECT * FROM _i569_vis23;
UPDATE _i569_vis23 SET id = 90251, state_kit = 90258;
INSERT INTO spellvisual SELECT * FROM _i569_vis23;
UPDATE _i569_vis23 SET id = 90252, state_kit = 0, impact_kit = 12327;
INSERT INTO spellvisual SELECT * FROM _i569_vis23;
DROP TEMPORARY TABLE _i569_vis23;
CREATE TEMPORARY TABLE _i569_vis24 SELECT * FROM spellvisual WHERE id = 90242;
UPDATE _i569_vis24 SET id = 90248, missile_model = 90141, missile_motion = 701;
INSERT INTO spellvisual SELECT * FROM _i569_vis24;
UPDATE _i569_vis24 SET id = 90249, missile_attachment = 4294967295;
INSERT INTO spellvisual SELECT * FROM _i569_vis24;
DROP TEMPORARY TABLE _i569_vis24;
