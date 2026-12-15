-- ACI-499 / Gilneas class training quests target Cataclysm spells at Cataclysm levels (Kezan: I-273).
--
-- The Gilneas class trainers now teach the STOCK 3.3.5a lists (cli/data/gilneas/fixtures/
-- trainer_stock_profiles.json), so each quest must ask for a spell that list teaches, at the level
-- it teaches it. Quest level = MinLevel = the 3.3.5a learn level:
--
--   Quest  Class    Trainer                       Spell (3.3.5a learn level)        was
--   14266  Warrior  Sergeant Cleese               Charge 100 (4)                      level 3
--   14272  Rogue    Loren the Fence               Eviscerate 2098 (starting spell)    unchanged
--   14274  Warlock  Vitus Darkwalker              Immolate 348 (3)                    level 2
--   14276  Hunter   Huntsman Blake                Serpent Sting 1978 (4)              Steady Shot 56641 (50)
--   14279  Priest   Sister Almyra                 Lesser Heal 2052 rank 2 (4)         Flash Heal 2061 (20)
--   14281  Mage     Myriam Spellwaker             Frostbolt 116 (4)                   Arcane Missiles 5143 (8)
--   14283  Druid    Celestine of the Harvest      Rejuvenation 774 (4)                level 2
--
-- A worgen reaches these quests at level 3 (quest XP through Your Instructor 14265 = level 2, 745 xp
-- in, plus kills), so the level-4 quests are side quests now: each class's Safety in Numbers
-- (14285-14291) follows the class intro quest instead of the spell quest, and the spell quest no
-- longer points at it. Old Divisions 14157 / 24930 still wait for any Safety in Numbers.
--
-- Loads after zz_[AUTO,F-242]_30/_31/_65 ("[I-" sorts after "[AUTO,"): one UPDATE per AUTO-owned id.

-- ---------------------------------------------------------------------------
-- quest_template
-- ---------------------------------------------------------------------------

UPDATE quest_template SET QuestLevel = 4, MinLevel = 4 WHERE ID = 14266;
UPDATE quest_template SET QuestLevel = 3, MinLevel = 3 WHERE ID = 14274;
UPDATE quest_template SET QuestLevel = 4, MinLevel = 4 WHERE ID = 14283;

-- 14276 Hunter: Steady Shot (level 50) -> Serpent Sting (level 4); credit stays 44175 x2
UPDATE quest_template SET
  QuestLevel = 4,
  MinLevel = 4,
  LogTitle = 'Serpent Sting',
  LogDescription = 'Speak to Huntsman Blake and learn Serpent Sting. Practice using Serpent Sting 2 times against a Bloodfang Worgen.',
  ObjectiveText1 = 'Practice Serpent Sting'
WHERE ID = 14276;

-- 14279 Priest: Flash Heal (level 20) -> Lesser Heal (rank 2 at level 4)
UPDATE quest_template SET
  QuestLevel = 4,
  MinLevel = 4,
  LogDescription = 'Reach level 4 and learn ''Lesser Heal'' from Sister Almyra. Practice casting Lesser Heal 3 times on Wounded Guards.',
  ObjectiveText1 = 'Practice Lesser Heal on Wounded Guard'
WHERE ID = 14279;

-- 14281 Mage: Arcane Missiles (level 8, Cata proc wording) -> Frostbolt (level 4)
UPDATE quest_template SET
  QuestLevel = 4,
  MinLevel = 4,
  LogTitle = 'Frostbolt',
  LogDescription = 'Speak to Myriam Spellwaker and learn Frostbolt. Use Frostbolt against a Bloodfang Worgen.',
  QuestDescription = 'The path ahead is difficult, $N.  We must devote the entirety of our mental power to the task at hand.$B$BYet sometimes, that is not enough.  Sometimes the situation calls for raw firepower.$B$BI know just the spell for such a situation and I''ll be more than glad to share it with you. Once you''ve learned it, practice using it against the Bloodfang Worgen to our west. A bolt of frost will slow them long enough for a second.',
  ObjectiveText1 = 'Practice Frostbolt'
WHERE ID = 14281;

-- ---------------------------------------------------------------------------
-- quest_template_addon - Safety in Numbers follows the intro quest; spell quests become side quests
-- ---------------------------------------------------------------------------

UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14266;
UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14272;
UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14274;
UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14276;
UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14279;
UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14281;
UPDATE quest_template_addon SET NextQuestID = 0 WHERE ID = 14283;
UPDATE quest_template_addon SET PrevQuestID = 14265 WHERE ID = 14286;  -- warrior
UPDATE quest_template_addon SET PrevQuestID = 14269 WHERE ID = 14285;  -- rogue
UPDATE quest_template_addon SET PrevQuestID = 14273 WHERE ID = 14287;  -- warlock
UPDATE quest_template_addon SET PrevQuestID = 14275 WHERE ID = 14290;  -- hunter
UPDATE quest_template_addon SET PrevQuestID = 14278 WHERE ID = 14289;  -- priest
UPDATE quest_template_addon SET PrevQuestID = 14277 WHERE ID = 14288;  -- mage
UPDATE quest_template_addon SET PrevQuestID = 14280 WHERE ID = 14291;  -- druid

-- ---------------------------------------------------------------------------
-- smart_scripts - credit for the WotLK spells
-- ---------------------------------------------------------------------------

-- Bloodfang Worgen 35118: Serpent Sting -> hunter credit 44175, Frostbolt -> mage credit 35118
DELETE FROM smart_scripts WHERE entryorguid = 35118 AND source_type = 0 AND id IN (20, 21);
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (35118, 0, 20, 0, 8, 0, 100, 0, 1978, 0, 0, 0, 33, 44175, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Worgen - On Spell Hit Serpent Sting 1978 - Quest 14276 Credit 44175 (I-499)'),
  (35118, 0, 21, 0, 8, 0, 100, 0, 116, 0, 0, 0, 33, 35118, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Bloodfang Worgen - On Spell Hit Frostbolt 116 - Quest 14281 Credit 35118 (I-499)');

-- Wounded Guard 47091: Lesser Heal rank 2 (rank 1 2050 is id 3 in zz_[I-499]_class_heal_quests.sql)
DELETE FROM smart_scripts WHERE entryorguid = 47091 AND source_type = 0 AND id = 5;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (47091, 0, 5, 0, 8, 0, 100, 0, 2052, 0, 0, 0, 33, 47091, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Wounded Guard - On Spell Hit Lesser Heal 2052 - Quest 14279 Credit 47091 (I-499)');
