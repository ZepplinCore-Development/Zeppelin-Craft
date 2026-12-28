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
