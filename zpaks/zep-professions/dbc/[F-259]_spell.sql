-- ACF-259 Profession Racials: +15 skill (effect 1, aura 98) and 20% faster casts of the same profession
-- (effect 2, aura 108, misc value 10 = cast time, base points -21).
-- Family and masks are those of the profession tools (ACF-001). The racials are in no tool's spell group, so both count.
-- The effect 2 mask is effect_spell_class_mask_b_*.
-- Flayer and Better Living Through Chemistry are created in mod-worgoblin [BASE,F-030]_spell.sql; the others are stock.

-- Prospecting: family 14, bit 33 (mask_2 = 1), a bit of its own so that the Jeweler's Kits do not change it.
UPDATE `spell` SET
    `spell_class_set` = 14,
    `spell_class_mask_2` = 1
WHERE `id` = 31252;

-- Flayer (Worgen, Skinning)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 8,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Skinning skill increased by $s1. Reduces skinning time by $s2%.'
WHERE `id` = 68978;

-- Better Living Through Chemistry (Goblin, Alchemy)
UPDATE `spell` SET
    `spell_class_set` = 13,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 2147483648,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Alchemy skill increased by $s1. Reduces craft time for Alchemy recipes by $s2%.'
WHERE `id` = 69045;

-- Cultivation (Tauren, Herbalism)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 2,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Herbalism skill increased by $s1. Reduces gathering time for herbs by $s2%.'
WHERE `id` = 20552;

-- Engineering Specialization (Gnome, Engineering)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 128,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Engineering skill increased by $s1. Reduces craft time for Engineering recipes by $s2%.'
WHERE `id` = 20593;

-- Arcane Affinity (Blood Elf, Enchanting)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 256,
    `effect_spell_class_mask_b_2` = 0,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Enchanting skill increased by $s1. Reduces craft time for Enchanting recipes and Disenchanting by $s2%.'
WHERE `id` = 28877;

-- Gemcutting (Draenei, Jewelcrafting)
UPDATE `spell` SET
    `spell_class_set` = 14,
    `effect_2` = 6,
    `effect_die_sides_2` = 1,
    `effect_base_points_1` = 14,
    `effect_base_points_2` = -21,
    `effect_implicit_target_a_2` = 1,
    `effect_apply_aura_name_2` = 108,
    `effect_misc_value_a_2` = 10,
    `effect_spell_class_mask_b_1` = 512,
    `effect_spell_class_mask_b_2` = 1,
    `effect_spell_class_mask_b_3` = 0,
    `spell_desc_enus` = 'Jewelcrafting skill increased by $s1. Reduces craft time for Jewelcrafting recipes and Prospecting by $s2%.'
WHERE `id` = 28875;

