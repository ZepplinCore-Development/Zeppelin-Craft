-- [I-499] 14386 Leader of the Pack -> 14396 As the Land Shatters: the earthquake in the Allen cellar
--
-- Donor: 14386 RewardSpellCast 69027 Forcecast Cataclysm I -> 68709 -> 68707 Cataclysm (4 s stun,
-- SpellVisual 14478 = kit 13352: sound 16417 "Gilneas Cataclysm Event I" + CameraShakes 85) whose
-- 4 s periodic fires 68953 Cataclysm (SpellVisual 14530 = kit 13390: sound 16426 Earthquake_Gilneas
-- + CameraShakes 86). The port shipped none of it: quests.py keeps RewardSpellCast only when the
-- spell is already present, and quest reward spells are not a _spellscope reference site, so 69027
-- never entered the spell scope (RewardDisplaySpell 0) and the reward was silent and still.
-- (Even ported, spellvisuals.py would zero both Cata-only sounds: our SoundEntries has neither.)
--
-- Stand-in until the generator ports the chain: on the 14386 reward Lord Godfrey 36290 makes the
-- player cast stock 66772 Earthquake Camera Shake on himself twice, 4 s apart, like the donor's
-- cast + periodic tick. 66772 = SpellVisual 14735 -> kit 13589: SoundEntries 1485
-- EarthquakeCameraShake + CameraShakes 6 (4 s), all stock 3.3.5a client data (no patch).
-- Godfrey 36290 ids 0-2 are the generated donor rows (zz_[AUTO,F-242]_65_smart_scripts.sql);
-- this file owns id 3 and actionlist 3629000 (Godfrey had no actionlists).
-- Reload: `.reload smart_scripts` (no restart).

DELETE FROM `smart_scripts` WHERE (`entryorguid` = 36290 AND `source_type` = 0 AND `id` = 3)
                               OR (`entryorguid` = 3629000 AND `source_type` = 9);
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36290, 0, 3, 0, 20, 0, 100, 0, 14386, 0, 0, 0, 0, 80, 3629000, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lord Godfrey - On 14386 Leader of the Pack rewarded - Run Cataclysm earthquake actionlist (I-499)'),
  (3629000, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 134, 66772, 2, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Lord Godfrey - Cataclysm - Invoker casts Earthquake Camera Shake (sound + shake) (I-499)'),
  (3629000, 9, 1, 0, 0, 0, 100, 0, 4000, 4000, 0, 0, 0, 134, 66772, 2, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, 'Lord Godfrey - Cataclysm +4 s - Invoker casts Earthquake Camera Shake again (donor periodic tick) (I-499)');
