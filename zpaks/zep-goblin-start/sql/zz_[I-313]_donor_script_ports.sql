-- I-313 — F-011 donor C++ CreatureScript ports (wave 1).
--
-- Background: the F-011 port collector is a SQL->SQL pipeline over the Neltharion
-- dump. It carries `AIName` verbatim (creatures.py:311) but hard-blanks
-- `ScriptName` on every emitted row (creatures.py:317/522/541, gameobjects.py:175/221),
-- and it never reads the donor's C++ at all. Any donor entry whose behaviour lived
-- in a CreatureScript therefore arrived inert, with nothing logged. An audit of the
-- donor DB against what we ported found 26 creature templates and 2 GO templates in
-- F-011 scope carrying a donor ScriptName — the roster of most returned F-011 bugs
-- (I-248, I-285, I-308, I-309, I-310, I-311, I-312).
--
-- This file wires the first wave of re-implementations, which live in
-- Zeppelin-Core/src/server/scripts/Custom/zeppelin_goblin_creatures.cpp.
-- These rows do nothing until that core build is deployed.
--
-- Ported elsewhere, as SmartAI: 38455 Ace (I-336), 38195 Wild Clucker Egg (I-320),
-- 38928 Sassy Hardwrench and her bomber (I-343).
--
-- Deliberately NOT wired here (documented in the I-313 note):
--   35075 Kezan Citizen, 50310 Goblin Captive, 205065 Big Red Button,
--   207355 Boarding Mortar — the donor DB names a ScriptName but ships NO code for
--   it; there is nothing to port. Dangling references, left blank on purpose.

-- ---- q24901 "Town-In-A-Box: Under Attack" ----
-- The manned turret: rooted, unkillable, streams Oomlot Warriors (75116) from six
-- fixed points while ridden. Closure verified complete (75116, 42716, 50630 all
-- present; 38526 already has its 5 spawns).
-- AUTO-owned row -> one consolidated UPDATE.
UPDATE creature_template SET
  `ScriptName` = 'npc_zep_bc_eliminator'
WHERE entry = 38526;

-- ---- q24942 "Zombies vs. Super Booster Rocket Boots" ----
-- Summoned ride that drops the player at >20yd, or on reaching Crosscheck (38738)
-- once the quest is complete.
UPDATE creature_template SET
  `ScriptName` = 'npc_zep_super_booster_rocket_boots'
WHERE entry = 38802;

-- ---- q25184 "Wild Mine Cart Ride" ----
-- The cart runs two spline legs with a scripted jump between them and detonates at
-- the bottom. The three freed prisoners plus Assistant Greely ride along in seats
-- 1-4; the CART seats them on boarding rather than the donor's phantom 151154
-- "ping" spell (that id exists in no client DBC — see the I-277 note).
UPDATE creature_template SET
  `ScriptName` = 'npc_zep_wild_mine_cart'
WHERE entry = 39329;

-- One AI serves all four companions; per-entry credit / controller-aura / follow
-- angle are a lookup inside the script.
UPDATE creature_template SET
  `ScriptName` = 'npc_zep_wild_cart_companion'
WHERE entry IN (39198, 39199, 39200, 39201);

-- The 39203/39204/39205 "_2" variants the donor also pointed at this script were
-- never collected into our DB, so there is nothing to wire for them yet; they are
-- part of the same wave-2 closure gap.

-- ---- q14126 "Life Savings" ----
-- Sassy's gossip option casts 70321 on the player: the car appears, she drives, the
-- player sits beside her, and the script takes them from headquarters to the yacht.
-- The spell side of it is dbc/[I-313]_spell.sql.
UPDATE creature_template SET
  `ScriptName` = 'npc_zep_life_savings_hot_rod'
WHERE entry = 37676;

-- Start of the drive: first point of the donor path (-8419.166 1335.844 102.48).
DELETE FROM spell_target_position WHERE ID = 70321;
INSERT INTO spell_target_position (`ID`, `EffectIndex`, `MapID`, `PositionX`, `PositionY`, `PositionZ`, `Orientation`) VALUES
  (70321, 0, 1, -8952.4993, -11464.156, 102.48, 0);

-- The Sassy at the wheel. The donor script summons her, so the port never saw her.
-- Unit flags 768 = cannot be attacked by players or creatures (ours: the car drives
-- through a burning city, and she would drop into combat).
DELETE FROM creature_template WHERE entry = 37680;
INSERT INTO creature_template SET
  `entry` = 37680,
  `name` = 'Sassy Hardwrench',
  `subname` = 'Your Executive Assistant',
  `minlevel` = 5,
  `maxlevel` = 5,
  `exp` = 0,
  `faction` = 35,
  `npcflag` = 0,
  `speed_walk` = 1,
  `speed_run` = 1.14286,
  `speed_swim` = 1,
  `speed_flight` = 1.14286,
  `detection_range` = 18,
  `rank` = 0,
  `DamageModifier` = 0.75,
  `BaseAttackTime` = 2000,
  `RangeAttackTime` = 2000,
  `BaseVariance` = 1,
  `RangeVariance` = 1,
  `unit_class` = 1,
  `unit_flags` = 768,
  `unit_flags2` = 2048,
  `type` = 7,
  `VehicleId` = 0,
  `AIName` = '',
  `MovementType` = 0,
  `HoverHeight` = 1,
  `HealthModifier` = 1,
  `ManaModifier` = 1,
  `ArmorModifier` = 1,
  `ExperienceModifier` = 1,
  `RegenHealth` = 1,
  `ScriptName` = '',
  `VerifiedBuild` = 0;

DELETE FROM creature_template_model WHERE CreatureID = 37680;
INSERT INTO creature_template_model (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`, `Probability`, `VerifiedBuild`) VALUES
  (37680, 0, 29464, 1, 1, 0);

DELETE FROM creature_text WHERE CreatureID = 37680;
INSERT INTO creature_text (`CreatureID`, `GroupID`, `ID`, `Text`, `Type`, `Language`, `Probability`, `Emote`, `Duration`, `Sound`, `BroadcastTextId`, `TextRange`, `comment`) VALUES
  (37680, 0, 0, 'We''ll have to go around.', 12, 0, 100, 0, 0, 0, 0, 0, 'Sassy Hardwrench - drive to the yacht, at the blocked road'),
  (37680, 1, 0, 'OUT OF THE WAY!', 14, 0, 100, 0, 0, 0, 0, 0, 'Sassy Hardwrench - drive to the yacht, turning back'),
  (37680, 2, 0, 'Here we are, safe and... OH NO! We''ve been double-crossed!', 12, 0, 100, 0, 0, 0, 0, 0, 'Sassy Hardwrench - drive to the yacht, on the deck');
