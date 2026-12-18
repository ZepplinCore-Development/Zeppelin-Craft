-- ACI-504 Gilneas hunter taming: Cata pet families Fox (50) and Dog (52), so Blackwald Fox 37492
-- and Wary Mastiff 41561 (and the other Cata foxes/dogs the Gilneas port carries) are tameable.
-- Ids, scale, diet and talent tree are the Cata 4.3.4 CreatureFamily.dbc rows (Whitemane 15595):
-- both Ferocity (pet_talent_type 0). Retail later moved them to Cunning; we follow Cata.
-- Differences from Cata, on purpose:
--   skill_line_1: Cata 808 "Pet - Fox" / 811 "Pet - Dog" hold Cata-only abilities (Tailspin,
--     Lock Jaw). Dog reuses Wolf's 208 (Bite, Furious Howl), Fox reuses Cat's 209 (Claw, Prowl).
--     The core builds pet family spells per family id from either skill line
--     (DBCStores sPetFamilySpellsStore, SpellMgr::LoadPetLevelupSpellMap), so sharing is fine.
--   category_enum_id: Cata 29 / 27 are not in any 3.3.5 Talent.dbc allow_for_pet_flags mask,
--     so the Ferocity Dash/Charge row would be hidden for them. Dog takes Wolf's 23, Fox takes
--     Cat's 5: the client then gives them the same Ferocity tree as a wolf / cat. The server
--     never reads category_enum_id. (Talent rows are the talent editor's, never hand-edited.)
-- Icons are the Cata ones, shipped in mpq/source-assets/Interface/ICONS.

DELETE FROM `creaturefamily` WHERE `id` IN (50, 52);
INSERT INTO `creaturefamily` (`id`, `min_scale`, `min_scale_level`, `max_scale`, `max_scale_level`, `skill_line_1`, `skill_line_2`, `pet_food_mask`, `pet_talent_type`, `category_enum_id`, `name_enus`, `name_flags`, `icon`) VALUES
  (50, '0.6000000238418579', 1, '0.8999999761581421', 60, 209, 270, 35, 0, 5, 'Fox', 16712190, 'Interface\\Icons\\INV_Misc_MonsterTail_07'),
  (52, '0.6000000238418579', 1, '0.8000000119209290', 60, 208, 270, 63, 0, 23, 'Dog', 16712190, 'Interface\\Icons\\INV_Jewelry_Necklace_22');
