-- ACF-220: Gurubashi Bat Rider (14750) = troll rider 900503 (zep-npc-wardrobe) on bat 15303
-- (zep-hd-curated turned the fused BatRider display into the riderless BatTaxi).
--
-- - type_flags 8 (DO_NOT_PLAY_WOUND_ANIM) + 0x800 ALLOW_MOUNTED_COMBAT: Creature::AtEngage
--   dismounts otherwise.
-- - A spawn's creature_addon row replaces the template addon whole, so every spawn that has one
--   (8 of the 16) needs the mount too; the other 8 use the template addon.
-- - The core dismounts at death: the corpse is the troll alone.
-- Jeklik's summoned riders are the same entry (npc_batrider boss mode): template addon, mounted.

-- type_flags was 8
UPDATE creature_template SET type_flags = 2056 WHERE entry = 14750;

-- CreatureDisplayID was 15303 (now the mount)
UPDATE creature_template_model SET CreatureDisplayID = 900503 WHERE CreatureID = 14750 AND Idx = 0;

DELETE FROM creature_template_addon WHERE entry = 14750;
INSERT INTO creature_template_addon SET
  entry = 14750,
  path_id = 0,
  mount = 15303,
  bytes1 = 0,
  bytes2 = 1,
  emote = 0,
  visibilityDistanceType = 0,
  auras = NULL;

-- mount was 0 on every spawn addon of 14750
UPDATE creature_addon ca
  JOIN creature c ON c.guid = ca.guid
SET ca.mount = 15303
WHERE c.id = 14750;
