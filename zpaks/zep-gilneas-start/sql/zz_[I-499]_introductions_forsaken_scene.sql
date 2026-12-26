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

-- ACI-583 (2026-12-20): Koroth 37808 fought Prince Liam instead of the Forsaken.
-- Not a faction-port gap: 1693 (Koroth, "Monster Spar Buddy" 966), 1692 (Forsaken, "Monster
-- Spar" 965) and 2165 (Liam, Gilneas 1134) match Cata FactionTemplate exactly. Liam's 2165
-- carries faction_group 3 (PLAYER|ALLIANCE), and Koroth's enemy_group 1 (players) makes any
-- player-group unit hostile, so aggressive Koroth (SAI row 5, react 2) aggroes Liam as his
-- path 37808 passes within ~20 yd of the banner (WP 3), drops the path before WP 4 (the WP 4
-- DATA_SET is what sends the Forsaken at him) and knocks the passive Liam west across the map.
-- Liam never fights (react passive on respawn, no combat SAI): IMMUNE_TO_NPC (0x200) keeps
-- Koroth and the Forsaken off him; players are unaffected. 32768 (0x8000) | 0x200 = 33280.
UPDATE creature_template SET unit_flags = 33280 WHERE entry = 37065;

-- ACI-583 (2026-12-26): Liam turned his back on the Forsaken after planting the banner.
-- The donor escort path 37065 walks him 6.5 yd east to WP 1 (banner, yell), then back west to
-- his spawn, back to the enemy, just as the Forsaken line appears. (AC also reports WP 2 early on
-- that leg after the pause, so list 3706502 ran mid-walk: he stood 2.3 yd short of his spawn.)
-- Now one timed list and no escort: a short step east, banner, yell, and he stands facing the
-- Forsaken until their 300 s summon timer is over; only then does he go back to his spawn.
-- The step is 3 yd, not 6.5, so a player taking 24483 from him stays clear of Koroth's path
-- (WP 3 -2198.8 1815). Row 1 has allowOverride 1: a new reward restarts the scene.
-- AUTO rows replaced: 37065 ids 1-3 and list 3706500 (smartai_exclude.json).
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 37065 AND id IN (1, 2, 3);
DELETE FROM smart_scripts WHERE source_type = 9 AND entryorguid = 3706500;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (37065, 0, 1, 0, 20, 0, 100, 0, 24472, 0, 0, 0, 0, 0, 80, 3706500, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam - On Reward 24472 - Run scene list (ACI-583)'),
  (3706500, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 81, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - NPC flags off'),
  (3706500, 9, 1, 0, 0, 0, 100, 0, 2000, 2000, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - Talk 0'),
  (3706500, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 59, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - Walk, not run'),
  (3706500, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 69, 1, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -2219, 1809.39, 11.81, 6.26573, 'Prince Liam 24472 - Step toward the Forsaken'),
  (3706500, 9, 4, 0, 0, 0, 100, 0, 2500, 2500, 0, 0, 0, 0, 66, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 6.26573, 'Prince Liam 24472 - Face the Forsaken'),
  (3706500, 9, 5, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 11, 70511, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - Cast Place Banner'),
  (3706500, 9, 6, 0, 0, 0, 100, 0, 2000, 2000, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - Yell 1'),
  (3706500, 9, 7, 0, 0, 0, 100, 0, 9000, 9000, 0, 0, 0, 0, 45, 1, 1, 0, 0, 0, 0, 19, 75134, 100, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - Bunny Data 1 1 (Forsaken line)'),
  (3706500, 9, 8, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 0, 81, 3, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam 24472 - NPC flags on'),
  (3706500, 9, 9, 0, 0, 0, 100, 0, 300000, 300000, 0, 0, 0, 0, 69, 2, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -2222.06, 1809.64, 11.8432, 6.26573, 'Prince Liam 24472 - Forsaken gone: back to spawn'),
  (3706500, 9, 10, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 0, 66, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 6.26573, 'Prince Liam 24472 - Face east at spawn');

-- ACI-583 (2026-12-26): on his way in Koroth 37808 (react aggressive, AUTO row 5) charged a player
-- standing in front of Liam and left path 37808 before WP 4. Defensive (1): he walks past
-- bystanders and still fights back when the WP 4 DATA_SET sends the Forsaken at him.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 37808 AND id = 5;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `event_param6`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (37808, 0, 5, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 0, 8, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Koroth 24472 - Just Summoned - React Defensive (ACI-583)');
