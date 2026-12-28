-- I-313: quest 14126 "Life Savings", Sassy's drive to the yacht (Hot Rod 37676).
-- Both rows are owned by [AUTO,F-011]_spell.sql, so one consolidated UPDATE each.

-- 66724 "Sassy's Driving", the ride aura. Its value picks the seat (value - 1).
-- Retail stores 2 (seat 1, beside Sassy); the import added DieSides 1, which made
-- it seat 2, and vehicle 592 has only seats 0 and 1.
UPDATE spell SET
  effect_die_sides_1 = 0
WHERE id = 66724;

-- 70321 "Summon the Hot Rod".
-- DieSides: the value is the id of the ride aura. 66724 + 1 = 66725 does not exist,
-- so the core seated the player with the generic 46598 instead.
-- Target 46 (nearest entry) has no condition in any source, so the car appeared at
-- whatever object stood nearest. 17 (database position) reads the start of the drive
-- from spell_target_position, see zz_[I-313]_donor_script_ports.sql.
UPDATE spell SET
  effect_die_sides_1 = 0,
  effect_implicit_target_a_1 = 17
WHERE id = 70321;
