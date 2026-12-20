-- ACI-531 / ACF-242: 14401 Grandma's Cat - click Chance 36459 (spellclick 56685), Lucius the
-- Cruel 36461 appears, kill him for Chance 85109, return to Grandma Wahl.
-- Sections 1-4: user report "I trigger the event multiple times" (2026-12-18).
-- Section 5: the encounter's RP (2026-12-20).
--
-- 1. Lucius gave no kill credit and no loot. Grandma Wahl's summoned worgen form 36462
--    (DamageModifier 4) joins the fight and deals most of his 413 hp, so AC's
--    Creature::IsDamageEnoughForLootingAndReward (players must deal half the health) failed:
--    no XP, an empty corpse ("loot error 0"), no Chance - and clicking the cat again was the
--    only way to retry, so the event re-ran over and over. 4.3.4 has no such rule.
--    NO_PLAYER_DAMAGE_REQ 0x00200000 credits the tapping player.
UPDATE creature_template SET flags_extra = 2097152 WHERE entry = 36461;

-- 2. Two Chances sat 1.5 yd apart: 14000540 (donor map 654, mask 1|2) and 14000539 (flood map
--    655, mask 4). On 14401 a player is in phase 1|4 (14375 + 14386 rewarded), so both showed
--    and both were clickable. Keep the pre-flood cat to phase 2 only (pre-flood Duskhaven, never
--    together with 4 on a real chain; 14401 needs 14386, which gives 4).
UPDATE creature SET phaseMask = 2 WHERE guid = 14000540 AND id = 36459;

-- 3. The donor actionlist gives the cat its spellclick flag back 1 s after the click, so it
--    stayed clickable through the whole fight (only the "no Lucius within 30 yd of the player"
--    condition stopped a second summon - kite him away and it fired again). Now the cat stays
--    unclickable until Lucius dies or evades (he tells his summoner, DATA 1 1), with the
--    actionlist's last row as a stall net past his 120 s timed despawn.
--    The click row gets allowOverride 1: the stall-net row keeps the list "running" for 125 s,
--    and AC drops a non-override list call meanwhile, so a retry after a failed attempt (Lucius
--    evaded) would summon nothing.
UPDATE smart_scripts SET event_param1 = 125000, event_param2 = 125000
  WHERE source_type = 9 AND entryorguid = 3645900 AND id = 2;
UPDATE smart_scripts SET action_param3 = 1
  WHERE source_type = 0 AND entryorguid = 36459 AND id = 0;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36459 AND id = 1;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36461 AND id IN (7, 8);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36459, 0, 1, 0, 38, 0, 100, 0, 1, 1, 0, 0, 81, 16777216, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Chance - Lucius died or evaded: clickable again (I-499)'),
  (36461, 0, 7, 0, 6, 0, 100, 0, 0, 0, 0, 0, 45, 1, 1, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - death: tell Chance (summoner) the attempt is over (I-499)'),
  (36461, 0, 8, 0, 7, 0, 100, 0, 0, 0, 0, 0, 45, 1, 1, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - evade: tell Chance (summoner) the attempt is over (I-499)');

-- 4. Once the player holds Chance 85109 the cat does nothing for them (it re-summoned Lucius
--    after every kill). Spellclick and the SAI row both refuse a clicker carrying the item.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 18 AND SourceGroup = 36459 AND SourceEntry = 56685 AND ConditionTypeOrReference = 2;
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 22 AND SourceGroup = 1 AND SourceEntry = 36459 AND SourceId = 0 AND ConditionTypeOrReference = 2;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (18, 36459, 56685, 0, 0, 2, 0, 85109, 1, 0, 1, 0, 0, '', 'Chance spellclick - not while carrying Chance 85109 (I-499)'),
  (22, 1, 36459, 0, 0, 2, 0, 85109, 1, 0, 1, 0, 0, '', 'Chance click - not while carrying Chance 85109 (I-499)');

-- 5. The RP (user report 2026-12-20: "Lucius slides in, the cat stays, we go into combat
--    straight away"). Donor timeline, traced headless: Lucius was created 4.5 yd from the
--    cat and started a 0.57 s run in the same tick, while his Talk played its creature_text
--    emote 16 (kneel) - a kneeling glide. He kneeled again at the cat, became attackable
--    3 s after the click and attacked at 4.1 s; Grandma was summoned on his AGGRO. The cat
--    never left, though Lucius drops it as loot.
--    Now (times from the click):
--      0.0  Chance: summon Lucius 14 yd away on the donor's approach line (straight leg,
--           flat ground 7.3-7.6), stays immune (template unit_flags 0x300) and passive.
--      1.0  Lucius runs to the cat (MOVE_TO_POS, not walking = run, ~1.7 s). The 1 s wait
--           lets the client create him standing, so it plays the whole run.
--           Not WP_START: AC turns a one-point SAI path into a pathfound MoveTo whose smooth
--           path has a node every ~4 yd, and SplineHandler (Unit.cpp) reports EVERY node as
--           ESCORT MovementInform; SmartAI::MovepointReached ignores the id, so "point 1
--           reached" fired after 4 yd (kneel + cat gone mid-run). Same on upstream master.
--           MOVE_TO_POS informs once, on arrival (MOVEMENTINFORM 8/1 -> grab list).
--      2.7  Arrives: faces the cat, kneels (emote 16, the donor's grab).
--      3.5  Tells his summoner (DATA 2 2): Chance despawns, respawn 60 s (Lucius's corpse
--           drops the cat item; a DB spawn returns as a new creature with its flag back).
--      4.7  Turns to the player, taunt (creature_text emote 16 -> 1 talk: no second kneel).
--      7.7  Pause, then summons Grandma Wahl 36462 (was on his AGGRO). She runs ~2 s in.
--      9.7  She reaches her point: yells, transforms (donor list 3646200), and tells Lucius
--           DATA 2 2: he drops IMMUNE_TO_PC|NPC, turns aggressive and attacks the closest
--           player. Her own list attacks him 1 s later.
--    The donor rows replaced here are in the gilneas smartai_exclude fixture (one owner).
UPDATE smart_scripts SET target_x = -2119.1, target_y = 2327.2, target_z = 7.7, target_o = 0.35
  WHERE source_type = 9 AND entryorguid = 3645900 AND id = 0;
UPDATE creature_text SET Emote = 1 WHERE CreatureID = 36461 AND GroupID = 0 AND ID = 0;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36459 AND id = 2;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36461 AND id IN (1, 6, 9, 10, 11);
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36462 AND id = 5;
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid IN (3646100, 3646101);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36459, 0, 2, 0, 38, 0, 100, 0, 2, 2, 0, 0, 41, 0, 60, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Chance - Lucius grabbed me: despawn, respawn in 60 s (I-531)'),
  (36461, 0, 1, 0, 34, 0, 100, 0, 8, 1, 0, 0, 80, 3646101, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - reached the cat: grab list (I-531)'),
  (36461, 0, 9, 10, 38, 0, 100, 0, 2, 2, 0, 0, 19, 768, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - Grandma arrived: attackable (I-531)'),
  (36461, 0, 10, 11, 61, 0, 100, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - Grandma arrived: aggressive (I-531)'),
  (36461, 0, 11, 0, 61, 0, 100, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 21, 40, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - Grandma arrived: attack the closest player (I-531)'),
  (36462, 0, 5, 0, 40, 0, 100, 0, 2, 36462, 0, 0, 45, 2, 2, 0, 0, 0, 0, 19, 36461, 30, 0, 0, 0, 0, 0, 0, 'Grandma Wahl - arrived: tell Lucius to engage (I-531)'),
  (3646100, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - summoned: passive until Grandma arrives (I-531)'),
  (3646100, 9, 1, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 69, 1, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -2105.98, 2331.95, 7.3, 0.31, 'Lucius the Cruel - after 1 s: run to the cat (I-531)'),
  (3646101, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 66, 0, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - at the cat: face it (I-531)'),
  (3646101, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 5, 16, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - grab: kneel (I-531)'),
  (3646101, 9, 2, 0, 0, 0, 100, 0, 800, 800, 0, 0, 45, 2, 2, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - grabbed: Chance despawns (I-531)'),
  (3646101, 9, 3, 0, 0, 0, 100, 0, 1200, 1200, 0, 0, 66, 0, 0, 0, 0, 0, 0, 21, 40, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - face the player (I-531)'),
  (3646101, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lucius the Cruel - taunt (I-531)'),
  (3646101, 9, 5, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 12, 36462, 3, 80000, 0, 0, 0, 8, 0, 0, 0, 0, -2100.48, 2351.89, 6.88, 3.22, 'Lucius the Cruel - dramatic pause, then Grandma Wahl runs in (I-531)');
