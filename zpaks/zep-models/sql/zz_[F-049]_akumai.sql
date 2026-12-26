-- Update model to use a modern Hydra (was 2837)
-- DisplayScale 2.4 = original boss size (ACI-642): the original display draws at 2.0 x 0.6 = 1.2,
-- display 17239 at 0.5 x 1.0. Covers Normal, Heroic and Mythic; a full rebuild makes the
-- clones later by copying the 4829 row.
UPDATE `creature_template_model` SET `CreatureDisplayID` = 17239, `DisplayScale` = 2.4 WHERE `CreatureID` IN (4829, 9100521, 9100555);

-- Stock 17239 has 0 / 0. The core multiplies these by DisplayScale, so at 2.4 the boss gets
-- the original display's bounding radius 2 and combat reach 10.
UPDATE `creature_model_info` SET `BoundingRadius` = 0.8333, `CombatReach` = 4.1667 WHERE `DisplayID` = 17239;
