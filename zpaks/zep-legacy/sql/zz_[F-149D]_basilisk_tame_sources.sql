-- ACF-149D Hunter Pet Family - Basilisk: tameable creatures (CreatureFamily 54; type_flags 0x1 = tameable).
-- Family 54 is in zpaks/zep-legacy/dbc/[F-149D]_creaturefamily.sql. Templates load at boot: worldserver restart.
-- Elites, named rares and dungeon basilisks are left out.
UPDATE `creature_template` SET `family` = 54, `type_flags` = `type_flags` | 1 WHERE `entry` IN (
  4041, 4042, 4044,                                  -- Stonetalon Mountains (23-28)
  4147, 4150, 4151,                                  -- Thousand Needles (30-35)
  4728, 4729,                                        -- Desolace (31-36)
  688, 689, 690, 1550, 1551,                         -- Stranglethorn Vale (31-44)
  5419, 5420, 5421,                                  -- Tanaris (42-49)
  5990, 5991,                                        -- Blasted Lands (47-52)
  19706, 19729, 19730, 20279, 20280, 20283,          -- Zangarmarsh (61-64)
  18461, 18463, 21816, 21854,                        -- Terokkar Forest (62-64)
  20924, 20925, 20987, 22187,                        -- Blade's Edge Mountains (66-72)
  20607,                                             -- Netherstorm (68-69)
  28145                                              -- Zul'Drak (75-76)
);
