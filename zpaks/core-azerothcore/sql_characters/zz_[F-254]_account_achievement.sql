-- ACF-254 Account-Wide Achievements: every achievement an account has earned, with the first date.
-- The worldserver prepares statements on this table at boot, so it must exist before it starts.
-- It adds a row whenever a character saves a new achievement, and shares the rows with every character of the
-- account at login. The table outlives a deleted character, so its achievements stay on the account.
CREATE TABLE IF NOT EXISTS `account_achievement` (
  `account` INT UNSIGNED NOT NULL COMMENT 'acore_auth.account.id',
  `achievement` SMALLINT UNSIGNED NOT NULL,
  `date` INT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'first completion on the account',
  PRIMARY KEY (`account`, `achievement`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ACF-254 account-wide achievements';

-- What the existing characters already have.
INSERT IGNORE INTO `account_achievement` (`account`, `achievement`, `date`)
SELECT c.`account`, ca.`achievement`, MIN(ca.`date`)
FROM `character_achievement` ca
INNER JOIN `characters` c ON c.`guid` = ca.`guid`
WHERE c.`account` <> 0
GROUP BY c.`account`, ca.`achievement`;
