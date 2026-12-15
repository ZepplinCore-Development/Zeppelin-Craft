-- =============================================================================
-- F-011A  Bilgewater Cartel reputation from the Horde-side goblins of the WotLK world
--
-- Every quest offered by a goblin quest giver who stands with the Horde (goblin
-- display: CreatureDisplayInfoExtra race 9 or a goblin model path; Horde-friendly
-- FactionTemplate; outside Kezan / the Lost Isles) also pays Bilgewater Cartel
-- (1133). Holiday givers (Brewfest, ram racing, Love is in the Air, fishing) are
-- left out. The quest's existing faction stays; 1133 takes the first free slot.
--
-- Amount: the same value index as the quest's first faction, so a goblin's quest
-- pays the Cartel what it pays its main faction; index 5 (250 rep) when the quest
-- paid no reputation at all.
--
-- Pixel's custom quests 91223/91230/91231/91232 are owned by
-- zep-legacy/sql/zz_[F-094]_*.sql, so their 1133 reward lives in those INSERTs.
-- Stock rows: one consolidated UPDATE per quest ID.
-- =============================================================================

-- Pixel (12724), Splintertree Post, Ashenvale
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 6441;  -- Satyr Horns
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 6581;  -- Warsong Saw Blades

-- Nogg (3412) / Sovik (3413), Orgrimmar
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 7, RewardFactionOverride2 = 0 WHERE ID = 2841;  -- Rig Wars
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 2950;  -- Nogg's Ring Redo
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 2842;  -- Chief Engineer Scooty

-- Rilli Greasygob (9317), Orgrimmar
UPDATE quest_template SET RewardFactionID3 = 1133, RewardFactionValue3 = 6, RewardFactionOverride3 = 0 WHERE ID = 3924;  -- Samophlange Manual

-- Wizlo Bearingshiner (10941), Thousand Needles
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0, QuestInfoID = 0 WHERE ID = 5151;  -- Hypercapacitor Gizmo (QuestInfoID 0: solo, its Enraged Panther 10992 is named_solo_fight in de-L33TER, ACF-080)
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 4, RewardFactionOverride2 = 0 WHERE ID = 9433;  -- A Dip in the Moonwell
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 9434;  -- Testing the Tonic

-- Orwin Gizzmick (8021), Camp Mojache, Feralas
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 2987;  -- Gordunni Cobalt

-- Megzeg Nukklebust (21283), Thrallmar, Hellfire Peninsula
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 10086;  -- I Work... For the Horde!
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 10087;  -- Burn It Up... For the Horde!

-- Mobu (25475), Warsong Hold, Borean Tundra
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 11643;  -- Mobu's Pneumatic Tank Transjigamarig
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 11644;  -- Super Strong Metal Plates!
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 2, RewardFactionOverride2 = 0 WHERE ID = 11651;  -- Tanks a lot...

-- Fezzix Geartwist (25849), Borean Tundra
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 11881;  -- Load'er Up!
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 11894;  -- Patching Up

-- Grennix Shivwiggle (27719), Conquest Hold, Grizzly Hills
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 12427;  -- The Conquest Pit: Bear Wrestling!
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 12428;  -- The Conquest Pit: Mad Furbolg Fighting
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 12429;  -- The Conquest Pit: Blood and Metal
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 12430;  -- The Conquest Pit: Death Is Likely
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 7, RewardFactionOverride2 = 0 WHERE ID = 12431;  -- The Conquest Pit: Final Showdown

-- Chief Engineer Copperclaw (30825), Orgrim's Hammer, Icecrown
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13239;  -- Volatility
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13261;  -- Volatility
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 1, RewardFactionOverride2 = 0 WHERE ID = 13293;  -- Get to Ymirheim!
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13356;  -- Retest Now
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13357;  -- Retest Now
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13379;  -- Green Technology

-- Fringe Engineer Tezzla (32430), Icecrown
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13373;  -- Fringe Science Benefits
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13374;  -- Amped for Revolt!
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13376;  -- Total Ohmage: The Valley of Lost Hope!
UPDATE quest_template SET RewardFactionID1 = 1133, RewardFactionValue1 = 5, RewardFactionOverride1 = 0 WHERE ID = 13406;  -- Riding the Wavelength: The Bombardment

-- Blast Thunderbomb (31781), Icecrown
UPDATE quest_template SET RewardFactionID2 = 1133, RewardFactionValue2 = 5, RewardFactionOverride2 = 0 WHERE ID = 13283;  -- King of the Mountain
