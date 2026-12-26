-- ============================================================================
-- ACI-505 Gilneas druid class quests - Bear Form (ACF-242)
-- ============================================================================
-- 3.3.5a teaches Bear Form only through a level-10 quest chain (stock night elf 5921 ->
-- 5929 -> 5931 -> 6001, tauren 6002), none open to worgen; the Gilneas druid trainers
-- teach the stock list 33. Worgen druids now do it at Stormglen (phase 8), where they
-- reach 10, from Celestine of the Harvest 38799 (two phase-8 spawns: Stormglen and
-- Emberstone - both offer it):
--
--   91250 The Great Bear Spirit: speak with the Great Bear Spirit west of the village
--         (stock 11956, one more spawn; gossip 3882 -> 3884 pays credit 11956)
--   91251 Body and Heart: Cenarion Moondust (85483, spell 900949) at the Moonkin Stone
--         in the Blackwald north of the village summons Lunaclaw 12138 (kill = objective 1); it dies into the Lunaclaw
--         Spirit 12144 (stock death spell 18986), whose gossip pays credit 12144 (objective 2)
--         -> Bear Form (19179). Counted objectives, not stock's quest event (action 15), so the
--         log shows progress and the ACF-219 quest bot drives them like any credit
--
-- Same creatures and gossip as stock; only the summon point differs (spell 900949 =
-- clone of 18974 with SEND_EVENT 900949, dbc/[I-505]_spell.sql). Spots picked with
-- `zep world terrain deadzones` (open walkable ground, off the roads, no spawn or patrol
-- within ~22-32 yd): the spirit in the forest clearing west of the village (-2416, 1732), the
-- stone and summon point in a Blackwald clearing north of it (-2240, 1672). Never inside the
-- refugee camp: the Duskhaven Survivors (37499) there kill Lunaclaw before the player can tag
-- it (no kill credit), and the road spot by the village read as a bear parked on the road
-- (ACI-505).
-- ============================================================================

SET @CELESTINE := 38799;
SET @Q_SPIRIT  := 91250;
SET @Q_BODY    := 91251;
SET @DUST      := 85483;
SET @EVENT     := 900949;

-- Great Bear Spirit (stock 11956), a second spawn at Stormglen; Moonkin Stone (stock 177525)
DELETE FROM creature WHERE guid = 14090006;
INSERT INTO creature (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, spawntimesecs, wander_distance, MovementType) VALUES
  (14090006, 11956, 0, 1, 8, -2416.0, 1732.0, 7.4, 4.4, 300, 0, 0);
-- Quest-only spirit: everyone else saw a big bear standing outside Stormglen (ACI-505).
-- This spawn wears stock 61297 NPC Cloak (invisibility type 10, amount 1000; per guid, so the
-- Moonglade spawn 42356 stays visible). A druid with 91250 or 91251 in the log gets stock
-- 61298 Uncloak (type 10, 1000) from spell_area in Gilneas 4714; turn-in or abandon drops it.
-- Type 10 is unused in Gilneas (7, 8, 9 and 36 -> bit 4 are taken there). Not the type-5
-- Tier 4 pair (56783 / 56774): both carry AreaGroup 483 (Zul'Drak), so spell_area never
-- casts the detection outside Zul'Drak.
-- creature_addon auras load at boot only; spell_area has `.reload spell_area`.
DELETE FROM creature_addon WHERE guid = 14090006;
INSERT INTO creature_addon (guid, path_id, mount, bytes1, bytes2, emote, visibilityDistanceType, auras) VALUES
  (14090006, 0, 0, 0, 0, 0, 0, '61297');
-- quest_start_status 10 = COMPLETE (1<<1) | INCOMPLETE (1<<3): the quest is in the log
DELETE FROM spell_area WHERE spell IN (56774, 61298) AND area = 4714;
INSERT INTO spell_area (spell, area, quest_start, quest_end, aura_spell, racemask, gender, autocast, quest_start_status, quest_end_status) VALUES
  (61298, 4714, @Q_SPIRIT, 0, 0, 0, 2, 1, 10, 0),
  (61298, 4714, @Q_BODY,   0, 0, 0, 2, 1, 10, 0);
-- Hand GO block 7590000-7590099 (ACI-504..506), above the generator's 7500001+
DELETE FROM gameobject WHERE guid = 7590000;
INSERT INTO gameobject (guid, id, map, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state) VALUES
  (7590000, 177525, 0, 1, 8, -2240.0, 1672.0, -36.4, 0.8, 0, 0, 0.3894183, 0.9210610, 300, 100, 1);
-- rotation = yaw 0.8 to 7 places: 0.3894/0.9211 was 6e-5 off unit length, which AC rejects at
-- boot (non-unit quaternion, tolerance 1e-5) and rebuilds from orientation (ACI-505).

-- Moondust: summons Lunaclaw beside the stone (stock event 5991 summons it for 180 s)
DELETE FROM event_scripts WHERE id = @EVENT;
INSERT INTO event_scripts (id, delay, command, datalong, datalong2, dataint, x, y, z, o) VALUES
  (@EVENT, 0, 10, 12138, 180000, 0, -2246.0, 1676.0, -34.8, 5.7);

DELETE FROM item_template WHERE entry = @DUST;
INSERT INTO item_template SET
  entry = @DUST,
  class = 12,
  subclass = 0,
  name = 'Cenarion Moondust',
  displayid = 20614,
  Quality = 1,
  Flags = 64,
  BuyCount = 1,
  ItemLevel = 1,
  maxcount = 1,
  stackable = 1,
  spellid_1 = 900949,
  spelltrigger_1 = 0,
  spellcharges_1 = -1,
  spellcooldown_1 = -1,
  spellcategorycooldown_1 = -1,
  bonding = 4,
  description = 'Use at the Moonkin Stone near Stormglen.',
  Material = -1;

-- ---------------------------------------------------------------------------
-- Quests (fields follow stock 5929 / 6001)
-- ---------------------------------------------------------------------------
DELETE FROM quest_template WHERE ID IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO quest_template SET
  ID = @Q_SPIRIT,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -263,
  RewardNextQuest = @Q_BODY,
  RewardXPDifficulty = 4,
  AllowableRaces = 2048,
  RequiredNpcOrGo1 = 11956,
  RequiredNpcOrGoCount1 = 1,
  ObjectiveText1 = 'Speak with the Great Bear Spirit',
  LogTitle = 'The Great Bear Spirit',
  LogDescription = 'Speak with the Great Bear Spirit west of Stormglen, then return to Celestine of the Harvest.',
  QuestDescription = 'The curse gave you claws, $N, but a claw is not the Claw. The druids of Tal''doren learned that the beast can be ridden, not merely endured.$B$BA Great Bear Spirit has come to the woods just west of the village. It came for you. Go and listen to what it has to say, and then come back to me.',
  QuestCompletionLog = 'Return to Celestine of the Harvest.';

INSERT INTO quest_template SET
  ID = @Q_BODY,
  QuestType = 2,
  QuestLevel = 10,
  MinLevel = 10,
  QuestSortID = -263,
  RewardXPDifficulty = 5,
  RewardSpell = 19179,
  StartItem = @DUST,
  ItemDrop1 = @DUST, -- takes a leftover dust at turn-in (ACI-468)
  ItemDropQuantity1 = 1,
  AllowableRaces = 2048,
  RequiredNpcOrGo1 = 12138,
  RequiredNpcOrGoCount1 = 1,
  RequiredNpcOrGo2 = 12144,
  RequiredNpcOrGoCount2 = 1,
  ObjectiveText2 = 'Speak with the Lunaclaw Spirit',
  LogTitle = 'Body and Heart',
  LogDescription = 'Use the Cenarion Moondust at the Moonkin Stone in the Blackwald, north of Stormglen, and defeat what answers. Then return to Celestine of the Harvest.',
  QuestDescription = 'The spirit has seen your heart. Now it must test your body.$B$BTake this Cenarion Moondust to the Moonkin Stone in the Blackwald, north of the village. Scatter it there, and Lunaclaw will come. Defeat it, and ask its spirit for the strength of body and heart.$B$BDo not hold back, $N. Lunaclaw will not.',
  QuestCompletionLog = 'Return to Celestine of the Harvest.';

DELETE FROM quest_template_addon WHERE ID IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO quest_template_addon (ID, AllowableClasses, PrevQuestID, ProvidedItemCount, SpecialFlags) VALUES
  (@Q_SPIRIT, 1024, 0,         0, 0),
  (@Q_BODY,   1024, @Q_SPIRIT, 1, 0);

DELETE FROM quest_request_items WHERE ID IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO quest_request_items (ID, EmoteOnComplete, EmoteOnIncomplete, CompletionText) VALUES
  (@Q_SPIRIT, 1, 1, 'Did the spirit speak to you?'),
  (@Q_BODY,   1, 1, 'Has Lunaclaw been answered?');

DELETE FROM quest_offer_reward WHERE ID IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO quest_offer_reward (ID, Emote1, RewardText) VALUES
  (@Q_SPIRIT, 1, 'Then it has chosen you. Good. The hard part is still ahead.'),
  (@Q_BODY,   2, 'You carry the bear''s strength now, $N, by your own will and not the curse''s. Take the form of the bear when Gilneas needs a wall that will not break.');

DELETE FROM creature_queststarter WHERE quest IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO creature_queststarter (id, quest) VALUES (@CELESTINE, @Q_SPIRIT), (@CELESTINE, @Q_BODY);
DELETE FROM creature_questender WHERE quest IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO creature_questender (id, quest) VALUES (@CELESTINE, @Q_SPIRIT), (@CELESTINE, @Q_BODY);

-- ---------------------------------------------------------------------------
-- Gossip: the stock spirits complete stock quests only; each gets our quest too
-- (stock rows stay; new conditions use their own ElseGroup, new SAI rows their own ids)
-- ---------------------------------------------------------------------------
-- Great Bear Spirit menu 3882: text 4719 and option 0 also while 91250 is in the log
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 14 AND SourceGroup = 3882 AND SourceEntry = 4719 AND ElseGroup = 2;
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 15 AND SourceGroup = 3882 AND SourceEntry = 0 AND ElseGroup = 2;
-- Lunaclaw Spirit menu 3862 option 0 (alliance): also while 91251 is in the log
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 15 AND SourceGroup = 3862 AND SourceEntry = 0 AND ElseGroup = 3;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (14, 3882, 4719, 0, 2, 9, 0, @Q_SPIRIT, 0, 0, 0, 0, 0, '', 'I-505 Great Bear Spirit - text while 91250 taken'),
  (15, 3882, 0,    0, 2, 9, 0, @Q_SPIRIT, 0, 0, 0, 0, 0, '', 'I-505 Great Bear Spirit - option while 91250 taken'),
  (15, 3862, 0,    0, 3, 9, 0, @Q_BODY,   0, 0, 0, 0, 0, '', 'I-505 Lunaclaw Spirit - option while 91251 taken');

DELETE FROM smart_scripts WHERE source_type = 0 AND ((entryorguid = 11956 AND id = 10) OR (entryorguid = 12144 AND id = 10));
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags, event_param1, event_param2, event_param3, event_param4, action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6, target_type, target_param1, target_param2, target_param3, target_x, target_y, target_z, target_o, comment) VALUES
  (11956, 0, 10, 0, 62, 0, 100, 0, 3884, 0, 0, 0, 33, 11956, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Great Bear Spirit - On Gossip Select - Credit 11956 for 91250 (I-505)'),
  (12144, 0, 10, 0, 62, 0, 100, 0, 3862, 0, 0, 0, 33, 12144, 0, 0, 0, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 'Lunaclaw Spirit - On Gossip Select - Credit 12144 for 91251 (I-505)');

-- ---------------------------------------------------------------------------
-- Quest POIs (539 = Gilneas WorldMapArea; 545 does not exist, ACI-504)
-- ---------------------------------------------------------------------------
DELETE FROM quest_poi WHERE QuestID IN (@Q_SPIRIT, @Q_BODY);
INSERT INTO quest_poi (QuestID, id, ObjectiveIndex, MapID, WorldMapAreaId, Floor, Priority, Flags, VerifiedBuild) VALUES
  (@Q_SPIRIT, 0, -1, 0, 539, 0, 0, 1, 0),
  (@Q_SPIRIT, 1, 0,  0, 539, 0, 0, 1, 0),
  (@Q_BODY,   0, -1, 0, 539, 0, 0, 1, 0),
  (@Q_BODY,   1, 0,  0, 539, 0, 0, 1, 0),
  (@Q_BODY,   2, 1,  0, 539, 0, 0, 1, 0);
DELETE FROM quest_poi_points WHERE QuestID IN (@Q_SPIRIT, @Q_BODY);
-- objectives = organic blobs from zep world quest poi-area --point X Y --pad 22
-- (spirit -2416 1732; stone / summon point -2242 1673); turn-in = Celestine's spot
INSERT INTO quest_poi_points (QuestID, Idx1, Idx2, X, Y, VerifiedBuild) VALUES
  (@Q_SPIRIT, 0, 0, -2468, 1552, 0),
  (@Q_SPIRIT, 1, 0, -2394, 1732, 0), (@Q_SPIRIT, 1, 1, -2403, 1743, 0), (@Q_SPIRIT, 1, 2, -2412, 1754, 0),
  (@Q_SPIRIT, 1, 3, -2429, 1755, 0), (@Q_SPIRIT, 1, 4, -2436, 1739, 0), (@Q_SPIRIT, 1, 5, -2434, 1725, 0),
  (@Q_SPIRIT, 1, 6, -2426, 1714, 0), (@Q_SPIRIT, 1, 7, -2412, 1709, 0), (@Q_SPIRIT, 1, 8, -2396, 1716, 0),
  (@Q_BODY,   0, 0, -2468, 1552, 0),
  (@Q_BODY,   1, 0, -2225, 1673, 0), (@Q_BODY,   1, 1, -2223, 1689, 0), (@Q_BODY,   1, 2, -2238, 1698, 0),
  (@Q_BODY,   1, 3, -2253, 1691, 0), (@Q_BODY,   1, 4, -2261, 1680, 0), (@Q_BODY,   1, 5, -2261, 1666, 0),
  (@Q_BODY,   1, 6, -2254, 1652, 0), (@Q_BODY,   1, 7, -2237, 1647, 0), (@Q_BODY,   1, 8, -2227, 1661, 0),
  (@Q_BODY,   2, 0, -2225, 1673, 0), (@Q_BODY,   2, 1, -2223, 1689, 0), (@Q_BODY,   2, 2, -2238, 1698, 0),
  (@Q_BODY,   2, 3, -2253, 1691, 0), (@Q_BODY,   2, 4, -2261, 1680, 0), (@Q_BODY,   2, 5, -2261, 1666, 0),
  (@Q_BODY,   2, 6, -2254, 1652, 0), (@Q_BODY,   2, 7, -2237, 1647, 0), (@Q_BODY,   2, 8, -2227, 1661, 0);
