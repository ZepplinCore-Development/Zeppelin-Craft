-- ACI-752: Silvermoon City barber shop (the room south of the Silvermoon City Inn, map 0).
-- The Open Azeroth building has the pole, counters, mirrors, wigs and razors, but stock has no
-- barber NPC, no barber chair and no guard direction for this city.
-- Chairs: one per mirror, 2.6 yd from the counter and 0.29 yd above the floor, as in
-- Stormwind and Ironforge; the occupant faces the mirror (west).

SET @BARBER    := 900975;  -- creature_template
SET @BARBER_SP := 3110741; -- creature.guid
SET @CHAIR     := 190697;  -- stock Barbershop Chair (gameobject type 32)
SET @CHAIR_SP  := 3110709; -- gameobject.guid, 2 rows
SET @MENU      := 900975;  -- gossip_menu + npc_text of the guard's answer
SET @POI       := 1026;    -- points_of_interest

-- Barber: same template values and gossip (9781) as the Undercity and Orgrimmar barbers
DELETE FROM `creature_template` WHERE `entry` = @BARBER;
INSERT INTO `creature_template` SET
  `entry` = @BARBER,
  `name` = 'Maelira Silkshear',
  `subname` = 'Barber',
  `gossip_menu_id` = 9781,
  `minlevel` = 35,
  `maxlevel` = 35,
  `faction` = 1604,
  `npcflag` = 1,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `unit_class` = 4,
  `unit_flags` = 32768,
  `unit_flags2` = 2048,
  `type` = 7,
  `type_flags` = 4096,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `RegenHealth` = 1;

DELETE FROM `creature_template_model` WHERE `CreatureID` = @BARBER;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`) VALUES
(@BARBER, 0, 18335, 1, 1);

DELETE FROM `creature` WHERE `id` = @BARBER OR `guid` = @BARBER_SP;
INSERT INTO `creature` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`, `orientation`, `spawntimesecs`) VALUES
(@BARBER_SP, @BARBER, 0, 1, 1, 7511.4, -5211.3, 12.70, 0.2, 180);

DELETE FROM `gameobject` WHERE `guid` IN (@CHAIR_SP, @CHAIR_SP + 1);
INSERT INTO `gameobject` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`, `position_z`, `orientation`, `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecs`, `animprogress`, `state`) VALUES
(@CHAIR_SP,     @CHAIR, 0, 1, 1, 7507.9, -5207.6, 12.985, 3.14159, 0, 0, 1, 0, 180, 255, 1),
(@CHAIR_SP + 1, @CHAIR, 0, 1, 1, 7507.9, -5214.5, 12.945, 3.14159, 0, 0, 1, 0, 180, 255, 1);

-- Silvermoon City Guardian (menu 7633): "Barber" with a map mark at the shop's door
DELETE FROM `points_of_interest` WHERE `ID` = @POI;
INSERT INTO `points_of_interest` (`ID`, `PositionX`, `PositionY`, `Icon`, `Flags`, `Importance`, `Name`) VALUES
(@POI, 7524.5, -5208.9, 7, 99, 0, 'Silvermoon City, Barber');

DELETE FROM `npc_text` WHERE `ID` = @MENU;
INSERT INTO `npc_text` SET
  `ID` = @MENU,
  `text0_0` = 'Maelira Silkshear keeps her barber shop right beside the Silvermoon City Inn. Look for the striped pole by the door.',
  `text0_1` = 'Maelira Silkshear keeps her barber shop right beside the Silvermoon City Inn. Look for the striped pole by the door.',
  `Probability0` = 1;

DELETE FROM `gossip_menu` WHERE `MenuID` = @MENU;
INSERT INTO `gossip_menu` (`MenuID`, `TextID`) VALUES (@MENU, @MENU);

DELETE FROM `gossip_menu_option` WHERE `MenuID` = 7633 AND `OptionID` = 13;
INSERT INTO `gossip_menu_option` (`MenuID`, `OptionID`, `OptionIcon`, `OptionText`, `OptionBroadcastTextID`, `OptionType`, `OptionNpcFlag`, `ActionMenuID`, `ActionPoiID`, `BoxCoded`, `BoxMoney`, `BoxText`, `BoxBroadcastTextID`) VALUES
(7633, 13, 0, 'Barber', 45376, 1, 1, @MENU, @POI, 0, 0, '', 0);
