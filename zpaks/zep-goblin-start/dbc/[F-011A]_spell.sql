-- F-011A  Champion of the Bilgewater Cartel - the Bilgewater Cartel Tabard's on-equip aura.
-- Same shape as every F-019 reputation tabard (zep-reputation/dbc/[F-019]_spell.sql,
-- e.g. 91132 Champion of Thrallmar): aura 156 SPELL_AURA_MOD_REPUTATION_GAIN,
-- MiscValue = faction, +25% reputation from ALL sources while the tabard is worn.
-- Faction 1133 = Bilgewater Cartel (dbc/[I-337]_faction.sql).

DELETE FROM `spell` WHERE `id` = 900924;

INSERT INTO `spell` SET
    `id` = 900924,
    `attributes` = 2164261120,
    `attributes_ex_3` = 1048576,
    `attributes_ex_4` = 128,
    `attributes_ex_6` = 4096,
    `cast_time_index` = 1,
    `proc_chance` = 101,
    `duration_index` = 21,
    `range_index` = 1,
    `equipped_item_class` = -1,
    `effect_1` = 6,
    `effect_die_sides_1` = 1,
    `effect_base_points_1` = 24,
    `effect_implicit_target_a_1` = 1,
    `effect_apply_aura_name_1` = 156,
    `effect_misc_value_a_1` = 1133,
    `spell_icon_id` = 2625,
    `active_icon_id` = 2625,
    `spell_name_enus` = 'Champion of the Bilgewater Cartel',
    `spell_name_flags` = 16712190,
    `spell_subtext_enus` = '',
    `spell_subtext_flags` = 16712190,
    `spell_desc_enus` = 'You champion the cause of the Bilgewater Cartel. Increases Bilgewater Cartel reputation gained from all sources by $s1%.',
    `spell_desc_flags` = 16712190,
    `spell_tooltip_enus` = 'Increases Bilgewater Cartel reputation gained from all sources by $s1%.',
    `spell_tooltip_flags` = 16712190,
    `effect_damage_multiplier_1` = 1.0;
