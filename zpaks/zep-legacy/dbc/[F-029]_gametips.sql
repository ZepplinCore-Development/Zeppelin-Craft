-- ACF-029: loading-screen tips (GameTips.dbc)
-- The client shows the tips one after another in id order; the CVar gameTip holds the next index.
-- Our tips use id 1000 + the draft number in the ACF-029 note. Tips 1010 and 1041 are added here
-- once their feature has passed its tester check.

-- Stock tips that are wrong on this server
DELETE FROM gametips WHERE id IN (223, 282, 389, 423, 435, 440, 448, 453);

-- Stock tips about Blizzard's own service
DELETE FROM gametips WHERE id IN (387, 427, 460, 500, 501, 503, 504, 506);

-- Our tips
DELETE FROM gametips WHERE id BETWEEN 1001 AND 1042;
INSERT INTO gametips (id, name_enus, name_flags) VALUES
(1001, '|cffffd100Tip:|r At level 60, Expert Riding lets you use a flying mount in Eastern Kingdoms and Kalimdor.', 16712190),
(1002, '|cffffd100Tip:|r Ground mounts get faster as you level, from 20% extra speed at level 20 to 100% at level 60. Your first mount never goes out of date.', 16712190),
(1003, '|cffffd100Tip:|r Keep a Riding Crop in your bags to mount faster and ride faster. Leatherworkers make them, and you do not need to equip it.', 16712190),
(1004, '|cffffd100Tip:|r Scribes can make a Scroll of Teleport for each capital city. Reagent vendors in a city sell the technique for that city.', 16712190),
(1005, '|cffffd100Tip:|r The raid teleporter pads in the capital cities send you to the classic raids for 20 gold.', 16712190),
(1006, '|cffffd100Tip:|r Deep water will not tire you out. Swim as far from the shore as you like.', 16712190),
(1007, '|cffffd100Tip:|r There is no two profession limit. One character can learn every profession.', 16712190),
(1008, '|cffffd100Tip:|r Your professions have their own tab in the spellbook.', 16712190),
(1009, '|cffffd100Tip:|r Profession tools work from your bags. Ask a profession trainer about better ones: they speed up your crafting or give extra materials when gathering.', 16712190),
(1011, '|cffffd100Tip:|r Your bag window has a Vault tab. It stores trade goods for your whole account and takes no bag space.', 16712190),
(1012, '|cffffd100Tip:|r Recipes can use materials straight from your Item Vault. You do not need to take them out first.', 16712190),
(1013, '|cffffd100Tip:|r Press Deposit in your bag window to send all trade goods to the Item Vault, or <Alt> Right Click a stack to send just that one.', 16712190),
(1014, '|cffffd100Tip:|r Common (white) gear marked "Disenchantable." can be disenchanted by any enchanter.', 16712190),
(1015, '|cffffd100Tip:|r Mining and gathering herbs give experience, about as much as killing a monster of your level. Gray nodes give none.', 16712190),
(1016, '|cffffd100Tip:|r Some creatures can be gathered after you kill them: mine rock elementals, pick herbs from plant creatures and salvage machines with Engineering.', 16712190),
(1017, '|cffffd100Tip:|r Every class can pick locks. Look for Pick Lock in your spellbook.', 16712190),
(1018, '|cffffd100Tip:|r Fishing recasts and loots by itself. Cast once and watch your bags fill.', 16712190),
(1019, '|cffffd100Tip:|r You can track several things at once. Click more than one entry in the minimap tracking menu.', 16712190),
(1020, '|cffffd100Tip:|r Most materials stack to 200, and most bags hold more than you may remember.', 16712190),
(1021, '|cffffd100Tip:|r Looting one corpse also loots the other corpses near you.', 16712190),
(1022, '|cffffd100Tip:|r Gray items are sold for you the moment you loot them.', 16712190),
(1023, '|cffffd100Tip:|r A beam of light marks a corpse you can still loot. You can change or turn off loot beams in the Video options.', 16712190),
(1024, '|cffffd100Tip:|r Every class can interrupt spells. Most learn how from their class trainer at level 4.', 16712190),
(1025, '|cffffd100Tip:|r A potion''s cooldown starts when you drink it, even in combat, so long fights allow more than one. This does not work against other players.', 16712190),
(1026, '|cffffd100Tip:|r Any class can learn raid buffs such as Prayer of Fortitude and Gift of the Wild from books. Casting one from another class costs Azerite Shards.', 16712190),
(1027, '|cffffd100Tip:|r Only one rare creature is alive in a zone at a time. Open your map: a skull shows where it is. Another one appears a few minutes after it dies.', 16712190),
(1028, '|cffffd100Tip:|r Hunters can tame cloud serpents, dogs and foxes.', 16712190),
(1029, '|cffffd100Tip:|r Dungeons and raids adjust to the size of your group. You can enter with friends or on your own.', 16712190),
(1030, '|cffffd100Tip:|r You can queue for the Dungeon Finder alone and start without a full group.', 16712190),
(1031, '|cffffd100Tip:|r If you die in a dungeon and release, you return to the entrance alive and at full health.', 16712190),
(1032, '|cffffd100Tip:|r Classic dungeons have Heroic and Mythic modes for level 60 characters.', 16712190),
(1033, '|cffffd100Tip:|r Want a dungeon for today? Travis Coomingham in Stormwind and Overlord Runthak in Orgrimmar have a daily dungeon quest for each level range, with a teleport to the entrance.', 16712190),
(1034, '|cffffd100Tip:|r Your first random dungeon each day gives extra currency. Spend Badges of Heroism on classic armor at the quartermasters in Stormwind and Orgrimmar.', 16712190),
(1035, '|cffffd100Tip:|r Press J to open the Encounter Journal. It lists what each boss does and what it drops.', 16712190),
(1036, '|cffffd100Tip:|r Experience stops at level 60 until you finish the classic raids. Defeat Kel''Thuzad in Naxxramas, then complete Into the Breach to open Outland.', 16712190),
(1037, '|cffffd100Tip:|r Mounts and companion pets are shared with your other characters. They learn them the next time they log in.', 16712190),
(1038, '|cffffd100Tip:|r Achievements are shared by all characters on your account.', 16712190),
(1039, '|cffffd100Tip:|r Alliance and Horde players can chat, group and join guilds together.', 16712190),
(1040, '|cffffd100Tip:|r Your quest log holds 100 quests.', 16712190),
(1042, '|cffffd100Tip:|r You can earn reputation with both the Aldor and the Scryers. Gaining one does not lower the other.', 16712190);
