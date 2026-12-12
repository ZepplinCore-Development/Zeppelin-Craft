-- [I-493] Sickly Critter Aura (19502): own SpellVisual 90200.
-- Copy of stock 5339 (all zeros except state_kit 221), pointed at kit 90200.
-- 5339 itself stays stock because 24702 Hallow's End Aura also uses it.
DELETE FROM spellvisual WHERE id = 90200;
CREATE TEMPORARY TABLE _i493_vis SELECT * FROM spellvisual WHERE id = 5339;
UPDATE _i493_vis SET id = 90200, state_kit = 90200;
INSERT INTO spellvisual SELECT * FROM _i493_vis;
DROP TEMPORARY TABLE _i493_vis;
