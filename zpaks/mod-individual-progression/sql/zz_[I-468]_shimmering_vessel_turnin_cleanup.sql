-- ACI-468: take a leftover Shimmering Vessel (24157, the StartItem) at turn-in of Claiming the Light.
-- IPP zone_silvermoon.sql deletes and re-inserts both quests, so this has to run after it.
-- Why ItemDrop: see core-azerothcore zz_[I-468]_startitem_turnin_cleanup.sql.
UPDATE quest_template SET ItemDrop1 = StartItem, ItemDropQuantity1 = 1 WHERE ID IN (9684, 109684);
