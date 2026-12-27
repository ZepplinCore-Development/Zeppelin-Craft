-- Troll female death knight colours 15-17: underwear cut to its cloth, so body markings show on the skin round it.
-- The HD pack's own files (PATCH-Q) are opaque and load after PATCH-L, hence the copies under a new name, written by
-- `zep build underwear-cloth -r 8 -s 1 -c 15 -c 16 -c 17 ...`.
UPDATE charsections SET texture_1 = 'Character\\Troll\\Female\\TrollFemaleNakedPelvisSkin00_06_cloth.blp', texture_2 = 'Character\\Troll\\Female\\TrollFemaleNakedTorsoSkin00_06_cloth.blp' WHERE id = 10756;
UPDATE charsections SET texture_1 = 'Character\\Troll\\Female\\TrollFemaleNakedPelvisSkin00_07_cloth.blp', texture_2 = 'Character\\Troll\\Female\\TrollFemaleNakedTorsoSkin00_07_cloth.blp' WHERE id = 10758;
UPDATE charsections SET texture_1 = 'Character\\Troll\\Female\\TrollFemaleNakedPelvisSkin00_08_cloth.blp', texture_2 = 'Character\\Troll\\Female\\TrollFemaleNakedTorsoSkin00_08_cloth.blp' WHERE id = 10760;
