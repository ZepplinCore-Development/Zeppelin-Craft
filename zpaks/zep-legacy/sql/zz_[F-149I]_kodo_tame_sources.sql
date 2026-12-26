-- ACF-149I Hunter Pet Family - Kodo: tameable creatures (CreatureFamily 61; type_flags 0x1 = tameable, not exotic).
-- Family 61 is in zpaks/zep-legacy/dbc/[F-149I]_creaturefamily.sql. Templates load at boot: worldserver restart.
-- Elites, mounts, pack kodos and the quest kodo Tamed Kodo 11627 are left out.
UPDATE `creature_template` SET `family` = 61, `type_flags` = `type_flags` | 1 WHERE `entry` IN (
  2972, 2973, 2974,                                  -- Mulgore (7-12)
  3234, 3235, 3236, 3237,                            -- The Barrens (14-26)
  4700, 4701, 4702,                                  -- Desolace (34-37)
  17132, 17133, 18205,                               -- Nagrand (64-67)
  22105,                                             -- Terokkar Forest (64-65)
  22287                                              -- Blade's Edge Mountains (71-72)
);
