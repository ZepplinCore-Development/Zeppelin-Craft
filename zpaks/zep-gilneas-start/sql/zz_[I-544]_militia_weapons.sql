-- [I-544] 24904 The Battle for Gilneas City - Gilnean Militia 382210 (Liam's squad, Genn's charge) hold weapons
--
-- The donor has no equipment for this summoned entry, so both groups fought bare-handed. Same set as
-- the other Gilnean Militia with these displays (37784, 39017, 44388): 3364 Monster - Sword, Rapier in
-- the main hand, 2552 Monster - Gun in the ranged slot.
-- No creature_template_addon row on purpose: without one the core draws the melee weapon at spawn.
-- creature_equip_template has no .reload: this needs a worldserver restart.
DELETE FROM `creature_equip_template` WHERE `CreatureID` = 382210;
INSERT INTO `creature_equip_template` (`CreatureID`, `ID`, `ItemID1`, `ItemID2`, `ItemID3`, `VerifiedBuild`) VALUES
(382210, 1, 3364, 0, 2552, 0);
