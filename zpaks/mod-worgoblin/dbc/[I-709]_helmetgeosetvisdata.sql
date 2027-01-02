-- ACI-709: [BASE,F-030] wrote the hair column of rows 249 and 265 (hoods, wide brim hats) one too high (4294963136), which
-- cleared human, orc, dwarf, night elf and undead and set tauren: their hair came through. Bit = 1 << race id.
-- Back to the stock value of row 246: every race loses its hair under these looks except tauren (bit 64). Worgen (bit 4096)
-- included on purpose: retail leaves the mane on under these two rows, ours runs through the hat. Worgen ears stay, as retail.
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 4294967231 WHERE id = 249;
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 4294967231 WHERE id = 265;
