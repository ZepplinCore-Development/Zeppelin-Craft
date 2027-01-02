-- I-499, quest 14293 "Save Krennan Aranas": 900951 King Greymane's Horse Bar - aura 293
-- (SPELL_AURA_OVERRIDE_SPELLS) -> OverrideSpellData 494 (68219 Rescue Krennan).
-- Clone of the proven ACI-311 cyclone rider bar 900881 (attributes, duration -1), icon
-- of 68219. The horse SmartAI adds it on boarding and strips it on any passenger removal
-- and before the eject (zz_[I-499]_krennan_rescue_ride.sql); spell_custom_attr there
-- keeps it out of character_aura, so a logout mid-ride cannot strand the bar.
DELETE FROM spell WHERE id = 900951;
INSERT INTO spell SET
  `id` = 900951,
  `attributes` = 2281701376,
  `attributes_ex_1` = 32,
  `attributes_ex_2` = 268976128,
  `attributes_ex_3` = 197120,
  `attributes_ex_4` = 8392896,
  `attributes_ex_5` = 393224,
  `attributes_ex_6` = 1024,
  `cast_time_index` = 1,
  `proc_chance` = 101,
  `duration_index` = 21,
  `range_index` = 1,
  `equipped_item_class` = -1,
  `effect_1` = 6,
  `effect_die_sides_1` = 1,
  `effect_implicit_target_a_1` = 1,
  `effect_apply_aura_name_1` = 293,
  `effect_misc_value_a_1` = 494,
  `spell_icon_id` = 2583,
  `spell_name_enus` = 'King Greymane''s Horse',
  `spell_desc_enus` = 'Ride to Krennan Aranas and pull him down from the tree.',
  `damage_class` = 1,
  `school_mask` = 1;

-- 68219 Rescue Krennan (row from the AUTO port): drop SPELL_ATTR6_ORIGINATE_FROM_CONTROLLER
-- 0x40000. The client resolves the caster of such a spell to the player's charmer or creator
-- (wowdecomp Spell_C_CastSpell, attributesExF & 0x40000) and silently does nothing when there
-- is none, so the override bar's Rescue Krennan never left the real client (ACF-219 Track B
-- 2026-12-14: bar shown, key 1 / /cast -> no packet, no error, cooldown 0). The server casts
-- it as the player either way (Spell ctor: no charmer/owner -> caster stays the player).
-- Kept: ALLOW_WHILE_RIDING_VEHICLE 0x1000 (client vehicle-seat check).
UPDATE spell SET `attributes_ex_6` = 4096 WHERE id = 68219;  -- was 266240 (0x41000)

-- 68221 Summon Greymane's Horse: the horse lasts until the ride ends (its SmartAI despawns it,
-- zz_[I-499]_krennan_rescue_ride.sql). It was a 5 minute summon, which dropped a player who had
-- not yet rescued Krennan at the tree (ACI-528).
UPDATE spell SET `duration_index` = 21 WHERE id = 68221;  -- was 5 (300 s)

-- I-499, quest 14212 "Sacrifices": 900954 Crowley's Horse Bar - aura 293 -> OverrideSpellData
-- 463 (67063 Throw Torch). Clone of 900951 above, icon of 67063. Added by the horse SmartAI
-- when the rider boards, stripped on any passenger removal and before the eject
-- (zz_[I-499]_sacrifices.sql, which also keeps it out of character_aura).
DELETE FROM spell WHERE id = 900954;
INSERT INTO spell SET
  `id` = 900954,
  `attributes` = 2281701376,
  `attributes_ex_1` = 32,
  `attributes_ex_2` = 268976128,
  `attributes_ex_3` = 197120,
  `attributes_ex_4` = 8392896,
  `attributes_ex_5` = 393224,
  `attributes_ex_6` = 1024,
  `cast_time_index` = 1,
  `proc_chance` = 101,
  `duration_index` = 21,
  `range_index` = 1,
  `equipped_item_class` = -1,
  `effect_1` = 6,
  `effect_die_sides_1` = 1,
  `effect_implicit_target_a_1` = 1,
  `effect_apply_aura_name_1` = 293,
  `effect_misc_value_a_1` = 463,
  `spell_icon_id` = 2944,
  `spell_name_enus` = 'Crowley''s Horse',
  `spell_desc_enus` = 'Ride with Lord Darius Crowley and throw torches at the Bloodfang Stalkers.',
  `damage_class` = 1,
  `school_mask` = 1;

-- 67063 Throw Torch (row from the AUTO port): drop SPELL_ATTR6_ORIGINATE_FROM_CONTROLLER
-- 0x40000, same trap as 68219: on the override bar the client would swap the caster to a
-- charmer/creator the rider does not have and never send the cast. Kept ALLOW_WHILE_RIDING
-- 0x1000.
-- ACI-540 (2026-12-20, "30 cap in 10 s of a 2 minute ride"): the torch is a 5 yd area with no
-- target cap, so one throw into a stalker group rounded up 12-27 at once. One stalker per
-- throw (max_affected_targets 1, AC picks one at random from the area) and a 2.5 s cooldown
-- (was 1.5 s): 30 needs at least 75 s of the ~105 s ride, with ~14 throws of slack.
-- ACI-540 (2027-01-02, "trouble collecting all 30", "only a single Worgen instead of multiple"): up
-- to 3 stalkers per throw in 10 yd (radius index 13 on all three effects, so they share one target
-- list); cooldown kept. A rider still short of 30 laps on (zz_[I-499]_sacrifices.sql).
UPDATE spell SET
  `attributes_ex_6` = 4096,      -- was 266240 (0x41000)
  `max_affected_targets` = 3,    -- was 0 (every stalker in the area)
  `effect_radius_index_1` = 13,  -- 10 yd, was 8 (5 yd)
  `effect_radius_index_2` = 13,
  `effect_radius_index_3` = 13,
  `recovery_time` = 2500         -- was 1500
WHERE id = 67063;

-- 72870 Worgen Bite (row from the AUTO port): aura 261 SPELL_AURA_PHASE misc 4 -> aura 4 DUMMY.
-- In AC a phase aura REPLACES the player's phase mask (AuraEffect::HandlePhase ->
-- GetPhaseByAuras), while F-194 PhaseMgr owns phasing in 4755/4714. Since
-- zz_[I-499]_worgen_bite.sql keeps the bite on through spell_area (14159 -> 14222), every
-- bitten player sat in phase 4 only: Crowley 35552, his horse 44427 and Tobias 35618 (phase 8)
-- vanished and 14212 Sacrifices could not even be picked up (ACF-219 Track A 2026-12-15).
-- PhaseMgr already grants mask 4 after 14159 (phase_definitions 4755/2), so the bite stays a
-- debuff marker only.
UPDATE spell SET `effect_apply_aura_name_1` = 4, `effect_misc_value_a_1` = 0 WHERE id = 72870;  -- was 261 / 4

-- I-499 / ACI-541, quest 14375 "Last Chance at Humanity": 69123 summons the personal Krennan 36331
-- for the stocks scene. Donor target 46 DEST_NEARBY_ENTRY has no target-entry condition here, so the
-- dest fell back to the caster and Krennan spawned inside the player in the stocks (user, 2026-12-16).
-- Target 47 DEST_CASTER_FRONT at radius 7 (2 yd): the player faces west from the stocks (68630 dest
-- -1818.4 2294.25 o 3.25), so Krennan stands 2 yd in front, between Genn and Godfrey (3 yd out).
UPDATE spell SET `effect_implicit_target_a_1` = 47, `effect_radius_index_1` = 7 WHERE id = 69123;

-- 70456 Stealth (Krennan's Potion of Stealth 85121, quest 24592; row from the AUTO port):
-- aura_interrupt_flags 0x1002 (TAKE_DAMAGE | MELEE_ATTACK) as in Cata SpellInterrupts 16067, + 0x2000
-- SPELL_ATTACK. AC strips SPELL_ATTACK/CAST auras when a stealth-breaking spell starts (Spell::prepare); with
-- neither flag a player could Fireball the lords out of stealth and stay hidden (user report 2026-12-19).
-- Same pair rogue Stealth 1784 carries.
UPDATE spell SET `aura_interrupt_flags` = 12290 WHERE id = 70456;  -- was 4098 (0x1002)
