-- ============================================================
-- AUTO-GENERATED FILE -- DO NOT EDIT BY HAND.
-- Produced by `zep goblin gen` (F-011 translation layer).
-- Any manual edit here is overwritten the next time gen runs.
--   * To change this output: edit the gen emitter or a fixture.
--   * For a one-off manual fix: add a separate zz_[I-xxx]_*.sql file
--     (it loads after these rows and overrides the ones it needs).
-- ============================================================

-- F-011 spellvisualeffectname (one file per table; rows carry final state)

DELETE FROM spellvisualeffectname WHERE id BETWEEN 93001 AND 93999;

INSERT INTO spellvisualeffectname (`id`, `name`, `file_name`, `area_effect_size`, `scale`, `min_allowed_scale`, `max_allowed_scale`) VALUES
  (93001, 'Missile: EasterEgg05', 'world\\generic\\passivedoodads\\eastereggs\\easteregg05.mdx', 1, 0.7, 0.01, 100),
  (93002, 'Missile: Torch, Unlit', 'spells\\torchlit.mdx', 1, 0.75, 0.01, 100),
  (93003, 'Goblin_Can_02', 'world\\generic\\goblin\\passivedoodads\\kezan\\items\\goblin_can_02.mdx', 1, 0.6, 0.01, 100),
  (93004, 'Missile: Twilight Hammer Orb 01', 'world\\expansion03\\doodads\\twilighthammer\\banners\\twilighthammer_orb_01.mdx', 1, 0.5, 0.01, 100),
  (93005, 'Missile: PlatterGoldOrnate01', 'world\\generic\\dwarf\\passive doodads\\platters\\plattergoldornate01.mdx', 0, 0.15, 0.01, 100),
  (93006, 'Missile: Gear', 'World\\Kalimdor\\ThousandNeedles\\PassiveDoodads\\Gears\\Spinning_Gear.mdx', 0, 0.1, 0.01, 100),
  (93007, 'SkullSpoutSplash', 'world\\generic\\undead\\passive doodads\\undercityslimefalls\\skullspoutsplash.mdx', 0, 0.2, 0.1, 10),
  (93008, 'Goblin Shredder Boot', 'world\\generic\\goblin\\passivedoodads\\shredder\\goblin_shredderboot.mdx', 0, 0.4, 0.1, 10),
  (93009, 'Vrykul Sack 02', 'world\\expansion02\\doodads\\generic\\vrykul\\quest\\vr_sack_02_q.mdx', 1, 0.75, 0.01, 100);

