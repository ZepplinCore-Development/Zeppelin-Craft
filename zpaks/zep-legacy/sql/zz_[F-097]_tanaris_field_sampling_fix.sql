-- Tanaris Field Sampling Quest Template
    DELETE FROM `quest_template` WHERE `ID` = 654;
    INSERT INTO `quest_template` SET
        `ID` = 654,
        `QuestLevel` = 46,
        `MinLevel` = 38,
        `QuestSortID` = 440,
        `RewardNextQuest` = 864,
        `RewardXPDifficulty` = 5,
        `StartItem` = 8523, -- the field testing kit: a failed or abandoned attempt destroys it, accepting again gives a new one
        `ItemDrop1` = 9437,
        `ItemDropQuantity1` = 8, -- 0 would leave unused samples in the bags after turn-in, failure or abandon
        `ItemDrop2` = 9439,
        `ItemDropQuantity2` = 8,
        `ItemDrop3` = 9442,
        `ItemDropQuantity3` = 8,
        `RewardFactionID1` = 68,
        `RewardFactionValue1` = 5,
        `TimeAllowed` = 7200,
        `AllowableRaces` = 946, -- Horde including goblins, like the rest of the chain (379, 841, 864)
        `LogTitle` = 'Tanaris Field Sampling',
        `LogDescription` = 'Acquire untested samples for 8 basilisks, 8 hyenas, and 8 scorpions. Bring the testing kit back to Chief Engineer Bilgewhizzle in Gadgetzan before the power source runs out.',   
        `QuestDescription` = 'Activating the power source makes the field testing kit start to glow and vibrate. It would seem to be working as planned.$B$BI will have it shipped immediately.$B$BAccording to Chief Engineer Bilgewhizzle, you now have some time to collect the data you need in the Tanaris desert.$B$BReturn to him when you have completed the task.',
        `QuestCompletionLog` = 'Return to Chief Engineer Bilgewhizzle at Gadgetzan in Tanaris.',
        `RequiredItemId1` = 9440,
        `RequiredItemId2` = 9441,
        `RequiredItemId3` = 9438,
        `RequiredItemId4` = 8523,
        `RequiredItemCount1` = 8,
        `RequiredItemCount2` = 8,
        `RequiredItemCount3` = 8,
        `RequiredItemCount4` = 1,
        `VerifiedBuild` = '12340';

    UPDATE `quest_template_addon` SET `ProvidedItemCount` = 1 WHERE `ID` = 654;

-- Another Power Source? (841): repeatable until Field Sampling (654) is turned in, so a second failed
-- attempt is not a dead end. Accepting 654 uses up the power source 8524.
    UPDATE `quest_template_addon` SET `SpecialFlags` = `SpecialFlags` | 1 WHERE `ID` = 841;
    DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` IN (19, 20) AND `SourceGroup` = 0 AND `SourceEntry` = 841;
    INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
    (19, 0, 841, 0, 0, 8, 0, 654, 0, 0, 1, 0, 0, '', 'Another Power Source? (841) only until Tanaris Field Sampling (654) is rewarded');

-- Untested Basilisk Sample Item Template
    DELETE FROM `item_template` WHERE `entry` = 9437;
    INSERT INTO `item_template` SET
        `entry` = 9437,
        `class` = 12,
        `name` = 'Untested Basilisk Sample',
        `displayid` = 3563,
        `Quality` = 1,
        `Flags` = 67648, -- 65600 | 2048 (party loot: every member on the quest loots their own)
        `stackable` = 20,
        `delay` = 0,
        `spellid_1` = 11759,
        `bonding` = 4,
        `Material` = -1,
        `duration` = 7260,
        `VerifiedBuild` = '12340';

-- Untested Hyena Sample Item Template
    DELETE FROM `item_template` WHERE `entry` = 9439;
    INSERT INTO `item_template` SET
        `entry` = 9439,
        `class` = 12,
        `name` = 'Untested Hyena Sample',
        `displayid` = 11164,
        `Quality` = 1,
        `Flags` = 67648, -- 65600 | 2048 (party loot: every member on the quest loots their own)
        `stackable` = 20,
        `delay` = 0,
        `spellid_1` = 11760,
        `bonding` = 4,
        `Material` = -1,
        `duration` = 7260,
        `VerifiedBuild` = '12340';

-- Untested Scorpid Sample Item Template
    DELETE FROM `item_template` WHERE `entry` = 9442;
    INSERT INTO `item_template` SET
        `entry` = 9442,
        `class` = 12,
        `name` = 'Untested Scorpid Sample',
        `displayid` = 18712,
        `Quality` = 1,
        `Flags` = 67648, -- 65600 | 2048 (party loot: every member on the quest loots their own)
        `stackable` = 20,
        `delay` = 0,
        `spellid_1` = 11761,
        `bonding` = 4,
        `Material` = -1,
        `duration` = 7260,
        `VerifiedBuild` = '12340';


