-- ACI-615 Rocket Barrage (69041): remove mod-worgoblin's spell_dbc shadow row.
-- spell_dbc overrides Spell.dbc on the server (DBCDatabaseLoader). The module's row
-- (data/sql/db-world/workflow/spell_dbc.sql) still has implicit target 0; without it the server reads the
-- target-enemy row from Spell.dbc (dbc/[I-615]_spell.sql), the same as the client. Needs a worldserver restart.
DELETE FROM `spell_dbc` WHERE `ID` = 69041;
