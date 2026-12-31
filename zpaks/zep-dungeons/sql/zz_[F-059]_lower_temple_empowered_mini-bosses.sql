-- Lower Sunken Temple Mini-bosses
-- Entries: Normal 9102594-9102596, Heroic 9102601 / 9102603 / 9102605, Mythic 9102602 / 9102604 / 9102606 (end of file).
-- spawnMask 7 = Normal + Heroic + Mythic (the column default is Normal only).

-- Empowered Deep Lurker

    -- Empowered Deep Lurker Creature Template
        DELETE FROM `creature_template` WHERE (`entry` = 9102595);
        INSERT INTO `creature_template` SET
            `entry` = 9102595,
            `difficulty_entry_1` = 9102603,
            `difficulty_entry_2` = 9102604,
            `name` = 'Empowered Deep Lurker',
            `minlevel` = 47,
            `maxlevel` = 49,
            `faction` = 14,
            `speed_walk` = '0.666668',
            `rank` = 1,
            `DamageModifier` = 6,
            `BaseAttackTime` = 2000,
            `RangeAttackTime` = 2000,
            `unit_class` = 1,
            `unit_flags` = 64,
            `unit_flags2` = 2048,
            `type` = 4,
            `type_flags` = 256,
            `lootid` = 9102595,
            `skinloot` = 100044,
            `MovementType` = 1,
            `HealthModifier` = 12,
            `CreatureImmunitiesId` = -68,
            `VerifiedBuild` = '12340';

    -- Empowered Deep Lurker Creature Template Model
        DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102595;
        INSERT INTO `creature_template_model` SET
            `CreatureID` = '9102595',
            `idx` = 1,
            `CreatureDisplayID` = '631',
            `DisplayScale` = 1.5,
            `probability` = 1.0;

    -- Remove the original Deep Lurker Spawns
        DELETE FROM `creature` WHERE (`id` = 8384) AND (`guid` IN (33609, 33610, 34469, 34475));

    -- Add the new Empowered Deep Lurker Spawns
        DELETE FROM `creature` WHERE (`id` = 9102595);
        INSERT INTO `creature` SET
            `guid` = 3110555,
            `id` = 9102595,
            `map` = 109,
            `spawnMask` = 7,
            `position_x` = -439.079,
            `position_y` = 142.352,
            `position_z` = -148.744,
            `orientation` = 0.361132,
            `spawntimesecs` = 300,
            `curhealth` = 3253;

        INSERT INTO `creature` SET
            `guid` = 3110556,
            `id` = 9102595,
            `map` = 109,
            `spawnMask` = 7,
            `position_x` = -492.514,
            `position_y` = 48.5624,
            `position_z` = -148.743,
            `orientation` = 3.51451,
            `spawntimesecs` = 300,
            `curhealth` = 3495;

    -- Empowered Deep Lurker Loot
    DELETE FROM `creature_loot_template` WHERE (`Entry` = 9102595) AND (`Item` IN (24025, 35010));
    INSERT INTO `creature_loot_template` SET
        `Entry` = 9102595,
        `Item` = 35010,
        `Reference` = 35010,
        `Chance` = 50,
        `GroupId` = 1,
        `Comment` = 'Deep Lurker - (ReferenceTable)';

-- Empowered Murk Worm

    -- Empowered Murk Worm Template
        DELETE FROM `creature_template` WHERE (`entry` = 9102594);
        INSERT INTO `creature_template` SET
            `entry` = 9102594,
            `difficulty_entry_1` = 9102601,
            `difficulty_entry_2` = 9102602,
            `name` = 'Empowered Murk Worm',
            `minlevel` = 47,
            `maxlevel` = 48,
            `faction` = 14,
            `rank` = 1,
            `DamageModifier` = 6,
            `BaseAttackTime` = 2000,
            `RangeAttackTime` = 2000,
            `unit_class` = 1,
            `unit_flags` = 64,
            `unit_flags2` = 2048,
            `family` = 42,
            `type` = 1,
            `type_flags` = 65537,
            `lootid` = 9102594,
            `skinloot` = 5226,
            `MovementType` = 1,
            `HealthModifier` = 12,
            `VerifiedBuild` = '12340';

    -- Empowered Murk Worm Models
        DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102594;
        INSERT INTO `creature_template_model` SET
            `CreatureID` = '9102594',
            `idx` = 1,
            `CreatureDisplayID` = '7549',
            `DisplayScale` = 1.5,
            `probability` = 0.3333333333333333;

        INSERT INTO `creature_template_model` SET
            `CreatureID` = '9102594',
            `idx` = 2,
            `CreatureDisplayID` = '7671',
            `DisplayScale` = 1.5,
            `probability` = 0.3333333333333333;

        INSERT INTO `creature_template_model` SET
            `CreatureID` = '9102594',
            `idx` = 3,
            `CreatureDisplayID` = '7672',
            `DisplayScale` = 1.5,
            `probability` = 0.3333333333333333;

    -- Remove the original Murk Worm Spawns
        DELETE FROM `creature` WHERE (`id` = 5226) AND (`guid` IN (33598, 34173, 34476, 33619, 33620));

    -- Add the new Empowered Murk Worm Spawns
        DELETE FROM `creature` WHERE (`id` = 9102594);
        INSERT INTO `creature` SET
            `guid` = 3110553,
            `id` = 9102594,
            `map` = 109,
            `spawnMask` = 7,
            `position_x` = -492.734,
            `position_y` = 142.199,
            `position_z` = -148.744,
            `orientation` = 0.502489,
            `spawntimesecs` = 300,
            `curhealth` = 3253;

        INSERT INTO `creature` SET
            `guid` = 3110554,
            `id` = 9102594,
            `map` = 109,
            `spawnMask` = 7,
            `position_x` = -440.856,
            `position_y` = 48.5799,
            `position_z` = -148.743,
            `orientation` = 4.94,
            `spawntimesecs` = 300,
            `curhealth` = 3253;

    -- Empowered Murk Worm Loot
        DELETE FROM `creature_loot_template` WHERE (`Entry` = 9102594) AND (`Item` IN (24025, 35010));
        INSERT INTO `creature_loot_template` SET
            `Entry` = 9102594,
            `Item` = 35010,
            `Reference` = 35010,
            `Chance` = 50,
            `GroupId` = 1,
            `Comment` = 'Murk Worm - (ReferenceTable)';

-- Empowered Ooze

    -- Empowered Ooze Creature Template
        DELETE FROM `creature_template` WHERE (`entry` = 9102596);
        INSERT INTO `creature_template` SET
            `entry` = 9102596,
            `difficulty_entry_1` = 9102605,
            `difficulty_entry_2` = 9102606,
            `name` = 'Empowered Ooze',
            `minlevel` = 47,
            `maxlevel` = 48,
            `faction` = 14,
            `rank` = 1,
            `DamageModifier` = 6,
            `BaseAttackTime` = 2000,
            `RangeAttackTime` = 2000,
            `unit_class` = 1,
            `unit_flags` = 64,
            `unit_flags2` = 2048,
            `type` = 10,
            `lootid` = 9102596,
            `pickpocketloot` = 5228,
            `MovementType` = 1,
            `HealthModifier` = 12,
            `VerifiedBuild` = '12340';

    -- Empowered Ooze Creature Template Model
        DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102596;
        INSERT INTO `creature_template_model` SET
            `CreatureID` = '9102596',
            `idx` = 1,
            `CreatureDisplayID` = '682',
            `DisplayScale` = 1.5,
            `probability` = 1.0;

    -- Remove the original Saturated Ooze Spawns
        DELETE FROM `creature` WHERE (`id` = 5228) AND (`guid` IN (33628, 33629, 34472));

    -- Add the new Empowered Ooze Spawns
    DELETE FROM `creature` WHERE (`id` = 9102596);
    INSERT INTO `creature` SET
        `guid` = 3110557,
        `id` = 9102596,
        `map` = 109,
        `spawnMask` = 7,
        `position_x` = -521.588,
        `position_y` = 94.8218,
        `position_z` = -148.744,
        `orientation` = 1.09155,
        `spawntimesecs` = 300,
        `curhealth` = 3371;

    INSERT INTO `creature` SET
        `guid` = 3110558,
        `id` = 9102596,
        `map` = 109,
        `spawnMask` = 7,
        `position_x` = -413.433,
        `position_y` = 95.8003,
        `position_z` = -148.743,
        `orientation` = 6.2202,
        `spawntimesecs` = 300,
        `curhealth` = 3253;

    -- Empowered Ooze loot
        DELETE FROM `creature_loot_template` WHERE (`Entry` = 9102596) AND (`Item` IN (24025, 35010));
        INSERT INTO `creature_loot_template` SET
            `Entry` = 9102596,
            `Item` = 35010,
            `Reference` = 35010,
            `Chance` = 50,
            `GroupId` = 1,
            `Comment` = 'Saturated Ooze - (ReferenceTable)';

-- Heroic and Mythic versions
-- Level 60 like the rest of the dungeon there. The Empowered-to-ordinary ratio of Normal is kept (health x4, damage about
-- x2.1) on top of the generated Heroic / Mythic elites (9101306, 9101311, 9101316 / 9101351, 9101356, 9101361).
-- Loot: the same Atal'ai set at 50% in its Heroic (66472-66477) / Mythic (69472-69477) version, plus the 0.5% caches of elites.

-- Heroic Empowered Murk Worm
DELETE FROM `creature_template` WHERE `entry` = 9102601;
INSERT INTO `creature_template` SET
    `entry` = 9102601,
    `name` = 'Heroic Empowered Murk Worm',
    `minlevel` = 60,
    `maxlevel` = 60,
    `faction` = 14,
    `rank` = 1,
    `DamageModifier` = 4.2,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 1,
    `unit_flags` = 64,
    `unit_flags2` = 2048,
    `family` = 42,
    `type` = 1,
    `type_flags` = 65537,
    `lootid` = 9102601,
    `skinloot` = 5226,
    `MovementType` = 1,
    `HealthModifier` = 12.4,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102601;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102601,
    `idx` = 1,
    `CreatureDisplayID` = '7549',
    `DisplayScale` = 1.5,
    `probability` = 0.3333333333333333;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102601,
    `idx` = 2,
    `CreatureDisplayID` = '7671',
    `DisplayScale` = 1.5,
    `probability` = 0.3333333333333333;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102601,
    `idx` = 3,
    `CreatureDisplayID` = '7672',
    `DisplayScale` = 1.5,
    `probability` = 0.3333333333333333;

DELETE FROM `creature_loot_template` WHERE `Entry` = 9102601;
INSERT INTO `creature_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `GroupId`, `Comment`)
VALUES
    (9102601, 66472, 0, 5.555, 1, 'Empowered Murk Worm - Atal''ai Spaulders (Heroic)'),
    (9102601, 66473, 0, 4.165, 1, 'Empowered Murk Worm - Atal''ai Breastplate (Heroic)'),
    (9102601, 66474, 0, 6.95, 1, 'Empowered Murk Worm - Atal''ai Leggings (Heroic)'),
    (9102601, 66475, 0, 11.11, 1, 'Empowered Murk Worm - Atal''ai Boots (Heroic)'),
    (9102601, 66476, 0, 9.72, 1, 'Empowered Murk Worm - Atal''ai Gloves (Heroic)'),
    (9102601, 66477, 0, 12.5, 1, 'Empowered Murk Worm - Atal''ai Girdle (Heroic)'),
    (9102601, 66200, 0, 0.5, 2, 'Empowered Murk Worm - trash armor cache (0.5%)'),
    (9102601, 66201, 0, 0.5, 2, 'Empowered Murk Worm - trash weapon cache (0.5%)');

-- Mythic Empowered Murk Worm
DELETE FROM `creature_template` WHERE `entry` = 9102602;
INSERT INTO `creature_template` SET
    `entry` = 9102602,
    `name` = 'Mythic Empowered Murk Worm',
    `minlevel` = 60,
    `maxlevel` = 60,
    `faction` = 14,
    `rank` = 1,
    `DamageModifier` = 6.3,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 1,
    `unit_flags` = 64,
    `unit_flags2` = 2048,
    `family` = 42,
    `type` = 1,
    `type_flags` = 65537,
    `lootid` = 9102602,
    `skinloot` = 5226,
    `MovementType` = 1,
    `HealthModifier` = 17,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102602;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102602,
    `idx` = 1,
    `CreatureDisplayID` = '7549',
    `DisplayScale` = 1.5,
    `probability` = 0.3333333333333333;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102602,
    `idx` = 2,
    `CreatureDisplayID` = '7671',
    `DisplayScale` = 1.5,
    `probability` = 0.3333333333333333;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102602,
    `idx` = 3,
    `CreatureDisplayID` = '7672',
    `DisplayScale` = 1.5,
    `probability` = 0.3333333333333333;

DELETE FROM `creature_loot_template` WHERE `Entry` = 9102602;
INSERT INTO `creature_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `GroupId`, `Comment`)
VALUES
    (9102602, 69472, 0, 5.555, 1, 'Empowered Murk Worm - Atal''ai Spaulders (Mythic)'),
    (9102602, 69473, 0, 4.165, 1, 'Empowered Murk Worm - Atal''ai Breastplate (Mythic)'),
    (9102602, 69474, 0, 6.95, 1, 'Empowered Murk Worm - Atal''ai Leggings (Mythic)'),
    (9102602, 69475, 0, 11.11, 1, 'Empowered Murk Worm - Atal''ai Boots (Mythic)'),
    (9102602, 69476, 0, 9.72, 1, 'Empowered Murk Worm - Atal''ai Gloves (Mythic)'),
    (9102602, 69477, 0, 12.5, 1, 'Empowered Murk Worm - Atal''ai Girdle (Mythic)'),
    (9102602, 66202, 0, 0.5, 2, 'Empowered Murk Worm - trash armor cache (0.5%)'),
    (9102602, 66203, 0, 0.5, 2, 'Empowered Murk Worm - trash weapon cache (0.5%)');

-- Heroic Empowered Deep Lurker
DELETE FROM `creature_template` WHERE `entry` = 9102603;
INSERT INTO `creature_template` SET
    `entry` = 9102603,
    `name` = 'Heroic Empowered Deep Lurker',
    `minlevel` = 60,
    `maxlevel` = 60,
    `faction` = 14,
    `speed_walk` = '0.666668',
    `rank` = 1,
    `DamageModifier` = 4.2,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 1,
    `unit_flags` = 64,
    `unit_flags2` = 2048,
    `type` = 4,
    `type_flags` = 256,
    `lootid` = 9102603,
    `skinloot` = 100044,
    `MovementType` = 1,
    `HealthModifier` = 12.4,
    `CreatureImmunitiesId` = -68,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102603;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102603,
    `idx` = 1,
    `CreatureDisplayID` = '631',
    `DisplayScale` = 1.5,
    `probability` = 1.0;

DELETE FROM `creature_loot_template` WHERE `Entry` = 9102603;
INSERT INTO `creature_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `GroupId`, `Comment`)
VALUES
    (9102603, 66472, 0, 5.555, 1, 'Empowered Deep Lurker - Atal''ai Spaulders (Heroic)'),
    (9102603, 66473, 0, 4.165, 1, 'Empowered Deep Lurker - Atal''ai Breastplate (Heroic)'),
    (9102603, 66474, 0, 6.95, 1, 'Empowered Deep Lurker - Atal''ai Leggings (Heroic)'),
    (9102603, 66475, 0, 11.11, 1, 'Empowered Deep Lurker - Atal''ai Boots (Heroic)'),
    (9102603, 66476, 0, 9.72, 1, 'Empowered Deep Lurker - Atal''ai Gloves (Heroic)'),
    (9102603, 66477, 0, 12.5, 1, 'Empowered Deep Lurker - Atal''ai Girdle (Heroic)'),
    (9102603, 66200, 0, 0.5, 2, 'Empowered Deep Lurker - trash armor cache (0.5%)'),
    (9102603, 66201, 0, 0.5, 2, 'Empowered Deep Lurker - trash weapon cache (0.5%)');

-- Mythic Empowered Deep Lurker
DELETE FROM `creature_template` WHERE `entry` = 9102604;
INSERT INTO `creature_template` SET
    `entry` = 9102604,
    `name` = 'Mythic Empowered Deep Lurker',
    `minlevel` = 60,
    `maxlevel` = 60,
    `faction` = 14,
    `speed_walk` = '0.666668',
    `rank` = 1,
    `DamageModifier` = 6.3,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 1,
    `unit_flags` = 64,
    `unit_flags2` = 2048,
    `type` = 4,
    `type_flags` = 256,
    `lootid` = 9102604,
    `skinloot` = 100044,
    `MovementType` = 1,
    `HealthModifier` = 17,
    `CreatureImmunitiesId` = -68,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102604;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102604,
    `idx` = 1,
    `CreatureDisplayID` = '631',
    `DisplayScale` = 1.5,
    `probability` = 1.0;

DELETE FROM `creature_loot_template` WHERE `Entry` = 9102604;
INSERT INTO `creature_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `GroupId`, `Comment`)
VALUES
    (9102604, 69472, 0, 5.555, 1, 'Empowered Deep Lurker - Atal''ai Spaulders (Mythic)'),
    (9102604, 69473, 0, 4.165, 1, 'Empowered Deep Lurker - Atal''ai Breastplate (Mythic)'),
    (9102604, 69474, 0, 6.95, 1, 'Empowered Deep Lurker - Atal''ai Leggings (Mythic)'),
    (9102604, 69475, 0, 11.11, 1, 'Empowered Deep Lurker - Atal''ai Boots (Mythic)'),
    (9102604, 69476, 0, 9.72, 1, 'Empowered Deep Lurker - Atal''ai Gloves (Mythic)'),
    (9102604, 69477, 0, 12.5, 1, 'Empowered Deep Lurker - Atal''ai Girdle (Mythic)'),
    (9102604, 66202, 0, 0.5, 2, 'Empowered Deep Lurker - trash armor cache (0.5%)'),
    (9102604, 66203, 0, 0.5, 2, 'Empowered Deep Lurker - trash weapon cache (0.5%)');

-- Heroic Empowered Ooze
DELETE FROM `creature_template` WHERE `entry` = 9102605;
INSERT INTO `creature_template` SET
    `entry` = 9102605,
    `name` = 'Heroic Empowered Ooze',
    `minlevel` = 60,
    `maxlevel` = 60,
    `faction` = 14,
    `rank` = 1,
    `DamageModifier` = 4.2,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 1,
    `unit_flags` = 64,
    `unit_flags2` = 2048,
    `type` = 10,
    `lootid` = 9102605,
    `pickpocketloot` = 5228,
    `MovementType` = 1,
    `HealthModifier` = 12.4,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102605;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102605,
    `idx` = 1,
    `CreatureDisplayID` = '682',
    `DisplayScale` = 1.5,
    `probability` = 1.0;

DELETE FROM `creature_loot_template` WHERE `Entry` = 9102605;
INSERT INTO `creature_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `GroupId`, `Comment`)
VALUES
    (9102605, 66472, 0, 5.555, 1, 'Empowered Ooze - Atal''ai Spaulders (Heroic)'),
    (9102605, 66473, 0, 4.165, 1, 'Empowered Ooze - Atal''ai Breastplate (Heroic)'),
    (9102605, 66474, 0, 6.95, 1, 'Empowered Ooze - Atal''ai Leggings (Heroic)'),
    (9102605, 66475, 0, 11.11, 1, 'Empowered Ooze - Atal''ai Boots (Heroic)'),
    (9102605, 66476, 0, 9.72, 1, 'Empowered Ooze - Atal''ai Gloves (Heroic)'),
    (9102605, 66477, 0, 12.5, 1, 'Empowered Ooze - Atal''ai Girdle (Heroic)'),
    (9102605, 66200, 0, 0.5, 2, 'Empowered Ooze - trash armor cache (0.5%)'),
    (9102605, 66201, 0, 0.5, 2, 'Empowered Ooze - trash weapon cache (0.5%)');

-- Mythic Empowered Ooze
DELETE FROM `creature_template` WHERE `entry` = 9102606;
INSERT INTO `creature_template` SET
    `entry` = 9102606,
    `name` = 'Mythic Empowered Ooze',
    `minlevel` = 60,
    `maxlevel` = 60,
    `faction` = 14,
    `rank` = 1,
    `DamageModifier` = 6.3,
    `BaseAttackTime` = 2000,
    `RangeAttackTime` = 2000,
    `unit_class` = 1,
    `unit_flags` = 64,
    `unit_flags2` = 2048,
    `type` = 10,
    `lootid` = 9102606,
    `pickpocketloot` = 5228,
    `MovementType` = 1,
    `HealthModifier` = 17,
    `VerifiedBuild` = '12340';

DELETE FROM `creature_template_model` WHERE `CreatureID` = 9102606;
INSERT INTO `creature_template_model` SET
    `CreatureID` = 9102606,
    `idx` = 1,
    `CreatureDisplayID` = '682',
    `DisplayScale` = 1.5,
    `probability` = 1.0;

DELETE FROM `creature_loot_template` WHERE `Entry` = 9102606;
INSERT INTO `creature_loot_template`
    (`Entry`, `Item`, `Reference`, `Chance`, `GroupId`, `Comment`)
VALUES
    (9102606, 69472, 0, 5.555, 1, 'Empowered Ooze - Atal''ai Spaulders (Mythic)'),
    (9102606, 69473, 0, 4.165, 1, 'Empowered Ooze - Atal''ai Breastplate (Mythic)'),
    (9102606, 69474, 0, 6.95, 1, 'Empowered Ooze - Atal''ai Leggings (Mythic)'),
    (9102606, 69475, 0, 11.11, 1, 'Empowered Ooze - Atal''ai Boots (Mythic)'),
    (9102606, 69476, 0, 9.72, 1, 'Empowered Ooze - Atal''ai Gloves (Mythic)'),
    (9102606, 69477, 0, 12.5, 1, 'Empowered Ooze - Atal''ai Girdle (Mythic)'),
    (9102606, 66202, 0, 0.5, 2, 'Empowered Ooze - trash armor cache (0.5%)'),
    (9102606, 66203, 0, 0.5, 2, 'Empowered Ooze - trash weapon cache (0.5%)');
