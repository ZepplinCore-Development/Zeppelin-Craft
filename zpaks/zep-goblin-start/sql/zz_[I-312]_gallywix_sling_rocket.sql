-- [I-312] 14244 Up, Up & Away! - Trade Prince Gallywix's own Sling Rocket 36514
--
-- When the player accepts 14244, Sassy summons Gallywix 36513. At the end of his path his
-- actionlist 3651301 (generated, zz_[AUTO,F-011]_65_smart_scripts.sql) does this:
--   cast 68817 "Summon Sling Rocket - Trade Prince Gallywix" (summons 36514)
--   -> JUMP_TO_POS (345.954, -10061.8, 132.39)
--   -> cast 46598 Ride Vehicle Hardcoded on the closest 36514 (20 yd)
--   -> despawn after 5 s.
-- 36514 was never ported: no spawn, only that spell summons it, so the generator's summon
-- closure missed it. Every 14244 accept logged `Creature::Create(): creature template ...
-- entry: 36514 does not exist`, and Gallywix jumped onto nothing.
--
-- Built here from Neltharion 4.3.4 (donor creature_template 36514, smart_scripts 36514 +
-- 3651400, waypoints 36514):
--   * template = our ported player rocket 36505 (same model 30177, Vehicle 524, faction 35,
--     flags, immunities), with the donor's own speeds (walk 2.5, run 1.0) and npcflag 0. A
--     player can't click Gallywix's rocket: the donor's 16777216 spellclick flag had no
--     npc_spellclick row anyway.
--   * flying movement (donor InhabitType 4). The donor addon aura 66110 is not in our Spell.dbc,
--     so it is dropped.
--   * SAI as the donor: PASSENGER_BOARDED -> actionlist 3651400 (cast 54422 Flight, then after
--     1 s WP_START path 36514 running). WAYPOINT_REACHED 4 -> despawn Gallywix and itself.
--   * path 36514 = donor points shifted map 648 -> map 1 (x - 533.3333, y - 12800; F-011 offset).
--     It climbs from beside his jump point to ~183 yd over the bay.
-- Known left-over: 3651301 id 4 (generated) despawns Gallywix 5 s after he boards, so he
-- vanishes partway up the climb (about 19 s). The donor kept him aboard to wp 4. Changing it
-- means the generator: either port 3651301 id 4 as-is but let 36514's wp-4 row do the
-- despawn, or drop id 4 for the goblin profile.
-- Needs: `.reload creature_template` is not enough for a new entry; restart (or reload smart_scripts
-- + a restart for the template). Templates load at boot.
-- Visibility: 68817's SummonProperties 3054 has 0x10 ONLY_VISIBLE_TO_SUMMONER and the summoner is
-- Gallywix, himself the player's personal summon (68815, props 3048). Stock AC showed the rocket to
-- Gallywix only; core 718b1d208 (forge 0079) gives it Gallywix's player as its viewer.

DELETE FROM `creature_template` WHERE `entry` = 36514;
INSERT INTO `creature_template` SET
  `entry` = 36514,
  `difficulty_entry_1` = 0,
  `difficulty_entry_2` = 0,
  `difficulty_entry_3` = 0,
  `KillCredit1` = 0,
  `KillCredit2` = 0,
  `name` = 'Sling Rocket',
  `subname` = NULL,
  `IconName` = NULL,
  `gossip_menu_id` = 0,
  `minlevel` = 10,
  `maxlevel` = 10,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 2.5,
  `speed_run` = 1,
  `speed_swim` = 1,
  `speed_flight` = 3.5,
  `detection_range` = 18,
  `rank` = 0,
  `dmgschool` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 0,
  `RangeAttackTime` = 0,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 33555200,
  `unit_flags2` = 2048,
  `dynamicflags` = 0,
  `family` = 0,
  `type` = 9,
  `type_flags` = 1048576,
  `lootid` = 0,
  `pickpocketloot` = 0,
  `skinloot` = 0,
  `PetSpellDataId` = 0,
  `VehicleId` = 524,
  `mingold` = 0,
  `maxgold` = 0,
  `AIName` = 'SmartAI',
  `MovementType` = 0,
  `HoverHeight` = 0,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RacialLeader` = 0,
  `movementId` = 0,
  `RegenHealth` = 1,
  `CreatureImmunitiesId` = 91101,
  `flags_extra` = 0,
  `ScriptName` = '',
  `VerifiedBuild` = 0;

DELETE FROM `creature_template_model` WHERE `CreatureID` = 36514;
INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
  (36514, 0, 30177, 1, 1, 0);

DELETE FROM `creature_template_movement` WHERE `CreatureId` = 36514;
INSERT INTO `creature_template_movement` (`CreatureId`, `Ground`, `Swim`, `Flight`, `Rooted`, `Chase`, `Random`, `InteractionPauseTimer`) VALUES
  (36514, 0, 0, 1, NULL, NULL, NULL, NULL);

DELETE FROM `waypoints` WHERE `entry` = 36514;
INSERT INTO `waypoints` (`entry`, `pointid`, `position_x`, `position_y`, `position_z`, `orientation`, `delay`, `point_comment`) VALUES
  (36514, 1, 348.930, -10069.910, 139.273, NULL, 0, 'I-312 Gallywix sling rocket'),
  (36514, 2, 362.895, -10098.050, 156.273, NULL, 0, 'I-312 Gallywix sling rocket'),
  (36514, 3, 375.987, -10123.780, 169.312, NULL, 0, 'I-312 Gallywix sling rocket'),
  (36514, 4, 408.035, -10185.790, 182.893, NULL, 0, 'I-312 Gallywix sling rocket');

DELETE FROM `smart_scripts` WHERE (`entryorguid` = 36514 AND `source_type` = 0) OR (`entryorguid` = 3651400 AND `source_type` = 9);
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36514, 0, 0, 0, 27, 0, 100, 0, 0, 0, 0, 0, 0, 80, 3651400, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sling Rocket (Gallywix) - passenger boarded: launch (I-312)'),
  (36514, 0, 1, 2, 40, 0, 100, 0, 4, 36514, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 19, 36513, 60, 0, 0, 0, 0, 0, 0, 'Sling Rocket (Gallywix) - wp 4: despawn Gallywix (I-312)'),
  (36514, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sling Rocket (Gallywix) - wp 4: despawn self (I-312)'),
  (3651400, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 11, 54422, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sling Rocket (Gallywix) - cast Flight (I-312)'),
  (3651400, 9, 1, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 53, 1, 36514, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Sling Rocket (Gallywix) - fly path 36514 (I-312)');
