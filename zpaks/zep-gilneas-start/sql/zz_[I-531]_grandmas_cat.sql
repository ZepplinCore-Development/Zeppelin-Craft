-- ACI-499 / ACF-242: 14401 Grandma's Cat - click Chance 36459 (spellclick 56685), Lucius the
-- Cruel 36461 appears, kill him for Chance 85109, return to Grandma Wahl.
-- User report: "I trigger the event multiple times".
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
