-- I-343 round 2: hang the rope ladder off the bomber. See
-- [I-343]_spellvisualeffectname.sql for why the chain rendered nothing.
--
-- Donor row (Whitemane SpellVisualKitModelAttach.dbc id 4016): parent kit 14268,
-- effect name 6429, attachment 40, offset (-4.0, 0.0, -6.25), yaw 0, pitch 0.6108650
-- (35 deg), roll 0. Id 4016 is free in our DBC.
--
-- Round 3: the DONOR OFFSET, unchanged. Round 2 re-based it to (-2.157, -0.044, -4.784)
-- on the belief that the rider is not bone-parented (seat 7567 names attachment 14 and no
-- mesh has an M2 attachment 14). That was wrong: VehicleSeat.m_attachmentID is an index
-- into the client table s_seatAttachments (wowdecomp VehiclePassenger_C.cpp:953), and
-- 14 maps to M2 attachment 40 — the same point the ladder hangs from. Rider and ladder
-- therefore move together on any mesh, and the donor's ladder-to-rider relationship
-- holds as authored. The re-base moved the ladder 1.84 yd forward and 1.47 yd up from
-- the rider, which is the gap the tester saw from the side.

DELETE FROM spellvisualkitmodelattach WHERE id = 4016;
INSERT INTO spellvisualkitmodelattach SET
  `id` = 4016,
  `parent_spell_vis_kit_id` = 14268,
  `spell_vis_effect_name_id` = 6429,
  `attachment_id` = 40,
  `offset_x` = -4.0,
  `offset_y` = 0.0,
  `offset_z` = -6.25,
  `yaw` = 0,
  `pitch` = 0.6108650,
  `roll` = 0;
