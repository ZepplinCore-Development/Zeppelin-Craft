-- Schematic: Fel Iron Arrows (57207) on Watchkeeper Gargolmar, 100% on every difficulty.
-- 17306 = Normal, 18436 = Heroic (its own lootid).
DELETE FROM `creature_loot_template` WHERE (`Entry` IN (17306, 18436) AND `Item` = 57207);
INSERT INTO `creature_loot_template` SET
    `Entry` = 17306,
    `Item` = 57207,
    `Chance` = 100,
    `Comment` = 'Schematic: Fel Iron Arrows';
INSERT INTO `creature_loot_template` SET
    `Entry` = 18436,
    `Item` = 57207,
    `Chance` = 100,
    `Comment` = 'Schematic: Fel Iron Arrows';
