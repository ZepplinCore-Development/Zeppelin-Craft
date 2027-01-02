-- ACI-745: nobody knows the Hearthstone spell (8690) or Ethereal Portal (75136, once the Reagent Banker) any more.
-- The Hearthstone item 6948 stays and casts 8690 itself, so the 8690 cooldown rows stay too.
-- Idempotent. A server still running with the old starting-spell list teaches both again at every
-- login, so run this once more after the restart that drops the grant.

-- Action bars: the Hearthstone spell button becomes the item button (type 128), the portal button goes.
UPDATE character_action SET action = 6948, type = 128 WHERE action = 8690 AND type = 0;
DELETE FROM character_action WHERE action = 75136 AND type = 0;

DELETE FROM character_spell WHERE spell IN (8690, 75136);
