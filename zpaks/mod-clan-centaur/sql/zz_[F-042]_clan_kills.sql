-- ============================================================================
-- Desolace centaur clans: reputation for kills (F-042)
-- ============================================================================
-- Killing a Gelkis or Magram centaur only lowers that clan's reputation, the
-- other clan gains nothing. Killing a Desolace Kolkar raises both clans, up to
-- the end of Friendly (MaxStanding 4). Kolkar of Durotar and the Barrens have
-- no row.
--
-- The cap also stops LOSSES: the core skips the change when the player's rank is
-- above MaxStanding. So the clan rows use 7 (Exalted), or a player at Honored
-- could kill the clan for free.
-- ============================================================================

-- Gelkis (92): members, Khan Shaka 5602. Stock loss 100 each.
UPDATE `creature_onkill_reputation` SET
  `RewOnKillRepFaction1` = 92,
  `MaxStanding1` = 7,
  `RewOnKillRepValue1` = -100,
  `RewOnKillRepFaction2` = 0,
  `MaxStanding2` = 0,
  `RewOnKillRepValue2` = 0
WHERE `creature_id` IN (4646, 4647, 4648, 4649, 4651, 4652, 4653, 4661, 5602);

-- Magram (93): members. Stock loss 100 each.
UPDATE `creature_onkill_reputation` SET
  `RewOnKillRepFaction1` = 93,
  `MaxStanding1` = 7,
  `RewOnKillRepValue1` = -100,
  `RewOnKillRepFaction2` = 0,
  `MaxStanding2` = 0,
  `RewOnKillRepValue2` = 0
WHERE `creature_id` IN (4638, 4639, 4640, 4641, 4642, 4643, 4644, 4645);

-- Magram (93): Magram Bonepaw 4662, Khan Jehn 5601, Warug's Bodyguard 6068. Stock loss 500 each.
UPDATE `creature_onkill_reputation` SET
  `RewOnKillRepFaction1` = 93,
  `MaxStanding1` = 7,
  `RewOnKillRepValue1` = -500,
  `RewOnKillRepFaction2` = 0,
  `MaxStanding2` = 0,
  `RewOnKillRepValue2` = 0
WHERE `creature_id` IN (4662, 5601, 6068);

-- Desolace Kolkar: both clans gain. Khan Dez'hepah 5600 gives 100.
DELETE FROM `creature_onkill_reputation` WHERE `creature_id` IN (4632, 4633, 4634, 4635, 4636, 4637, 5600, 12976, 12977);
INSERT INTO `creature_onkill_reputation`
  (`creature_id`, `RewOnKillRepFaction1`, `RewOnKillRepFaction2`, `MaxStanding1`, `IsTeamAward1`, `RewOnKillRepValue1`, `MaxStanding2`, `IsTeamAward2`, `RewOnKillRepValue2`, `TeamDependent`)
VALUES
  (4632, 92, 93, 4, 0, 20, 4, 0, 20, 0),   -- Kolkar Centaur
  (4633, 92, 93, 4, 0, 20, 4, 0, 20, 0),   -- Kolkar Scout
  (4634, 92, 93, 4, 0, 20, 4, 0, 20, 0),   -- Kolkar Mauler
  (4635, 92, 93, 4, 0, 20, 4, 0, 20, 0),   -- Kolkar Windchaser
  (4636, 92, 93, 4, 0, 20, 4, 0, 20, 0),   -- Kolkar Battle Lord
  (4637, 92, 93, 4, 0, 20, 4, 0, 20, 0),   -- Kolkar Destroyer
  (5600, 92, 93, 4, 0, 100, 4, 0, 100, 0), -- Khan Dez'hepah
  (12976, 92, 93, 4, 0, 20, 4, 0, 20, 0),  -- Kolkar Waylayer
  (12977, 92, 93, 4, 0, 20, 4, 0, 20, 0);  -- Kolkar Ambusher
