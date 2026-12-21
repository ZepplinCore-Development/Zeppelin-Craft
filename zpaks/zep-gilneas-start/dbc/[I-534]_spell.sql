-- ACI-534 quest 14416 "The Hungry Ettin": 68940 Rope Channel (ported from Cata by the generator,
-- cli/data/gilneas/fixtures/missing_spells.json) is the visible rope a roped Mountain Horse 36555
-- channels onto its rider (zz_[I-499]_hungry_ettin_horses.sql row 5).
-- Add SPELL_ATTR5_ALLOW_ACTION_DURING_CHANNEL (0x1) to the Cata value 393224: without it a
-- channelling creature cannot move (Creature::IsMovementPreventedByCasting), so the horse stood
-- where it was roped. That is why the donor (gilneas.cpp npc_summoned_mountain_horse_worgen)
-- shipped the rope without its visual.
UPDATE spell SET attributes_ex_5 = 393225 WHERE id = 68940;
