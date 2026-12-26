-- Azeroth Heroic / Mythic satchels (F-008): reward of the first random run of the day
-- (quests 90003 / 90005, set in zz_[F-179]_lfg_cache_rewards.sql).
-- Each satchel holds exactly ONE cache, armor or weapon: both rows share loot group 1
-- with Chance 0, which means an equal chance (50/50) and always one winner.
--   58300 Heroic: 66200 armor / 66201 weapon    58301 Mythic: 66202 armor / 66203 weapon
SET @CLASSIC_HEROIC_SATCHEL = 58300,
    @CLASSIC_MYTHIC_SATCHEL = 58301;

-- Classic Heroic
    DELETE FROM `item_template` WHERE (`entry` = @CLASSIC_HEROIC_SATCHEL);
    INSERT INTO `item_template` SET
        `entry` = @CLASSIC_HEROIC_SATCHEL,
        `class` = 15,
        `name` = 'Satchel of Helpful Goods',
        `displayid` = 56915,
        `Quality` = 3,
        `Flags` = 4,
        `ItemLevel` = 57,
        `delay` = 0,
        `bonding` = 1,
        `Material` = 4,
        `VerifiedBuild` = '11159';

    DELETE FROM `item_loot_template` WHERE (`Entry` = @CLASSIC_HEROIC_SATCHEL);
    INSERT INTO `item_loot_template` SET
        `Entry` = @CLASSIC_HEROIC_SATCHEL,
        `Item` = 66200,
        `Reference` = 0,
        `Chance` = 0,
        `GroupId` = 1,
        `MinCount` = 1,
        `MaxCount` = 1,
        `Comment` = 'Satchel of Helpful Goods - Azeroth Heroic Armor Cache';

    INSERT INTO `item_loot_template` SET
        `Entry` = @CLASSIC_HEROIC_SATCHEL,
        `Item` = 66201,
        `Reference` = 0,
        `Chance` = 0,
        `GroupId` = 1,
        `MinCount` = 1,
        `MaxCount` = 1,
        `Comment` = 'Satchel of Helpful Goods - Azeroth Heroic Weapon Cache';

-- Classic Mythic
    DELETE FROM `item_template` WHERE (`entry` = @CLASSIC_MYTHIC_SATCHEL);
        INSERT INTO `item_template` SET
            `entry` = @CLASSIC_MYTHIC_SATCHEL,
            `class` = 15,
            `name` = 'Satchel of Helpful Goods',
            `displayid` = 56915,
            `Quality` = 3,
            `Flags` = 4,
            `ItemLevel` = 57,
            `delay` = 0,
            `bonding` = 1,
            `Material` = 4,
            `VerifiedBuild` = '11159';

    DELETE FROM `item_loot_template` WHERE (`Entry` = @CLASSIC_MYTHIC_SATCHEL);
    INSERT INTO `item_loot_template` SET
        `Entry` = @CLASSIC_MYTHIC_SATCHEL,
        `Item` = 66202,
        `Reference` = 0,
        `Chance` = 0,
        `GroupId` = 1,
        `MinCount` = 1,
        `MaxCount` = 1,
        `Comment` = 'Satchel of Helpful Goods - Azeroth Mythic Armor Cache';

    INSERT INTO `item_loot_template` SET
        `Entry` = @CLASSIC_MYTHIC_SATCHEL,
        `Item` = 66203,
        `Reference` = 0,
        `Chance` = 0,
        `GroupId` = 1,
        `MinCount` = 1,
        `MaxCount` = 1,
        `Comment` = 'Satchel of Helpful Goods - Azeroth Mythic Weapon Cache';
