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
