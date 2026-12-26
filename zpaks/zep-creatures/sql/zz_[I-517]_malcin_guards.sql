-- ACI-517: Ambassador Malcin (12865, quests 6521 / 14353 An Unholy Alliance) as a solo fight.
-- His own values are named_solo_fight in zz_[AUTO,F-080]_de-L33TER.sql. This file unlinks his guards,
-- because every solo pull ended with the whole pack on the player.

-- The Razorfen Thornweaver between Malcin (6 yd), the Battleguard (9 yd) and the Cultist (8 yd) links all
-- of them inside the 10 yd assist radius. Without it the guards can be pulled one at a time.
DELETE FROM `creature` WHERE `guid` = 20338 AND `id` = 7874;
DELETE FROM `creature_addon` WHERE `guid` = 20338;

-- The Death's Head Cultist stood 13.79 yd from the Battleguard; the assist reach between them is 13.83 yd
-- (10 + both combat reaches), so it joined every Battleguard pull. Now 29 yd from him and 21 yd from
-- Malcin, so a player fighting Malcin at his post stays out of its aggro range too.
UPDATE `creature` SET `position_x` = -4864, `position_y` = -2307, `position_z` = 88.03, `orientation` = 0.266836 WHERE `guid` = 20253 AND `id` = 7872;

-- Malcin does not answer assist calls (IGNORE_ALL_ASSISTANCE_CALLS 0x04000000): the guards flee for help at
-- 15 % health with a 30 yd search. He still attacks anyone who comes into his own range or hits him.
UPDATE `creature_template` SET `flags_extra` = `flags_extra` | 0x04000000 WHERE `entry` = 12865;

-- The Battleguard beside Malcin (spawn 20282) keeps Slam but does not "Flee For Assist" at 15 % health:
-- that search reaches 30 yd, far enough to bring the Cultist when he is fought near his post. Rows on the
-- spawn (-guid) replace the entry's rows for this spawn only.
DELETE FROM `smart_scripts` WHERE `source_type` = 0 AND `entryorguid` = -20282;
INSERT INTO `smart_scripts` SET
  `entryorguid` = -20282,
  `source_type` = 0,
  `id` = 0,
  `event_type` = 0,
  `event_chance` = 100,
  `event_param1` = 7000,
  `event_param2` = 12000,
  `event_param3` = 9000,
  `event_param4` = 15000,
  `action_type` = 11,
  `action_param1` = 11430,
  `target_type` = 21,
  `target_param1` = 5,
  `comment` = 'Razorfen Battleguard (Malcin) - Within 0-5 Range - Cast Slam';
