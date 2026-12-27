-- F-001N: First Aid - bandage crafts take 5 to 10 seconds, rising with the cloth
-- Stock is cast_time_index 16 (1.5 sec) on all of them.
-- SpellCastTimes: 6 = 5 sec, 171 = 6, 32 = 7, 170 = 8, 204 = 9, 7 = 10 (all flat, no per-level change)

-- 5 sec: Linen, Heavy Linen
UPDATE `spell` SET `cast_time_index` = 6 WHERE `id` IN (3275, 3276);

-- 6 sec: Wool, Heavy Wool
UPDATE `spell` SET `cast_time_index` = 171 WHERE `id` IN (3277, 3278);

-- 7 sec: Silk, Heavy Silk, Mageweave
UPDATE `spell` SET `cast_time_index` = 32 WHERE `id` IN (7928, 7929, 10840);

-- 8 sec: Heavy Mageweave, Runecloth, Heavy Runecloth
UPDATE `spell` SET `cast_time_index` = 170 WHERE `id` IN (10841, 18629, 18630);

-- 9 sec: Netherweave, Heavy Netherweave
UPDATE `spell` SET `cast_time_index` = 204 WHERE `id` IN (27032, 27033);

-- 10 sec: Frostweave, Heavy Frostweave
UPDATE `spell` SET `cast_time_index` = 7 WHERE `id` IN (45545, 45546);
