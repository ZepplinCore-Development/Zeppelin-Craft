-- =============================================================================
-- F-011A  Goblin Trike + Turbo-Trike as the goblin racial mounts
--
-- mod-worgoblin ships the keys (Cata 62461/62462, renumbered to 58104/58105 by
-- mod-worgoblin/sql/zz_[I-186]_worgoblin_item_id_compliance.sql) but no vendor sells
-- them. They now follow the other Horde racial mounts (Ogunaro Wolfrunner's wolves,
-- Zjolnir's raptors, Harb Clawhoof's kodos, ...):
--   * AllowableRace 946 (any Horde race, incl. goblin), no reputation gate, same as
--     the stock racial mount items on this server;
--   * prices and riding requirements already match stock (10000 / Riding 75,
--     100000 / Riding 150 - Horn of the Timber Wolf / Swift Brown Wolf);
--   * sold by Kall Worthaton (48510, Trike Dealer - his Cata job), spawned on the
--     Bladefist Bay goblin ship by the F-011 generator (manual_spawns fixture, guid
--     11900051). His vendor list is written here, not by the generator: the generator
--     would remap the Cata ids 62461/62462, which on this server are F-013 items.
-- =============================================================================

-- mod-worgoblin rows (not ours): one UPDATE per ID.
UPDATE item_template SET AllowableRace = 946 WHERE entry = 58104;  -- Goblin Trike Key
UPDATE item_template SET AllowableRace = 946 WHERE entry = 58105;  -- Goblin Turbo-Trike Key

-- Kall Worthaton's stock: this file owns every npc_vendor row of entry 48510.
DELETE FROM npc_vendor WHERE entry = 48510;
INSERT INTO npc_vendor (entry, slot, item, maxcount, incrtime, ExtendedCost, VerifiedBuild) VALUES
  (48510, 0, 58104, 0, 0, 0, 0),
  (48510, 1, 58105, 0, 0, 0, 0);
