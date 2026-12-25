-- ACI-468: quest tools handed out via quest_template.ItemDrop1-4 stay in bags after abandon.
-- Player::AbandonQuest destroys ItemDrop items only when item_template.bonding = 4
-- (BIND_QUEST_ITEM) and ItemDropQuantity > 0. RewardQuest already takes ItemDropQuantity
-- copies on turn-in whatever the bonding, and bonding 4 there also clears every copy.
-- These 16 stock items are pure quest tools (no vendor, no reward, needed by no other quest,
-- not the quest's StartItem) with bonding 1, so they are moved to 4 like the 710 others.
-- Left alone on purpose: Thieves' Tools 5060, Ango'rosh Belt 24926, Recruit's Robe 52729,
-- world-drop notes 10839/10840/21142, Fei Fei Doggy Treat 31799
-- (vendor, 10919), Drakuru chain items 35797/35799/35836/36758, Brann's Communicator 40971,
-- and every item that is also its quest's StartItem (TakeQuestSourceItem removes those).
UPDATE item_template SET bonding = 4 WHERE entry IN (
  5692,  -- Remote Detonator (Red)          1079 Covert Ops - Alpha
  5693,  -- Remote Detonator (Blue)         1079
  5694,  -- NG-5 Explosives (Red)           1079
  5695,  -- NG-5 Explosives (Blue)          1079
  7970,  -- E.C.A.C.                        2381 Plundering the Plunderers
  15875, -- Rotten Apple                    6146 Nathanos' Ruse
  18501, -- Felvine Shard                   5526 Shards of the Felvine
  23270, -- Tainted Helboar Meat            9361 Helboar, the Other White Meat
  30426, -- Coilskar Chest Key              10522 The Cipher of Damnation - Grom'tor's Charge
  30712, -- The Doctor's Key                10606 / 10611 The Art of Fel Reaver Maintenance
  33050, -- Grimtotem Note                  11144 / 11201
  33477, -- Giant Yeti Meal                 11284 The Yeti Next Door
  43059, -- Drakuru's Last Wish             12713 Betrayal
  44459, -- Cult of the Damned Research - Page 1   13345 / 13366 Need More Info
  44460, -- Cult of the Damned Research - Page 2
  44461  -- Cult of the Damned Research - Page 3
);

-- Same defect for the turn-in items (quest_template.RequiredItemId1-6): AbandonQuest takes them
-- only at bonding 4. These 16 come only from their own quest (quest-gated loot, the quest's own
-- package or tool, quest-gated gossip or duel), have no other use, and can be collected again after
-- taking the quest again. Left alone on purpose: trade goods, crafted items and gear, vendor items,
-- quest rewards needed by a later quest, items that start the quest, items that drop without the
-- quest, raid and battleground tokens, Shadowmourne items, and same-quest StartItems.
UPDATE item_template SET bonding = 4 WHERE entry IN (
  737,   -- Holy Spring Water               48 Sweet Amber / 573 Mok'thardin's Enchantment
  7295,  -- Tazan's Logbook                 1858 The Shattered Hand
  8050,  -- Tallonkai's Jewel               2459 Ferocitas the Dream Eater
  8683,  -- Clara's Fresh Apple             2746 Items of Some Consequence
  11242, -- Evoroot                         4041 / 3909 The Videre Elixir
  12734, -- Enchanted Scarlet Thread        5063 Cap of the Scarlet Savant
  12806, -- Unforged Rune Covered Breastplate  5127 The Demon Forge
  18799, -- Charger's Redeemed Soul         7647 Judgment and Redemption
  21158, -- Hive'Zora Scout Report          8534
  21160, -- Hive'Regal Scout Report         8738
  21161, -- Hive'Ashi Scout Report          8739
  23878, -- Impact Site Crystal Sample      9581 Learning from the Crystals
  29796, -- Socrethar's Teleportation Stone 10507 Turning Point
  30259, -- Voren'thal's Presence           10507
  45127, -- Mark of the Valiant             The Grand Melee (10 dailies, 13665 ...)
  45500  -- Mark of the Champion            Among the Champions (13790 / 13793 / 13811 / 13814)
);
