-- [I-544] 24904 The Battle for Gilneas City - Forsaken Crossbowman 38210 holds and shoots its crossbow
--
-- 1. Sheath state. Slot 3 of its equipment is the crossbow 36629, slot 1 a cleaver 2827. The donor has
--    bytes2 = 1 (melee weapon drawn) on the template AND on every spawn row, so the cleaver was in hand.
--    2 = ranged weapon drawn. The spawn row wins over the template row, so both are set.
--    Neither addon table has a .reload: this part needs a worldserver restart.
-- 2. Shooting. Donor row 0 shot only at creature 38221, which no longer exists in the battle, so he
--    never fired and just ran in to melee. Now he shoots whoever he fights, 5-30 yd (Shoot 6660,
--    the stock archer pattern: he stands still while the shot can be cast, flag 64).
--    Donor row 1 ("random move test", every 3 s, in combat too) is dropped: it would walk him about
--    between shots. All his spawns already wander 15 yd out of combat (MovementType 1).
--    Both donor rows are also kept out of the generator (smartai_exclude [0,38210,0..1]).
--    Live load: .reload smart_scripts, then a respawn.
UPDATE `creature_template_addon` SET `bytes2` = 2 WHERE `entry` = 38210;
UPDATE `creature_addon` a JOIN `creature` c ON c.`guid` = a.`guid` SET a.`bytes2` = 2 WHERE c.`id` = 38210;

DELETE FROM `smart_scripts` WHERE `entryorguid` = 38210 AND `source_type` = 0;
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
(38210, 0, 0, 0, 9, 0, 100, 0, 0, 0, 2300, 3900, 5, 30, 11, 6660, 64, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 'Forsaken Crossbowman - Within 5-30 Range - Cast Shoot');
