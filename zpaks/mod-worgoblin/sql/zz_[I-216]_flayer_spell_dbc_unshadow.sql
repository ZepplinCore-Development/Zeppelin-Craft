-- ACI-216 Worgen racial Flayer (68978): remove mod-worgoblin's spell_dbc shadow row.
-- spell_dbc overrides Spell.dbc on the server (DBCDatabaseLoader). The module's row
-- (data/sql/db-world/workflow/spell_dbc.sql) still has the old targeting, SpellFamily 3
-- (Mage) and the effect-2 cast-time spellmod on mask_3 bit 6, while ACF-001 moved
-- Skinning to SpellFamily 14 / mask_1 bit 8 and retargeted Flayer to match
-- (zpaks/zep-professions/dbc/[F-001]_spell.sql). With the row gone the server reads
-- Flayer from Spell.dbc, which carries the retarget. Needs a worldserver restart.
DELETE FROM `spell_dbc` WHERE `ID` = 68978;
