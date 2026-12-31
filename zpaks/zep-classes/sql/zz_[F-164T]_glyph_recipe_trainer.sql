-- [F-164T] Glyph of Thunderborne Leap - Inscription trainer wiring.
--
-- Teaches the recipe (spell 900296, defined in [F-164T]_spell.sql) at every Inscription
-- trainer that goes past skill 215: TrainerId 121 (cities, to 315), 120 (Outland, to 350)
-- and 119 (Northrend, to 440). Not on 6511 (Jack Derrington), whose list stops at 150.
-- The core reads trainer_spell only; the old npc_trainer row did nothing and is removed.
--
-- ReqSkillRank 215 matches the ability's level (talent tier 10, about level 59) and the
-- skill that makes Celestial Ink (43120).
DELETE FROM `npc_trainer` WHERE `SpellID` = 900296;

DELETE FROM `trainer_spell` WHERE `SpellId` = 900296;
INSERT INTO `trainer_spell` (`TrainerId`, `SpellId`, `MoneyCost`, `ReqSkillLine`, `ReqSkillRank`, `ReqAbility1`, `ReqAbility2`, `ReqAbility3`, `ReqLevel`) VALUES
(121, 900296, 10000, 773, 215, 0, 0, 0, 0),  -- cities
(120, 900296, 10000, 773, 215, 0, 0, 0, 0),  -- Outland
(119, 900296, 10000, 773, 215, 0, 0, 0, 0);  -- Northrend
