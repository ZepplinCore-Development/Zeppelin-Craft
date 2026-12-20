-- ACI-533 quest 14204 From the Shadows: the turn-in's hidden reward cast 43511 Force Dismiss
-- Plaguehound makes the player cast 43687 "Quest - Dismiss Plaguehound" (DUMMY, TARGET_UNIT_PET),
-- whose hit despawns the Gilnean Mastiff 35631 (its SAI row 7). Stock range 4 is 30 yd: a mastiff
-- still fighting a lurker 51 yd away when the player handed in got SMSG_CAST_FAILED and stayed out
-- (Track A 2026-12-20). The donor's C++ despawned it on the quest status at any distance; range 13
-- (Anywhere) does the same. TARGET_UNIT_PET only ever picks the caster's own pet, and 43687 has no
-- script, so the only other user (stock 11227 -> 43511) is unaffected.
-- Range alone was not enough: Spell::CheckTarget also tests line of sight to the pet, so a mastiff
-- fighting around a corner of the lurker alley was skipped (Track A s_q13). SPELL_ATTR2_IGNORE_LINE_OF_SIGHT
-- (0x4) drops that check, as the donor's status-based despawn did.
UPDATE spell SET
  range_index = 13,       -- was 4 (30 yd)
  attributes_ex_2 = 0x4   -- was 0; SPELL_ATTR2_IGNORE_LINE_OF_SIGHT
WHERE id = 43687;
