-- ============================================================================
-- ACI-499 14348 You Can't Take 'Em Alone - the exploded Horrid Abomination must die
-- ============================================================================
-- Chain (generated SmartAI, zz_[AUTO,F-242]_65_smart_scripts.sql): Black Gunpowder Keg 85105
-- -> 69094 Toss Keg -> 68555 Keg Placed on a Horrid Abomination 36231 -> SPELLHIT 68555 row 0 ->
-- actionlist 3623100 (root, phase 1, then 98914 at Prince Liam 36140) -> Liam's SPELLHIT 98914
-- casts 68559 Shoot -> 68561 on the abomination -> row 1 casts 68560 "Horrid Abomination
-- Explosion" on itself, row 2 makes it unselectable.
--
-- 68560 is SCRIPT_EFFECT (77) + TRANSFORM (56, to Invisible Man 17286) and neither donor has a
-- script for it, so the abomination vanished but never died - and the quest credit is its
-- phase-1 DEATH row 3 (33 -> 36233 to players within 26 yd). Row 6 kills it at the explosion,
-- linked from row 2.
--
-- Fuse (ACI-527, quest 14348's own note): the donor actionlist waits 6.5 s + 0.5 s before it even
-- asks Liam to fire, and his 68559 Shoot then flies up to ~115 yd at speed 30 - 8-11 s from the
-- keg landing to the bang. Row 2 now waits 3.5 s ("This not be good..." still plays first; +2 s at the user's ask 2026-12-20).
--
-- Explosion (ACI-527): 68560 has a 0.5 s cast time, and row 6 kills the caster in the same tick, which
-- interrupted it: the abomination dropped dead without exploding. Row 1 casts it triggered (instant);
-- 68560 is death persistent, so the transform stays on the corpse.
--
-- Liam (ACI-527): SMART_ACTION_CAST never fires at a ROOTED target in melee range (it steps away and
-- retries), so an abomination standing next to him kept its keg for ever. His row 5 uses CROSS_CAST
-- (86, caster = self), which has no such rule.
--
-- Overrides generated rows of creatures the port owns: this file sorts after [AUTO,F-242].
-- ============================================================================

UPDATE smart_scripts SET action_param2 = 2 WHERE entryorguid = 36231 AND source_type = 0 AND id = 1;

UPDATE smart_scripts SET link = 6 WHERE entryorguid = 36231 AND source_type = 0 AND id = 2;

DELETE FROM smart_scripts WHERE entryorguid = 36231 AND source_type = 0 AND id = 6;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (36231, 0, 6, 0, 61, 1, 100, 1, 0, 0, 0, 0, 51, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Linked (exploded) - Kill Self -> death credit 36233 (I-499)');

UPDATE smart_scripts SET event_param1 = 3500, event_param2 = 3500
WHERE entryorguid = 3623100 AND source_type = 9 AND id = 2;

UPDATE smart_scripts SET action_type = 86, action_param1 = 68559, action_param2 = 2, action_param3 = 1
WHERE entryorguid = 36140 AND source_type = 0 AND id = 5;
