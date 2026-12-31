-- Legacy starting-spells grab-bag (professions, hearthstone, mage extras, banking).
-- Lockpicking (1804) moved to zep-professions/sql/zz_[F-031]_lockpicking_grant.sql.
-- Mind Freak 91057 is trainer-taught at 6 (zz_[F-014]_mage_taunt_trainer.sql), not a start spell.
-- Find Minerals and Herbs 91049 retired (ACI-520): tracking is multi-select, so everyone gets the two stock spells.
-- Summon Guild Bank 42766 retired (ACF-184): the Item Vault replaced it.
DELETE FROM playercreateinfo_spell_custom WHERE Spell IN (91057, 91049, 42766);
REPLACE INTO playercreateinfo_spell_custom (racemask,classmask,Spell,Note)
    VALUES
    (0,0,10768,'Skinning'),
    (0,0,10248,'Mining'),
    (0,0,11993,'Herbalism'),
    (0,0,2018,'blacksmithing'),
    (0,0,2259,'alchemy'),
    (0,0,2108,'leatherworking'),
    (0,0,3908,'tailoring'),
    (0,0,4036,'engineering'),
    (0,0,7411,'enchanting'),
    (0,0,25229,'jewelcrafting'),
    (0,0,45357,'inscription'),
    (0,0,8690,'Hearthstone'),
    (0,0,2383,'Find Herbs'),
    (0,0,2580,'Find Minerals'),
    (0,128,91056,'Magical Attunement'),
    (0,128,91058,'Conjure Arcane Ward'),
    (0,0,75136,'Reagent Banker');
