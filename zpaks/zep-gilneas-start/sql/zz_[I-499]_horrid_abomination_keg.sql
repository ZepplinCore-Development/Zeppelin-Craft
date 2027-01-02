-- ============================================================================
-- ACI-499 / ACI-527 14348 You Can't Take 'Em Alone - the keg on a Horrid Abomination
-- ============================================================================
-- Black Gunpowder Keg 85105 -> 69094 Toss Keg -> 68555 Keg Placed on a Horrid Abomination 36231
-- -> its SPELLHIT row 0 -> actionlist 3623100, which this file owns completely:
--   talk, root, 3.5 s fuse, phase 1, Prince Liam 36140 shoots, explosion, death.
-- The quest credit is its phase-1 DEATH row 3 (33 -> 36233 to players within 26 yd).
--
-- Why not the donor chain (order 98914 -> Liam's SPELLHIT -> 68559 -> 68561 -> SPELLHIT row 1 ->
-- 68560): every link can miss, and about 1 keg in 20 then sat on the head for ever. Here Liam's
-- shot (68559) is only the picture; the explosion and the death do not depend on him.
--   * Row 3 is a CROSS_CAST (86: caster = closest Liam within 200 yd, target = self), because
--     SMART_ACTION_CAST never fires at a ROOTED target in melee range. Flags 1, not triggered.
--   * 68560 has a 0.5 s cast time and must be cast normally (the client shows no fireball for the
--     triggered cast) and must finish before the death, or it is interrupted: row 4, then the kill
--     1.5 s later. 68560 is death persistent, so the corpse stays transformed (invisible).
--   * 68560 itself kills nobody (SCRIPT_EFFECT without a script), hence KILL_UNIT in row 7.
--   * Row 6 sets phase 1 again: an evade during the fuse resets it, and the credit needs it.
-- Rows 1 and 2 of 36231 (explode on 68561) are removed, or it would explode twice.
--
-- Overrides generated rows of creatures the port owns: this file sorts after [AUTO,F-242].
-- ============================================================================

DELETE FROM smart_scripts WHERE entryorguid = 36231 AND source_type = 0 AND id IN (1, 2, 6);

DELETE FROM smart_scripts WHERE entryorguid = 3623100 AND source_type = 9;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (3623100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Talk'),
  (3623100, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 11, 42716, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Root self'),
  (3623100, 9, 2, 0, 0, 0, 100, 0, 3500, 3500, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Phase 1 (death pays the credit)'),
  (3623100, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 86, 68559, 1, 19, 36140, 200, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Prince Liam shoots it'),
  (3623100, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 11, 68560, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Explosion (0.5 s cast)'),
  (3623100, 9, 5, 0, 0, 0, 100, 0, 1500, 1500, 0, 0, 18, 33554432, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Not selectable'),
  (3623100, 9, 6, 0, 0, 0, 100, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Phase 1 again (evade resets it)'),
  (3623100, 9, 7, 0, 0, 0, 100, 0, 0, 0, 0, 0, 51, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Horrid Abomination - Keg - Kill self -> credit 36233');
