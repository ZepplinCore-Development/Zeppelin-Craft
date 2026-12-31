-- ACI-569: kits of visual 90211 (Ground Smash), clones of stock 2409 (12734's cast kit, shake 7).
-- 90211 precast: anim 125 ChannelCastOmni, which loops on the ogre: he swings the hammer over his head.
-- 90212 cast: anim 181 DragonStomp (0.5 s): he drives it into the ground; dust ring 3388 (Dust Nova x2),
--       sound 3090 ThunderClap.
DELETE FROM spellvisualkit WHERE id IN (90211, 90212);
CREATE TEMPORARY TABLE _i569_kit SELECT * FROM spellvisualkit WHERE id = 2409;
UPDATE _i569_kit SET id = 90211, anim_id = 125, shake_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit;
UPDATE _i569_kit SET id = 90212, anim_id = 181, base_effect = 3388, sound_id = 3090, shake_id = 7;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit;
DROP TEMPORARY TABLE _i569_kit;

-- == Sneed's Shredder + Sneed, Heroic + Mythic ==
-- 90213 Overdrive cast: clone of stock 660 (red glow), anim 111: the shredder raises and swings its saw.
--       The 8 yd saw ring 90121 shows from the start of the cast, as the warning.
--       The model has no Whirlwind (126) animation, so the channel keeps the walk (anim -1).
-- 90214 Overdrive channel: clone of 660 (red glow, whirlwind loop sound) with the same saw ring.
-- 90215 Oil Slick / 90216 Burning Oil: clones of stock 8044 (flame patch on the ground) with oil 90120 / fire 90122.
DELETE FROM spellvisualkit WHERE id IN (90213, 90214, 90215, 90216);
CREATE TEMPORARY TABLE _i569_kit2 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit2 SET id = 90213, anim_id = 111, base_effect = 90121, sound_id = 3700;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit2;
UPDATE _i569_kit2 SET id = 90214, anim_id = 4294967295, base_effect = 90121, sound_id = 4354;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit2;
DROP TEMPORARY TABLE _i569_kit2;
CREATE TEMPORARY TABLE _i569_kit3 SELECT * FROM spellvisualkit WHERE id = 8044;
UPDATE _i569_kit3 SET id = 90215, base_effect = 90120;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit3;
UPDATE _i569_kit3 SET id = 90216, base_effect = 90122, sound_id = 11835;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit3;
DROP TEMPORARY TABLE _i569_kit3;

-- == Sneed's Shredder + Sneed, Mythic only ==
-- 90217 Sawblade Launch cast: anim 108 ReadyThrown (loops on the shredder), lane 90124 at his feet, saw loop sound.
-- 90218 Sawblade Launch throw: anim 107 AttackThrown, shredder saw attack sound.
-- 90219 Sticky Bomb throw: clone of 239 (dynamite throw) with a bomb in the hand.
-- 90220 Sticky Bomb on the player: countdown over the head, range ring on the ground.
DELETE FROM spellvisualkit WHERE id BETWEEN 90217 AND 90220;
CREATE TEMPORARY TABLE _i569_kit4 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit4 SET id = 90217, anim_id = 108, base_effect = 90124, sound_id = 3700;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit4;
UPDATE _i569_kit4 SET id = 90218, anim_id = 107, base_effect = 0, sound_id = 10862;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit4;
DROP TEMPORARY TABLE _i569_kit4;
CREATE TEMPORARY TABLE _i569_kit5 SELECT * FROM spellvisualkit WHERE id = 239;
UPDATE _i569_kit5 SET id = 90219, right_hand_effect = 1862;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit5;
DROP TEMPORARY TABLE _i569_kit5;
CREATE TEMPORARY TABLE _i569_kit6 SELECT * FROM spellvisualkit WHERE id = 2950;
UPDATE _i569_kit6 SET id = 90220, head_effect = 90126, base_effect = 90125;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit6;
DROP TEMPORARY TABLE _i569_kit6;

-- == Gilnid, Mythic only ==
-- 90221 Pour the Crucible cast: anim 52 ReadySpellOmni, red glow; 90222 its end: anim 54 SpellCastOmni.
-- 90223 marked lane 90127 + steam sound; 90224 molten metal 90128 + stock lava flow sound.
DELETE FROM spellvisualkit WHERE id BETWEEN 90221 AND 90224;
CREATE TEMPORARY TABLE _i569_kit7 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit7 SET id = 90221, anim_id = 52, base_effect = 0, sound_id = 3381;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit7;
UPDATE _i569_kit7 SET id = 90222, anim_id = 54, sound_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit7;
DROP TEMPORARY TABLE _i569_kit7;
CREATE TEMPORARY TABLE _i569_kit8 SELECT * FROM spellvisualkit WHERE id = 8044;
UPDATE _i569_kit8 SET id = 90223, base_effect = 90127, sound_id = 3381;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit8;
UPDATE _i569_kit8 SET id = 90224, base_effect = 90128, sound_id = 3052;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit8;
DROP TEMPORARY TABLE _i569_kit8;

-- == Mr. Smite, Heroic + Mythic ==
-- 90225 drinking: tankard in the hand, drinking sound (the script plays the drink emote every 2 s).
-- 90226 lighting the powder: anim 123 UseStandingLoop, sizzle sound.
-- 90228 the powder keg explodes, 90229 a keg breaks: sent by the script (SMSG_PLAY_SPELL_VISUAL) to the marker at the keg.
-- 90229 uses the low dust nova at half size (5382); 4716 fills the screen. 90230 his last swig: stock 237 with the tankard
-- in place of Cookie's red potion.
DELETE FROM spellvisualkit WHERE id IN (90225, 90226, 90228, 90229, 90230);
CREATE TEMPORARY TABLE _i569_kit9 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit9 SET id = 90225, base_effect = 0, right_hand_effect = 417, sound_id = 3373;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit9;
UPDATE _i569_kit9 SET id = 90226, anim_id = 123, right_hand_effect = 0, sound_id = 6763;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit9;
UPDATE _i569_kit9 SET id = 90228, anim_id = 4294967295, base_effect = 4715, sound_id = 11564, shake_id = 4;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit9;
UPDATE _i569_kit9 SET id = 90229, base_effect = 5382, sound_id = 12143, shake_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit9;
DROP TEMPORARY TABLE _i569_kit9;
CREATE TEMPORARY TABLE _i569_kit10 SELECT * FROM spellvisualkit WHERE id = 237;
UPDATE _i569_kit10 SET id = 90230, right_weapon_effect = 0, right_hand_effect = 417;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit10;
DROP TEMPORARY TABLE _i569_kit10;

-- == Mr. Smite, Mythic only: Anchor Throw ==
-- 90231 wind-up: anim 108 ReadyThrown + rattling chain; 90232 throw: anim 107 AttackThrown.
-- 90233 the mark on the ground (90129). 90234 the anchor lands: low dust + heavy metal hit, sent by the script to the mark.
-- 90235 the iron chain from him to whoever is caught: stock 10198 without its throw animation.
DELETE FROM spellvisualkit WHERE id BETWEEN 90231 AND 90235;
CREATE TEMPORARY TABLE _i569_kit11 SELECT * FROM spellvisualkit WHERE id = 90229;
UPDATE _i569_kit11 SET id = 90231, anim_id = 108, base_effect = 0, sound_id = 12214, shake_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit11;
UPDATE _i569_kit11 SET id = 90232, anim_id = 107, sound_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit11;
UPDATE _i569_kit11 SET id = 90234, anim_id = 4294967295, base_effect = 5382, sound_id = 982, shake_id = 4;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit11;
DROP TEMPORARY TABLE _i569_kit11;
CREATE TEMPORARY TABLE _i569_kit12 SELECT * FROM spellvisualkit WHERE id = 8044;
UPDATE _i569_kit12 SET id = 90233, base_effect = 90129;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit12;
DROP TEMPORARY TABLE _i569_kit12;
CREATE TEMPORARY TABLE _i569_kit13 SELECT * FROM spellvisualkit WHERE id = 10198;
UPDATE _i569_kit13 SET id = 90235, anim_id = 4294967295;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit13;
DROP TEMPORARY TABLE _i569_kit13;

-- == Cookie, all difficulties: Feast Table ==
-- 90236 eating: a leg of meat (stock effect 3537) in his hand, eating sound (the script plays the eat emote every 1.5 s).
-- 90237 the last bite: stock 237 with the meat in place of the red potion.
DELETE FROM spellvisualkit WHERE id IN (90236, 90237);
CREATE TEMPORARY TABLE _i569_kit14 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit14 SET id = 90236, base_effect = 0, right_hand_effect = 3537, sound_id = 45;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit14;
DROP TEMPORARY TABLE _i569_kit14;
CREATE TEMPORARY TABLE _i569_kit15 SELECT * FROM spellvisualkit WHERE id = 237;
UPDATE _i569_kit15 SET id = 90237, right_weapon_effect = 0, right_hand_effect = 3537, sound_id = 45;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit15;
DROP TEMPORARY TABLE _i569_kit15;

-- == Cookie, Heroic + Mythic: Soup's On ==
-- 90238 he lifts a bucket (stock effect 3618; anim 108 ReadyThrown, which loops on the murloc), stirring sound.
-- 90239 he pours it out: anim 107 AttackThrown, splash. 90240 the pool on the ground + bubbling cauldron loop.
DELETE FROM spellvisualkit WHERE id BETWEEN 90238 AND 90240;
CREATE TEMPORARY TABLE _i569_kit16 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit16 SET id = 90238, anim_id = 108, base_effect = 0, right_hand_effect = 3618, sound_id = 7035;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit16;
UPDATE _i569_kit16 SET id = 90239, anim_id = 107, sound_id = 12142;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit16;
DROP TEMPORARY TABLE _i569_kit16;
CREATE TEMPORARY TABLE _i569_kit17 SELECT * FROM spellvisualkit WHERE id = 8044;
UPDATE _i569_kit17 SET id = 90240, base_effect = 90131, sound_id = 3379;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit17;
DROP TEMPORARY TABLE _i569_kit17;

-- == Cookie, Mythic only: Rotten Ingredients ==
-- 90241 wind-up with a sack in his hand (anim 108 ReadyThrown, as for the soup); 90242 throw: anim 107 AttackThrown.
-- 90243 the mark on the ground. 90244 the sack bursts: green splash (stock effect 621) + stock pumpkin burst sound,
--   sent by the script to the marker. 90245 the puddle at the heap + fly buzz loop (the heap's model has the flies).
DELETE FROM spellvisualkit WHERE id BETWEEN 90241 AND 90245;
CREATE TEMPORARY TABLE _i569_kit18 SELECT * FROM spellvisualkit WHERE id = 660;
UPDATE _i569_kit18 SET id = 90241, anim_id = 108, base_effect = 0, right_hand_effect = 90135, sound_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit18;
UPDATE _i569_kit18 SET id = 90242, anim_id = 107, right_hand_effect = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit18;
UPDATE _i569_kit18 SET id = 90244, anim_id = 4294967295, base_effect = 621, sound_id = 11837;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit18;
DROP TEMPORARY TABLE _i569_kit18;
CREATE TEMPORARY TABLE _i569_kit19 SELECT * FROM spellvisualkit WHERE id = 8044;
UPDATE _i569_kit19 SET id = 90243, base_effect = 90132, sound_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit19;
UPDATE _i569_kit19 SET id = 90245, base_effect = 90134, sound_id = 1575;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit19;
DROP TEMPORARY TABLE _i569_kit19;

-- == Captain Greenskin, Heroic + Mythic: Powder Keg Fuse ==
-- 90246 he bends down with a torch (stock effect 3032) in his hand: anim 123 UseStandingLoop, sizzle sound.
-- 90247 a piece of fuse on the ground, 90248 the spark + the sizzle sound of burning powder.
DELETE FROM spellvisualkit WHERE id BETWEEN 90246 AND 90248;
CREATE TEMPORARY TABLE _i569_kit20 SELECT * FROM spellvisualkit WHERE id = 90226;
UPDATE _i569_kit20 SET id = 90246, right_hand_effect = 3032;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit20;
DROP TEMPORARY TABLE _i569_kit20;
CREATE TEMPORARY TABLE _i569_kit21 SELECT * FROM spellvisualkit WHERE id = 8044;
UPDATE _i569_kit21 SET id = 90247, base_effect = 90136;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit21;
UPDATE _i569_kit21 SET id = 90248, base_effect = 90137, sound_id = 6763;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit21;
DROP TEMPORARY TABLE _i569_kit21;

-- == Captain Greenskin, Mythic only: Boarding Party ==
-- 90249 the rope (stock kit 9901, chain effect 682 RopeBeam), no animation of its own.
-- 90250 anim 474 Strangulate = both fists together in front of his chin, legs dangling: he hangs on the rope.
DELETE FROM spellvisualkit WHERE id IN (90249, 90250);
CREATE TEMPORARY TABLE _i569_kit22 SELECT * FROM spellvisualkit WHERE id = 9901;
UPDATE _i569_kit22 SET id = 90249, anim_id = 4294967295;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit22;
DROP TEMPORARY TABLE _i569_kit22;
CREATE TEMPORARY TABLE _i569_kit23 SELECT * FROM spellvisualkit WHERE id = 90247;
UPDATE _i569_kit23 SET id = 90250, anim_id = 474, base_effect = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit23;
DROP TEMPORARY TABLE _i569_kit23;

-- == Edwin VanCleef, Heroic + Mythic: Fan of Knives ==
-- 90251 wind-up: anim 108 ReadyThrown, the rogue spell's glowing knives (stock effect 4813) at both weapons, the cone on the
--   ground. 90252 throw: anim 107 AttackThrown + the sound of the rogue spell.
DELETE FROM spellvisualkit WHERE id IN (90251, 90252);
CREATE TEMPORARY TABLE _i569_kit24 SELECT * FROM spellvisualkit WHERE id = 90232;
UPDATE _i569_kit24 SET id = 90251, anim_id = 108, base_effect = 90138, left_weapon_effect = 4813, right_weapon_effect = 4813, sound_id = 0, shake_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit24;
UPDATE _i569_kit24 SET id = 90252, anim_id = 107, base_effect = 0, left_weapon_effect = 0, right_weapon_effect = 0, sound_id = 13913;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit24;
DROP TEMPORARY TABLE _i569_kit24;

-- == Edwin VanCleef, Mythic only: Vanish and Ambush ==
-- 90253 the smoke where he disappears and comes back: stock 404 (Vanish) without its animation, sent by the script to a helper
--   creature. 90254 the mark on the ground (90139).
DELETE FROM spellvisualkit WHERE id IN (90253, 90254);
CREATE TEMPORARY TABLE _i569_kit25 SELECT * FROM spellvisualkit WHERE id = 404;
UPDATE _i569_kit25 SET id = 90253, anim_id = 4294967295;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit25;
DROP TEMPORARY TABLE _i569_kit25;
CREATE TEMPORARY TABLE _i569_kit26 SELECT * FROM spellvisualkit WHERE id = 90233;
UPDATE _i569_kit26 SET id = 90254, base_effect = 90139;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit26;
DROP TEMPORARY TABLE _i569_kit26;

-- == Miner Johnson, Mythic only: Pickaxe Boomerang ==
-- 90255 wind-up: anim 108 ReadyThrown. 90256 throw: anim 107 AttackThrown + the sound of the warrior's Heroic Throw.
-- 90257 the lane on the ground (90140). 90258 the pick stuck in the wall (90141) + pick on rock sound.
DELETE FROM spellvisualkit WHERE id BETWEEN 90255 AND 90258;
CREATE TEMPORARY TABLE _i569_kit27 SELECT * FROM spellvisualkit WHERE id = 90252;
UPDATE _i569_kit27 SET id = 90255, anim_id = 108, sound_id = 0;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit27;
UPDATE _i569_kit27 SET id = 90256, anim_id = 107, sound_id = 15229;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit27;
DROP TEMPORARY TABLE _i569_kit27;
CREATE TEMPORARY TABLE _i569_kit28 SELECT * FROM spellvisualkit WHERE id = 90254;
UPDATE _i569_kit28 SET id = 90257, base_effect = 90140;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit28;
UPDATE _i569_kit28 SET id = 90258, base_effect = 90141, sound_id = 3782;
INSERT INTO spellvisualkit SELECT * FROM _i569_kit28;
DROP TEMPORARY TABLE _i569_kit28;
