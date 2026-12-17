-- ACI-551: files of movie 21 (worgen). 455943 is the retail FileDataID of worgen_1280.avi; 460010 is ours (1024 variant).
-- Made with `zep build cinematic fetch-retail 21` + `zep build cinematic convert ... -a worgen.mp3 -n Worgen -w 1280 -w 1024`.
DELETE FROM `filedata` WHERE `id` IN (455943, 460010);
INSERT INTO `filedata` SET
  `id` = 455943,
  `file_name` = 'WORGEN_1280.AVI',
  `file_path` = 'INTERFACE\\CINEMATICS\\';
INSERT INTO `filedata` SET
  `id` = 460010,
  `file_name` = 'WORGEN_1024.AVI',
  `file_path` = 'INTERFACE\\CINEMATICS\\';
