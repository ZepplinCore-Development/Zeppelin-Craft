-- ============================================================================
-- Gilneas: murlocs in the Emberstone fishing shacks + side quest (ACF-242 / ACI-576)
-- ============================================================================
-- The coast below the Livery Outpost (map 0, about -1300..-1510, 880..915) has a
-- line of Swamp-of-Sorrows waterhuts with crates, barrels and torches. They are
-- Open Azeroth scenery (Azeroth_30_34) that Cata never populated: no donor
-- murlocs anywhere in 654/655. This file fills them with STOCK murlocs and adds
-- one side quest at the Livery Outpost hub.
--
--   91264 Squatters on the Shore - kill 6 Murloc Raiders 515 and collect 6
--         Emberstone Smoked Herring 85487 (quest drop on all three murlocs).
--         Magda Whitewall 38143 (the outpost cook, Last Meal 24675).
--         PrevQuestID 24677 Flank the Forsaken: offered with Liberation Day 24575,
--         Last Meal 24675 and Slaves to No One 24674 (hub levels 10-11).
--
-- Phase: the hub (Lorna Crowley, Magda, Marcus) and Brothogg's camp are 1032.
-- At this step the player is phase 8 (phase_definitions 4714 entry 3, 14466
-- rewarded; entries OVERWRITE in order, 1024 only while 24904 is taken, 2048
-- after it). Murlocs are 8 | 1024 | 2048 = 3080 so the shacks are never empty
-- again after the battle. No 656 swap tile on grid 34,30 (base map-0 terrain).
--
-- Stock templates, not touched: 515 Murloc Raider 11-12 (flee for assist),
-- 732 Murloc Lurker 9-10 (backstab), 46 Murloc Forager 9-10 (drinks a potion).
-- Ours: 14 spawns (guids 14090030-14090043, hand block 14090000-099), one
-- quest loot row on each of their loot tables (our item only), quest giver rows.
-- ============================================================================

SET @Q       := 91264;
SET @MAGDA   := 38143;  -- Magda Whitewall, Livery Outpost (npcflag already 2)
SET @RAIDER  := 515;    -- Murloc Raider 11-12
SET @LURKER  := 732;    -- Murloc Lurker 9-10
SET @FORAGER := 46;     -- Murloc Forager 9-10
SET @HERRING := 85487;  -- Emberstone Smoked Herring (F-242 hand block)
SET @PHASE   := 3080;   -- 8 | 1024 | 2048

-- ----------------------------------------------------------------------------
-- 91264 Squatters on the Shore
-- ----------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID = @Q;
INSERT INTO quest_template SET
    ID = @Q,
    QuestType = 2,
    QuestLevel = 11,
    MinLevel = 5,
    QuestSortID = 4714,
    RewardXPDifficulty = 5,
    RewardMoney = 470,
    Flags = 8,
    AllowableRaces = 2048,
    RequiredNpcOrGo1 = @RAIDER,
    RequiredNpcOrGoCount1 = 6,
    RequiredItemId1 = @HERRING,
    RequiredItemCount1 = 6,
    RewardItem1 = 4592,      -- Longjaw Mud Snapper
    RewardAmount1 = 5,
    LogTitle = 'Squatters on the Shore',
    LogDescription = 'Magda Whitewall at the Livery Outpost wants you to kill 6 Murloc Raiders and recover 6 Emberstone Smoked Herring from the murlocs on the shore.',
    QuestDescription = 'Before the Forsaken came, the Emberstone folk kept fishing shacks on the shore below us. They smoked herring there all summer and stacked it in crates against the winter.$B$BThe Forsaken marched the fishermen off to the mine, and the shacks weren''t empty a week before the murlocs crept up out of the Veiled Sea and moved in. Now they squat around the torches, gurgling over barrels that were never theirs.$B$BI''ve a whole outpost to feed before we march on the city, $N. Go down to the shore, run those raiders off, and bring me back whatever herring they haven''t fouled.',
    QuestCompletionLog = 'Return to Magda Whitewall at the Livery Outpost in Gilneas.',
    VerifiedBuild = 0;

DELETE FROM quest_template_addon WHERE ID = @Q;
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
    (@Q, 0, 24677, 0, 0);

DELETE FROM quest_request_items WHERE ID = @Q;
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
    (@Q, 1, 1, 'You''ve the smell of the sea on you, but no herring. Smoked or not, it won''t keep forever.');

DELETE FROM quest_offer_reward WHERE ID = @Q;
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
    (@Q, 4, 'Ugh, the stink of them! Still, a good scrub and a hot pan, and nobody at my fire will ever know a murloc had his fins on it.$B$BThe Emberstone folk will be glad to hear their shacks are clear. Here, take these for the road. Fresh from the pan, and not a fin-mark on them.');

DELETE FROM creature_queststarter WHERE quest = @Q;
INSERT INTO creature_queststarter (id, quest) VALUES (@MAGDA, @Q);
DELETE FROM creature_questender WHERE quest = @Q;
INSERT INTO creature_questender (id, quest) VALUES (@MAGDA, @Q);

-- QUEST ITEM - Emberstone Smoked Herring (display 24719, the Smoked Sagefish icon)
DELETE FROM item_template WHERE entry = @HERRING;
INSERT INTO item_template SET
    entry = @HERRING,
    class = 12,
    subclass = 0,
    name = 'Emberstone Smoked Herring',
    displayid = 24719,
    Quality = 1,
    Flags = 2048,
    BuyCount = 1,
    ItemLevel = 1,
    maxcount = 6,
    stackable = 6,
    bonding = 4,
    Material = -1,
    VerifiedBuild = 0;

-- LOOT - quest-only drop on the three stock murloc tables (stock rows untouched), 60%
DELETE FROM creature_loot_template WHERE Item = @HERRING;
INSERT INTO creature_loot_template (Entry, Item, Reference, Chance, QuestRequired, LootMode, GroupId, MinCount, MaxCount, Comment) VALUES
    (@RAIDER,  @HERRING, 0, 60, 1, 1, 0, 1, 1, 'ACI-576 Murloc Raider - Emberstone Smoked Herring'),
    (@LURKER,  @HERRING, 0, 60, 1, 1, 0, 1, 1, 'ACI-576 Murloc Lurker - Emberstone Smoked Herring'),
    (@FORAGER, @HERRING, 0, 60, 1, 1, 0, 1, 1, 'ACI-576 Murloc Forager - Emberstone Smoked Herring');

-- creature_questitem: next free Idx per entry (stock rows for 735 / 780 kept)
DELETE FROM creature_questitem WHERE ItemId = @HERRING;
INSERT INTO creature_questitem (CreatureEntry, Idx, ItemId, VerifiedBuild)
SELECT e.entry, COALESCE((SELECT MAX(q.Idx) + 1 FROM creature_questitem q WHERE q.CreatureEntry = e.entry), 0), @HERRING, 0
FROM (SELECT @RAIDER AS entry UNION ALL SELECT @LURKER UNION ALL SELECT @FORAGER) e;

-- ----------------------------------------------------------------------------
-- Spawns. Hand block 14090000-099 (ACI-504..506 000-007, ACI-571 010-019,
-- ACI-499 060-072): ours 14090030-14090049.
-- Ground from the server heightmap, water from liquid_at.py (sea level 0).
-- Raiders at the four hut clusters (-1306,907) (-1367,894) (-1420,899)
-- (-1490,893), 9+ yd from hut models and 4+ yd from crates/barrels; Foragers on
-- the dry beach behind them; Lurkers 2 yd deep in the surf (deeper spots are off the navmesh). 70+ yd and 22 yd
-- below Brothogg's slave camp (x > -1210, z 24), no friendly NPC within 60 yd.
-- ----------------------------------------------------------------------------
DELETE FROM creature WHERE guid BETWEEN 14090030 AND 14090049;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES
  -- huts: Murloc Raiders
  (14090030, @RAIDER,  0, 1, @PHASE, -1296.0, 915.0, 1.8, 3.6, 120, 4, 1),
  (14090031, @RAIDER,  0, 1, @PHASE, -1320.0, 903.0, 0.7, 0.4, 120, 4, 1),
  (14090032, @RAIDER,  0, 1, @PHASE, -1356.0, 905.0, 1.6, 4.0, 120, 4, 1),
  (14090033, @RAIDER,  0, 1, @PHASE, -1381.0, 904.0, 1.6, 5.4, 120, 4, 1),
  (14090034, @RAIDER,  0, 1, @PHASE, -1414.0, 905.0, 1.6, 3.9, 120, 4, 1),
  (14090035, @RAIDER,  0, 1, @PHASE, -1442.0, 905.0, 1.6, 5.8, 120, 4, 1),
  (14090036, @RAIDER,  0, 1, @PHASE, -1484.0, 909.0, 3.1, 4.5, 120, 4, 1),
  (14090037, @RAIDER,  0, 1, @PHASE, -1512.0, 897.0, 2.9, 0.2, 120, 4, 1),
  -- beach: Murloc Foragers
  (14090038, @FORAGER, 0, 1, @PHASE, -1282.0, 906.0, 1.7, 2.1, 120, 6, 1),
  (14090039, @FORAGER, 0, 1, @PHASE, -1336.0, 914.0, 1.8, 3.3, 120, 6, 1),
  (14090040, @FORAGER, 0, 1, @PHASE, -1462.0, 911.0, 2.5, 1.2, 120, 6, 1),
  -- surf: Murloc Lurkers
  (14090041, @LURKER,  0, 1, @PHASE, -1335.0, 886.0, -2.3, 1.6, 120, 5, 1),
  (14090042, @LURKER,  0, 1, @PHASE, -1398.0, 886.0, -2.3, 1.4, 120, 5, 1),
  (14090043, @LURKER,  0, 1, @PHASE, -1455.0, 878.0, -2.1, 1.7, 120, 5, 1);

-- ----------------------------------------------------------------------------
-- QUEST POI (WorldMapArea 539 Gilneas) - filled from zep world quest poi-area --map 0 --phase 8
-- --box -1600 -1200 850 950 (515 / 515,732,46), Minkowski pad 40 (ACF-243)
-- ----------------------------------------------------------------------------
DELETE FROM quest_poi WHERE QuestID = @Q;
DELETE FROM quest_poi_points WHERE QuestID = @Q;
-- Raiders = hull of the 8 Murloc Raider spawns (ObjectiveIndex 0); herring =
-- hull of all 14 murlocs (ObjectiveIndex 4, RequiredItemId1); turn-in at Magda.
INSERT INTO quest_poi (QuestID, id, ObjectiveIndex, MapID, WorldMapAreaId, Floor, Priority, Flags, VerifiedBuild) VALUES
    (@Q, 0,  0, 0, 539, 0, 0, 1, 0),
    (@Q, 1,  4, 0, 539, 0, 0, 1, 0),
    (@Q, 2, -1, 0, 539, 0, 0, 1, 0);
INSERT INTO quest_poi_points (QuestID, Idx1, Idx2, X, Y, VerifiedBuild) VALUES
    (@Q, 0, 0, -1552, 897, 0),
    (@Q, 0, 1, -1540, 869, 0),
    (@Q, 0, 2, -1512, 857, 0),
    (@Q, 0, 3, -1320, 863, 0),
    (@Q, 0, 4, -1292, 875, 0),
    (@Q, 0, 5, -1268, 887, 0),
    (@Q, 0, 6, -1256, 915, 0),
    (@Q, 0, 7, -1268, 943, 0),
    (@Q, 0, 8, -1296, 955, 0),
    (@Q, 0, 9, -1484, 949, 0),
    (@Q, 0, 10, -1512, 937, 0),
    (@Q, 0, 11, -1540, 925, 0),
    (@Q, 1, 0, -1552, 897, 0),
    (@Q, 1, 1, -1540, 869, 0),
    (@Q, 1, 2, -1512, 857, 0),
    (@Q, 1, 3, -1455, 838, 0),
    (@Q, 1, 4, -1335, 846, 0),
    (@Q, 1, 5, -1254, 878, 0),
    (@Q, 1, 6, -1242, 906, 0),
    (@Q, 1, 7, -1254, 934, 0),
    (@Q, 1, 8, -1296, 955, 0),
    (@Q, 1, 9, -1462, 951, 0),
    (@Q, 1, 10, -1484, 949, 0),
    (@Q, 1, 11, -1540, 925, 0),
    (@Q, 2, 0, -1366, 1217, 0);
