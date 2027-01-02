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
--
-- 3) Some crows still folded their wings mid-flight (low take-offs, also seen live).
-- MoveRandom picks a destination z of start z + rand x 50, so many legs barely climb. While the crow
-- moves, Creature::Update re-runs UpdateMovementFlags every few yards. Within the ground tolerance it
-- counts as "not in air" and drops CAN_FLY + DISABLE_GRAVITY (SMSG_SPLINE_MOVE_GRAVITY_ENABLE), and
-- the next leg is a ground spline. The client then plays the folded-wing ground pose (RAVEN.M2 has no
-- Walk/Run). flags_extra NO_MOVE_FLAGS_UPDATE (0x200) keeps the take-off flags for the whole flight.
-- Despawn resets DISABLE_GRAVITY (setDeathState), and row 4 clears CAN_FLY/gravity again on respawn,
-- so the crow perches normally (addon bytes1 puts the sit back).
--
-- 4) One caw per flock on take-off (user request). The donor has no take-off sound (no PLAY_SOUND in
-- its SAI, and RAVEN's display has no sound row), so row 5 plays stock SoundEntries 4554 StormCrowAttack
-- (three random A/B/C caws, about 1.2 s, Sound\Creature\StormCrow in common.MPQ, no client patch),
-- positional from the crow (distance 1). Flocks leave together, so a roll per crow piled several caws
-- on top of each other. Event phase 1 = may caw, 2 = silent:
--   8 every reset (spawn, respawn) -> phase 1;
--   5 take-off, phase 1 only -> caw; 6 -> data 10/1 to every live crow within 30 yd (widest flock 18 yd);
--   7 -> itself silent too, because it re-fires while the player stays in range;
--   9 data 10/1 -> silent, in the same server tick, before the next crow checks;
--   10 silent for 10 s -> phase 1, for a crow that was told but never took off.
-- Rows 0-3 have no phase, so every crow still takes off.
-- 5) Client side, not in this file: RAVEN.M2 Fly (135) has two variations at equal weight. Var 1 is a
-- 4 s glide with the wings held still, so half of all take-offs played no flap even with the flight
-- flags right ("they wouldn't always flap", live too). Its weight is set to 0 in zep-gilneas-start's
-- RAVEN.M2 (gitignored; redo after any re-port):
--   zep model anim-weights --anim 135 --weight 0=32767 --weight 1=0 <source-assets raven.M2> <parsed RAVEN.M2>
-- SAI rows are live via `.reload smart_scripts` for new spawns; flags_extra via
-- `.reload creature_template 50260`; spawned flocks re-init their AI only at a worldserver restart.

UPDATE creature_template SET flags_extra = flags_extra | 0x200 WHERE entry = 50260;

UPDATE smart_scripts SET event_param5 = 1, link = 1
WHERE entryorguid = 50260 AND source_type = 0 AND id = 0 AND event_type = 10;

DELETE FROM smart_scripts WHERE entryorguid = 50260 AND source_type = 0 AND id IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10);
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
  link = 5,
  event_type = 61,
  event_chance = 100,
  action_type = 136,
  action_param1 = 0,
  action_param2 = 3,
  action_param3 = 2,
  target_type = 1,
  comment = 'Gilnean Crow - Linked - Walk speed 3.2 = 8 yd/s flight (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 4,
  link = 0,
  event_type = 11,
  event_chance = 100,
  action_type = 60,
  action_param1 = 0,
  action_param2 = 0,
  action_param3 = 0,
  target_type = 1,
  comment = 'Gilnean Crow - On Respawn - Clear Fly + Disable Gravity, perch again (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 5,
  link = 6,
  event_type = 61,
  event_phase_mask = 1,
  event_chance = 100,
  action_type = 4,
  action_param1 = 4554,
  action_param2 = 0,
  action_param3 = 1,
  target_type = 1,
  comment = 'Gilnean Crow - Linked - Caw on take-off, StormCrowAttack, Phase 1 (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 6,
  link = 7,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  action_type = 45,
  action_param1 = 10,
  action_param2 = 1,
  target_type = 11,
  target_param1 = 50260,
  target_param2 = 30,
  target_param3 = 1,
  comment = 'Gilnean Crow - Linked - Silence the flock, Set Data 10 1 (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 7,
  link = 0,
  event_type = 61,
  event_phase_mask = 0,
  event_chance = 100,
  action_type = 22,
  action_param1 = 2,
  target_type = 1,
  comment = 'Gilnean Crow - Linked - Set Event Phase 2, silent (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 8,
  link = 0,
  event_type = 25,
  event_phase_mask = 0,
  event_chance = 100,
  action_type = 22,
  action_param1 = 1,
  target_type = 1,
  comment = 'Gilnean Crow - On Reset - Set Event Phase 1, may caw (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 9,
  link = 0,
  event_type = 38,
  event_phase_mask = 0,
  event_chance = 100,
  event_param1 = 10,
  event_param2 = 1,
  event_param3 = 0,
  event_param4 = 0,
  action_type = 22,
  action_param1 = 2,
  target_type = 1,
  comment = 'Gilnean Crow - On Data Set 10 1 - Set Event Phase 2, silent (ACI-537)';
INSERT INTO smart_scripts SET
  entryorguid = 50260,
  source_type = 0,
  id = 10,
  link = 0,
  event_type = 60,
  event_phase_mask = 2,
  event_chance = 100,
  event_param1 = 10000,
  event_param2 = 10000,
  event_param3 = 10000,
  event_param4 = 10000,
  action_type = 22,
  action_param1 = 1,
  target_type = 1,
  comment = 'Gilnean Crow - After 10 s silent - Set Event Phase 1, may caw, Phase 2 (ACI-537)';
