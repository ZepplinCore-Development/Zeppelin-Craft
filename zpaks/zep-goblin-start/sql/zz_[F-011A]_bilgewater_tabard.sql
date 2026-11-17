-- =============================================================================
-- F-011A  Bilgewater Cartel Tabard (84521, Cata 64884) -> +25% Bilgewater rep
--
-- The item row is generated (zz_[AUTO,F-011]_05_item_template.sql, vendors domain,
-- sold by Frizzo Villamar 50323 on the Bladefist Bay ship). The Cata tabard has no
-- spell, so the generator cannot produce this: it is a Zeppelin design addition,
-- the F-019 reputation-tabard rule (+25% from all sources while worn, aura 156),
-- not a port defect. Spell 900924 is in dbc/[F-011A]_spell.sql.
-- One UPDATE on the generated row; loads after the AUTO file (zz_[F > zz_[A).
-- =============================================================================

UPDATE item_template SET
  spellid_1 = 900924,
  spelltrigger_1 = 1,
  spellcharges_1 = 0,
  spellcooldown_1 = -1,
  spellcategory_1 = 0,
  spellcategorycooldown_1 = -1
WHERE entry = 84521;
