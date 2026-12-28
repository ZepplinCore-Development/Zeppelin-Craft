-- ACI-457, ACI-661: the human and blood elf males' own eyebrows are geoset 1600 now (group 16). Row 371
-- (Helm_Circlet_C_01, two raid helms) hides group 16 for every race; human bit (2) and blood elf bit (1024) cleared, or
-- NPCs, unset characters and worgen in human form lose their brows under it.
-- Neither race has anything else in group 16. Stock value 4294967295.
UPDATE helmetgeosetvisdata SET hide_geoset_6 = 4294966269 WHERE id = 371;
