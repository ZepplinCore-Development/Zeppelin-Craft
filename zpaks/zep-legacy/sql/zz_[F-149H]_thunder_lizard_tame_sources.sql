-- ACF-149H Hunter Pet Family - Thunder Lizard: tameable creatures (CreatureFamily 60; type_flags 0x1 = tameable).
-- Family 60 is in zpaks/zep-legacy/dbc/[F-149H]_creaturefamily.sql. Templates load at boot: worldserver restart.
UPDATE `creature_template` SET `family` = 60, `type_flags` = `type_flags` | 1 WHERE `entry` IN (
  3130,                                              -- Durotar (9-10)
  4726                                               -- Desolace (33-34)
);
