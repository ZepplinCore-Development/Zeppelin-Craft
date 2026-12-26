-- ACF-194: help text for the custom GM command `.reload phase_definitions` (cs_reload.cpp)
DELETE FROM command WHERE name = 'reload phase_definitions';
INSERT INTO command (name, security, help) VALUES
('reload phase_definitions', 3, 'Syntax: .reload phase_definitions\nReload the phase_definitions table and re-phase all online players. Run .reload conditions first if the phase conditions changed. New terrain swap maps still need a restart.');
