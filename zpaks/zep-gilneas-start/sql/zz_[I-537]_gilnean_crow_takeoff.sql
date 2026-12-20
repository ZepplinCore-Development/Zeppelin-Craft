-- ACI-537: Gilnean Crow 50260 flocks - take-off when a player walks up.
--
-- 1) Never seen at its spawns.
-- Donor SAI (OOC_LOS, not-hostile, 10 yd -> action list 5026000: random fly 100 yd, despawn after 5 s)
-- is meant to make the flock take off when a player walks up. The donor row has no PlayerOnly field,
-- so it ported as event_param5 = 0 and any non-hostile unit triggers it - including the crow's own
-- flock mates 1-5 yd away. AC forces a relocation notify on every respawn (Creature::Respawn,
-- m_last_notify_position = -5000), so each respawned crow sees its neighbours, flies off and despawns
-- again for 300 s: after the first take-off of a boot the flocks never come back
-- (characters.creature_respawn showed every flock re-despawning seconds after each respawn).
-- PlayerOnly = 1: only a player sets them off, as on retail.
--
-- 2) Glided off without flapping, at a crawl.
-- The crows perch with stand state SIT (addon bytes1 0x03000001, byte 0 = 1, the RAVEN.M2 SitGround
-- pose) on the ground, so AC's UpdateMovementFlags gives them no CAN_FLY / DISABLE_GRAVITY (not in
-- the air). The donor action list then launched a plain ground spline (MoveRandom, walk flag, no
-- Flying spline flag) at speed_walk 0.5 = 1.25 yd/s, and nothing ever stood the crow up: the 3.3.5
-- client slid the perched SitGround pose upward at walking pace. RAVEN.M2 has no Walk/Run at all;
-- its only travel animation is Fly (135). Retail crows burst up flapping and are gone in seconds.
-- Linked rows on the OOC_LOS take-off, before the action list moves the crow:
--   1 REMOVE_UNIT_FIELD_BYTES_1 sit (byte 0) -> stand, so the client plays the movement animation;
--   2 SET_FLY fly 1 + disableGravity 1 -> the MoveRandom spline carries the Flying flag -> Fly (135);
--   3 SET_MOVEMENT_SPEED walk 3.2 (8 yd/s) -> MoveRandom always walks (creature_template_movement
--     Random NULL), so the walk speed is the flight speed. 8 yd/s covers ~40 yd before the 5 s despawn.
-- Respawn restores the perch: LoadCreaturesAddon re-applies bytes1 (sit) and UpdateMovementFlags drops
-- CAN_FLY / DISABLE_GRAVITY on the ground. All live via `.reload smart_scripts`.

UPDATE smart_scripts SET event_param5 = 1, link = 1
WHERE entryorguid = 50260 AND source_type = 0 AND id = 0 AND event_type = 10;

DELETE FROM smart_scripts WHERE entryorguid = 50260 AND source_type = 0 AND id IN (1, 2, 3);
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 1,
  link = 2,
  event_type = 61,
  event_chance = 100,
  action_type = 91,
  action_param1 = 1,
  action_param2 = 0,
  target_type = 1,
  comment = 'Gilnean Crow - Linked - Stand up from the perch (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 2,
  link = 3,
  event_type = 61,
  event_chance = 100,
  action_type = 60,
  action_param1 = 1,
  action_param2 = 0,
  action_param3 = 1,
  target_type = 1,
  comment = 'Gilnean Crow - Linked - Set Fly + Disable Gravity (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 3,
  link = 0,
  event_type = 61,
  event_chance = 100,
  action_type = 136,
  action_param1 = 0,
  action_param2 = 3,
  action_param3 = 2,
  target_type = 1,
  comment = 'Gilnean Crow - Linked - Walk speed 3.2 = 8 yd/s flight (ACI-537)';
