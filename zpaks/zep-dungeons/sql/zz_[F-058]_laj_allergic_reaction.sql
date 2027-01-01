-- Laj (Botanica): only one Allergic Reaction on a player at a time.
-- 34697 is Laj's own cast; on its damage ticks the carrier casts 34700 on the nearest party member.
-- A spell_group stack rule cannot keep the two apart: Aura::CanStackWith always lets an aura and
-- the aura it triggers coexist. The nearest party member is also the carrier, so 34700 landed there.

-- The old group (2015) never had any effect.
DELETE FROM `spell_group` WHERE `id` = 2015;
DELETE FROM `spell_group_stack_rules` WHERE `group_id` = 2015;

-- 34700 only comes from a player who carries 34697, and only lands on one who has neither.
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 13 AND `SourceEntry` = 34700;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `Comment`) VALUES
(13, 7, 34700, 0, 0, 1, 0, 34697, 0, 0, 1, 'Allergic Reaction (spread) - target does not have Allergic Reaction 34697'),
(13, 7, 34700, 0, 0, 1, 0, 34700, 0, 0, 1, 'Allergic Reaction (spread) - target does not have Allergic Reaction 34700'),
(13, 7, 34700, 0, 0, 1, 1, 34697, 0, 0, 0, 'Allergic Reaction (spread) - caster has Allergic Reaction 34697');

-- Laj's own cast replaces a spread one.
DELETE FROM `spell_linked_spell` WHERE `spell_trigger` = 34697 AND `spell_effect` = -34700;
INSERT INTO `spell_linked_spell` (`spell_trigger`, `spell_effect`, `type`, `comment`) VALUES
(34697, -34700, 1, 'Laj - Allergic Reaction removes the spread Allergic Reaction');

-- One spread per cast (the aura lasts 18 s), so it does not run through the whole party.
DELETE FROM `spell_proc` WHERE `SpellId` = 34697;
INSERT INTO `spell_proc` SET
  `SpellId` = 34697,
  `ProcFlags` = 0x80000,
  `AttributesMask` = 2,
  `DisableEffectsMask` = 3,
  `Chance` = 100,
  `Cooldown` = 18000;
