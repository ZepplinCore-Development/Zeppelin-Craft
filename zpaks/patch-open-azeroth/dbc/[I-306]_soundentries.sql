-- ============================================================
-- I-306  Lost Isles / OA zone music silent
-- ============================================================
-- Row 23115 MUS_KajamiteCavern (zonemusic 919 -> area 4778 Kaja'mite Cavern)
-- ships in [BASE,F-036]_soundentries.sql with ROOT-LESS paths ('zonemusic\...',
-- 'cataclysm\...') and an empty base_dir, so the client resolves them from the
-- archive root and finds nothing -> the cave is silent (reported on OA Discord
-- too; the row is broken in the OA release itself).
--
-- Stock row 1103 (WyvernWingFlap) proves empty base_dir + FULL path is valid
-- client behavior, so the minimal fix is prepending sound\music\ to each file.
-- Targets: naxx hub tracks are stock-client files; the two tanaris tracks ship
-- in PATCH-M (rebuilt from the fresh OA sound.rar, I-306).
-- One consolidated UPDATE - the row is owned by the generated OA BASE file.

UPDATE `soundentries` SET
  `file_1` = 'sound\\music\\zonemusic\\naxxramas\\naxxramashubbase1.mp3',
  `file_2` = 'sound\\music\\zonemusic\\naxxramas\\naxxramashubbase2.mp3',
  `file_3` = 'sound\\music\\cataclysm\\mus_tanaris_gu05.mp3',
  `file_4` = 'sound\\music\\cataclysm\\mus_tanaris_gu09.mp3'
WHERE `id` = 23115;

-- ------------------------------------------------------------
-- OA zone AMBIENCE silent (found by ACI-567, Gilneas zone music, 2026-12-18)
-- ------------------------------------------------------------
-- These 40 OA rows name `.wav` files, but PATCH-M ships the same names as `.ogg`
-- (Cata's client swaps the extension; the 3.3.5a client opens exactly the name the
-- row gives - wowdecomp SI2::InitSoundKitLookup / SFile::OpenEx, no fallback), so
-- every OA zone ambience bed (Gilneas forest/coast/city rain, Azshara, Lost Isles
-- coast, Hyjal...) played nothing. Stock 3.3.5a has 0 such rows. One UPDATE per row,
-- renaming only the files whose .wav is missing and whose .ogg ships.

-- AMB_Azshara_BlackmawHold_INT
UPDATE `soundentries` SET
  `file_1` = 'amb_azshara_blackmawhold_int.ogg'
WHERE `id` = 17879;

-- AMB_CoastalBarren_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalbarren_day01.ogg'
WHERE `id` = 17885;

-- AMB_CoastalBarren_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalbarren_night01.ogg'
WHERE `id` = 17886;

-- AMB_CoastalNormal_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalnormal_day02.ogg'
WHERE `id` = 17889;

-- AMB_CoastalNormal_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalnormal_night01.ogg'
WHERE `id` = 17890;

-- AMB_CoastalRainy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalrainy_day01.ogg'
WHERE `id` = 17891;

-- AMB_CoastalRainy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalrainy_night01.ogg'
WHERE `id` = 17892;

-- AMB_CoastalStormy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalstormy_day01.ogg'
WHERE `id` = 17893;

-- AMB_CoastalStormy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_coastalstormy_night01.ogg'
WHERE `id` = 17894;

-- AMB_DesertHigh_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_deserthigh_day05.ogg'
WHERE `id` = 17895;

-- AMB_DesertHigh_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_deserthigh_night03.ogg'
WHERE `id` = 17896;

-- AMB_ForestDry_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_forestdry_day03.ogg'
WHERE `id` = 17897;

-- AMB_ForestDry_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_forestdry_night02.ogg'
WHERE `id` = 17898;

-- AMB_ForestPlagued_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_forestplagued_day03.ogg'
WHERE `id` = 17902;

-- AMB_ForestPlagued_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_forestplagued_night02.ogg'
WHERE `id` = 17903;

-- AMB_ForestRainy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_forestrainy_day01.ogg'
WHERE `id` = 17904;

-- AMB_ForestRainy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_forestrainy_night02.ogg'
WHERE `id` = 17905;

-- AMB_ForestStormy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_foreststormy_day03.ogg'
WHERE `id` = 17906;

-- AMB_ForestStormy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_foreststormy_night01.ogg'
WHERE `id` = 17907;

-- AMB_ForestStormyEerie_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_foreststormyeerie_day01.ogg'
WHERE `id` = 17908;

-- AMB_ForestStormyEerie_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_foreststormyeerie_night01.ogg'
WHERE `id` = 17909;

-- AMB_JungleOasis_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_jungleoasis_day01.ogg'
WHERE `id` = 17918;

-- AMB_JungleOasis_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_jungleoasis_night01.ogg'
WHERE `id` = 17919;

-- AMB_Wasteland_Scorched_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_wasteland_scorched_day02.ogg'
WHERE `id` = 17920;

-- AMB_Wasteland_Scorched_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_wasteland_scorched_night03.ogg'
WHERE `id` = 17921;

-- AMB_ForestBlackwald
UPDATE `soundentries` SET
  `file_1` = 'amb_forestblackwald.ogg'
WHERE `id` = 18021;

-- AMB_PlainsRainy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_plainsrainy_day01.ogg'
WHERE `id` = 18088;

-- AMB_PlainsRainy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_plainsrainy_night01.ogg'
WHERE `id` = 18089;

-- AMB_UniBreezy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_unibreezy_day01.ogg'
WHERE `id` = 18151;

-- AMB_UniBreezy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_unibreezy_night01.ogg'
WHERE `id` = 18152;

-- AMB_ForestDryLakeMennar_DAY
UPDATE `soundentries` SET
  `file_1` = 'amb_forestdrylakemennar_day01.ogg'
WHERE `id` = 18153;

-- AMB_ForestDryLakeMennar_NIGHT
UPDATE `soundentries` SET
  `file_1` = 'amb_forestdrylakemennar_night01.ogg'
WHERE `id` = 18154;

-- AMB_WastelandHauntedHeavy_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_wastelandhauntedheavy_day04.ogg'
WHERE `id` = 18196;

-- AMB_WastelandHauntedHeavy_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_wastelandhauntedheavy_night03.ogg'
WHERE `id` = 18197;

-- AMB_ForestCleansed_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_forestcleansed_day04.ogg'
WHERE `id` = 18198;

-- AMB_ForestCleansed_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_forestcleansed_night02.ogg'
WHERE `id` = 18199;

-- AMB_WoodsEerie_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_woodseerie_day03.ogg'
WHERE `id` = 20052;

-- AMB_WoodsEerie_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_woodseerie_night03.ogg'
WHERE `id` = 20053;

-- AMB_DesertEnchanted_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_desertenchanted_night02.ogg'
WHERE `id` = 20167;

-- AMB_DesertEnchanted_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_desertenchanted_day03.ogg'
WHERE `id` = 20168;


-- Gilneas City ambience: same .wav name, and the .ogg shipped nowhere at all until
-- zep goblin gen's zone_sounds domain (ACI-567) shipped it in zep-gilneas-start.
-- AMB_CityGilneas_Day
UPDATE `soundentries` SET
  `file_1` = 'amb_citygilneas_day01.ogg'
WHERE `id` = 17883;

-- AMB_CityGilneas_Night
UPDATE `soundentries` SET
  `file_1` = 'amb_citygilneas_night01.ogg'
WHERE `id` = 17884;
