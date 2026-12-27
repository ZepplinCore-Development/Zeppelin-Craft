-- ACI-468: 9018 Anthion's Parting Words (Horde mage) hands out the Banner of Provocation (21986) at accept.
-- The other class versions of the quest hand out the Top Piece of Lord Valthalak's Amulet (22047). The previous
-- quest, 9015 The Challenge, takes that piece at turn-in, and it is needed again later to recombine the amulet.
-- The piece must stay after turn-in, so it is NOT added to an ItemDrop slot. ProvidedItemCount is already 1.

UPDATE quest_template SET StartItem = 22047 WHERE ID = 9018;
