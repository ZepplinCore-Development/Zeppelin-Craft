-- [F-003A] Interrupt Rewards: what a player gets for an interrupt that really stopped a cast.
-- Read by the core (Spells/ZepInterruptReward.cpp) at startup and by `.reload zep_interrupt_reward` (no restart).
-- form: 0 = every form without a row of its own, 1 = cat, 5 = bear, 8 = dire bear (ShapeshiftForm).
-- mana_pct = percent of maximum mana; rage and runic_power in points as shown to the player.
CREATE TABLE IF NOT EXISTS `zep_interrupt_reward` (
  `class` TINYINT UNSIGNED NOT NULL,
  `form` TINYINT UNSIGNED NOT NULL DEFAULT 0,
  `mana_pct` FLOAT NOT NULL DEFAULT 0,
  `rage` TINYINT UNSIGNED NOT NULL DEFAULT 0,
  `runic_power` TINYINT UNSIGNED NOT NULL DEFAULT 0,
  `combo_points` TINYINT UNSIGNED NOT NULL DEFAULT 0,
  `comment` VARCHAR(64) NOT NULL DEFAULT '',
  PRIMARY KEY (`class`, `form`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
DELETE FROM `zep_interrupt_reward`;
INSERT INTO `zep_interrupt_reward` (`class`, `form`, `mana_pct`, `rage`, `runic_power`, `combo_points`, `comment`) VALUES
(1, 0, 0, 10, 0, 0, 'Warrior'),
(2, 0, 5, 0, 0, 0, 'Paladin'),
(3, 0, 5, 0, 0, 0, 'Hunter'),
(4, 0, 0, 0, 0, 1, 'Rogue'),
(5, 0, 5, 0, 0, 0, 'Priest'),
(6, 0, 0, 0, 10, 0, 'Death Knight'),
(7, 0, 5, 0, 0, 0, 'Shaman'),
(8, 0, 5, 0, 0, 0, 'Mage'),
(9, 0, 5, 0, 0, 0, 'Warlock'),
(11, 0, 5, 0, 0, 0, 'Druid, caster, moonkin and tree'),
(11, 1, 0, 0, 0, 1, 'Druid, cat'),
(11, 5, 0, 10, 0, 0, 'Druid, bear'),
(11, 8, 0, 10, 0, 0, 'Druid, dire bear');

-- help text for the GM command (cs_reload.cpp)
DELETE FROM `command` WHERE `name` = 'reload zep_interrupt_reward';
INSERT INTO `command` (`name`, `security`, `help`) VALUES
('reload zep_interrupt_reward', 3, 'Syntax: .reload zep_interrupt_reward\nReload the zep_interrupt_reward table (what a stopped cast pays, per class and form). The next interrupt uses the new values.');
