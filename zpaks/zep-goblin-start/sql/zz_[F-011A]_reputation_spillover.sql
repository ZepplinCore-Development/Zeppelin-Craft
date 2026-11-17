-- =============================================================================
-- F-011A  Bilgewater Cartel joins the Horde capital reputation spillover
--
-- reputation_spillover_template (world DB) overrides the Faction.dbc spillover
-- fields. Stock gives each of the five Horde capitals - Orgrimmar 76,
-- Undercity 68, Thunder Bluff 81, Darkspear Trolls 530, Silvermoon City 911 -
-- a 25% share to the other four, up to Exalted (rank 7). Bilgewater Cartel
-- (1133, shipped by dbc/[I-337]_faction.sql) was in none of those rows and had
-- no row of its own, so it received nothing and gave nothing.
--
-- After this file it follows the same rule as the other five capitals, as in
-- Cataclysm:
--   * every capital row gets 1133 in its free slot 5 (rate 0.25, rank 7), so
--     any Horde capital quest feeds 25% to Bilgewater;
--   * 1133 gets its own row spilling 0.25 to the five capitals, so the goblin
--     zone quests feed each capital.
-- This is also the rep source after level 12, where the goblin zones end.
-- =============================================================================

-- Stock rows: one UPDATE per faction, slot 5 only (slots 1-4 stay stock).
UPDATE reputation_spillover_template SET faction5 = 1133, rate_5 = 0.25, rank_5 = 7 WHERE faction = 68;
UPDATE reputation_spillover_template SET faction5 = 1133, rate_5 = 0.25, rank_5 = 7 WHERE faction = 76;
UPDATE reputation_spillover_template SET faction5 = 1133, rate_5 = 0.25, rank_5 = 7 WHERE faction = 81;
UPDATE reputation_spillover_template SET faction5 = 1133, rate_5 = 0.25, rank_5 = 7 WHERE faction = 530;
UPDATE reputation_spillover_template SET faction5 = 1133, rate_5 = 0.25, rank_5 = 7 WHERE faction = 911;

-- Our row.
DELETE FROM reputation_spillover_template WHERE faction = 1133;
INSERT INTO reputation_spillover_template SET
  faction = 1133,
  faction1 = 76,
  rate_1 = 0.25,
  rank_1 = 7,
  faction2 = 68,
  rate_2 = 0.25,
  rank_2 = 7,
  faction3 = 81,
  rate_3 = 0.25,
  rank_3 = 7,
  faction4 = 530,
  rate_4 = 0.25,
  rank_4 = 7,
  faction5 = 911,
  rate_5 = 0.25,
  rank_5 = 7,
  faction6 = 0,
  rate_6 = 0,
  rank_6 = 0;
