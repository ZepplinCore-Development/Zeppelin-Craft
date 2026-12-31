-- ACF-184: Summon Guild Bank (42766) retired, the Item Vault replaced it.
-- Idempotent. A server still running with the old starting-spell list saves the spell on
-- newly created characters, so run this once more after the restart that drops the grant.
DELETE FROM character_spell WHERE spell = 42766;
DELETE FROM character_spell_cooldown WHERE spell = 42766;
