-- ACI-499 - 24472 Introductions Are in Order: reward scene at Stormglen.
-- Prince Liam 37065 plants the Greymane banner, yells at the Forsaken, then SET_DATA 1 1 on
-- Wondi's Bunny 75134, whose actionlist 7513400 summons the Forsaken line (37805 soldiers,
-- 37806 Captain Asther, 37807 catapult) and Koroth 37808, who charges them.
-- The summons themselves are generated (cli/data/gilneas/fixtures/sai_summons.json).
--
-- This file only replaces the cleanup: the donor casts 72384 "Despawn Forsaken" first, a
-- SCRIPT_EFFECT with no AC spell script (no-op), so a second reward inside the 5 min summon
-- timer stacked a second Forsaken line and Koroth. Despawn the previous scene's actors on the
-- same DATA_SET, before the actionlist (it starts on the next update) summons the new ones.
-- New row ids 1-4 beside the AUTO row 0 (no generated row replaced: not in smartai_exclude).
-- Target 11 CREATURE_DISTANCE = (entry, maxDist, alive): maxDist sits in target_param2. A 150 in
-- target_param3 left maxDist 0, so nothing was despawned and a 2nd reward stacked 28 soldiers.

DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 75134 AND id IN (1, 2, 3, 4);
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (75134, 0, 1, 0, 38, 0, 100, 0, 1, 1, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 11, 37805, 150, 0, 0, 0, 0, 0, 0, 'Wondi''s Bunny 24472 - On Data 1 1 - Despawn previous Forsaken Soldiers (72384 is a no-op, ACI-499)'),
  (75134, 0, 2, 0, 38, 0, 100, 0, 1, 1, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 11, 37806, 150, 0, 0, 0, 0, 0, 0, 'Wondi''s Bunny 24472 - On Data 1 1 - Despawn previous Captain Asther (ACI-499)'),
  (75134, 0, 3, 0, 38, 0, 100, 0, 1, 1, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 11, 37807, 150, 0, 0, 0, 0, 0, 0, 'Wondi''s Bunny 24472 - On Data 1 1 - Despawn previous Forsaken Catapult (ACI-499)'),
  (75134, 0, 4, 0, 38, 0, 100, 0, 1, 1, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 11, 37808, 150, 0, 0, 0, 0, 0, 0, 'Wondi''s Bunny 24472 - On Data 1 1 - Despawn previous Koroth (ACI-499)');
