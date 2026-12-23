-- I-328 spell 71658 "Egg-splosive Barrage" — the Mechashark's volley fired projectiles
-- with no model.
--
-- Identical defect to I-323's 71657 "Deadly Egg Barrage", one spell over: the emitter
-- zeroed `missile_model` because Cata effectname 6246 has no 3.3.5a row pointing at its
-- .mdx, and `has_missile` = 1 with `missile_model` = 0 is a missile the client cannot
-- draw. I-323 already created the effectname for that mesh (90101,
-- `world\generic\passivedoodads\eastereggs\easteregg05.mdx`) — the two barrages throw
-- the same giant Easter egg, so this reuses it rather than minting a second row.
--
-- Restored from the 4.3.4 SpellVisual.dbc row for 15156, which the emitter also zeroed:
--   missile_sound   14336 — our stock `RocketMultipleMissilesLoop.wav` (donor 23820
--                   `.ogg`; the .wav/.ogg stem trap, resolved the same way in I-323)
--   flags           1
--   impact_area_kit 11162 — present in our spellvisualkit already, just unreferenced
-- `missile_motion` is left 0: the donor's 20 is a Cata SpellMissileMotion id with no
-- 3.3.5a counterpart, and 0 (straight line) is the safe default.
--
-- AUTO-owned row -> one consolidated UPDATE.
UPDATE spellvisual SET
  `missile_model` = 90101,
  `missile_sound` = 14336,
  `impact_area_kit` = 11162,
  `flags` = 1
WHERE id = 15156;

-- I-328 spell 71659 "Freakin' Laser Beam" fired from the wrong place, not the eyes.
--
-- The visible laser is a SpellChainEffects beam, not a missile: cast kit 14540 has
-- char_proc_1 = 0 (chain) with char_param_0_1 = 498 (Beam_FireRed). The client starts
-- the beam at LightningObject::GetCasterPosition (wowdecomp SpellVisuals.cpp:70):
-- s_effectAttachmentIds[missile_attachment] plus (cast_offset_x, -cast_offset_y,
-- cast_offset_z) in that attachment's frame. missile_attachment 5 -> M2 attachment 17
-- Breath, the same point the eye lights hang off (kit 14016, bone 26 identity rest).
-- The donor offset y 0.75 was set for the STOCK hammerhead (half-width 1.65); on the
-- HD mesh (patch-hd-everything, half-width 1.21) it put the beam start out past the
-- head. Set it to the signed-off eye-light offset (0.017, +-0.43, 0.105) so the beam
-- leaves one eye. A chain has one source, so one eye, as on retail.
-- AUTO-owned row -> one consolidated UPDATE.
UPDATE spellvisual SET
  `missile_cast_offset_x` = 0.017,
  `missile_cast_offset_y` = 0.43,
  `missile_cast_offset_z` = 0.105
WHERE id = 15153;
