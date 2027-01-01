-- ACF-092: Mining works in every shapeshift form, as Herb Gathering does.
-- attributes 0x10000 = NOT_SHAPESHIFTED; excluded_stances 2 = Tree of Life (form 2).
UPDATE spell SET
  attributes = attributes & ~65536,
  excluded_stances = 0
WHERE id IN (2575, 2576, 3564, 10248, 29354, 32606, 50310);
