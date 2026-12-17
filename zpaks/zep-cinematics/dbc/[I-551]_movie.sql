-- ACI-551 (ACF-242): movie 21, the Cataclysm worgen cinematic. Plays on 14222 Last Stand turn-in (retail spell 93477
-- "Play Movie", Cata effect 45 PLAY_MOVIE misc 21; fired here by Crowley's SmartAI, SMART_ACTION_PLAY_MOVIE).
-- movie_path is never read by the client (ACF-200); the file comes from FileData via MovieVariation.
DELETE FROM `movie` WHERE `id` = 21;
INSERT INTO `movie` SET
  `id` = 21,
  `movie_path` = 'Interface\\Cinematics\\Worgen',
  `volume` = 100;
