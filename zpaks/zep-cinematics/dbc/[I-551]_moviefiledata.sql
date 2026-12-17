-- ACI-551: frame widths of movie 21's files. The client picks the variation equal to the screen width, else the largest below it.
DELETE FROM `moviefiledata` WHERE `id` IN (455943, 460010);
INSERT INTO `moviefiledata` SET
  `id` = 455943,
  `resolution` = 1280;
INSERT INTO `moviefiledata` SET
  `id` = 460010,
  `resolution` = 1024;
