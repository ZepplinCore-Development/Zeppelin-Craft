-- ACI-534 quest 14416 "The Hungry Ettin": the rope of 68940 Rope Channel (SpellVisual 14528,
-- channel kit 16866, ported by the generator) is a SpellChainEffects beam: char_proc_1 = 0
-- (chain) with char_param_0_1 = the SpellChainEffects id. Cata 16866 names chain 1330
-- (Textures\SpellChainEffects\RopeBeam.blp), which 3.3.5a does not have (stock ids end at 1178),
-- so the ported kit draws nothing. Point it at stock chain 682, the same RopeBeam.blp with the
-- same flags (257), joints (51) and smoothness (0.7227) that the stock "Rope" spells 69701/69702/
-- 72687 and Tur's Chains use. The generator does not resolve chain-effect ids (ACI-534 note).
-- 16866 is also the (unused) channel kit of 68908 Rope in Horse, an instant spell.
-- anim_id 124 (ChannelCastDirected) -> -1 (none, as 272 other chain kits have it): the client plays
-- the channel kit's animation in place of the movement animation for as long as the unit channels
-- (CGUnit_C::GetSpellVisualKitAnim), so the roped horse slid along in a standing pose.
UPDATE spellvisualkit SET
  anim_id = 4294967295,
  char_param_0_1 = 682
WHERE id = 16866;
