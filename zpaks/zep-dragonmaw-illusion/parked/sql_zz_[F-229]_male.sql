-- ACF-229 male disguise (ACI-601), PARKED until tested: merge into zz_[F-229]_dragonmaw_illusion.sql on ship
-- (replace the 23130 -> 900571 UPDATE; add the model info).
UPDATE `creature_template_model` SET `CreatureDisplayID` = 900651 WHERE `CreatureID` = 23130 AND `Idx` = 0;
DELETE FROM `creature_model_info` WHERE `DisplayID` = 900651;
INSERT INTO `creature_model_info` (`DisplayID`, `BoundingRadius`, `CombatReach`, `Gender`, `DisplayID_Other_Gender`, `VerifiedBuild`) VALUES
(900651, 0.306, 1.5, 0, 0, 0);
