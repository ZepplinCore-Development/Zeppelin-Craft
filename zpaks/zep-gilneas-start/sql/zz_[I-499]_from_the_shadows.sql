-- ACI-499 / ACI-533 quest 14204 "From the Shadows": kill 6 Bloodfang Lurkers 35463, which stand
-- stealthed (5916). Lorna Crowley hands out the Gilnean Mastiff Collar 85104 (StartItem); USING it
-- casts 67807, summoning Gilnean Mastiff 35631 as a controllable guardian (SummonProperties 2161,
-- pet bar). Lorna's donor accept row that summoned the dog for the player (35378 id 1, INVOKER_CAST
-- 67807) is dropped by cli/data/gilneas/fixtures/smartai_exclude.json (user 2026-12-20: the collar
-- must be the only way to get the dog).
-- The hunt is the retail pet bar: the generator ports the dog's donor bar spell 67805 Attack Lurker
-- (JUMP to the nearest Bloodfang Lurker, condition 13) into creature_template_spell, and the
-- lurker's generated SPELLHIT 67805 row makes it attack the dog (its aggro row then strips the
-- stealth). The dog does NOT hunt lurkers on its own any more; out of combat it only joins fights
-- with VISIBLE enemies within 15 yd (row 4 - stealthed lurkers are not valid targets).
-- The lurker's headless link row (35463 id 8, 98914) is dropped by smartai_exclude.json too.
-- Dismiss on turn-in: 43687 "Quest - Dismiss Plaguehound" (DUMMY on TARGET_UNIT_PET = the owner's pet
-- guid = this guardian) cast BY THE PLAYER hits the dog; row 7 despawns it (AC has no script for 43687).
-- The quest's hidden reward cast 43511 Force Dismiss Plaguehound (FORCE_CAST 43687) is meant to do that,
-- but in Track A (2026-12-20) neither the turn-in nor a GM `.cast self 43511` dismissed the dog, while
-- `.cast self 43687` did. So Lorna's reward row (35378 id 10 below) makes the invoker cast 43687 directly.
-- 43687's stock 30 yd range is lifted in dbc/[I-533]_spell.sql (a dog fighting 51 yd away stays out).
--
-- ACI-533: 67807's SummonProperties 2161 (control 2 = pet category, type 1 = pet) makes the mastiff a
-- CONTROLLABLE guardian. Unit::Attack does not engage a player-controlled creature (it waits for "contact":
-- a melee swing or a spell hit), but SmartAI::UpdateAI only swings once the creature is engaged - so
-- ATTACK_START alone left the dog standing beside its target forever, and the base owner-assist hooks
-- (OwnerAttacked / OwnerAttackedBy -> AttackStart) never land a blow either. Every attack row is therefore
-- linked to a melee-range cast of 54185 Claw Slash (120 % weapon damage; no cost, cooldown, stance or
-- weapon requirement - 52506 Maul fails ONLY_SHAPESHIFT) on the victim: its hit
-- (Spell -> AtTargetAttacked) engages the dog; from then on SmartAI melees and Creature::SelectVictim keeps
-- it on the owner's attackers. Out of range the cast fails and the OOC row retries every 1-2 s while it closes.

-- 35631 is AUTO-owned; it shipped without an AI
UPDATE creature_template SET AIName = 'SmartAI' WHERE entry = 35631;

-- ACI-533: a lurker the mastiff kills alone paid no quest credit - AC only counts damage from the player
-- itself (Creature::_damagedByPlayer ignores guardians), so the kill was "not enough player damage".
-- CREATURE_FLAG_EXTRA_NO_PLAYER_DAMAGE_REQ (0x00200000) lets the owner take the mastiff's kills.
UPDATE creature_template SET flags_extra = flags_extra | 0x00200000 WHERE entry = 35463;

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35631;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35631, 0, 0, 0, 63, 0, 100, 0, 0, 0, 0, 0, 29, 2, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - On created - Follow owner (I-499)'),
  (35631, 0, 3, 0, 7, 0, 100, 0, 0, 0, 0, 0, 29, 2, 0, 0, 0, 0, 0, 23, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - On evade - Follow owner again (I-499)'),
  -- Retail mastiffs fight alongside the player. SmartAI has no owner-assist hook, so the dog
  -- picks up any VISIBLE hostile within 15 yd (the owner's fights, an unmasked lurker).
  (35631, 0, 4, 6, 1, 0, 100, 0, 1500, 1500, 1500, 1500, 49, 0, 0, 0, 0, 0, 0, 25, 15, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - OOC - Attack nearest visible enemy (I-499)'),
  -- ACI-533: the opening claw that engages the controllable guardian (see the header)
  (35631, 0, 6, 0, 61, 0, 100, 0, 0, 0, 0, 0, 11, 54185, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - Linked - Claw the enemy to engage (I-533)'),
  -- ACI-533: 14204 turn-in casts 43511 -> the owner casts 43687 Quest - Dismiss Plaguehound on its pet
  (35631, 0, 7, 0, 8, 0, 100, 0, 43687, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - Hit by 43687 Dismiss - Despawn (I-533)'),
  -- ACI-533: abandoning 14204 (collar 85104 goes with it) also sends the owner's dog home (SMART_EVENT_QUEST_ABANDONED,
  -- onlyOwnSummon 1); the donor C++ did this on quest status NONE.
  (35631, 0, 8, 0, 111, 0, 100, 0, 14204, 1, 0, 0, 41, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 'Gilnean Mastiff - Owner abandoned 14204 - Despawn (I-533)');

-- ACI-533: Lorna Crowley 35378 (AUTO-owned SAI; one added row): 14204 rewarded -> the player casts 43687 on its mastiff.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35378 AND id = 10;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35378, 0, 10, 0, 20, 0, 100, 0, 14204, 0, 0, 0, 134, 43687, 2, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Lorna Crowley - 14204 rewarded - Invoker casts 43687 Dismiss on its mastiff (I-533)');
