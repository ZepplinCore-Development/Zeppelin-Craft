-- ACI-499 / ACI-534 quest 14416 "The Hungry Ettin": bring 5 Mountain Horses to Lorna Crowley 36457
-- (credit 36560). Ride a Mountain Horse 36540 (vehicle 527); its bar spell 68903 Round Up Horse
-- on a wild Mountain Horse 36555 triggers 68908 Rope in Horse, which summons a roped 36555
-- (SummonProperties 2501, a guardian whose owner/summoner is the RIDER, not the ridden horse).
-- Lorna pulses 68916 Mountain Horse Dummy (15 yd) every 3 s (AUTO SAI). In both donors the horses
-- were C++ (npc_mountain_horse_worgen / npc_summoned_mountain_horse_worgen).
-- The wild horses you rope in Duskhaven phase 4 are 36540 too (the 36555 spawns are phase 1|2
-- scenery; cond 17 limits 68903 to a 36540 target). Donor npc_mountain_horse_worgen despawned
-- the wild 36540 on Round Up Horse unless it was in use, and despawned the ridden one when its
-- rider got off; that SAI is at the end of this file (it was missing, so a roped horse stayed
-- standing next to its summoned follower).
-- Replacement on 36555:
--   summoned -> event phase 1; in phase 1, every 1.5 s, move to within 3 yd of the rider.
--     NOT SAI FOLLOW (29): a follower whose target rides a vehicle never moves once the vehicle
--     drives off (ACI-534 Track A, both with the rider and with the owner-of-owner as target);
--   hit by Lorna's dummy -> credit 36560 to the summoner (the rider) and despawn;
--     action_param2 250 = group members within 250 yd of the rider get it too (Zeppelin core,
--     ACI-534). The default MaxGroupXPDistance is 74 yd, but the herd stands 87-212 yd from
--     Lorna, so a member still roping horses got nothing;
--   a wild one hit by Rope in Horse -> despawn (it respawns on its spawn timer);
--   0.3 s after the summon (phase 1, once) -> channel 68940 Rope Channel on the rider: the
--     visible rope (SpellVisual 14528, channel kit 16866 -> stock rope chain 682). 68940 is
--     ported with SPELL_ATTR5_ALLOW_ACTION_DURING_CHANNEL ([I-534]_spell.sql), else the
--     channel holds the horse in place (Creature::IsMovementPreventedByCasting); the donor
--     dropped the rope for exactly that reason. The channel ends when the horse despawns.
-- Wild spawns stand 77 yd or more from Lorna, out of the dummy's reach.
-- 68916 is conditioned to 36540 in the donor (C++ credited through the ridden horse); the
-- conditions row at the end adds 36555.

-- 36555 is AUTO-owned; it shipped without an AI
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 36555;

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36555;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (36555, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 22, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - On summoned - Event phase 1 (roped, I-534)'),
  (36555, 0, 4, 0, 60, 1, 100, 0, 500, 500, 1500, 1500, 69, 0, 0, 0, 3, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - Roped, every 1.5 s - Move to the rider (I-534)'),
  (36555, 0, 1, 2, 8, 0, 100, 0, 68916, 0, 0, 0, 33, 36560, 250, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - On Lorna dummy hit - Credit 36560 to the summoner (rider) and his group within 250 yd (I-499, I-534)'),
  (36555, 0, 2, 0, 61, 0, 100, 0, 0, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - Linked - Despawn (I-499)'),
  (36555, 0, 3, 0, 8, 0, 100, 0, 68908, 0, 0, 0, 41, 500, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - On roped (wild, never in phase 4) - Despawn (I-499)'),
  (36555, 0, 5, 0, 60, 1, 100, 0, 300, 300, 0, 0, 11, 68940, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - Roped, once after 0.3 s - Cast Rope Channel on the rider (I-534)');

-- Lorna's dummy 68916 is conditioned onto the ridden horse 36540 only (AUTO conditions row,
-- ElseGroup 0). Add the roped 36555 as ElseGroup 1 so the pulse reaches the followers the
-- SAI above credits.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 13 AND SourceGroup = 1 AND SourceEntry = 68916 AND ElseGroup = 1;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (13, 1, 68916, 0, 1, 31, 0, 3, 36555, 0, 0, 0, 0, '', 'Mountain Horse Dummy - also roped Mountain Horse 36555 (I-499)');

-- Wild/ridden Mountain Horse 36540 (AUTO-owned, shipped without an AI; donor C++ only).
--   0: hit by Round Up Horse 68903 -> despawn, back in 60 s. No WHILE_CHARMED flag, so a
--      horse someone is riding (charmed vehicle) never despawns: the donor's "in use" check.
--   1: rider got off -> despawn after 2 s, back in 60 s (donor PassengerBoarded(apply=false)).
--      WHILE_CHARMED 0x200: the event can fire before the charm is gone.
--   2: a player near it finished the 14416 objectives (5/5, paid at Lorna by the last follower)
--      -> that player gets off his horse (I-534). Zeppelin event 112 QUEST_COMPLETED, invoker =
--      the player; WHILE_CHARMED so the ridden (charmed) horse reacts too. Every horse in 150 yd
--      fires; ExitVehicle on a player who is already off is a no-op. The donor ejected on EVERY
--      arrival at Lorna (SpellHit 68916 while ridden), which strands a player who delivers 2-4
--      horses 80 yd from the herd; ejecting only on 5/5 keeps partial deliveries mounted.
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 36540;

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36540;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (36540, 0, 0, 0, 8, 0, 100, 0, 68903, 0, 0, 0, 41, 300, 60, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - On Round Up Horse hit (wild) - Despawn, respawn 60 s (I-499)'),
  (36540, 0, 1, 0, 28, 0, 100, 512, 0, 0, 0, 0, 41, 2000, 60, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - On rider removed - Despawn, respawn 60 s (I-499)'),
  (36540, 0, 2, 0, 112, 0, 100, 512, 14416, 0, 0, 0, 203, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Mountain Horse - On 14416 objectives complete nearby - Put that player off his horse (I-534)');
