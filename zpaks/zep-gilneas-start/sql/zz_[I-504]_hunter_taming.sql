-- ============================================================================
-- ACI-504 Gilneas hunter class quests - Taming the Beast (ACF-242)
-- ============================================================================
-- 3.3.5a grants Tame Beast / Call Pet (1579) and Beast Training (5300) only through
-- the race-locked stock Taming the Beast chains; none is open to worgen, and the
-- Gilneas hunter trainers teach the stock list 7, which has no Tame Beast. Worgen
-- hunters now do it at the Tal'doren-area camp (phase 8), where they reach 10:
-- Huntsman Blake 38798 hands out three Taming Rods, then Training the Beast.
-- Same build as the goblin chain (ACI-376, zz_[I-376]_hunter_taming.sql).
--
--   91246 Taming the Beast - Vilebrood Skitterer 36813 (spider nest south of the camp)
--   91247 Taming the Beast - Swamp Crocolisk 36882      (marsh north-east of the camp)
--   91248 Taming the Beast - Blackwald Wolf 900967      (new, among the skitterers)
--         -> rewards Tame Beast (1579 = 1515 + 883)
--   91249 Training the Beast -> rewards Beast Training (5300)
--
-- Mechanism = stock 6062/6083/6082: rod spell (900943-900945) channels on the
-- beast; when it ends the core casts the final spell (900946-900948, named in the
-- rod's effect 2 trigger spell - Zeppelin-Core I-376 fallback), which charms the
-- beast as a temporary pet and credits the never-spawned tracker 900964-900966.
-- Spells in dbc/[I-504]_spell.sql. The skitterers (7-8) and crocolisks (8-9) are the
-- zone's own beasts: a charmed one despawns when the charm ends and respawns as usual.
-- Gilneas has no third tameable beast at 10, so the Blackwald Wolf (stock Gray Forest
-- Wolf 1922 look, level 10) stands on the ground of the phase-16 skitterer spawns,
-- which nobody in phase 8 sees.
--
-- Huntsman Blake 38798 has two spawns, both phase 8 (this camp and Emberstone): both
-- offer the chain, fine - both are level-10 hubs.
-- ============================================================================

SET @BLAKE      := 38798;
SET @Q_SPIDER   := 91246;
SET @Q_CROC     := 91247;
SET @Q_WOLF     := 91248;
SET @Q_TRAIN    := 91249;
SET @SPIDER     := 36813;   -- Vilebrood Skitterer (zone creature)
SET @CROC       := 36882;   -- Swamp Crocolisk (zone creature)
SET @WOLF       := 900967;  -- Blackwald Wolf
SET @ROD_S      := 85480;
SET @ROD_C      := 85481;
SET @ROD_W      := 85482;
SET @CR_SPIDER  := 900964;  -- tracker credit: Vilebrood Skitterer tamed
SET @CR_CROC    := 900965;  -- tracker credit: Swamp Crocolisk tamed
SET @CR_WOLF    := 900966;  -- tracker credit: Blackwald Wolf tamed

-- Blackwald Wolf: copy of Gray Forest Wolf 1922, level 10
DELETE FROM creature_template WHERE entry = @WOLF;
INSERT INTO creature_template SET
  entry = @WOLF,
  name = 'Blackwald Wolf',
  minlevel = 10,
  maxlevel = 10,
  faction = 38,
  speed_walk = 1,
  speed_run = 0.857143,
  speed_swim = 1,
  speed_flight = 1,
  detection_range = 18,
  DamageModifier = 1,
  BaseAttackTime = 1700,
  BaseVariance = 1,
  RangeVariance = 1,
  unit_class = 1,
  unit_flags = 32768,
  family = 1,
  type = 1,
  type_flags = 1,
  lootid = 1922,
  skinloot = 100002,
  MovementType = 1,
  HoverHeight = 1,
  HealthModifier = 1,
  ManaModifier = 1,
  ArmorModifier = 1,
  ExperienceModifier = 1,
  RegenHealth = 1;
DELETE FROM creature_template_model WHERE CreatureID = @WOLF;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (@WOLF, 0, 380, 1, 1, 0);

-- Tracker credit (never spawned): the final tame spells give KILL_CREDIT for these, so each
-- taming quest shows "<Beast> tamed 0/1" and killing a beast never counts.
-- unit_class 1: the column defaults to 0, which AC rejects at load (I-383).
DELETE FROM creature_template WHERE entry BETWEEN @CR_SPIDER AND @CR_WOLF;
INSERT INTO creature_template (entry, name, subname, minlevel, maxlevel, faction, unit_class, unit_flags, flags_extra, RegenHealth) VALUES
  (@CR_SPIDER, 'Vilebrood Skitterer tamed', 'I-504 credit', 1, 1, 35, 1, 33554432, 130, 1),
  (@CR_CROC,   'Swamp Crocolisk tamed',     'I-504 credit', 1, 1, 35, 1, 33554432, 130, 1),
  (@CR_WOLF,   'Blackwald Wolf tamed',      'I-504 credit', 1, 1, 35, 1, 33554432, 130, 1);
DELETE FROM creature_template_model WHERE CreatureID BETWEEN @CR_SPIDER AND @CR_WOLF;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (@CR_SPIDER, 0, 11686, 1, 1, 0), (@CR_CROC, 0, 11686, 1, 1, 0), (@CR_WOLF, 0, 11686, 1, 1, 0);

-- Blackwald Wolves on the phase-16 skitterer spots (ground the zone already stands on).
-- Hand spawn block 14090000-14090099 (ACI-504..506), far above the generator's 14000001+.
DELETE FROM creature WHERE guid BETWEEN 14090000 AND 14090005;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES
  (14090000, @WOLF, 0, 1, 8, -2439.6, 1464.1, 16.8, 1.2, 120, 5, 1),
  (14090001, @WOLF, 0, 1, 8, -2453.1, 1435.8, 16.8, 3.4, 120, 5, 1),
  (14090002, @WOLF, 0, 1, 8, -2438.4, 1394.8, 16.9, 0.6, 120, 5, 1),
  (14090003, @WOLF, 0, 1, 8, -2481.2, 1389.7, 16.3, 5.1, 120, 5, 1),
  (14090004, @WOLF, 0, 1, 8, -2474.0, 1349.0, 16.9, 2.2, 120, 5, 1),
  (14090005, @WOLF, 0, 1, 8, -2446.9, 1310.3, 17.1, 4.0, 120, 5, 1);

-- Taming Rods (clones of the goblin rods 84516-84518)
DELETE FROM item_template WHERE entry BETWEEN @ROD_S AND @ROD_W;
INSERT INTO item_template (entry, class, subclass, name, displayid, Quality, Flags, BuyCount, ItemLevel, maxcount, stackable, spellid_1, spelltrigger_1, spellcharges_1, spellcooldown_1, spellcategorycooldown_1, bonding, description, Material) VALUES
  (@ROD_S, 12, 0, 'Taming Rod', 26595, 1, 64, 1, 1, 1, 1, 900943, 0, 0, -1, -1, 4, 'Use on a Vilebrood Skitterer.', -1),
  (@ROD_C, 12, 0, 'Taming Rod', 26595, 1, 64, 1, 1, 1, 1, 900944, 0, 0, -1, -1, 4, 'Use on a Swamp Crocolisk.', -1),
  (@ROD_W, 12, 0, 'Taming Rod', 26595, 1, 64, 1, 1, 1, 1, 900945, 0, 0, -1, -1, 4, 'Use on a Blackwald Wolf.', -1);

-- ---------------------------------------------------------------------------
-- Quests (fields follow stock 6062/6083/6082/6081 and the goblin chain)
-- ---------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO quest_template SET
  ID = @Q_SPIDER,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -261,
  RewardNextQuest = @Q_CROC,
  RewardXPDifficulty = 5,
  StartItem = @ROD_S,
  Flags = 2,
  AllowableRaces = 2048,
  RequiredItemId1 = @ROD_S,
  RequiredItemCount1 = 1,
  RequiredNpcOrGo1 = @CR_SPIDER,
  RequiredNpcOrGoCount1 = 1,
  ObjectiveText1 = 'Vilebrood Skitterer tamed',
  LogTitle = 'Taming the Beast',
  LogDescription = 'Use the Taming Rod to tame a Vilebrood Skitterer in the woods south of the camp, then return the rod to Huntsman Blake.',
  QuestDescription = 'The curse sharpened your senses, $N. Now put them to use. A hunter alone in these woods is a meal; a hunter with a beast at $g his:her; side is a pack.$B$BTake this Taming Rod. The Vilebrood Skitterers nest in the woods just south of here. Use the rod on one and hold its attention until it bows to you.$B$BThen bring the rod back to me.',
  QuestCompletionLog = 'Return the Taming Rod to Huntsman Blake.';

INSERT INTO quest_template SET
  ID = @Q_CROC,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -261,
  RewardNextQuest = @Q_WOLF,
  RewardXPDifficulty = 5,
  StartItem = @ROD_C,
  Flags = 2,
  AllowableRaces = 2048,
  RequiredItemId1 = @ROD_C,
  RequiredItemCount1 = 1,
  RequiredNpcOrGo1 = @CR_CROC,
  RequiredNpcOrGoCount1 = 1,
  ObjectiveText1 = 'Swamp Crocolisk tamed',
  LogTitle = 'Taming the Beast',
  LogDescription = 'Use the Taming Rod to tame a Swamp Crocolisk in the marsh north-east of the camp, then return the rod to Huntsman Blake.',
  QuestDescription = 'A spider will follow anything that feeds it. A crocolisk is another matter: slow to trust, quick to bite, and it never lets go.$B$BThe Swamp Crocolisks lie in the marsh north-east of the camp. Take this rod and make one of them yours. Keep your eyes on it the whole time.',
  QuestCompletionLog = 'Return the Taming Rod to Huntsman Blake.';

INSERT INTO quest_template SET
  ID = @Q_WOLF,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -261,
  RewardNextQuest = @Q_TRAIN,
  RewardXPDifficulty = 5,
  RewardDisplaySpell = 23356,
  RewardSpell = 1579,
  StartItem = @ROD_W,
  Flags = 2,
  AllowableRaces = 2048,
  RequiredItemId1 = @ROD_W,
  RequiredItemCount1 = 1,
  RequiredNpcOrGo1 = @CR_WOLF,
  RequiredNpcOrGoCount1 = 1,
  ObjectiveText1 = 'Blackwald Wolf tamed',
  LogTitle = 'Taming the Beast',
  LogDescription = 'Use the Taming Rod to tame a Blackwald Wolf in the woods south of the camp, then return the rod to Huntsman Blake.',
  QuestDescription = 'One more, $N, and this one should come easy to you. The Blackwald Wolves run among the spiders south of here. They know the smell of a worgen, and they will test you for it.$B$BTame one of those and no beast in Gilneas will refuse you. Here is your last rod.',
  QuestCompletionLog = 'Return the Taming Rod to Huntsman Blake.';

INSERT INTO quest_template SET
  ID = @Q_TRAIN,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -261,
  RewardXPDifficulty = 3,
  RewardDisplaySpell = 23357,
  RewardSpell = 5300,
  Flags = 8,
  AllowableRaces = 2048,
  LogTitle = 'Training the Beast',
  LogDescription = 'Speak to Huntsman Blake.',
  QuestDescription = 'Taming a beast is the easy part. Keeping it fed, keeping it alive and teaching it to fight beside you, that is the craft.$B$BLet me show you how to train your companion. Then go and find one worth keeping.';

DELETE FROM quest_template_addon WHERE ID BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
  (@Q_SPIDER, 4, 0,         1, 0),
  (@Q_CROC,   4, @Q_SPIDER, 1, 0),
  (@Q_WOLF,   4, @Q_CROC,   1, 0),
  (@Q_TRAIN,  4, @Q_WOLF,   0, 0);

DELETE FROM quest_request_items WHERE ID BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
  (@Q_SPIDER, 1, 1, 'Has the skitterer come to heel? Mind the fangs.'),
  (@Q_CROC,   1, 1, 'Still got both hands? Good. Count your fingers anyway.'),
  (@Q_WOLF,   1, 1, 'Did it run with you, or from you?');

DELETE FROM quest_offer_reward WHERE ID BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
  (@Q_SPIDER, 273, 'Well done, $N. You have the patience for this. Now something with a harder bite.'),
  (@Q_CROC,   273, 'Not a mark on you. Well, not many. One more and you are ready.'),
  (@Q_WOLF,   273, 'Three for three. From now on you can tame any beast you meet, no rod needed. Gilneas will need every hunter it has, and every beast that follows them.'),
  (@Q_TRAIN,  1,   'There. Your companion can learn new tricks now, and you know how to feed and mend it. Look after it and it will look after you. Good hunting, $N.');

DELETE FROM creature_queststarter WHERE quest BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO creature_queststarter (id, quest) VALUES
  (@BLAKE, @Q_SPIDER), (@BLAKE, @Q_CROC), (@BLAKE, @Q_WOLF), (@BLAKE, @Q_TRAIN);
DELETE FROM creature_questender WHERE quest BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO creature_questender (id, quest) VALUES
  (@BLAKE, @Q_SPIDER), (@BLAKE, @Q_CROC), (@BLAKE, @Q_WOLF), (@BLAKE, @Q_TRAIN);

-- ---------------------------------------------------------------------------
-- Spells: each rod only works on its own creature (source type 17 = spell,
-- target 1 = explicit target, type 31 = object entry: TypeID 3 unit + entry).
-- ---------------------------------------------------------------------------
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 17 AND SourceEntry IN (900943, 900944, 900945);
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (17, 0, 900943, 0, 0, 31, 1, 3, @SPIDER, 0, 0, 0, 0, '', 'I-504 Tame Vilebrood Skitterer - only on a Vilebrood Skitterer'),
  (17, 0, 900944, 0, 0, 31, 1, 3, @CROC,   0, 0, 0, 0, '', 'I-504 Tame Swamp Crocolisk - only on a Swamp Crocolisk'),
  (17, 0, 900945, 0, 0, 31, 1, 3, @WOLF,   0, 0, 0, 0, '', 'I-504 Tame Blackwald Wolf - only on a Blackwald Wolf');

-- Same scripts as the stock rods and final tames: tame checks on the rod,
-- despawn-on-dismiss on the temporary pet.
DELETE FROM spell_script_names WHERE spell_id BETWEEN 900943 AND 900948;
INSERT INTO spell_script_names (spell_id, ScriptName) VALUES
  (900943, 'spell_hun_tame_beast'),
  (900944, 'spell_hun_tame_beast'),
  (900945, 'spell_hun_tame_beast'),
  (900946, 'spell_hun_taming_the_beast'),
  (900947, 'spell_hun_taming_the_beast'),
  (900948, 'spell_hun_taming_the_beast');

-- ---------------------------------------------------------------------------
-- Quest POIs (WorldMapAreaId 545 = Gilneas): turn-in at Blake's camp, the ground on objective 0
-- ---------------------------------------------------------------------------
DELETE FROM quest_poi WHERE QuestID BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO quest_poi (QuestID, id, ObjectiveIndex, MapID, WorldMapAreaId, Floor, Priority, Flags, VerifiedBuild) VALUES
  (@Q_SPIDER, 0, -1, 0, 545, 0, 0, 1, 0),
  (@Q_SPIDER, 1, 0, 0, 545, 0, 0, 1, 0),
  (@Q_CROC,   0, -1, 0, 545, 0, 0, 1, 0),
  (@Q_CROC,   1, 0, 0, 545, 0, 0, 1, 0),
  (@Q_WOLF,   0, -1, 0, 545, 0, 0, 1, 0),
  (@Q_WOLF,   1, 0, 0, 545, 0, 0, 1, 0),
  (@Q_TRAIN,  0, -1, 0, 545, 0, 0, 1, 0);

DELETE FROM quest_poi_points WHERE QuestID BETWEEN @Q_SPIDER AND @Q_TRAIN;
INSERT INTO quest_poi_points (QuestID, Idx1, Idx2, X, Y, VerifiedBuild) VALUES
  (@Q_SPIDER, 0, 0, -2438, 1537, 0),
  (@Q_SPIDER, 1, 0, -2380, 1490, 0), (@Q_SPIDER, 1, 1, -2380, 1310, 0),
  (@Q_SPIDER, 1, 2, -2490, 1310, 0), (@Q_SPIDER, 1, 3, -2490, 1490, 0),
  (@Q_CROC,   0, 0, -2438, 1537, 0),
  (@Q_CROC,   1, 0, -2030, 1830, 0), (@Q_CROC, 1, 1, -2030, 1740, 0),
  (@Q_CROC,   1, 2, -2105, 1740, 0), (@Q_CROC, 1, 3, -2105, 1830, 0),
  (@Q_WOLF,   0, 0, -2438, 1537, 0),
  (@Q_WOLF,   1, 0, -2425, 1475, 0), (@Q_WOLF, 1, 1, -2425, 1300, 0),
  (@Q_WOLF,   1, 2, -2495, 1300, 0), (@Q_WOLF, 1, 3, -2495, 1475, 0),
  (@Q_TRAIN,  0, 0, -2438, 1537, 0);
