-- ACI-468: items handed out at accept (quest_template.StartItem) stay in the bags after turn-in.
-- Player::RewardQuest destroys RequiredItemId1-6 and ItemDrop1-4, never StartItem (TakeQuestSourceItem
-- runs on abandon only). 400 stock quests list their StartItem in an ItemDrop slot too, and those are
-- cleaned up. This file does the same for the quests that miss it: quantity 1 = ProvidedItemCount.
-- Each quest uses its first ItemDrop slot that is empty and has no quest_poi row (ObjectiveIndex 10-13).
--
-- Left alone on purpose (survey in the note):
--   needed by a later quest or a later gossip (Dartol's Rod, Symbol of Life, Valthalak amulet pieces,
--   Vargoth's Staff, Spectrecles, flare guns, disguises, Drakuru and Brann items, orphan whistles ...),
--   gear and bags the player keeps, consumables, tools used again outside the quest (Thieves' Tools,
--   Evergreen Pouch, Blackened Urn, Violet Hold Key, Brewfest reins, charm kits ...), quests nobody can take.
-- Quests owned elsewhere are fixed at their source: 9684 / 109684 (mod-individual-progression), 91251 ([I-505]),
-- 441155-441232 ([AUTO,F-018]).

UPDATE quest_template SET ItemDrop1 = StartItem, ItemDropQuantity1 = 1 WHERE ID IN (
  138, -- A Clue to Sanders' Treasure (1358), Captain Sanders' Hidden Treasure
  139, -- Another Clue to Sanders' Treasure (1361), Captain Sanders' Hidden Treasure
  140, -- Final Clue to Sanders' Treasure (1362), Captain Sanders' Hidden Treasure
  656, -- Scroll of Myzrael (4472), Summoning the Princess
  695, -- Enchanted Agate (4529), An Apprentice's Enchantment
  735, -- Bonegrip's Note (4649), The Star, the Hand and the Heart
  736, -- Bel'dugur's Note (4650), The Star, the Hand and the Heart
  754, -- Winterhoof Cleansing Totem (5411), Winterhoof Cleansing
  758, -- Thunderhorn Cleansing Totem (5415), Thunderhorn Cleansing
  760, -- Wildmane Cleansing Totem (5416), Wildmane Cleansing
  772, -- Water of the Seers (4823), Rite of Vision
  849, -- Explosive Stick of Gann (5021), Revenge of Gann
  877, -- Dried Seeds (5068), The Stagnant Oasis
  881, -- Horn of Echeyakee (10327), Echeyakee
  894, -- Control Console Operating Manual (5088), Samophlange
  921, -- Crystal Phial (5185), Crown of the Earth
  929, -- Jade Phial (5619), Crown of the Earth
  933, -- Tourmaline Phial (5621), Crown of the Earth
  934, -- Amethyst Phial (5623), Crown of the Earth
  957, -- Ancient Moonstone Seal (5338), Bashal'Aran
  992, -- Untapped Dowsing Widget (8584), Gadgetzan Water Survey
  1016, -- Divining Scroll (5456), Elemental Bracers
  1023, -- Teronis' Journal (5505), Raene's Cleansing
  1086, -- Toxic Fogger (5638), The Flying Machine Airport
  1136, -- Kodo Skin Scroll (5838), Frostmaw
  1148, -- Cracked Silithid Carapace (5877), Parts of the Swarm
  1194, -- Sample of Indurium Ore (5866), Rizzle's Schematics
  1197, -- Filled Etched Phial (5868), The Sacred Flame
  1517, -- Earth Sapta (6635), Call of Earth
  1520, -- Earth Sapta (6635), Call of Earth
  1534, -- Empty Blue Waterskin (7767), Call of Water
  1535, -- Empty Brown Waterskin (7766), Call of Water
  1536, -- Empty Red Waterskin (7768), Call of Water
  1654, -- Jordan's Weapon Notes (6996), The Test of Righteousness
  1701, -- Furen's Instructions (6842), Fire Hardened Mail
  1712, -- Bath'rah's Parchment (6929), Cyclonian
  1838, -- Thun'grim's Instructions (7587), Brutal Armor
  1858, -- Tazan's Satchel (7209), The Shattered Hand
  1861, -- Jennea's Flask (7207), Mirror Lake
  1944, -- Deino's Flask (7269), Waters of Xavian
  1948, -- Tabetha's Instructions (7516), Items of Power
  2078, -- Gyromast's Key (7442), Gyromast's Revenge
  2118, -- Tharnariun's Hope (7586), Plagued Lands
  2201, -- Bloodstained Journal (7668), Find the Gems
  2203, -- Thaumaturgy Vessel Lockbox (7870), Badlands Reagent Run II
  2318, -- Untranslated Journal (7886), Translating the Journal
  2339, -- Bloodstained Journal (7668), Find the Gems and Power Source
  2359, -- Kearnen's Journal (8046), Klaven's Tower
  2501, -- Thaumaturgy Vessel Lockbox (7870), Badlands Reagent Run II
  2520, -- Sathrah's Sacrifice (8155), Sathrah's Sacrifice
  2561, -- Voodoo Charm (8149), Druid of the Claw
  2879, -- Troyas' Stave (9263), The Stave of Equinex
  2926, -- Empty Leaden Collection Phial (9283), Gnogaine
  2937, -- Gadrin's Parchment (9323), Summoning Shadra
  2969, -- Bamboo Cage Key (12301), Freedom for All Creatures
  3449, -- Drawing Kit (10445), Arcane Runes
  3463, -- Torch of Retribution (10515), Set Them Ablaze!
  3514, -- Kadrak's Flag (10622), Horde Presence
  3528, -- Egg of Hakkar (10465), The God Hakkar
  3568, -- Box of Empty Vials (10695), Seeping Corruption
  3602, -- Felhound Tracker Kit (10834), Azsharite
  3638, -- Nixx's Pledge of Secrecy (10792), The Pledge of Secrecy
  3640, -- Overspark's Pledge of Secrecy (10793), The Pledge of Secrecy
  3642, -- Oglethorpe's Pledge of Secrecy (10794), The Pledge of Secrecy
  3825, -- Gor'tesh's Lopped Off Head (11079), Ogre Head On A Stick = Party
  3845, -- A Small Pack (11107), It's a Secret to Everybody
  3883, -- Unused Scraping Vial (11132), Alien Ecology
  3912, -- Linken's Tempered Sword (11136), Meet at the Grave
  4005, -- Eridan's Supplies (11617), Aquementas
  4024, -- Altered Black Dragonflight Molt (11231), A Taste of Flame
  4201, -- Nagmara's Vial (11412), The Love Potion
  4292, -- Torwa's Pouch (11568), The Bait for Lar'korwi
  4441, -- Eridan's Vial (11682), Felbound Ancients
  4505, -- Hardened Flasket (12566), Well of Corruption
  4506, -- Winna's Kitten Carrier (12565), Corrupted Sabers
  4507, -- Gorishi Queen Lure (11833), Pawn Captures Queen
  4512, -- Package of Empty Ooze Containers (11912), A Little Slime Goes a Long Way
  4513, -- Bag of Empty Ooze Containers (11955), A Little Slime Goes a Long Way
  4642, -- Encased Corrupt Ooze (12288), Melding of Influences
  4729, -- Empty Worg Pup Cage (12262), Kibler's Exotic Pets
  4743, -- Vaelan's Gift (12339), Seal of Ascension
  4762, -- Empty Sampling Tube (12350), The Cliffspring River
  4771, -- Dawn's Gambit (12368), Dawn's Gambit
  4812, -- Empty Water Tube (14338), As Water Cascades
  4867, -- Warosh's Scroll (12730), Urok Doomhowl
  5097, -- Beacon Torch (12815), All Along the Watchtowers
  5098, -- Beacon Torch (12815), All Along the Watchtowers
  5127, -- Blood Stained Pike (12848), The Demon Forge
  5157, -- Empty Canteen (12922), Collection of the Corrupt Water
  5165, -- Purified Moonwell Water (12906), Dousing the Flames of Protection
  5245, -- Jaron's Pick (12891), Troubled Spirits of Kel'Theril
  5247, -- Empty Water Vial (16974), Fragments of the Past
  5282, -- Egan's Blaster (13289), The Restless Souls
  5466, -- Soulbound Keepsake (13752), The Lich, Ras Frostwhisper
  5721, -- Relic Bundle (15209), The Battle of Darrowshire
  5727, -- Lieutenant's Insignia (14544), Hidden Enemies
  5801, -- Skeleton Key Mold (14644), Fire Plume Forged
  5802, -- Skeleton Key Mold (14644), Fire Plume Forged
  5902, -- Barrel of Plagueland Termites (15044), A Plague Upon Thee
  5904, -- Barrel of Plagueland Termites (15044), A Plague Upon Thee
  6001, -- Cenarion Moondust (15208), Body and Heart
  6002, -- Cenarion Lunardust (15710), Body and Heart
  6041, -- Smokey's Special Compound (15736), When Smokey Sings, I Get Violent
  6122, -- Empty Cliffspring Falls Sampler (15844), The Principal Source
  6124, -- Curative Animal Salve (15826), Curing the Sick
  6127, -- Empty Dreadmist Peak Sampler (15842), The Principal Source
  6129, -- Curative Animal Salve (15826), Curing the Sick
  6146, -- Nathanos' Chest (15876), Nathanos' Ruse
  6481, -- Enchanted Resonite Crystal (16603), Earthen Arise
  6543, -- Bundle of Reports (16783), The Warsong Reports
  6621, -- Karang's Banner (16972), King of the Foulweald
  7001, -- Frostwolf Muzzle (17626), Empty Stables
  7003, -- Zorbin's Ultra-Shrinker (18904), Zapped Giants
  7027, -- Stormpike Training Collar (17689), Empty Stables
  7029, -- Coated Cerulean Vial (17693), Vyletongue Corruption
  7041, -- Coated Cerulean Vial (17693), Vyletongue Corruption
  7067, -- The Pariah's Instructions (17781), The Pariah's Instructions
  7383, -- Amethyst Phial (18152), Crown of the Earth
  7509, -- Unfired Ancient Blade (18489), The Forging of Quel'Serrar
  7603, -- Fel Fire (18626), Kroshius' Infernal Core
  7631, -- Mor'zul's Instructions (18818), Dreadsteed of Xoroth
  7636, -- Petrified Bark (18708), Stave of the Ancients
  7647, -- Lord Grayson's Satchel (18804), Judgment and Redemption
  7725, -- Zorbin's Ultra-Shrinker (18904), Again With the Zapped Giants
  7843, -- Final Message to the Wildhammer (19036), The Final Message to the Wildhammer
  8149, -- Uther's Tribute (19850), Honoring a Hero
  8150, -- Grom's Tribute (19851), Honoring a Hero
  8201, -- Sacred Cord (19883), A Collection of Heads
  8303, -- The War of the Shifting Sands (20415), Anachronos
  8315, -- Glyphs of Calling (20464), The Calling
  8507, -- Unsigned Field Duty Papers (21143), Field Duty
  8606, -- Narain's Special Kit (21042), Decoy!
  8620, -- Magical Book Binding (21112), The Only Prescription
  8729, -- Arcanite Buoy (21136), The Wrath of Neptulon
  8731, -- Unsigned Field Duty Papers (21143), Field Duty
  8746, -- Smokywood Satchel (21315), Metzen the Reindeer
  8762, -- Smokywood Satchel (21315), Metzen the Reindeer
  9015, -- Banner of Provocation (21986), The Challenge
  9051, -- Devilsaur Barb (22432), Toxic Test
  9275, -- Apothecary's Poison (22796), A Little Dash of Seasoning
  9294, -- Neutralizing Agent (22955), Healing the Lake
  9383, -- Sanctified Crystal (23417), An Ambitious Plan
  9397, -- Empty Birdcage (23485), Birds of a Feather
  9403, -- Azure Phial (23566), The Purest Water
  9467, -- Fireproof Satchel (24336), Call of Fire
  9472, -- Carinda's Scroll of Retribution (23693), Arelion's Mistress
  9475, -- Featherbeard's Map (23695), Reclaiming the Eggs
  9504, -- Empty Bota Bag (23749), Call of Water
  9526, -- Tree Seedlings (23788), Reclaiming Felfire Hill
  9538, -- Stillpine Furbolg Language Primer (23818), Learning the Language
  9600, -- Symbol of Life (6866), Redemption
  9666, -- Draenei Banner (24084), Declaration of Power
  9685, -- Filled Shimmering Vessel (24184), Redeeming the Dead
  9689, -- Bundle of Dragon Bones (24221), Razormaw
  9692, -- Bloodvalor's Notes (24223), The Path of the Adept
  9711, -- Flare Gun (24278), Matis the Cruel
  9723, -- Items for Magister Astalor Bloodsworn (24277), A Gesture of Commitment
  9748, -- Water Sample Flask (24318), Don't Drink the Water
  9816, -- Murloc Cage (24470), Have You Ever Seen One of These?
  9821, -- Gordawg's Imprint (24475), Eating Damnation
  9975, -- Kokorek's Talisman (25684), Primal Magic
  9976, -- Kokorek's Talisman (25684), Primal Magic
  10009, -- "Creatures That Owe Sal'salabim Golds" (25766), Crackin' Some Skulls
  10021, -- Blessed Vial (25817), Restoring the Light
  10029, -- Extract of the Afterlife (25840), The Spirits Are Calling
  10045, -- Greatmother's List of Herbs (25866), Material Components
  10098, -- The Relics of Terokk (32888), Terokk's Legacy
  10182, -- Dathric's Blade (28351), Battle-Mage Dathric
  10252, -- Nitrin's Instructions (28664), Vision of the Dead
  10305, -- Belmara's Tome (28336), Abjurist Belmara
  10306, -- Luminrath's Mantle (28352), Conjurer Luminrath
  10307, -- Cohlien's Cap (28353), Cohlien Frostweaver
  10409, -- Socrethar's Teleportation Stone (29796), Deathblow to the Legion
  10438, -- Phase Disruptor (29778), On Nethery Wings
  10507, -- Voren'thal's Package (30260), Turning Point
  10566, -- Dertrok's Wand Case (30650), Trial and Error
  10570, -- Bundle of Bloodthistle (30616), To Catch A Thistlehead
  10577, -- Blood Elf Disguise (30639), What Illidan Wants, Illidan Gets...
  10586, -- Deathforge Key (30688), Bring Down the Warbringer!
  10603, -- Deathforge Key (30688), Bring Down the Warbringer!
  10679, -- Forged Illidari-Bane Blade (30875), Quenching the Blade
  10710, -- Tally's Waiver (Unsigned) (30540), Test Flight: The Singing Ridge
  10712, -- Nether-weather Vane (31124), Test Flight: Ruuan Weald
  10721, -- Huffer's Whistle (31350), A Boaring Time for Grulloc
  10758, -- Unfired Key Mold (31251), Hotter than Hell
  10764, -- Unfired Key Mold (31251), Hotter than Hell
  10769, -- Enchanted Illidari Tabard (31279), Dissension Amongst the Ranks...
  10776, -- Enchanted Illidari Tabard (31279), Dissension Amongst the Ranks...
  10782, -- Unfinished Headpiece (31360), Imbuing the Headpiece
  10831, -- Primal Mooncloth Supplies (31522), Becoming a Mooncloth Tailor
  10833, -- Crystal of Deep Shadows (31736), Becoming a Shadoweave Tailor
  10853, -- Spirit Calling Totems (31663), Spirit Calling
  10876, -- Challenge from the Horde (31702), The Foot of the Citadel
  10895, -- Smoke Beacon (31739), Zeth'Gor Must Burn!
  11001, -- Morthis' Materials (32462), Vanquish the Raven God
  11089, -- Illidari Lord Balthas' Instructions (32823), The Soul Cannon of Reth'hedron
  11140, -- Renn's Supplies (33045), Recover the Cargo!
  11147, -- Raptor Bait (33070), Unleash the Raptors
  11379, -- Cooking Pot (33852), Super Hot Stew
  11381, -- Cooking Pot (33851), Soup for the Soul
  11436, -- Icehammer's Harpoon Controller (34078), Let's Go Surfing Now
  11571, -- The King's Empty Conch (34598), Learning to Communicate
  11657, -- Unlit Torches (34833), Torch Catching
  11670, -- Crafty's Sack (34871), It Was The Orcs, Honest!
  11695, -- The Legend of the Horn (34960), The Horn of Elemental Fury
  11719, -- Pollinated Bloodspore Flower (34978), A Suitable Test Subject
  11731, -- Practice Torches (34862), Torch Tossing
  11921, -- Practice Torches (34862), More Torch Tossing
  11922, -- Practice Torches (34862), Torch Tossing
  11923, -- Unlit Torches (34833), Torch Catching
  11924, -- Unlit Torches (34833), More Torch Catching
  11925, -- Unlit Torches (34833), More Torch Catching
  11926, -- Practice Torches (34862), More Torch Tossing
  11986, -- Incomplete Journal (35739), The Damaged Journal
  12026, -- Incomplete Journal (35739), The Damaged Journal
  12033, -- Letter from Saurfang (35941), Message from the West
  12125, -- Blood Gem (36827), In Service of Blood
  12126, -- Unholy Gem (36835), In Service of the Unholy
  12127, -- Frost Gem (36847), In Service of Frost
  12206, -- Flask of Blight (37129), Blighted Last Rites
  12227, -- Anderhol's Slider Cider (37247), Doing Your Duty
  13100, -- Meatloaf Pan (43101), Infused Mushroom Meatloaf
  13102, -- Stew Cookpot (43147), Sewer Stew
  13103, -- Empty Cheese Serving Platter (43139), Cheese for Glowergold
  13107, -- Empty Picnic Basket (43142), Mustard Dogs!
  13112, -- Meatloaf Pan (43101), Infused Mushroom Meatloaf
  13114, -- Stew Cookpot (43147), Sewer Stew
  13115, -- Empty Cheese Serving Platter (43139), Cheese for Glowergold
  13116, -- Empty Picnic Basket (43142), Mustard Dogs!
  13129, -- Kurzel's Blouse Scrap (43214), Head Games
  13148, -- Damaged Necklace (43299), Necklace Repair
  14488, -- Standard Apothecary Serving Kit (49631), You've Been Served
  24553, -- Tainted Quel'Delar (49879), The Purification of Quel'Delar
  24595, -- Tainted Quel'Delar (49879), The Purification of Quel'Delar
  25286  -- Mekkatorque's Speech (52731), Words for Delivery
);

UPDATE quest_template SET ItemDrop2 = StartItem, ItemDropQuantity2 = 1 WHERE ID IN (
  2932, -- Nimboya's Pike (15002), Grim Message
  5051, -- Good Luck Half-Charm (12721), Two Halves Become One
  5096, -- Scourge Banner (12807), Scarlet Diversions
  5526, -- Reliquary of Purity (18539), Shards of the Felvine
  6022, -- Mortar and Pestle (15454), To Kill With Purpose
  11377  -- Cooking Pot (33837), Revenge is Tasty
);

UPDATE quest_template SET ItemDrop4 = StartItem, ItemDropQuantity4 = 1 WHERE ID IN (
  11306  -- Empty Apothecary's Flask (34023), Apply Heat and Stir
);

-- 1079 / 1080 Covert Ops - Alpha / Beta share one Covert Ops Pack (5738) and can both be open, and 1079 has
-- no free slot. The pack and the plans in it (5737) go at 1091 Kaela's Update, which needs both quests done.
UPDATE quest_template SET ItemDrop1 = 5738, ItemDropQuantity1 = 1, ItemDrop2 = 5737, ItemDropQuantity2 = 1 WHERE ID = 1091;
