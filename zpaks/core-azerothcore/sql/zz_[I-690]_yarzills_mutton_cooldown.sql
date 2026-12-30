-- ACI-690: Yarzill's Mutton (quest 11020 "A Slow Death") can be used again after 1 second.
-- Stock: 10000 ms on shared category 1167. Only this item changes, the other 28 items in the category keep theirs.
UPDATE item_template SET spellcategorycooldown_1 = 1000 WHERE entry = 32503;
