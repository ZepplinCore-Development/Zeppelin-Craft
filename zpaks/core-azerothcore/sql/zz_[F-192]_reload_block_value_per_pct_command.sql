-- ACF-192: help text for the custom GM command `.reload zep_block_value_per_pct` (cs_reload.cpp)
DELETE FROM command WHERE name = 'reload zep_block_value_per_pct';
INSERT INTO command (name, security, help) VALUES
('reload zep_block_value_per_pct', 3, 'Syntax: .reload zep_block_value_per_pct\nReload the zep_block_value_per_pct table (block value needed for 1% block damage reduction, per level). The next block uses the new values. The character sheet text in the client needs a PATCH-A parse-build.');
