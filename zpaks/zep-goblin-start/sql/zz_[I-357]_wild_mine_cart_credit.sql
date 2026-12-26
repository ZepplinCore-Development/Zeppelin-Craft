-- I-357 / I-313 q25184 "Wild Mine Cart Ride": removes the old ride-credit link.
--
-- The ride credit (39335) is paid by the core script `npc_zep_wild_mine_cart`
-- (Zeppelin-Core, Custom/zeppelin_goblin_creatures.cpp), just before it ejects the rider at
-- the bottom of the track.
--
-- WHY NOT A LINK. This file used to link -73747 (ride aura removed) -> 73755 (kill credit,
-- cast by the cart). That can never fire for the real cart: summon spell 73746 uses a
-- vehicle SummonProperties, so the cart is a Minion owned by its rider, and
-- `Unit::_ExitVehicle` dismisses it while the aura's effects are being undone, before
-- `Aura::HandleAuraSpecificMods` runs the link. A `.npc add temp` cart is nobody's minion,
-- so there the link does fire; do not test it that way.
--
-- Keep the link out: with both, a cart that is not dismissed would pay twice. Spell 73755
-- (dbc/[I-357]_spell.sql) is still in the DBC, but nothing casts it.
--
-- `spell_linked_spell` is loaded at boot.

DELETE FROM spell_linked_spell WHERE spell_trigger = -73747 AND spell_effect = 73755;
