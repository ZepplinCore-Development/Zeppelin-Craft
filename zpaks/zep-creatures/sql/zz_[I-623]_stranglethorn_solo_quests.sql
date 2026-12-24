-- ACI-623 / ACF-080 Solo World: Stranglethorn quests whose targets were open-world elites.
-- The Saltscale murlocs of the Vile Reef (871, 873, 875, 877, 879) are converted to normal
-- in zz_[AUTO,F-080]_de-L33TER.sql, so their quests lose the Group tag
-- (QuestInfoID 0 = plain solo quest). Both already have SuggestedGroupNum 0.

-- The Vile Reef (Horde, Tablet Shard from Gri'lek the Wanderer): was Group (1)
UPDATE `quest_template` SET `QuestInfoID` = 0 WHERE `ID` = 629;

-- Encrusted Tail Fins (Shimmering Flats, 10 fins from Saltscale murlocs): was Group (1)
UPDATE `quest_template` SET `QuestInfoID` = 0 WHERE `ID` = 1107;
