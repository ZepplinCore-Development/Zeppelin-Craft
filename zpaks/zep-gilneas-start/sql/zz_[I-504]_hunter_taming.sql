-- ============================================================================
-- ACI-504 Gilneas hunter class quests - Taming the Beast (ACF-242)
-- ============================================================================
-- 3.3.5a grants Tame Beast / Call Pet (1579) and Beast Training (5300) only through
-- the race-locked stock Taming the Beast chains; none is open to worgen, and the
-- Gilneas hunter trainers teach the stock list 7, which has no Tame Beast. Worgen
-- hunters do it at Stormglen (phase 8), where they reach 10: Huntsman Blake 38798
-- hands out three Taming Rods, then Training the Beast.
-- Same build as the goblin chain (ACI-376, zz_[I-376]_hunter_taming.sql).
--
--   91246 Taming the Beast - Wary Mastiff 41561   (Cata village dogs, Stormglen)
--   91247 Taming the Beast - Blackwald Fox 37492  (the Blackwald, north of the village)
--   91248 Taming the Beast - Blackwald Wolf 900967 (deeper in the Blackwald)
--         -> rewards Tame Beast (1579 = 1515 + 883)
--   91249 Training the Beast -> rewards Beast Training (5300)
--
-- Mastiff and fox are the zone's own Cata beasts (pet families Dog 52 / Fox 50 added in
-- dbc/[I-504]_creaturefamily.sql; the generator keeps a donor family the live DBC has).
-- The wolf is ours: a wild level-10 wolf (family Wolf), also tameable after the chain.
--
-- Mechanism = stock 6062/6083/6082: rod spell (900943-900945) channels on the
-- beast; when it ends the core casts the final spell (900946-900948, named in the
-- rod's effect 2 trigger spell - Zeppelin-Core I-376 fallback), which charms the
-- beast as a temporary pet and credits the never-spawned tracker 900964-900966.
-- Spells in dbc/[I-504]_spell.sql. A charmed beast despawns when the charm ends and
-- respawns as usual.
--
-- Huntsman Blake 38798 has two spawns, both phase 8 (this camp and Emberstone): both
-- offer the chain, fine - both are level-10 hubs.
-- ============================================================================

SET @BLAKE      := 38798;
SET @Q_DOG      := 91246;
SET @Q_FOX      := 91247;
SET @Q_WOLF     := 91248;
SET @Q_TRAIN    := 91249;
SET @DOG        := 41561;   -- Wary Mastiff (zone creature)
SET @FOX        := 37492;   -- Blackwald Fox (zone creature)
SET @WOLF       := 900967;  -- Blackwald Wolf
SET @ROD_D      := 85480;
SET @ROD_F      := 85481;
SET @ROD_W      := 85482;
SET @CR_DOG     := 900964;  -- tracker credit: Wary Mastiff tamed
SET @CR_FOX     := 900965;  -- tracker credit: Blackwald Fox tamed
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
DELETE FROM creature_template WHERE entry BETWEEN @CR_DOG AND @CR_WOLF;
INSERT INTO creature_template (entry, name, subname, minlevel, maxlevel, faction, unit_class, unit_flags, flags_extra, RegenHealth) VALUES
  (@CR_DOG,    'Wary Mastiff tamed',        'I-504 credit', 1, 1, 35, 1, 33554432, 130, 1),
  (@CR_FOX,    'Blackwald Fox tamed',       'I-504 credit', 1, 1, 35, 1, 33554432, 130, 1),
  (@CR_WOLF,   'Blackwald Wolf tamed',      'I-504 credit', 1, 1, 35, 1, 33554432, 130, 1);
DELETE FROM creature_template_model WHERE CreatureID BETWEEN @CR_DOG AND @CR_WOLF;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (@CR_DOG, 0, 11686, 1, 1, 0), (@CR_FOX, 0, 11686, 1, 1, 0), (@CR_WOLF, 0, 11686, 1, 1, 0);

-- Blackwald Wolves: five, spread out in the Blackwald north of Stormglen (area 4730, base
-- terrain - phase 8 resolves to swap 656, which has no tile here). z = navmesh floor; each spot
-- is 25+ yd from other phase-8 spawns and 110+ yd from Belysra 37822 / Darkbinder Ulric 900968.
-- Hand spawn block 14090000-14090099 (ACI-504..506), far above the generator's 14000001+.
DELETE FROM creature WHERE guid BETWEEN 14090000 AND 14090005;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES
  (14090000, @WOLF, 0, 1, 8, -2290.0, 1610.0, -25.5, 1.2, 120, 5, 1),
  (14090001, @WOLF, 0, 1, 8, -2230.0, 1700.0, -39.9, 3.4, 120, 5, 1),
  (14090002, @WOLF, 0, 1, 8, -2200.0, 1600.0, -41.4, 0.6, 120, 5, 1),
  (14090003, @WOLF, 0, 1, 8, -2270.0, 1680.0, -26.6, 5.1, 120, 5, 1),
  (14090004, @WOLF, 0, 1, 8, -2240.0, 1560.0, -37.0, 2.2, 120, 5, 1);

-- Taming Rods (clones of the goblin rods 84516-84518)
DELETE FROM item_template WHERE entry BETWEEN @ROD_D AND @ROD_W;
INSERT INTO item_template (entry, class, subclass, name, displayid, Quality, Flags, BuyCount, ItemLevel, maxcount, stackable, spellid_1, spelltrigger_1, spellcharges_1, spellcooldown_1, spellcategorycooldown_1, bonding, description, Material) VALUES
  (@ROD_D, 12, 0, 'Taming Rod', 26595, 1, 64, 1, 1, 1, 1, 900943, 0, 0, -1, -1, 4, 'Use on a Wary Mastiff.', -1),
  (@ROD_F, 12, 0, 'Taming Rod', 26595, 1, 64, 1, 1, 1, 1, 900944, 0, 0, -1, -1, 4, 'Use on a Blackwald Fox.', -1),
  (@ROD_W, 12, 0, 'Taming Rod', 26595, 1, 64, 1, 1, 1, 1, 900945, 0, 0, -1, -1, 4, 'Use on a Blackwald Wolf.', -1);

-- ---------------------------------------------------------------------------
-- Quests (fields follow stock 6062/6083/6082/6081 and the goblin chain)
-- ---------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO quest_template SET
  ID = @Q_DOG,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -261,
  RewardNextQuest = @Q_FOX,
  RewardXPDifficulty = 5,
  StartItem = @ROD_D,
  Flags = 2,
  AllowableRaces = 2048,
  RequiredItemId1 = @ROD_D,
  RequiredItemCount1 = 1,
  RequiredNpcOrGo1 = @CR_DOG,
  RequiredNpcOrGoCount1 = 1,
  ObjectiveText1 = 'Wary Mastiff tamed',
  LogTitle = 'Taming the Beast',
  LogDescription = 'Use the Taming Rod to tame a Wary Mastiff in Stormglen Village, then return the rod to Huntsman Blake.',
  QuestDescription = 'The curse sharpened your senses, $N. Now put them to use. A hunter alone in these woods is a meal; a hunter with a beast at $g his:her; side is a pack.$B$BStart close to home. The mastiffs that ran loose when Stormglen emptied still keep to the village, and they shy from anyone who smells like you now. Take this Taming Rod, use it on one and hold its attention until it trusts you.$B$BThen bring the rod back to me.',
  QuestCompletionLog = 'Return the Taming Rod to Huntsman Blake.';

INSERT INTO quest_template SET
  ID = @Q_FOX,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -261,
  RewardNextQuest = @Q_WOLF,
  RewardXPDifficulty = 5,
  StartItem = @ROD_F,
  Flags = 2,
  AllowableRaces = 2048,
  RequiredItemId1 = @ROD_F,
  RequiredItemCount1 = 1,
  RequiredNpcOrGo1 = @CR_FOX,
  RequiredNpcOrGoCount1 = 1,
  ObjectiveText1 = 'Blackwald Fox tamed',
  LogTitle = 'Taming the Beast',
  LogDescription = 'Use the Taming Rod to tame a Blackwald Fox in the Blackwald north of Stormglen, then return the rod to Huntsman Blake.',
  QuestDescription = 'A dog wants a master. A fox wants nothing from you at all, and that makes it the harder lesson.$B$BThe Blackwald Foxes run in the forest north of the village. Take this rod and make one of them yours. It will try to slip away; keep your eyes on it the whole time.',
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
  LogDescription = 'Use the Taming Rod to tame a Blackwald Wolf deep in the Blackwald, then return the rod to Huntsman Blake.',
  QuestDescription = 'One more, $N, and this one should come easy to you. The Blackwald Wolves hunt deeper in the forest, past the foxes. They know the smell of a worgen, and they will test you for it.$B$BTame one of those and no beast in Gilneas will refuse you. Here is your last rod.',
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

DELETE FROM quest_template_addon WHERE ID BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
  (@Q_DOG,   4, 0,       1, 0),
  (@Q_FOX,   4, @Q_DOG,  1, 0),
  (@Q_WOLF,  4, @Q_FOX,  1, 0),
  (@Q_TRAIN, 4, @Q_WOLF, 0, 0);

DELETE FROM quest_request_items WHERE ID BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
  (@Q_DOG,  1, 1, 'Did the mastiff come to heel? They remember kindness, those dogs.'),
  (@Q_FOX,  1, 1, 'Caught one, or just its tail?'),
  (@Q_WOLF, 1, 1, 'Did it run with you, or from you?');

DELETE FROM quest_offer_reward WHERE ID BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
  (@Q_DOG,   273, 'Well done, $N. You have the patience for this. Now something that does not want to be caught.'),
  (@Q_FOX,   273, 'Quick hands and quicker eyes. One more and you are ready.'),
  (@Q_WOLF,  273, 'Three for three. From now on you can tame any beast you meet, no rod needed. Gilneas will need every hunter it has, and every beast that follows them.'),
  (@Q_TRAIN, 1,   'There. Your companion can learn new tricks now, and you know how to feed and mend it. Look after it and it will look after you. Good hunting, $N.');

DELETE FROM creature_queststarter WHERE quest BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO creature_queststarter (id, quest) VALUES
  (@BLAKE, @Q_DOG), (@BLAKE, @Q_FOX), (@BLAKE, @Q_WOLF), (@BLAKE, @Q_TRAIN);
DELETE FROM creature_questender WHERE quest BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO creature_questender (id, quest) VALUES
  (@BLAKE, @Q_DOG), (@BLAKE, @Q_FOX), (@BLAKE, @Q_WOLF), (@BLAKE, @Q_TRAIN);

-- ---------------------------------------------------------------------------
-- Spells: each rod only works on its own creature (source type 17 = spell,
-- target 1 = explicit target, type 31 = object entry: TypeID 3 unit + entry).
-- ---------------------------------------------------------------------------
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 17 AND SourceEntry IN (900943, 900944, 900945);
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (17, 0, 900943, 0, 0, 31, 1, 3, @DOG,    0, 0, 0, 0, '', 'I-504 Tame Wary Mastiff - only on a Wary Mastiff'),
  (17, 0, 900944, 0, 0, 31, 1, 3, @FOX,    0, 0, 0, 0, '', 'I-504 Tame Blackwald Fox - only on a Blackwald Fox'),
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
-- Quest POIs (WorldMapAreaId 539 = Gilneas, floor 0; 545 does not exist): turn-in at Blake's camp, the ground on objective 0
-- ---------------------------------------------------------------------------
DELETE FROM quest_poi WHERE QuestID BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO quest_poi (QuestID, id, ObjectiveIndex, MapID, WorldMapAreaId, Floor, Priority, Flags, VerifiedBuild) VALUES
  (@Q_DOG,   0, -1, 0, 539, 0, 0, 1, 0),
  (@Q_DOG,   1, 0, 0, 539, 0, 0, 1, 0),
  (@Q_FOX,   0, -1, 0, 539, 0, 0, 1, 0),
  (@Q_FOX,   1, 0, 0, 539, 0, 0, 1, 0),
  (@Q_WOLF,  0, -1, 0, 539, 0, 0, 1, 0),
  (@Q_WOLF,  1, 0, 0, 539, 0, 0, 1, 0),
  (@Q_TRAIN, 0, -1, 0, 539, 0, 0, 1, 0);

-- Objective areas = padded hulls of the spawns (Scripts/F-094/quest_poi_hull.py --map 0 --phase 8, pad 40, ACF-243):
--   dogs   41561 --box -2600 -2200 1300 1700 --min 1 (mastiffs 14002147-149: village street + north edge)
--   foxes  37492 --min 1 (14000806-815, the Blackwald)
--   wolves 900967 --box -2310 -2180 1540 1720 (the 5 above, 14090000-004)
DELETE FROM quest_poi_points WHERE QuestID BETWEEN @Q_DOG AND @Q_TRAIN;
INSERT INTO quest_poi_points (QuestID, Idx1, Idx2, X, Y, VerifiedBuild) VALUES
  (@Q_DOG,   0, 0, -2438, 1537, 0),
  (@Q_DOG, 1, 0, -2501, 1472, 0),
  (@Q_DOG, 1, 1, -2489, 1443, 0),
  (@Q_DOG, 1, 2, -2461, 1432, 0),
  (@Q_DOG, 1, 3, -2433, 1443, 0),
  (@Q_DOG, 1, 4, -2335, 1494, 0),
  (@Q_DOG, 1, 5, -2323, 1523, 0),
  (@Q_DOG, 1, 6, -2335, 1551, 0),
  (@Q_DOG, 1, 7, -2363, 1563, 0),
  (@Q_DOG, 1, 8, -2452, 1547, 0),
  (@Q_DOG, 1, 9, -2480, 1536, 0),
  (@Q_DOG, 1, 10, -2492, 1507, 0),
  (@Q_FOX,   0, 0, -2438, 1537, 0),
  (@Q_FOX, 1, 0, -2349, 1676, 0),
  (@Q_FOX, 1, 1, -2234, 1452, 0),
  (@Q_FOX, 1, 2, -2148, 1350, 0),
  (@Q_FOX, 1, 3, -2120, 1339, 0),
  (@Q_FOX, 1, 4, -2005, 1355, 0),
  (@Q_FOX, 1, 5, -1977, 1367, 0),
  (@Q_FOX, 1, 6, -1965, 1395, 0),
  (@Q_FOX, 1, 7, -1977, 1424, 0),
  (@Q_FOX, 1, 8, -2161, 1680, 0),
  (@Q_FOX, 1, 9, -2189, 1692, 0),
  (@Q_FOX, 1, 10, -2309, 1716, 0),
  (@Q_FOX, 1, 11, -2337, 1705, 0),
  (@Q_WOLF,  0, 0, -2438, 1537, 0),
  (@Q_WOLF, 1, 0, -2330, 1610, 0),
  (@Q_WOLF, 1, 1, -2318, 1582, 0),
  (@Q_WOLF, 1, 2, -2268, 1532, 0),
  (@Q_WOLF, 1, 3, -2240, 1520, 0),
  (@Q_WOLF, 1, 4, -2212, 1532, 0),
  (@Q_WOLF, 1, 5, -2172, 1572, 0),
  (@Q_WOLF, 1, 6, -2160, 1600, 0),
  (@Q_WOLF, 1, 7, -2190, 1700, 0),
  (@Q_WOLF, 1, 8, -2202, 1728, 0),
  (@Q_WOLF, 1, 9, -2230, 1740, 0),
  (@Q_WOLF, 1, 10, -2298, 1708, 0),
  (@Q_WOLF, 1, 11, -2310, 1680, 0),
  (@Q_TRAIN, 0, 0, -2438, 1537, 0);
