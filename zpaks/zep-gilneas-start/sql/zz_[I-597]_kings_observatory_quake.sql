-- [I-597] 14466 The King's Observatory: the aftershock on the turn-in at King Genn Greymane 36743
--
-- Greymane's reward text ends "...wait -- do you feel that?". Next, 14467 Alas, Gilneas! plays the
-- telescope cinematic (Greymane SAI id 0, REWARD_QUEST 14467 -> 69258).
-- Donor: 14466 RewardSpellCast 68954 Cataclysm Forcecast (effect 140 FORCE_CAST) -> the player
-- casts 68953 Cataclysm (SpellVisual 14530 = kit 13390: sound 16426 Earthquake_Gilneas +
-- CameraShakes 86). That is one shake, the same spell as the Allen cellar quake's periodic tick.
-- The port lost it the same way as 14386 (zz_[I-499]_cataclysm_earthquake.sql): quests.py keeps
-- RewardSpellCast only when the spell is present, and quest reward spells are not a _spellscope
-- reference site, so 68954/68953 never entered scope (live RewardSpell 0).
--
-- Stand-in, the same mechanism as the cellar: on the 14466 reward Greymane makes the player cast
-- stock 66772 Earthquake Camera Shake (SpellVisual 14735 -> kit 13589: SoundEntries 1485
-- EarthquakeCameraShake + CameraShakes 6, 4 s), one cast like the donor's single 68953. 1 s into
-- the shake a single crow caw plays to the player: stock SoundEntries 4554 StormCrowAttack (one of
-- three random caws, about 1.2 s), the sound zz_[I-537]_gilnean_crow_takeoff.sql uses for the
-- crow take-off. No Gilnean Crow 50260 perches near the observatory (nearest about 170 yd off,
-- 100 yd below), so it is the sound only. All stock 3.3.5a client data: no patch.
-- Greymane 36743 ids 0-1 are the generated donor rows (zz_[AUTO,F-242]_65_smart_scripts.sql);
-- this file owns id 2 and actionlist 3674300 (Greymane had no actionlists).
-- Live: DB-spawned Greymane keeps his old AI until a worldserver restart.

DELETE FROM `smart_scripts` WHERE (`entryorguid` = 36743 AND `source_type` = 0 AND `id` = 2)
                               OR (`entryorguid` = 3674300 AND `source_type` = 9);
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36743, 0, 2, 0, 20, 0, 100, 0, 14466, 0, 0, 0, 0, 80, 3674300, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - On 14466 The King''s Observatory rewarded - Run aftershock actionlist (I-597)'),
  (3674300, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 134, 66772, 2, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - Aftershock - Invoker casts Earthquake Camera Shake (sound + shake, donor 68953) (I-597)'),
  (3674300, 9, 1, 0, 0, 0, 100, 0, 1000, 1000, 0, 0, 0, 4, 4554, 1, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - Aftershock +1 s - One crow caw to the invoker (StormCrowAttack 4554, I-537 take-off caw) (I-597)');
