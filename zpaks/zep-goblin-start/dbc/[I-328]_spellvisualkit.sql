-- I-328 spell 71659 "Freakin' Laser Beam" cast kit 14540: the fire flash played on the
-- shark's chest (attachment 15, under the chin). Move it to breath_effect (attachment 17
-- Breath, between the eyes) so the flash sits where the beam starts
-- ([I-328]_spellvisual.sql, visual 15153). 14540 is used by visual 15153 only, so it is
-- edited in place. State kit 10116 (Fire Precast Hand, chest) is shared with visual
-- 10967 and is left alone; the spell is instant.
-- AUTO-owned row -> one consolidated UPDATE.
UPDATE spellvisualkit SET
  `chest_effect` = 0,
  `breath_effect` = 4184
WHERE id = 14540;
