-- ACI-499 / ACF-242: 14375 Last Chance at Humanity - the Duskhaven stocks scene.
--
-- spell_area casts 68630 Curse of the Worgen on a worgen in Duskhaven (4786) between
-- 14222 and 14375: teleport into the stocks, 68631 (invisibility type 9 + stun) and
-- 69123 (summons a personal Krennan Aranas 36331, whose actionlist plays the scene and
-- makes Genn 36332 a quest giver after ~34 s).
--
-- 1. AC's WorldObject::CanDetectInvisibilityOf: an INVISIBLE seer cannot see a unit that
--    cannot detect its invisibility ("not possible in invisibility to detect something that
--    can't detect the invisible object"). The cursed player saw NOTHING - not Genn, not the
--    scene - so 14375 could never be taken. 4.3.4 has no such rule, which is why the donor
--    gives these NPCs no detection. 60922 Generic Quest Invisibility Detection 3 (type 9,
--    permanent) on the three stocks NPCs lets the cursed player see them.
DELETE FROM creature_template_addon WHERE entry IN (36330, 36331, 36332);
INSERT INTO creature_template_addon (`entry`, `path_id`, `mount`, `bytes1`, `bytes2`, `emote`, `visibilityDistanceType`, `auras`) VALUES
  (36330, 0, 0, 0, 0, 0, 0, '60922'),
  (36331, 0, 0, 0, 0, 0, 0, '60922'),
  (36332, 0, 0, 0, 0, 0, 0, '60922');

-- 2. Genn's release chain (generated rows 1-5: Worgen Intro Completion 68643, remove the
--    stun 68631 and the stocks 69196, Two Forms 68996, remove 67503) starts at donor row 0:
--    REWARD_QUEST 14375 -> cast 151180, a server-only spell the generator cannot port, so
--    row 0 was dropped and nothing ever released the player. 151180's only job was to hit
--    the personal Krennan (his SPELLHIT -> despawn): despawn him directly instead.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36332 AND id = 0;
INSERT INTO smart_scripts (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (36332, 0, 0, 1, 20, 0, 100, 0, 14375, 0, 0, 0, 41, 1000, 0, 0, 0, 0, 0, 19, 36331, 40, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - 14375 rewarded: Krennan leaves (was server-only 151180), then release the player (I-499)');

-- 3. Two Forms was cast twice on the 14375 reward: quest RewardSpell 68996 (Player::RewardQuest), then generated
--    row 4 (INVOKER_CAST 68996) from Genn's QUEST_REWARDED chain. mod-worgoblin's spell_worgen_two_forms toggles,
--    so the second cast removed the first and the player left the stocks as a worgen instead of human (Cata: human,
--    next quest 14313 "Among Humans Again"). Keep the quest's cast; drop row 4 and link row 3 straight to row 5.
UPDATE smart_scripts SET link = 5 WHERE source_type = 0 AND entryorguid = 36332 AND id = 3;
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 36332 AND id = 4;
