-- ACF-259 Better Living Through Chemistry (69045): remove mod-worgoblin's spell_dbc shadow row.
-- spell_dbc overrides Spell.dbc on the server (DBCDatabaseLoader). The module's row has the skill bonus only;
-- the 20% faster casts are in Spell.dbc (zep-professions dbc/[F-259]_spell.sql). Needs a worldserver restart.
DELETE FROM `spell_dbc` WHERE `ID` = 69045;
