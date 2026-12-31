-- ACI-679: sleeping Lazy Peons (10556) hung above the ground in the Valley of Trials.
-- Stock spawn heights are up to 0.33 yd above the terrain (client ADT = server map there) and a sleeping
-- peon never falls, so he keeps that height. z = terrain height at the spawn point; x, y, facing unchanged.
-- Guids 6523, 6525, 7373, 7375 and 7376 already stand on the ground. 6526 is in
-- zep-hd-curated/sql/zz_[I-138]_hd_tree_interference.sql with the rest of the peons' scripts.
UPDATE `creature` SET `position_z` = 64.868 WHERE `guid` = 3345 AND `id` = 10556; -- was 65.1967
UPDATE `creature` SET `position_z` = 54.678 WHERE `guid` = 3346 AND `id` = 10556; -- was 54.7811
UPDATE `creature` SET `position_z` = 63.8 WHERE `guid` = 3347 AND `id` = 10556; -- was 63.9317
UPDATE `creature` SET `position_z` = 46.215 WHERE `guid` = 3348 AND `id` = 10556; -- was 46.3741
UPDATE `creature` SET `position_z` = 46.422 WHERE `guid` = 6524 AND `id` = 10556; -- was 46.522
UPDATE `creature` SET `position_z` = 38.352 WHERE `guid` = 6527 AND `id` = 10556; -- was 38.4804
UPDATE `creature` SET `position_z` = 63.682 WHERE `guid` = 7372 AND `id` = 10556; -- was 63.727
UPDATE `creature` SET `position_z` = 41.721 WHERE `guid` = 7374 AND `id` = 10556; -- was 41.8407

-- Walk back to the sleeping spot (sleep script row 20, awakened script row 24): same height. The other
-- peons' return points are on the ground already.
UPDATE `smart_scripts` SET `target_z` = 64.868 WHERE `source_type` = 9 AND `action_type` = 69 AND ((`entryorguid` = 334500 AND `id` = 20) OR (`entryorguid` = 334501 AND `id` = 24)); -- was 65.1967
UPDATE `smart_scripts` SET `target_z` = 54.678 WHERE `source_type` = 9 AND `action_type` = 69 AND ((`entryorguid` = 334600 AND `id` = 20) OR (`entryorguid` = 334601 AND `id` = 24)); -- was 54.7811
UPDATE `smart_scripts` SET `target_z` = 63.8 WHERE `source_type` = 9 AND `action_type` = 69 AND ((`entryorguid` = 334700 AND `id` = 20) OR (`entryorguid` = 334701 AND `id` = 24)); -- was 63.9317
UPDATE `smart_scripts` SET `target_z` = 63.682 WHERE `source_type` = 9 AND `action_type` = 69 AND ((`entryorguid` = 737200 AND `id` = 20) OR (`entryorguid` = 737201 AND `id` = 24)); -- was 63.727
