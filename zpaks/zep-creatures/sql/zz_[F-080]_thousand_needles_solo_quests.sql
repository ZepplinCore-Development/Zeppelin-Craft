-- ACF-080 Solo World: Thousand Needles quests whose targets were open-world elites.
-- The elites are converted in zz_[AUTO,F-080]_de-L33TER.sql (creatures.json "Thousand_Needles"):
--   Rok'Alim the Pounder 4499 -> named_solo_fight, Death's Head Cultist 7872 / Razorfen Thornweaver 7874 -> normal.
-- Their quests lose the Group / Dungeon tag (QuestInfoID 0 = plain solo quest).
-- Quest 5151 Hypercapacitor Gizmo (Enraged Panther 10992) is set in its owning file,
-- zep-goblin-start/sql/zz_[F-011A]_goblin_quest_givers_rep.sql.

-- Test of Strength (Horde, kill Rok'Alim the Pounder): was Group (1)
UPDATE `quest_template` SET `QuestInfoID` = 0 WHERE `ID` = 1151;

-- A Host of Evil (Razorfen Downs entrance, kill cultists/thornweavers outside the instance): was Dungeon (81)
UPDATE `quest_template` SET `QuestInfoID` = 0 WHERE `ID` = 6626;

-- An Unholy Alliance (kill Ambassador Malcin 12865 outside Razorfen Downs; named_solo_fight in
-- creatures.json, ACI-517): was Dungeon (81). 14353 is the second version, given by NPC 36273.
UPDATE `quest_template` SET `QuestInfoID` = 0 WHERE `ID` IN (6521, 14353);
