-- I-518: Revert Melor Sends Word (1130) to its WotLK prerequisite (none).
-- IPP zone_barrens.sql sets PrevQuestID = 882 (Ishamuhale), which hangs 1130 and
-- Steelsnap (1131) off the end of the 8-quest vanilla Sergra Darkthorn hunt chain.
-- Stock 3.3.5: Jorn Skyseer offers 1130 to any Horde character level 20+.
UPDATE quest_template_addon SET PrevQuestID = 0 WHERE ID = 1130;
