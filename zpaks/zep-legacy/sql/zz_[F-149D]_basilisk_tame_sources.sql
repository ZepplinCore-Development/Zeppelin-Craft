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

-- A stun or knockback breaks the 20 sec Tame Beast channel, so a basilisk holds those spells back while it is being tamed.
-- Condition on the creature's SmartAI row (type 22: SourceGroup = row id + 1): it does not carry Tame Beast 1515.
-- While the condition fails the row is tried again every 5 sec, so the spells come back in an ordinary fight.
-- Threshalisk Charge triggers Rushing Charge 35382, a 1 sec stun; Stomp is a knockback; the others are stuns.
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 22 AND `SourceId` = 0 AND (`SourceEntry`, `SourceGroup`) IN (
  (688, 1), (689, 1), (690, 1), (1550, 1), (1551, 1), (4041, 1), (4042, 1), (4044, 1),
  (4147, 1), (4150, 1), (4728, 1), (4729, 1), (5419, 1), (5420, 1), (5421, 1), (5990, 1),
  (5991, 1), (18461, 1), (21854, 1), (19706, 1), (19706, 5), (19729, 1), (19729, 5), (19730, 1),
  (19730, 2), (19730, 6), (20279, 5), (20280, 6), (20283, 1), (20283, 5), (20607, 1), (20607, 2),
  (20607, 6), (20924, 7), (20925, 5), (20987, 1), (20987, 5), (22187, 1)
);
INSERT INTO `conditions`
  (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`)
VALUES
  (22, 1, 688, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Stone Maw Basilisk - Crystal Gaze 3635 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 689, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Crystal Spine Basilisk - Crystal Gaze 3635 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 690, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Cold Eye Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 1550, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Thrashtail Basilisk - Lash 6607 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 1551, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironjaw Basilisk - Crystal Flash 5106 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4041, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Scorched Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4042, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Singed Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4044, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Blackened Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4147, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Saltstone Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4150, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Saltstone Gazer - Crystal Gaze 3635 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4728, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Gritjaw Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 4729, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Hulking Gritjaw Basilisk - Crystalline Slumber 3636 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 5419, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Glasshide Basilisk - Crystal Flash 5106 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 5420, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Glasshide Gazer - Crystal Gaze 3635 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 5421, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Glasshide Petrifier - Petrify 11020 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 5990, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Redstone Basilisk - Crystal Gaze 3635 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 5991, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Redstone Crystalhide - Crystal Flash 5106 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 18461, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Dampscale Basilisk - Glare 32905 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 21854, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironspine Petrifier - Glare 32905 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 19706, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Marshrock Threshalisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 5, 19706, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Marshrock Threshalisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 19729, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironspine Threshalisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 5, 19729, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironspine Threshalisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 19730, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironspine Gazer - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 2, 19730, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironspine Gazer - Hypnotic Gaze 35313 only while not being tamed (Tame Beast 1515)'),
  (22, 6, 19730, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ironspine Gazer - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 5, 20279, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ragestone Threshalisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 6, 20280, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ragestone Trampler - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 20283, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Marshrock Stomper - Stomp 12612 only while not being tamed (Tame Beast 1515)'),
  (22, 5, 20283, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Marshrock Stomper - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 20607, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Craghide Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 2, 20607, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Craghide Basilisk - Hypnotic Gaze 35313 only while not being tamed (Tame Beast 1515)'),
  (22, 6, 20607, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Craghide Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 7, 20924, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Grishnath Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 5, 20925, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Scalded Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 20987, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ruuan Weald Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 5, 20987, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Ruuan Weald Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)'),
  (22, 1, 22187, 0, 0, 1, 1, 1515, 0, 0, 1, 0, 0, '', 'Bladespine Basilisk - Threshalisk Charge 35385 only while not being tamed (Tame Beast 1515)');
