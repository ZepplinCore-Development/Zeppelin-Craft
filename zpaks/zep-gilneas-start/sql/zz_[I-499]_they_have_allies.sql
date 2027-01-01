-- ACI-535 / ACI-499 - 24681 We Have Allies (was: They Have Allies, But So Do We).
--
-- The invasion of Gilneas is Sylvanas's own, without Thrall's Horde (ACI-547), so the orcs the
-- donor puts against the Glaive Throwers are Forsaken here. Entries, spawns, levels, kill credit
-- and the glaive conditions (13 / 84874 + 70738) are unchanged; only what the player sees and
-- reads changes, plus the faction id:
--   37916 Orc Raider         -> Forsaken Infantry (the Forsaken Invader looks of 34511, cleaver + torch)
--   37938 Wolfmaw Outrider   -> Forsaken Knight   (the Forsaken Infantry looks of 38192, on a skeletal warhorse)
--   37921 Orcish War Machine -> Forsaken Catapult (Forsaken Catapult model)
-- Names: Forsaken military terms instead of the orc unit words (Justin, 2027-01-01). Other Gilneas
-- creatures share two of them (38192, 38287 and more); kill credit goes by entry.
-- Faction: Orgrimmar 125 / 2211 -> Undercity 118 / 2213, the same flags and friend/enemy groups.
-- creature_template_model, equipment, addon and faction load at boot: needs a worldserver restart.

-- 1. Names and factions
UPDATE creature_template SET name = 'Forsaken Infantry', faction = 118 WHERE entry = 37916;
UPDATE creature_template SET name = 'Forsaken Knight', faction = 2213 WHERE entry = 37938;
UPDATE creature_template SET name = 'Forsaken Catapult', faction = 2213 WHERE entry = 37921;

-- 2. Models. The catapult mesh is about half the size of the orc demolisher (box 7.7 x 5.4 yd
--    against 14.3 x 11): scale 1.5 keeps it a target the glaives can hit and sets it apart from
--    the ordinary Forsaken Catapults 38287.
DELETE FROM creature_template_model WHERE CreatureID IN (37916, 37921, 37938);
INSERT INTO creature_template_model (CreatureID, Idx, CreatureDisplayID, DisplayScale, Probability, VerifiedBuild) VALUES
(37916, 0, 30055, 1, 1, 0),
(37916, 1, 30054, 1, 1, 0),
(37916, 2, 30056, 1, 1, 0),
(37916, 3, 30057, 1, 1, 0),
(37921, 0, 23884, 1.5, 1, 0),
(37938, 0, 30290, 1, 1, 0),
(37938, 1, 30291, 1, 1, 0),
(37938, 2, 30292, 1, 1, 0);

-- 3. Weapons: Abomination Cleaver + torch (as 34511); Monster - Cleaver, one hand, for the riders
UPDATE creature_equip_template SET ItemID1 = 31268, ItemID2 = 2081 WHERE CreatureID = 37916 AND ID = 1;
UPDATE creature_equip_template SET ItemID1 = 2827 WHERE CreatureID = 37938 AND ID = 1;

-- 4. Mount. Both donors lost the riders' mount (they stood among the foot soldiers and players
--    "did not see the outriders", 2026-12-19); type_flags already carry 0x800 ALLOW_MOUNTED_COMBAT.
--    10718 = the skeletal warhorse of the Gilneas Dark Rangers 36312 / 38464. No spawn has a
--    creature_addon row, so the template addon is what they load.
UPDATE creature_template_addon SET mount = 10718 WHERE entry = 37938;

-- 5. Quest text: the night elves are our allies and help us hold the Forsaken off
UPDATE quest_template SET
  LogTitle = 'We Have Allies',
  LogDescription = 'Use the Night Elven Glaivethrower to slay 40 Forsaken Infantry, 8 Forsaken Knights and 4 Forsaken Catapults.',
  QuestDescription = 'We are not alone, $N.  The night elves made good on their promise.  They''ve brought ships to rescue our people, and they are ready to offer us sanctuary in their lands.$B$BThe Forsaken mean to stop us before we can board.  Their infantry, knights and catapults are advancing on the harbor as we speak.$B$BThe druids are holding the enemy back, but won''t last long.  Fortunately, the elven ships were carrying siege weapons.  Take one of the glaive throwers and fight beside our allies.  We may not win Gilneas back today, but together we can drive the Forsaken back long enough to get our people out.'
WHERE ID = 24681;
