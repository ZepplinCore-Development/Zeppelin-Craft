-- ACI-551: movie 21 variations. 122 is the retail id (-> 455943, 1280); 210 is ours (-> 460010, 1024).
DELETE FROM `movievariation` WHERE `id` IN (122, 210);
INSERT INTO `movievariation` SET
  `id` = 122,
  `movie_id` = 21,
  `file_data_id` = 455943;
INSERT INTO `movievariation` SET
  `id` = 210,
  `movie_id` = 21,
  `file_data_id` = 460010;
