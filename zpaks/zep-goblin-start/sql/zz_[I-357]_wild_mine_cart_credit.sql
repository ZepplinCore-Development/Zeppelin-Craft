-- I-357 q25184 "Wild Mine Cart Ride" -- fires the credit spell when the ride ends.
--
-- Companion to zpaks/zep-goblin-start/dbc/[I-357]_spell.sql, which ports 73755
-- "Wild Mine Cart Ride: Exit - Master" (SPELL_EFFECT_KILL_CREDIT 39335, implicit target
-- 92 TARGET_UNIT_SUMMONER). That file explains why nothing credited the objective.
--
-- WHAT FIRES IT. Retail casts 73755 as the rider is thrown clear; neither the donor AI nor
-- any donor table does. Rather than add it to `npc_zep_wild_mine_cart` (which would need a
-- core build), hang it off the aura that already marks the ride:
--
--   73747 "Riding Mine Cart" is the SPELL_AURA_CONTROL_VEHICLE aura. AzerothCore's vehicle
--   summon path (`Spell::EffectSummonType`, SUMMON_CATEGORY_VEHICLE) has the summoning
--   player cast it ON THE CART, so the aura lives on creature 39329 with the player as
--   caster. That path reads 73747 out of the effect VALUE of summon spell 73746, so 73746
--   must keep DieSides 0 (goblin_gen/spells.py EFFECT_OVERRIDE): with 1 the value is 73748,
--   the rider silently gets 46598 instead and nothing pays the credit (ACI-313).
--   `npc_zep_wild_mine_cart` ends the ride with SPELL_EJECT_ALL_PASSENGERS (50630),
--   which removes it.
--
--   A negative `spell_trigger` is the "on aura removal" form: `Aura::HandleAuraSpecificMods`
--   (SpellAuras.cpp:1256) looks up GetSpellLinked(-spellId) when the aura comes off and does
--   `target->CastSpell(target, effect, true)`. `target` is the cart, so 73755 is cast BY the
--   cart -- which is exactly the caster its TARGET_UNIT_SUMMONER effect expects. The
--   summoner is the rider, and `EffectKillCreditPersonal` credits
--   `unitTarget->GetCharmerOrOwnerPlayerOrPlayerItself()`.
--
-- WHY THIS CANNOT PAY OUT EARLY. Seat 7625 no longer carries CAN_CONTROL or
-- CAN_ENTER_OR_EXIT (see dbc/[I-357]_vehicleseat.sql), so a rider cannot step off; the only
-- ways the aura comes off are the end-of-ride eject and the cart despawning under a
-- logout. AzerothCore also skips the link on AURA_REMOVE_BY_DEATH, so dying mid-descent
-- pays nothing. Retail's own spell is named "Exit" and carries a 73766 abandon-quest check,
-- i.e. it credits on exit too -- this is the same contract.
--
-- BLAST RADIUS. 73747 is referenced only for creature 39329, by its `npc_spellclick_spells`
-- entry. The donor addon row also self-applied a copy of 73747 on the cart; ACI-313 found
-- that copy is what paid the credit ON ACCEPT: Map::AddToMap -> Vehicle::Reset ->
-- InstallAllAccessories -> RemoveAllPassengers strips every CONTROL_VEHICLE aura the moment
-- the cart spawns, which fires this link. The goblin gen (creature_addon.py) now drops
-- CONTROL_VEHICLE auras from a vehicle's own template addon, so the only copy left is the
-- rider's, removed by the end-of-ride eject.

-- Needs a worldserver restart, not `.reload` -- the new Spell.dbc row is server-side and
-- `/workspace/project/data/dbc/` is written by the patch-mpq build.

DELETE FROM spell_linked_spell WHERE spell_trigger = -73747 AND spell_effect = 73755;
INSERT INTO spell_linked_spell (spell_trigger, spell_effect, type, comment) VALUES
  (-73747, 73755, 0, 'I-357 q25184 - Riding Mine Cart removed -> Wild Mine Cart Ride: Exit - Master (credit 39335)');
