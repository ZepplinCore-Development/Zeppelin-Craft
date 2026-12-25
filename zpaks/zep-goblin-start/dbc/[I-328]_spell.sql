-- I-328 "A Goblin in Shark's Clothing" (quest 24817) — spell 71648 "Mechashark X-Steam".
--
-- Effect 0 is SUMMON with SummonProperties 827 (control 4 = SUMMON_CATEGORY_VEHICLE).
-- AC reads the ride spell out of the effect VALUE (SpellEffects.cpp:2559):
--
--     int32 basePoints = m_spellInfo->Effects[effIndex].CalcValue();
--     if (basePoints > 1) { spellInfo = sSpellMgr->GetSpellInfo(basePoints);
--                           if (spellInfo->HasAura(SPELL_AURA_CONTROL_VEHICLE)) spellId = ...; }
--
-- The source encodes "71661" as BasePoints 71661 / DieSides 0, but spells.py forces
-- `die_sides = max(e[9], 1)` for $s tooltips and AC's CalcValue does `case 1: += 1`
-- (SpellInfo.cpp:435) — so the ported row calculates to 71662, which is the GO's own
-- controller spell and carries no CONTROL_VEHICLE aura. AC silently falls back to
-- VEHICLE_SPELL_RIDE_HARDCODED 46598: the pilot boards seat 0 but never receives
-- 71661's other two auras — WATER_BREATHING (82) and +150% swim speed (58) — i.e.
-- drowns. The generator-side twin of this fix is spells.EFFECT_OVERRIDE[71648].
--
-- AUTO-owned row -> one consolidated UPDATE. DieSides 0 (not BasePoints 71660) so the
-- stored value stays the literal spell id the effect names.
UPDATE spell SET
  `effect_die_sides_1` = 0
WHERE id = 71648;


-- ---- 900845 Mechashark X-Steam: Landing Site dismount ---------------------
-- Drops the pilot off the shark when they ride it back to the beach.
--
-- The donor did this with a marker spell: spell_area autocast 151145 on the player
-- in area 4870 (Landing Site) during quest 24817, a DUMMY on implicit target 94
-- (TARGET_UNIT_VEHICLE), and the shark's SAI answered the SPELLHIT with Eject All
-- Passengers + despawn. 151145 is a donor invention that no client DBC has, and the
-- SAI half cannot work here: a player-driven vehicle runs PossessedAI, so SmartAI
-- never sees the hit. This spell does the job itself.
--
-- REMOVE_AURA (164) of the ride aura 71661 on the caster's own vehicle ejects the
-- pilot; the shark is the pilot's minion, so Unit::_ExitVehicle dismisses it.
-- With no vehicle there is no target and nothing happens; on any other vehicle
-- there is no 71661 to remove.
--
-- Not an aura, so it runs again on every entry into the area.
-- Autocast row: sql/zz_[I-328]_mechashark_vehicle.sql (spell_area).
DELETE FROM spell WHERE id = 900845;
INSERT INTO spell SET
  `id` = 900845,
  `spell_name_enus` = 'Mechashark X-Steam Dismount',
  `spell_name_flags` = 16712190,
  `attributes` = 0x00000180,
  `cast_time_index` = 1,
  `range_index` = 13,
  `school_mask` = 1,
  `proc_chance` = 101,
  `equipped_item_class` = -1,
  `spell_icon_id` = 1,
  `effect_1` = 164,
  `effect_implicit_target_a_1` = 94,
  `effect_trigger_spell_1` = 71661;
