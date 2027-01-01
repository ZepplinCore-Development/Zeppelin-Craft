-- ACI-688 Romulo (Karazhan Opera): Backward Lunge strikes a player behind him.
-- 2 = SPELL_ATTR0_CU_CONE_BACK. The core sets it by itself only for spells with visual 3879; 30815 has visual 39.
-- With the stock spell_cone row (-180 degrees) it covers exactly the rear half.
DELETE FROM spell_custom_attr WHERE spell_id = 30815;
INSERT INTO spell_custom_attr SET
  spell_id = 30815,
  attributes = 2;
