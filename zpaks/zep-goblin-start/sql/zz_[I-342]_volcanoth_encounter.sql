-- I-342: Volcanoth (38855) / quest 24958 "Volcanoth!" -- 1 HP spawn + no kill credit
--
-- Both rows below are defined by zz_[AUTO,F-011]_* files, so this file only UPDATEs
-- the columns that are wrong (loads after: 'A' < 'I' within the zpak).
--
-- 1. 1 HP boss
--    Neltharion ships 38855 with RegenHealth = 0, so AC's Creature::LoadFromDB takes
--    the spawn's `creature.curhealth` instead of GetMaxHealth(). The F-011 spawn
--    emitter hardcoded curhealth = 1 for every row, which is invisible on the ~99% of
--    entries that regen but literally spawns this one at 1 HP. Fixed at source in
--    cli/commands/goblin_gen/creatures.py (carry the donor value); this file sets the
--    live rows so the fix does not wait on a `zep goblin gen` run.
--
--    4800 = creature_classlevelstats(level 10, class 1).basehp0 (240) * HealthModifier
--    (20). LoadFromDB multiplies curhealth by the same _GetHealthMod(rank) that
--    SelectLevel applies to max health, so this lands on exactly 100% whatever
--    Rate.Creature.Elite.Elite.HP is configured to.
--
--    guid 11002841 is the phase-32768 (post-24958) posed body, not a live mob --
--    unit_flags carry DISABLE_MOVE|NOT_ATTACKABLE|IMMUNE_TO_PC|IMMUNE_TO_NPC|PACIFIED|
--    STUNNED|NOT_SELECTABLE. Neltharion stages it at curhealth 0; restore that.

UPDATE creature SET curhealth = 4800 WHERE guid = 11002842;   -- phase 8192, the killable one
UPDATE creature SET curhealth = 0    WHERE guid = 11002841;   -- phase 32768, slain pose

-- 2. No kill credit
--    Quest 24958 objective is RequiredNpcOrGo1 = 38868 "Volcanoth! Kill Credit", a
--    non-spawned credit stub. Nothing in either donor wires 38855 -> 38868: Neltharion
--    gives 38855 AIName 'SmartAI' with zero smart_scripts rows, ScriptName blank,
--    KillCredit1/2 = 0, and TDB 4.3.4 has the same hole. The Bootzooka (item 84324 ->
--    spell 73066) is a plain SPELL_EFFECT_SCHOOL_DAMAGE with no credit effect, so
--    killing Volcanoth credited nothing and the quest could not complete.
--
--    Player::KilledMonster walks creature_template.KillCredit[] after the entry's own
--    credit, so KillCredit1 is the data-driven fix and keeps AC's normal group/range
--    rules.
--
--    AIName 'SmartAI' is for part 3 only (the gen writes '' because the donor has no
--    rows); the KillCredit1 link needs no SAI. Entry-level rows are deliberately absent:
--    they would also run on the posed body 11002841.

UPDATE creature_template SET KillCredit1 = 38868, AIName = 'SmartAI' WHERE entry = 38855;

-- 3. Corpse not skinnable on the quest
--    The kill completes 24958, and phase_definitions 4720 entry 11 (condition 28,
--    24958 complete) moves the player from 8192 to 32768 at that moment. The killed
--    spawn lived only in 8192, so the player was left with the posed body (not dead,
--    no SKINNABLE flag) and the real corpse was gone before it could be skinned.
--    Fix: on death the killable spawn joins 32768 as well (40960 = 8192|32768) so the
--    player still sees and can skin the corpse; on respawn (also fired at creation) it
--    goes back to 8192 only, so a live Volcanoth never shows in the aftermath phase.
--    Guid rows keyed by the spawn's phaseMask, not a hardcoded guid, so a gen regen
--    that renumbers spawns keeps working.

DELETE s FROM smart_scripts s
  JOIN creature c ON s.entryorguid = -c.guid AND s.source_type = 0
  WHERE c.id = 38855 AND c.phaseMask = 8192;
INSERT INTO smart_scripts (entryorguid, source_type, id, link, event_type, event_phase_mask, event_chance, event_flags,
  event_param1, event_param2, event_param3, event_param4, event_param5, event_param6,
  action_type, action_param1, action_param2, action_param3, action_param4, action_param5, action_param6,
  target_type, target_param1, target_param2, target_param3, target_param4, target_x, target_y, target_z, target_o, comment)
SELECT -c.guid, 0, 0, 0, 6, 0, 100, 0,  0, 0, 0, 0, 0, 0,  44, 40960, 0, 0, 0, 0, 0,  1, 0, 0, 0, 0, 0, 0, 0, 0,
  'Volcanoth - On Just Died - Set Phase Mask 8192|32768 (corpse stays skinnable after 24958 phase flip, I-342)'
  FROM creature c WHERE c.id = 38855 AND c.phaseMask = 8192
UNION ALL
SELECT -c.guid, 0, 1, 0, 11, 0, 100, 0,  0, 0, 0, 0, 0, 0,  44, 8192, 0, 0, 0, 0, 0,  1, 0, 0, 0, 0, 0, 0, 0, 0,
  'Volcanoth - On Respawn - Set Phase Mask 8192 (I-342)'
  FROM creature c WHERE c.id = 38855 AND c.phaseMask = 8192;

-- Skinning is NOT set here: skinloot 38845 for 38855 is owned by
-- zz_[I-271]_f174_skinning_compliance.sql (F-174 compliance sweep) and already live.
