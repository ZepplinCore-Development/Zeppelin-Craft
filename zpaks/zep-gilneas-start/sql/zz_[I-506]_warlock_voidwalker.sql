-- ============================================================================
-- ACI-506 Gilneas warlock class quests - Voidwalker (ACF-242)
-- ============================================================================
-- 3.3.5a teaches Summon Voidwalker only by quest (stock Stormwind 1685 -> 1688 -> 1689,
-- race mask 3149 = Alliance + worgen); the Gilneas warlock trainers teach the stock list
-- 31. Worgen warlocks now do it at Stormglen (phase 8), where they reach 10, from Vitus
-- Darkwalker 38797 (phase-8 spawns at Stormglen and Emberstone - both offer it), and
-- lose the Stormwind chain (Lost Isles equivalent: ACI-375). Shape follows stock 1688/1689:
--
--   91252 The Darkbinder: a Forsaken warlock, Darkbinder Ulric (900968), works his
--         binding rites alone on the ledge above Tal'doren, the northeast corner of the
--         Blackwald (-1968, 1257); bring back his Bloodstone Choker (85484, quest drop).
--         Not in the Veteran Dark Ranger camp (-2130, 1618): ten level-11 rangers kill the
--         player. Not in the hollow below Stormglen (-2380, 1580): it lies on the path, and
--         passing level 10 players ran into him. The ledge is 68 yd from the nearest creature
--         (friendly Feral Worgen) and 76 yd from the nearest node or quest object
--   91253 The Binding: the choker, attuned (85485, spell 900950 = clone of stock 7728),
--         at the Summoning Circle beside Vitus calls the stock Summoned Voidwalker 5676;
--         subdue it -> Summon Voidwalker (11520)
-- ============================================================================

SET @VITUS   := 38797;
SET @Q_DARK  := 91252;
SET @Q_BIND  := 91253;
SET @ULRIC   := 900968;
SET @CHOKER  := 85484;   -- quest drop, inert
SET @ATTUNED := 85485;   -- usable, given by 91253
SET @EVENT   := 900950;

-- Darkbinder Ulric: Forsaken warlock (Richard Kerwin 4565 look), level 11, the dark rangers' faction
DELETE FROM creature_template WHERE entry = @ULRIC;
INSERT INTO creature_template SET
  entry = @ULRIC,
  name = 'Darkbinder Ulric',
  minlevel = 11,
  maxlevel = 11,
  faction = 2213,
  speed_walk = 1,
  speed_run = 1.14286,
  speed_swim = 1,
  speed_flight = 1,
  detection_range = 20,
  DamageModifier = 1,
  BaseAttackTime = 2000,
  BaseVariance = 1,
  RangeVariance = 1,
  unit_class = 8,
  unit_flags = 32768,
  type = 7,
  lootid = 900968,
  AIName = 'SmartAI',
  MovementType = 0,
  HoverHeight = 1,
  HealthModifier = 1.5,
  ManaModifier = 1,
  ArmorModifier = 1,
  ExperienceModifier = 1,
  RegenHealth = 1;
DELETE FROM creature_template_model WHERE CreatureID = @ULRIC;
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
  (@ULRIC, 0, 2646, 1, 1, 0);

DELETE FROM smart_scripts WHERE entryorguid = @ULRIC AND source_type = 0;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (@ULRIC, 0, 0, 0, 4, 0, 100, 0, 0, 0, 0, 0, 11, 172, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 'Darkbinder Ulric - On aggro - Corruption (I-506)'),
  (@ULRIC, 0, 1, 0, 0, 0, 100, 0, 0, 0, 3400, 4200, 11, 20791, 64, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 'Darkbinder Ulric - In combat - Shadow Bolt (I-506)');

DELETE FROM creature_loot_template WHERE Entry = @ULRIC;
INSERT INTO creature_loot_template (Entry, Item, Reference, Chance, QuestRequired, LootMode, GroupId, MinCount, MaxCount, Comment) VALUES
  (@ULRIC, @CHOKER, 0, 100, 1, 1, 0, 1, 1, 'Darkbinder Ulric - Bloodstone Choker (I-506)');

-- Alone on the ledge above Tal'doren (server heightmap; steepest ground on the way up is 31 deg).
-- Hand spawn block 14090000-14090099 (ACI-504..506).
DELETE FROM creature WHERE guid = 14090007;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES
  (14090007, @ULRIC, 0, 1, 8, -1968.0, 1257.0, -58.88, 2.81, 120, 0, 0);

-- Summoning Circle (stock 92015, focus 83) beside Vitus; the event summons 5676 inside it
DELETE FROM gameobject WHERE guid = 7590001;
INSERT INTO gameobject (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state) VALUES
  (7590001, 92015, 0, 1, 8, -2455.0, 1486.0, 16.8, 0, 0, 0, 0, 1, 300, 100, 1);
DELETE FROM event_scripts WHERE id = @EVENT;
INSERT INTO event_scripts (id, delay, command, datalong, datalong2, dataint, x, y, z, o) VALUES
  (@EVENT, 0, 10, 5676, 180000, 0, -2457.0, 1482.0, 16.8, 1.0);

DELETE FROM item_template WHERE entry IN (@CHOKER, @ATTUNED);
INSERT INTO item_template SET
  entry = @CHOKER,
  class = 12,
  subclass = 0,
  name = 'Bloodstone Choker',
  displayid = 13085,
  Quality = 1,
  Flags = 2048,
  BuyCount = 1,
  ItemLevel = 1,
  maxcount = 1,
  stackable = 1,
  bonding = 4,
  description = 'Darkbinder Ulric''s binding focus.',
  Material = -1;
INSERT INTO item_template SET
  entry = @ATTUNED,
  class = 12,
  subclass = 0,
  name = 'Attuned Bloodstone Choker',
  displayid = 13085,
  Quality = 1,
  Flags = 64,
  BuyCount = 1,
  ItemLevel = 1,
  maxcount = 1,
  stackable = 1,
  spellid_1 = 900950,
  spelltrigger_1 = 0,
  spellcharges_1 = 0,
  spellcooldown_1 = -1,
  spellcategorycooldown_1 = -1,
  bonding = 4,
  description = 'Use at the Summoning Circle beside Vitus Darkwalker.',
  Material = -1;

-- ---------------------------------------------------------------------------
-- Quests (fields follow stock 1688 / 1689)
-- ---------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID IN (@Q_DARK, @Q_BIND);
INSERT INTO quest_template SET
  ID = @Q_DARK,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -61,
  RewardNextQuest = @Q_BIND,
  RewardXPDifficulty = 5,
  AllowableRaces = 2048,
  RequiredItemId1 = @CHOKER,
  RequiredItemCount1 = 1,
  LogTitle = 'The Darkbinder',
  LogDescription = 'Kill Darkbinder Ulric on the ledge above Tal''doren, in the northeast corner of the Blackwald, and bring his Bloodstone Choker to Vitus Darkwalker.',
  QuestDescription = 'The Forsaken did not come to Gilneas with only bows and plague. They brought a darkbinder, $N, a dead man who bends the Void to his will, and he works his rites on a ledge above Tal''doren, in the northeast corner of the Blackwald, where few ever walk. Bold, or foolish.$B$BHis power lives in a bloodstone choker. Take it from him. In the right hands that choker can teach you to command what he only cowers before.$B$BKill him, and bring the choker to me.',
  QuestCompletionLog = 'Return to Vitus Darkwalker.';

INSERT INTO quest_template SET
  ID = @Q_BIND,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -61,
  RewardXPDifficulty = 5,
  RewardDisplaySpell = 11520,
  RewardSpell = 11520,
  StartItem = @ATTUNED,
  AllowableRaces = 2048,
  RequiredNpcOrGo1 = 5676,
  RequiredNpcOrGoCount1 = 1,
  RequiredItemId1 = @ATTUNED,
  RequiredItemCount1 = 1,
  LogTitle = 'The Binding',
  LogDescription = 'Using the Attuned Bloodstone Choker, summon and subdue a voidwalker at the Summoning Circle beside Vitus Darkwalker, then return the choker to him.',
  QuestDescription = 'I have cleansed the Forsaken''s taint from the choker and attuned it to you. Now it answers to a living will.$B$BStand in the summoning circle beside me and use it. A voidwalker will come through, and it will not come willingly. Beat it down until it knows who holds the leash.$B$BThen bring the choker back, and I will teach you to call it whenever you need it.',
  QuestCompletionLog = 'Return the Attuned Bloodstone Choker to Vitus Darkwalker.';

DELETE FROM quest_template_addon WHERE ID IN (@Q_DARK, @Q_BIND);
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
  (@Q_DARK, 256, 0,       0, 0),
  (@Q_BIND, 256, @Q_DARK, 1, 0);

DELETE FROM quest_request_items WHERE ID IN (@Q_DARK, @Q_BIND);
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
  (@Q_DARK, 1, 1, 'Is the darkbinder dead?'),
  (@Q_BIND, 1, 1, 'Has the voidwalker learned its place?');

DELETE FROM quest_offer_reward WHERE ID IN (@Q_DARK, @Q_BIND);
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
  (@Q_DARK, 1, 'His choker. Good. Give me a moment with it; the dead leave a stench on everything they touch.'),
  (@Q_BIND, 2, 'It answers to you now, $N. Call it, and it will stand between you and whatever comes. Gilneas has enough enemies; let the Void bleed for us for a change.');

DELETE FROM creature_queststarter WHERE quest IN (@Q_DARK, @Q_BIND);
INSERT INTO creature_queststarter (id, quest) VALUES (@VITUS, @Q_DARK), (@VITUS, @Q_BIND);
DELETE FROM creature_questender WHERE quest IN (@Q_DARK, @Q_BIND);
INSERT INTO creature_questender (id, quest) VALUES (@VITUS, @Q_DARK), (@VITUS, @Q_BIND);

-- ---------------------------------------------------------------------------
-- Quest POIs (539 = Gilneas WorldMapArea; 545 does not exist, ACI-504)
-- ---------------------------------------------------------------------------
-- 91252: zep world quest poi-area 91252 --auto --turn-in --map 0 --phase 8
DELETE FROM `quest_poi` WHERE `QuestID` IN (91252);
DELETE FROM `quest_poi_points` WHERE `QuestID` IN (91252);
INSERT INTO `quest_poi` (`QuestID`, `id`, `ObjectiveIndex`, `MapID`, `WorldMapAreaId`, `Floor`, `Priority`, `Flags`, `VerifiedBuild`) VALUES
(91252, 0, -1, 0, 539, 0, 0, 1, 0),
(91252, 1, 4, 0, 539, 0, 0, 1, 0);
INSERT INTO `quest_poi_points` (`QuestID`, `Idx1`, `Idx2`, `X`, `Y`, `VerifiedBuild`) VALUES
(91252, 0, 0, -2425, 1498, 0),
(91252, 0, 1, -2433, 1508, 0),
(91252, 0, 2, -2441, 1518, 0),
(91252, 0, 3, -2456, 1519, 0),
(91252, 0, 4, -2462, 1504, 0),
(91252, 0, 5, -2461, 1492, 0),
(91252, 0, 6, -2454, 1481, 0),
(91252, 0, 7, -2441, 1477, 0),
(91252, 0, 8, -2426, 1483, 0),
(91252, 1, 0, -1923, 1257, 0),
(91252, 1, 1, -1935, 1285, 0),
(91252, 1, 2, -1961, 1296, 0),
(91252, 1, 3, -1985, 1286, 0),
(91252, 1, 4, -2004, 1270, 0),
(91252, 1, 5, -2015, 1240, 0),
(91252, 1, 6, -1989, 1221, 0),
(91252, 1, 7, -1963, 1226, 0),
(91252, 1, 8, -1938, 1232, 0);
DELETE FROM quest_poi WHERE QuestID = @Q_BIND;
INSERT INTO quest_poi (QuestID, id, ObjectiveIndex, MapID, WorldMapAreaId, Floor, Priority, Flags, VerifiedBuild) VALUES
  (@Q_BIND, 0, -1, 0, 539, 0, 0, 1, 0),
  (@Q_BIND, 1, 0,  0, 539, 0, 0, 1, 0);
DELETE FROM quest_poi_points WHERE QuestID = @Q_BIND;
INSERT INTO quest_poi_points (QuestID, Idx1, Idx2, X, Y, VerifiedBuild) VALUES
  (@Q_BIND, 0, 0, -2444, 1498, 0),
  (@Q_BIND, 1, 0, -2455, 1486, 0);

-- ---------------------------------------------------------------------------
-- Worgen no longer take the Stormwind voidwalker chain (3149 -> 1101, stock rows)
-- ---------------------------------------------------------------------------
UPDATE quest_template SET AllowableRaces = 1101 WHERE ID = 1685;  -- Gakin's Summons
UPDATE quest_template SET AllowableRaces = 1101 WHERE ID = 1688;  -- Surena Caledon
UPDATE quest_template SET AllowableRaces = 1101 WHERE ID = 1689;  -- The Binding
