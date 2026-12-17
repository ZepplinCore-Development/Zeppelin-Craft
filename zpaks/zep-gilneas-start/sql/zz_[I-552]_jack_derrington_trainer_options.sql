-- ============================================================
-- ACI-552 : Jack "All-Trades" Derrington 50247 - profession gossip vs trainer lists
--
-- Override for the [AUTO,F-242] gen output (loads after it by filename sort).
--
-- Mechanism (core, ACI-552): a gossip_menu_option with OptionType 5 (TRAINER)
-- and ActionMenuID > 0 opens trainer profile `trainer`.Id = ActionMenuID instead
-- of the creature's creature_default_trainer. The gen sets that on the six
-- options the donor carries (0 Alchemy, 1 Blacksmithing, 3 Engineering,
-- 4 Herbalism, 6 Jewelcrafting, 8 Mining) from
-- cli/data/gilneas/fixtures/profession_trainer_profiles.json.
--
-- Tier (user decision, ACI-552): his greeting says he teaches only the basics,
-- so every option is a JOURNEYMAN list - Apprentice + Journeyman rank and the
-- recipes up to skill 150, no Expert/Artisan rank:
--   Alchemy 612, Blacksmithing 617, Enchanting 622, Engineering 627,
--   Leatherworking 632, Tailoring 637 = the stock 3.3.5a journeyman profiles
--   (no NPC uses them since zz_ipp_trainer_consolidation repointed theirs).
--   Herbalism 6510, Inscription 6511, Jewelcrafting 6512, Mining 6513,
--   Skinning 6514 = owned below: stock has no journeyman-capped list for these.
--
-- This file owns the options the Neltharion menu 12180 lacks. TDB 4.3.4 root
-- menu 12180 lists 7 Leatherworking, 9 Skinning, 10 Tailoring; Jack's
-- creature_trainer rows (tdb434) also teach Enchanting and Inscription, which
-- take the free slots 2 and 5 (the option ids are the alphabetical profession
-- order). Trainer ids = the same fixture.
--
-- Options 11 / 12 ("Tell me about gathering / production professions") are
-- dropped: their source rows carry ActionMenuID 0 in the dump (the sub-menus
-- 12185 / 12186 are never reached), so they rendered and did nothing.
-- ============================================================

DELETE FROM gossip_menu_option WHERE MenuID = 530032 AND OptionID IN (2, 5, 7, 9, 10, 11, 12);
INSERT INTO gossip_menu_option
  (`MenuID`, `OptionID`, `OptionIcon`, `OptionText`, `OptionBroadcastTextID`, `OptionType`,
   `OptionNpcFlag`, `ActionMenuID`, `ActionPoiID`, `BoxCoded`, `BoxMoney`, `BoxText`, `BoxBroadcastTextID`)
VALUES
  -- OptionIcon 3 = trainer, OptionType 5 = TRAINER, OptionNpcFlag 16, ActionMenuID = TrainerId
  (530032,  2, 3, 'Train me in Enchanting.',     0, 5, 16,  622, 0, 0, 0, '', 0),
  (530032,  5, 3, 'Train me in Inscription.',    0, 5, 16, 6511, 0, 0, 0, '', 0),
  (530032,  7, 3, 'Train me in Leatherworking.', 0, 5, 16,  632, 0, 0, 0, '', 0),
  (530032,  9, 3, 'Train me in Skinning.',       0, 5, 16, 6514, 0, 0, 0, '', 0),
  (530032, 10, 3, 'Train me in Tailoring.',      0, 5, 16,  637, 0, 0, 0, '', 0),
  -- OptionIcon 1 = vendor, OptionType 3 = VENDOR, OptionNpcFlag 128 (supplies, below)
  (530032, 11, 1, 'Let me browse your supplies.', 0, 3, 128, 0, 0, 0, 0, '', 0);

-- ------------------------------------------------------------
-- Profession supplies (user, 2026-12-17: a worgen could not level Inscription in
-- Duskhaven - no Virtuoso Inking Set anywhere in Gilneas). Jack sells the same
-- basic supply list as the goblin KTC Train-a-Tron Deluxe 45286 (tools, thread,
-- flux, vials, dyes, parchment, inking set, ...). npcflag 17 -> 145 (+ VENDOR 128).
UPDATE creature_template SET npcflag = 145 WHERE entry = 50247;
DELETE FROM npc_vendor WHERE entry = 50247;
INSERT INTO npc_vendor (`entry`, `slot`, `item`, `maxcount`, `incrtime`, `ExtendedCost`) VALUES
  (50247, 0,  2901, 0, 0, 0), (50247, 0,  5956, 0, 0, 0), (50247, 0,  7005, 0, 0, 0),
  (50247, 0, 39505, 0, 0, 0), (50247, 0, 39354, 0, 0, 0), (50247, 0, 20815, 0, 0, 0),
  (50247, 0,  6256, 0, 0, 0), (50247, 0,  6530, 0, 0, 0), (50247, 0,  6532, 0, 0, 0),
  (50247, 0,  6529, 0, 0, 0), (50247, 0,  2320, 0, 0, 0), (50247, 0,  2321, 0, 0, 0),
  (50247, 0,  4291, 0, 0, 0), (50247, 0,  2324, 0, 0, 0), (50247, 0,  2604, 0, 0, 0),
  (50247, 0,  2605, 0, 0, 0), (50247, 0,  6260, 0, 0, 0), (50247, 0,  2880, 0, 0, 0),
  (50247, 0,  3466, 0, 0, 0), (50247, 0,  3857, 0, 0, 0), (50247, 0,  3371, 0, 0, 0),
  (50247, 0,  4399, 0, 0, 0), (50247, 0,  4400, 0, 0, 0), (50247, 0,  4470, 0, 0, 0),
  (50247, 0,  6217, 0, 0, 0), (50247, 0,  2678, 0, 0, 0), (50247, 0,  4289, 0, 0, 0),
  (50247, 0, 30817, 0, 0, 0), (50247, 0,   159, 0, 0, 0);

-- ------------------------------------------------------------
-- Journeyman trainer profiles 6510-6514 (owned here; 6500/6501 = zep-professions
-- I-225, 6601-6799 goblin gen, 6801-6999 gilneas gen).
-- Each = the stock town trainer's rows with ReqSkillRank <= 150, minus its
-- Expert rank spell (ReqSkillRank 125, ReqLevel 10/20), so the list ends at the
-- Journeyman 150 cap:
--   6510 Herbalism     <- 641 (minus Expert Herbalist 3571; Artisan 11994 is skill 200)
--   6511 Inscription   <- 121 (minus Expert Scribe 45377)
--   6512 Jewelcrafting <- 113 (minus Expert Jewelcrafter 28896)
--   6513 Mining        <- 642 (minus Expert Miner 3568)
--   6514 Skinning      <- 643 (minus Expert Skinner 8620)
-- Stock spells only (SpellId < 90000): custom recipes are owned by the file that
-- creates them, which lists its trainers and deletes by SpellId on re-apply -
-- zz_[F-001]_jc_rivets_and_fasteners.sql (91256, 91267 -> 6512) and
-- zz_[F-015]_resistance_scrolls.sql / zz_[F-015]_armor_scrolls.sql
-- (103300-103305, 103348 -> 6511) in zep-professions.
-- ------------------------------------------------------------
DELETE FROM trainer_spell WHERE TrainerId BETWEEN 6510 AND 6514 AND SpellId < 90000;
DELETE FROM trainer WHERE Id BETWEEN 6510 AND 6514;

INSERT INTO trainer (`Id`, `Type`, `Requirement`, `Greeting`, `VerifiedBuild`)
SELECT 6510 + FIELD(t.Id, 641, 121, 113, 642, 643) - 1, t.Type, t.Requirement, t.Greeting, 0
FROM trainer t WHERE t.Id IN (641, 121, 113, 642, 643);

INSERT INTO trainer_spell
  (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`,
   `ReqAbility1`, `ReqAbility2`, `ReqAbility3`, `ReqLevel`, `VerifiedBuild`)
SELECT 6510 + FIELD(s.TrainerId, 641, 121, 113, 642, 643) - 1, s.SpellId, s.MoneyCost,
       s.ReqSkillLine, s.ReqSkillRank, s.ReqAbility1, s.ReqAbility2, s.ReqAbility3, s.ReqLevel, 0
FROM trainer_spell s
WHERE s.TrainerId IN (641, 121, 113, 642, 643)
  AND s.ReqSkillRank <= 150
  AND s.SpellId < 90000
  AND s.SpellId NOT IN (3571, 45377, 28896, 3568, 8620);
