-- ACF-149I Thick Hide 901069-901074, the Kodo pet's signature ability (spells: zpaks/zep-legacy/dbc/[F-149I]_spell.sql).
-- The rank chain makes a pet drop the lower rank when it learns the next one at pet level 16/32/48/64/80.
DELETE FROM `spell_ranks` WHERE `first_spell_id` = 901069;
INSERT INTO `spell_ranks` (`first_spell_id`, `spell_id`, `rank`) VALUES
  (901069, 901069, 1), (901069, 901070, 2), (901069, 901071, 3),
  (901069, 901072, 4), (901069, 901073, 5), (901069, 901074, 6);

-- Hidden trigger 901094: any damage taken (0x100000), also partly blocked or absorbed hits (1 + 2 + 0x40 + 0x400) and
-- damage from triggered spells (attribute 2). Health below 35% and the shared 40 s cooldown are checked by the script.
DELETE FROM `spell_proc` WHERE `SpellId` = 901094;
INSERT INTO `spell_proc` (`SpellId`, `SchoolMask`, `SpellFamilyName`, `SpellFamilyMask0`, `SpellFamilyMask1`, `SpellFamilyMask2`, `ProcFlags`, `SpellTypeMask`, `SpellPhaseMask`, `HitMask`, `AttributesMask`, `DisableEffectsMask`, `ProcsPerMinute`, `Chance`, `Cooldown`, `Charges`) VALUES
  (901094, 0, 0, 0, 0, 0, 1048576, 0, 0, 1091, 2, 0, 0, 100, 0, 0);

DELETE FROM `spell_script_names` WHERE `spell_id` = 901094;
INSERT INTO `spell_script_names` (`spell_id`, `ScriptName`) VALUES
  (901094, 'spell_hun_pet_thick_hide');
