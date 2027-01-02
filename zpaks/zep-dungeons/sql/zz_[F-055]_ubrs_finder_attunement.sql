-- ACF-055: quests a character needs before the Dungeon Finder lets them queue for a dungeon.
-- Keyed by lfgdungeons ID, because Upper and Lower Blackrock Spire share map 229 and
-- `dungeon_access_requirements` locks a whole map. Read by LFGMgr::LoadDungeonQuestRequirements
-- at startup and by `.reload zep_lfg_dungeon_quest`.
CREATE TABLE IF NOT EXISTS `zep_lfg_dungeon_quest` (
  `dungeon_id` INT UNSIGNED NOT NULL COMMENT 'lfgdungeons ID',
  `quest_id` INT UNSIGNED NOT NULL COMMENT 'quest every queueing character must have been rewarded for',
  `comment` VARCHAR(255) NOT NULL DEFAULT '',
  PRIMARY KEY (`dungeon_id`, `quest_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Upper Blackrock Spire: Seal of Ascension (4743)
DELETE FROM `zep_lfg_dungeon_quest` WHERE `dungeon_id` IN (44, 314, 370);
INSERT INTO `zep_lfg_dungeon_quest` (`dungeon_id`, `quest_id`, `comment`) VALUES
(44, 4743, 'Upper Blackrock Spire (Normal) - Seal of Ascension'),
(314, 4743, 'Upper Blackrock Spire (Heroic) - Seal of Ascension'),
(370, 4743, 'Upper Blackrock Spire (Mythic) - Seal of Ascension');

DELETE FROM `command` WHERE `name` = 'reload zep_lfg_dungeon_quest';
INSERT INTO `command` (`name`, `security`, `help`) VALUES
('reload zep_lfg_dungeon_quest', 3, 'Syntax: .reload zep_lfg_dungeon_quest\nReload the zep_lfg_dungeon_quest table (quests needed to queue for a dungeon in the Dungeon Finder) and recheck the locked dungeons of everyone online.');
