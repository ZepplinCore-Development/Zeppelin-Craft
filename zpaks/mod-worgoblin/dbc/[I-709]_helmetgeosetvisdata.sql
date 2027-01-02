-- ACI-709: helmet hide rows. Bit = 1 << race id (goblin 512, worgen 4096). Columns: 1 hair, 2-4 geoset groups 1-3, 5 ears (group 7).
-- Overrides of [BASE,F-030] and stock; compared per race with the Cata Classic HelmetGeosetData table. One UPDATE per row.

-- 249, 265 (hoods, wide brim hats): BASE wrote the hair column one too high (4294963136), which cleared human, orc, dwarf,
-- night elf and undead and set tauren. Back to stock: every race loses its hair except tauren. Worgen included on purpose:
-- retail leaves the mane on, ours runs through the hat. Worgen ears stay, as retail.
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 4294967231 WHERE id = 249;
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 4294967231 WHERE id = 265;

-- 305 (female side of 249), 345 (both sexes), 367 (female side of 366): worgen added to the hair column (4030 + 4096).
-- Retail leaves it on; female worgen hair came through crown and brow. Male row 366 has no clash and stays as retail.
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 8126 WHERE id = 305;
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 8126 WHERE id = 345;
UPDATE helmetgeosetvisdata SET hide_geoset_1 = 8126 WHERE id = 367;

-- 366: BASE typed 4424 for 4224 (gnome + worgen, as rows 246 and 307): dwarf, tauren and troll lost group 2, gnome kept it.
UPDATE helmetgeosetvisdata SET hide_geoset_3 = 4224 WHERE id = 366;

-- 247, 248, 368, 369: goblin bit cleared, as retail. A goblin's groups 1, 2 and 3 are chin, ears and nose, so hiding them
-- cuts them off the face. Stock had the bit from before goblins were playable.
UPDATE helmetgeosetvisdata SET hide_geoset_2 = 4294966751 WHERE id = 247;
UPDATE helmetgeosetvisdata SET hide_geoset_2 = 4294966751 WHERE id = 248;
UPDATE helmetgeosetvisdata SET hide_geoset_2 = 4294966751, hide_geoset_3 = 4294966783, hide_geoset_4 = 4294966783 WHERE id = 368;
UPDATE helmetgeosetvisdata SET hide_geoset_2 = 57822, hide_geoset_3 = 57790 WHERE id = 369;
