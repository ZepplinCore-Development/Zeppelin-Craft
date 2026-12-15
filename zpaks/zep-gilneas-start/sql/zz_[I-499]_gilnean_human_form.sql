-- ACI-499 / ACF-236 / ACF-242: a worgen is human in the Gilneas start zone until the bite.
--
-- Cata: the character is human from the first login until 14222 Last Stand, whose reward cutscene turns them;
-- 24593 Neither Human Nor Beast then teaches Two Forms. Here:
--   * 900952 Gilnean Human Form (aura 302, the Two Forms marker, mod-worgoblin dbc [F-236]_spell.sql) draws the
--     character's own stored human look (Player::SetZepAlteredForm via spell_worgen_two_forms, bound in
--     mod-worgoblin zz_[F-236]_worgen_two_forms.sql). Combat, shapeshift and Darkflight remove only 68995 / 68996,
--     so this form stays; Two Forms is blocked while it is up (ExcludeCasterAuraSpell 900952).
--   * spell_area casts it on worgen in Gilneas City (4755) and Gilneas (4714, the parent of 4755) until 14222 is
--     rewarded; rewarding 14222 removes it (Player::SendQuestUpdate, quest_end), just before Crowley's 72799
--     teleports the player into the Duskhaven stocks (68630 Curse of the Worgen).
--   * The cast is gated on NOT knowing Two Forms (conditions 17): a worgen who already has it (started elsewhere,
--     a death knight, done 24593) is never forced human when visiting Gilneas.
--   * mod-worgoblin teaches Two Forms at login / level-up except while the worgen is in zone 4755 / 4714 without
--     24593 rewarded; 24593 teaches it (900953 Learn Two Forms).
--
-- This file must sort after zz_[AUTO,F-242]_62_spell_area.sql, which DELETEs every Gilneas area's spell_area rows.

-- 1. The forced form. quest_end_status 11 = NONE | COMPLETE | INCOMPLETE (= not rewarded); racemask 2048 = worgen.
DELETE FROM spell_area WHERE spell = 900952;
INSERT INTO spell_area (`spell`, `area`, `quest_start`, `quest_end`, `aura_spell`, `racemask`, `gender`, `autocast`, `quest_start_status`, `quest_end_status`) VALUES
  (900952, 4755, 0, 14222, 0, 2048, 2, 1, 0, 11),
  (900952, 4714, 0, 14222, 0, 2048, 2, 1, 0, 11);

-- 2. Only for a worgen who does not know Two Forms yet (checked on every cast, triggered or not).
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 17 AND SourceEntry = 900952;
INSERT INTO conditions (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (17, 0, 900952, 0, 0, 25, 0, 68996, 0, 0, 1, 0, 0, '', 'Gilnean Human Form - only a worgen who does not know Two Forms yet (ACI-499)');

-- 3. 24593 Neither Human Nor Beast teaches Two Forms (Cata 72829 -> 72857 do not exist in 3.3.5): cast 900953
--    Learn Two Forms on reward; the quest frame shows Two Forms.
UPDATE quest_template SET RewardSpell = 900953, RewardDisplaySpell = 68996 WHERE ID = 24593;
