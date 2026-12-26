-- ACI-457: the human male's own eyebrows are geoset 1600 now (group 16). Row 371 (Helm_Circlet_C_01, two raid helms)
-- hides group 16 for every race; human bit (2) cleared, or NPCs and worgen in human form lose their brows under it.
-- Humans have nothing else in group 16. Stock value 4294967295.
UPDATE helmetgeosetvisdata SET hide_geoset_6 = 4294967293 WHERE id = 371;
