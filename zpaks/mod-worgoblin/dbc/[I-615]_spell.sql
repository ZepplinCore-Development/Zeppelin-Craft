-- ACI-615 Rocket Barrage (goblin racial, 69041): implicit target A 0 -> 6 (TARGET_UNIT_TARGET_ENEMY), as Immolate / Shadow Bolt.
-- The client's range check (Spell_C_RangeCheckSelected) gives no answer for a spell with no enemy target type and no
-- target flags, so IsActionInRange returned nil and the action button never turned red beyond 30 yd.
-- The server reads this row too: its spell_dbc shadow is removed in sql/zz_[I-615]_rocket_barrage_spell_dbc_unshadow.sql.
UPDATE `spell` SET `effect_implicit_target_a_1` = 6 WHERE `id` = 69041;
