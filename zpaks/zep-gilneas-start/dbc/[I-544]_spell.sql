-- ACI-544, quest 24904: the Damaged Catapult 38377 (vehicle 634, seat 7537) shows the aim arc and impact ring.
-- 72051 Fiery Boulder is a Cata port with spell_missile_id 0. The 3.3.5a client draws the arc and ring from the
-- SpellMissile row, so without one there is nothing to draw. Donor = stock demolisher spell 52338 Hurl Boulder.
--   spell_missile_id 642: speed 60, gravity 30, 120 yd at 45 degrees. speed 10 = the donor's pair.
--   range_index 1 (self, 0 yd) -> 13: the server cuts an aimed shot at the spell's range
--     (Spell::SelectImplicitTrajTargets), so with 0 yd the boulder lands on the catapult.
--   spell_visual_1 14463 (Cata id) -> stock 10639: same boulder, cast kits and ground burst. A custom visual id on
--     a missile spell can replay the old landing burst on the next shot (ACI-248).
UPDATE spell SET
  `spell_missile_id` = 642,
  `speed` = 10,
  `range_index` = 13,
  `spell_visual_1` = 10639
WHERE id = 72051;  -- was missile 0, speed 30, range 1, visual 14463

-- 72050 Fiery Boulder (the impact): range and visual of the donor's impact spell 52339. An impact spell must not
-- carry an area kit (12398 has one); the burst comes from 10639.
UPDATE spell SET
  `range_index` = 152,
  `spell_visual_1` = 2519
WHERE id = 72050;  -- was range 1, visual 12398
