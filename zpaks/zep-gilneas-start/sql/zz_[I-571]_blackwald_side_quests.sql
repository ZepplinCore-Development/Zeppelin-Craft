-- ============================================================================
-- Gilneas side quests in the Blackwald (ACF-242 / ACI-571)
-- ============================================================================
-- The Stormglen -> Tal'doren stretch ran one quest at a time. Two side quests
-- run beside the main chain (no quest gates on them):
--   91262 Thinning the Pack     - kill 6 Blackwald Wolves 900967 (ACI-504's wolf).
--                                 Lyros Swiftwind, Tal'doren. After 24617 Tal'doren,
--                                 the Wild Home: offered with Preparations / At Our Doorstep.
--   91263 Furs for the Cold Nights - collect 6 Blackwald Fox Pelts (quest drop on
--                                 Blackwald Fox 37492). Willa Arnes, innkeeper, Stormglen.
--                                 After 24483 Stormglen: offered with Pest Control /
--                                 Pieces of the Past.
-- Worgen only (2048) like every Gilneas quest. Numbers from the hub's own quests
-- (24627 / 24501: XP difficulty 5, 370-420c). No gear: Gilneas 8-10 already pays
-- a green choice on most finales; food rewards instead.
--
-- Owned elsewhere, NOT touched here: Blackwald Wolf 900967 template + spawns
-- 14090000-004 (ACI-504), Blackwald Fox 37492 template + spawns (generator / ACI-504).
-- Ours: 5 extra wolves in the northern Blackwald (guids 14090010-14090019),
-- one loot row on fox loot 37492 (our pelt only), quest giver flags on two NPCs.
-- ============================================================================

SET @Q_WOLF   := 91262;
SET @Q_FOX    := 91263;
SET @LYROS    := 37870;  -- Lyros Swiftwind, Tal'doren
SET @WILLA    := 38792;  -- Willa Arnes, Innkeeper, Stormglen
SET @WOLF     := 900967; -- Blackwald Wolf (ACI-504)
SET @FOX      := 37492;  -- Blackwald Fox
SET @PELT     := 85486;  -- Blackwald Fox Pelt (quest item, reserved F-242 hand block)

-- Generated NPCs: one UPDATE each, quest giver bit added
UPDATE creature_template SET npcflag = 2 WHERE entry = @LYROS;          -- 0 -> 2
UPDATE creature_template SET npcflag = 65538 WHERE entry = @WILLA;      -- innkeeper 65536 + 2

-- ----------------------------------------------------------------------------
-- 91262 Thinning the Pack
-- ----------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID = @Q_WOLF;
INSERT INTO quest_template SET
    ID = @Q_WOLF,
    QuestType = 2,
    QuestLevel = 10,
    MinLevel = 5,
    QuestSortID = 4714,
    RewardXPDifficulty = 5,
    RewardMoney = 420,
    Flags = 8,
    AllowableRaces = 2048,
    RequiredNpcOrGo1 = @WOLF,
    RequiredNpcOrGoCount1 = 6,
    RewardItem1 = 2287,      -- Haunch of Meat
    RewardAmount1 = 5,
    LogTitle = 'Thinning the Pack',
    LogDescription = 'Lyros Swiftwind at Tal''doren wants you to kill 6 Blackwald Wolves.',
    QuestDescription = 'The wolves of the Blackwald were here long before the Druids of the Pack ever took their shape, $N. Tal''doren has always lived beside them.$B$BBut the shaking of the earth drove the game from the hills, and the Forsaken drove off what was left. The pack is starving. They circle the grove every night, testing the watchers, and two nights ago they dragged down a refugee on the road from Stormglen.$B$BA pack only respects a stronger pack. Go into the Blackwald north of the grove and hunt six of them. Let the rest learn that Tal''doren has new hunters.',
    QuestCompletionLog = 'Return to Lyros Swiftwind at Tal''doren in Gilneas.',
    VerifiedBuild = 0;

DELETE FROM quest_template_addon WHERE ID = @Q_WOLF;
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
    (@Q_WOLF, 0, 24617, 0, 0);

DELETE FROM quest_request_items WHERE ID = @Q_WOLF;
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
    (@Q_WOLF, 1, 1, 'I can still hear them at the edge of the grove. The hunt is not over.');

DELETE FROM quest_offer_reward WHERE ID = @Q_WOLF;
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
    (@Q_WOLF, 2, 'Listen. The howling has moved off to the south.$B$BYou hunted them as the Druids of the Pack once did: not out of hatred, but with purpose. Perhaps the beast in you and the Gilnean in you are not so far apart after all.$B$BTake some of the meat. The pack shares its kill.');

DELETE FROM creature_queststarter WHERE quest = @Q_WOLF;
INSERT INTO creature_queststarter (id, quest) VALUES (@LYROS, @Q_WOLF);
DELETE FROM creature_questender WHERE quest = @Q_WOLF;
INSERT INTO creature_questender (id, quest) VALUES (@LYROS, @Q_WOLF);

-- ----------------------------------------------------------------------------
-- 91263 Furs for the Cold Nights
-- ----------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID = @Q_FOX;
INSERT INTO quest_template SET
    ID = @Q_FOX,
    QuestType = 2,
    QuestLevel = 9,
    MinLevel = 5,
    QuestSortID = 4714,
    RewardXPDifficulty = 5,
    RewardMoney = 370,
    Flags = 8,
    AllowableRaces = 2048,
    RequiredItemId1 = @PELT,
    RequiredItemCount1 = 6,
    RewardItem1 = 4541,      -- Freshly Baked Bread
    RewardAmount1 = 5,
    LogTitle = 'Furs for the Cold Nights',
    LogDescription = 'Willa Arnes at Stormglen wants 6 Blackwald Fox Pelts.',
    QuestDescription = 'Look at them, $N. Half of Duskhaven sleeping on my floorboards, and the marsh damp gets into everything. The little ones haven''t stopped coughing since we got here.$B$BI can''t mend the roof and I can''t stop the rain, but I can keep them warm. The foxes out in the Blackwald have put on thick coats this year. Bring me six good pelts and I''ll have blankets stitched by nightfall.$B$BWith that nose of yours you''ll find them quicker than any trapper. Just mind you take them clean - I''ll not have holes in a child''s blanket.',
    QuestCompletionLog = 'Return to Willa Arnes at Stormglen in Gilneas.',
    VerifiedBuild = 0;

DELETE FROM quest_template_addon WHERE ID = @Q_FOX;
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
    (@Q_FOX, 0, 24483, 0, 0);

DELETE FROM quest_request_items WHERE ID = @Q_FOX;
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
    (@Q_FOX, 1, 1, 'Any luck in the Blackwald? It gets colder in here by the hour.');

DELETE FROM quest_offer_reward WHERE ID = @Q_FOX;
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
    (@Q_FOX, 4, 'Oh, these are lovely. Soft as a cat''s ear, and not a hole between them.$B$BThe children will sleep warm tonight, thanks to you. Here - it isn''t much, but it''s fresh from the oven. You''ll not find a better loaf this side of the Greymane Wall.');

DELETE FROM creature_queststarter WHERE quest = @Q_FOX;
INSERT INTO creature_queststarter (id, quest) VALUES (@WILLA, @Q_FOX);
DELETE FROM creature_questender WHERE quest = @Q_FOX;
INSERT INTO creature_questender (id, quest) VALUES (@WILLA, @Q_FOX);

-- QUEST ITEM - Blackwald Fox Pelt (display 1421, the pelt icon of 58341/58374)
DELETE FROM item_template WHERE entry = @PELT;
INSERT INTO item_template SET
    entry = @PELT,
    class = 12,
    subclass = 0,
    name = 'Blackwald Fox Pelt',
    displayid = 1421,
    Quality = 1,
    Flags = 2048,
    BuyCount = 1,
    ItemLevel = 1,
    maxcount = 6,
    stackable = 6,
    bonding = 4,
    Material = 8,
    VerifiedBuild = 0;

-- LOOT - quest-only drop on the fox's own table (generated rows untouched), 70%
DELETE FROM creature_loot_template WHERE Item = @PELT;
INSERT INTO creature_loot_template (Entry, Item, Reference, Chance, QuestRequired, LootMode, GroupId, MinCount, MaxCount, Comment) VALUES
    (@FOX, @PELT, 0, 70, 1, 1, 0, 1, 1, 'ACI-571 Blackwald Fox - Blackwald Fox Pelt');

DELETE FROM creature_questitem WHERE ItemId = @PELT;
INSERT INTO creature_questitem (CreatureEntry, Idx, ItemId, VerifiedBuild) VALUES
    (@FOX, 0, @PELT, 0);

-- ----------------------------------------------------------------------------
-- Extra Blackwald Wolves, northern Blackwald (between Tal'doren and the
-- Woods' End cabin). Hand block 14090000-099 (ACI-504..506 + this file): ours 14090010-14090019.
-- 60+ yd apart, 120+ yd from ACI-504's wolves and Belysra 37822. Area 4730, base map-0 terrain (no 656 swap tile on grids 35/36,29), dry,
-- ground within 1-5 yd on a 10 yd ring, 90+ yd from the Tal'doren Feral Watchers
-- (worgen faction 2173 attacks monster faction 38), 100+ yd from the Dark Rangers.
-- Wolves (faction 38, enemy group = players) ignore the banshees around them.
-- ----------------------------------------------------------------------------
DELETE FROM creature WHERE guid BETWEEN 14090100 AND 14090119; -- first draft's guids (2026-12-18), never shipped
DELETE FROM creature WHERE guid BETWEEN 14090010 AND 14090019;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES
  (14090010, @WOLF, 0, 1, 8, -2035.0, 1500.0, -53.0, 0.8, 120, 8, 1),
  (14090011, @WOLF, 0, 1, 8, -2100.0, 1400.0, -70.9, 2.6, 120, 8, 1),
  (14090012, @WOLF, 0, 1, 8, -2150.0, 1470.0, -57.5, 4.1, 120, 8, 1),
  (14090013, @WOLF, 0, 1, 8, -2030.0, 1570.0, -48.3, 5.5, 120, 8, 1),
  (14090014, @WOLF, 0, 1, 8, -2090.0, 1560.0, -51.4, 1.9, 120, 8, 1);

-- ----------------------------------------------------------------------------
-- QUEST POI (WorldMapArea 539 Gilneas)
-- ----------------------------------------------------------------------------
DELETE FROM quest_poi WHERE QuestID IN (@Q_WOLF, @Q_FOX);
DELETE FROM quest_poi_points WHERE QuestID IN (@Q_WOLF, @Q_FOX);
-- Hulls from zep world quest poi-area --map 0 --phase 8 (Minkowski pad 40, --eps 400 for the wolves): wolves = all 10 spawns of
-- 900967 (ours + ACI-504's), foxes = the 10 Blackwald Fox spawns. Re-run if
-- ACI-504 moves its wolves.
INSERT INTO quest_poi (QuestID, id, ObjectiveIndex, MapID, WorldMapAreaId, Floor, Priority, Flags, VerifiedBuild) VALUES
    (@Q_WOLF, 0,  0, 0, 539, 0, 0, 1, 0),
    (@Q_WOLF, 1, -1, 0, 539, 0, 0, 1, 0),
    (@Q_FOX,  0,  4, 0, 539, 0, 0, 1, 0),
    (@Q_FOX,  1, -1, 0, 539, 0, 0, 1, 0);
INSERT INTO quest_poi_points (QuestID, Idx1, Idx2, X, Y, VerifiedBuild) VALUES
    (@Q_WOLF, 0, 0, -2330, 1610, 0),
    (@Q_WOLF, 0, 1, -2318, 1582, 0),
    (@Q_WOLF, 0, 2, -2128, 1372, 0),
    (@Q_WOLF, 0, 3, -2100, 1360, 0),
    (@Q_WOLF, 0, 4, -2072, 1372, 0),
    (@Q_WOLF, 0, 5, -2007, 1472, 0),
    (@Q_WOLF, 0, 6, -1995, 1500, 0),
    (@Q_WOLF, 0, 7, -1990, 1570, 0),
    (@Q_WOLF, 0, 8, -2002, 1598, 0),
    (@Q_WOLF, 0, 9, -2202, 1728, 0),
    (@Q_WOLF, 0, 10, -2230, 1740, 0),
    (@Q_WOLF, 0, 11, -2298, 1708, 0),
    (@Q_WOLF, 1, 0, -2058, 1270, 0),
    (@Q_FOX, 0, 0, -2349, 1676, 0),
    (@Q_FOX, 0, 1, -2234, 1452, 0),
    (@Q_FOX, 0, 2, -2148, 1350, 0),
    (@Q_FOX, 0, 3, -2120, 1339, 0),
    (@Q_FOX, 0, 4, -2005, 1355, 0),
    (@Q_FOX, 0, 5, -1977, 1367, 0),
    (@Q_FOX, 0, 6, -1965, 1395, 0),
    (@Q_FOX, 0, 7, -1977, 1424, 0),
    (@Q_FOX, 0, 8, -2161, 1680, 0),
    (@Q_FOX, 0, 9, -2189, 1692, 0),
    (@Q_FOX, 0, 10, -2309, 1716, 0),
    (@Q_FOX, 0, 11, -2337, 1705, 0),
    (@Q_FOX,  1, 0, -2456, 1550, 0);
