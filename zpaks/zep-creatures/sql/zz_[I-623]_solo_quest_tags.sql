-- Quests whose targets are no longer elite lose the Group tag (ACF-080 Solo World).
-- Written by `zep world quest group-tags --sql`.

-- Arathi Highlands
-- Sigil of Strom (level 37): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 639;
-- Trol'kalar (level 42): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 646;
-- Foul Magics (level 40): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 673;
-- Call to Arms (level 40): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 679;
-- Stromgarde Badges (level 37): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 682;
-- Wanted!  Marez Cowl (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 684;
-- Wanted!  Otto and Falconcrest (level 40): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 685;
-- Trelane's Defenses (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 694;
-- An Apprentice's Enchantment (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 695;
-- Attack on the Tower (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 696;
-- Malin's Request (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 697;

-- Ashenvale
-- Vorsha the Lasher (level 23): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6641;

-- Azshara
-- Azsharite (level 58): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 3602;

-- Azuremyst Isle
-- A Cry For Help (level 10): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9528;

-- Badlands
-- Pearl Diving (level 37): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 705;
-- Fiery Blaze Enchantments (level 45): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 706;
-- An Ambassador of Evil (level 44): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 762;
-- Badlands Reagent Run II (level 44): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2203;

-- Blackrock Mountain
-- Components of Importance (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8963;
-- More Components of Importance (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8985;

-- Blade's Edge Mountains
-- Planting the Banner (level 67): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10518;
-- Purging the Chambers of Bash'ir (level 70): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10975;

-- Bloodmyst Isle
-- Galaen's Journal - The Fate of Vindicator Saruan (level 18): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9706;
-- What We Know... (level 20): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9753;
-- What We Don't Know... (level 20): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9756;
-- Vindicator's Rest (level 20): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9760;

-- Borean Tundra
-- The Culler Cometh (level 72): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 11868;

-- Darkshore
-- The Absent Minded Prospector (level 20): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 731;

-- Dragonblight
-- To Dragon's Fall (level 75): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 12095;

-- Duskwood
-- Morbent Fel (level 32): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 55;
-- Nothing But The Truth (level 42): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1383;

-- Dustwallow Marsh
-- Overlord Mok'Morokk's Concern (level 43): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1166;
-- Army of the Black Dragon (level 43): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1168;
-- The Brood of Onyxia (level 45): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1172;
-- Spirits of Stonemaul Hold (level 41): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 11159;
-- Banner of the Stonemaul (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 11160;
-- The Essence of Enmity (level 39): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 11161;
-- Challenge to the Black Flight (level 41): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 11162;
-- Catch a Dragon by the Tail (level 40): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 11217;

-- Eastern Plaguelands
-- The Lost Tablets of Mosh'aru (level 58): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5065;
-- A Strange Historian (level 56): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5153;
-- Heroes of Darrowshire (level 56): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5168;
-- Lord Maxwell Tyrosus (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5264;
-- The Argent Hold (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5265;
-- Menethil's Gift (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5464;
-- Return to Nathanos (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6147;

-- Elwynn Forest
-- Wanted:  "Hogger" (level 11): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 176;

-- Felwood
-- Verifying the Corruption (level 54): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5156;

-- Ghostlands
-- Wanted: Knucklerot and Luzran (level 21): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9156;
-- The Traitor's Destruction (level 21): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9167;
-- Bring Me Kel'gash's Head! (level 20): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9215;

-- Hellfire Peninsula
-- The Road to Falcon Watch (level 63): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9375;
-- Crimson Crystal Clue (level 63): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10134;
-- Grillok "Darkeye" (level 62): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10834;
-- The Demoniac Scryer (level 61): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10838;

-- Hillsbrad Foothills
-- Elixir of Agony (level 30): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 517;
-- Battle of Hillsbrad (level 30): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 541;
-- Humbert's Sword (level 30): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 547;

-- Icecrown
-- Shatter the Shards (level 80): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 13328;
-- Shatter the Shards (level 80): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 13339;
-- Need More Info (level 80): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 13345;
-- Need More Info (level 80): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 13366;

-- Ironforge
-- Seeing What Happens (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2946;
-- Return to Ironforge (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2977;
-- At Last! (level 48): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 3201;

-- Loch Modan
-- Mercenaries (level 19): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 255;
-- Vyrin's Revenge (level 20): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 271;
-- A Dark Threat Looms (level 18): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 278;
-- Vyrin's Revenge (level 20): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 531;
-- Badlands Reagent Run II (level 44): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2501;
-- Proof of Deed (level 48): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 3182;

-- Nagrand
-- The Totem of Kar'dash (level 67): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9868;
-- The Totem of Kar'dash (level 67): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9879;
-- He Called Himself Altruis... (level 68): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9982;
-- He Called Himself Altruis... (level 68): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9983;
-- Survey the Land (level 68): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9991;

-- Netherstorm
-- Mark V is Alive! (level 68): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10191;
-- Doctor Vomisa, Ph.T. (level 69): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10247;
-- Sabotage the Warp-Gate! (level 70): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10310;
-- When the Cows Come Home (level 69): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10337;

-- Paladin
-- Bailor's Ore Shipment (level 22): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1655;

-- Redridge Mountains
-- Tharil'zun (level 25): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 19;
-- Shadow Magic (level 23): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 115;
-- Looking Further (level 22): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 248;

-- Searing Gorge
-- The Horn of the Beast (level 48): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 3181;
-- Set Them Ablaze! (level 52): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 3463;
-- Look at the Size of It! (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7704;

-- Shadowmoon Valley
-- Escape from Coilskar Cistern (level 70): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10451;
-- Divination: Gorefiend's Truncheon (level 70): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10636;
-- The Journal of Val'zareq: Portends of War (level 70): was Group, 4 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10793;
-- Karynaku (level 70): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10858;

-- Silithus
-- Dearest Natalia (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8304;
-- Brann Bronzebeard's Lost Letter (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8308;
-- Unraveling the Mystery (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8314;
-- Aurel Goldleaf (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8331;
-- Bor Wildmane (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8349;

-- Stormwind City
-- In Search of The Temple (level 43): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1448;
-- The First and the Last (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6182;
-- Honor the Dead (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6183;
-- The Blightcaller Cometh (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6186;

-- Stranglethorn Vale
-- Mai'Zoth (level 46): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 206;
-- The Mind's Eye (level 46): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 591;
-- The Curse of the Tides (level 40): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 611;
-- Cracking Maury's Foot (level 44): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 613;

-- Swamp of Sorrows
-- Pool of Tears (level 43): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1424;

-- Tanaris
-- The Stone Watcher (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2954;
-- A Shifty Merchant (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 8928;

-- Teldrassil
-- Oakenscowl (level 9): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2499;

-- Terokkar Forest
-- It's Just That Easy? (level 68): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10010;
-- Escape from Firewing Point! (level 64): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10051;
-- Escape from Firewing Point! (level 64): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10052;
-- Digging Through Bones (level 65): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10922;
-- Fumping (level 65): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10929;

-- The Hinterlands
-- Consult Master Gadrin (level 45): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2935;
-- Return to the Hinterlands (level 47): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2993;
-- Saving Sharpbeak (level 51): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2994;
-- Kidnapped Elder Torntusk! (level 51): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7845;
-- Return to Primal Torntusk (level 51): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7847;
-- Separation Anxiety (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7849;
-- Dark Vessels (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7850;
-- Wanted: Vile Priestess Hexx and Her Minions (level 51): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7861;
-- Job Opening: Guard Captain of Revantusk Village (level 51): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 7862;

-- Thousand Needles
-- Lonebrow's Journal (level 34): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 1100;

-- Thunder Bluff
-- Seeing What Happens (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2966;
-- Return to Thunder Bluff (level 50): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 2967;

-- Western Plaguelands
-- Alas, Andorhal (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 105;
-- Alas, Andorhal (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 211;
-- Wrath of the Blue Flight (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5162;
-- Catalogue of the Wayward (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5164;
-- The Human, Ras Frostwhisper (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5461;
-- The Dying, Ras Frostwhisper (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5462;
-- Soulbound Keepsake (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5465;
-- Araj's Scarab (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5803;
-- Araj's Scarab (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5804;
-- Scarlet Subterfuge (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5862;
-- Unfinished Business (level 58): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6025;
-- Flint Shadowmore (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 6184;
-- Tomb of the Lightbringer (level 58): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9446;

-- Westfall
-- The Defias Brotherhood (level 18): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 155;

-- Wetlands
-- The Dark Iron War (level 30): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 303;
-- A Grim Task (level 34): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 304;
-- Defeat Nek'rosh (level 32): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 474;
-- The Thandol Span (level 31): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 631;

-- Winterspring
-- Luck Be With You (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 969;
-- Rampaging Giants (level 60): was Group
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 5981;

-- Zangarmarsh
-- Fhwoor Smash! (level 65): was Group, 3 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9729;
-- Safeguarding the Watchers (level 62): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 9894;
-- Wanted: Chieftain Mummaki (level 64): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10116;
-- Wanted: Chieftain Mummaki (level 64): was Group, 2 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 10117;

-- Zul'Drak
-- The Champion's Call! (level 77): was Group, 5 players
UPDATE `quest_template` SET `QuestInfoID` = 0, `SuggestedGroupNum` = 0 WHERE `ID` = 12974;
