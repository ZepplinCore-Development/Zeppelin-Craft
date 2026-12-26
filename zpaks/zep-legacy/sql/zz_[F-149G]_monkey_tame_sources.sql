-- ACF-149G Hunter Pet Family - Monkey: tameable creatures (CreatureFamily 51; type_flags 0x1 = tameable).
-- Family 51 is in zpaks/zep-legacy/dbc/[F-149G]_creaturefamily.sql. Templates load at boot: worldserver restart.
-- Jumping Monkey 36383 is left out: friendly and not selectable, so it cannot be tamed.
UPDATE `creature_template` SET `family` = 51, `type_flags` = `type_flags` | 1 WHERE `entry` IN (
  34699, 35812                                       -- The Lost Isles (5-6)
);
