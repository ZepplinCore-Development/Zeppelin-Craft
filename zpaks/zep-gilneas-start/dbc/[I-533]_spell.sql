-- ACI-533 quest 14204 From the Shadows: the turn-in's hidden reward cast 43511 Force Dismiss
-- Plaguehound makes the player cast 43687 "Quest - Dismiss Plaguehound" (DUMMY, TARGET_UNIT_PET),
-- whose hit despawns the Gilnean Mastiff 35631 (its SAI row 7). Stock range 4 is 30 yd: a mastiff
-- still fighting a lurker 51 yd away when the player handed in got SMSG_CAST_FAILED and stayed out
-- (Track A 2026-12-20). The donor's C++ despawned it on the quest status at any distance; range 13
-- (Anywhere) does the same. TARGET_UNIT_PET only ever picks the caster's own pet, and 43687 has no
-- script, so the only other user (stock 11227 -> 43511) is unaffected.
UPDATE spell SET range_index = 13 WHERE id = 43687;  -- was 4 (30 yd)
