-- ACI-572: Mythic casts the Heroic spell instead of falling back to the Normal one
-- (SpellMgr::GetSpellIdForDifficulty: an empty third slot means the Normal spell on a 5-man Mythic).
-- The rows are shared: every dungeon creature that casts one of these spells gets the Heroic version on Mythic.
-- Read at boot only: needs a restart.

-- Shadow Bolt 12739 -> 15472 (Plugger Spazzring)
UPDATE `spelldifficulty_dbc` SET `DifficultySpellID_3` = 15472 WHERE `ID` = 12739;

-- Shadow Word: Pain 14032 -> 15654 (High Interrogator Gerstahn)
UPDATE `spelldifficulty_dbc` SET `DifficultySpellID_3` = 15654 WHERE `ID` = 14032;

-- Flame Shock 15039 -> 15616 (Pyromancer Loregrain)
UPDATE `spelldifficulty_dbc` SET `DifficultySpellID_3` = 15616 WHERE `ID` = 15039;

-- Chain Lightning 15659 -> 15305 (Golem Lord Argelmach)
UPDATE `spelldifficulty_dbc` SET `DifficultySpellID_3` = 15305 WHERE `ID` = 15659;
