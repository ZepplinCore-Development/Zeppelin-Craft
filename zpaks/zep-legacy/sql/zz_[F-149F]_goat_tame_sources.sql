-- ACF-149F Hunter Pet Family - Goat and Ram: tameable creatures (CreatureFamily 57; type_flags 0x1 = tameable).
-- Family 57 is in zpaks/zep-legacy/dbc/[F-149F]_creaturefamily.sql. Templates load at boot: worldserver restart.
-- Frosthorn Kid 24863 (calf), the battleground Alterac Rams and every riding, stabled or Brewfest ram are left out.
UPDATE `creature_template` SET `family` = 57, `type_flags` = `type_flags` | 1 WHERE `entry` IN (
  23740, 24901,                                      -- Howling Fjord, Grizzly Hills (70-71)
  26426,                                             -- Dragonblight (72-73)
  29958                                              -- The Storm Peaks (79-80)
);
