-- ACF-166: characters made before the Hearthstone (6948) came back get one by mail at their next login.
-- Server mail 6948 (core ServerMailMgr) is sent once per character: mail_server_character remembers it.
-- Conditions CreatedBefore and ItemMissing are ours (ServerMailMgr.h). A core without them drops them
-- with an error and mails everybody, so this file needs the ACF-166 core.

-- The stock enum plus our two conditions.
ALTER TABLE `mail_server_template_conditions`
  MODIFY COLUMN `conditionType` ENUM('Level','PlayTime','Quest','Achievement','Reputation','Faction','Race','Class','AccountFlags','CreatedBefore','ItemMissing') NOT NULL;

-- Never DELETE this row: a foreign key would empty mail_server_character for it, and everybody gets a second mail.
INSERT INTO `mail_server_template` SET
  `id` = 6948,
  `senderEntry` = 34337, -- The Postmaster
  `moneyA` = 0,
  `moneyH` = 0,
  `subject` = 'Your Hearthstone',
  `body` = 'We found this in the lost mail with your name on it. Speak to any innkeeper to make their inn your home, and the stone will always bring you back there.',
  `active` = 1
ON DUPLICATE KEY UPDATE
  `senderEntry` = VALUES(`senderEntry`), `moneyA` = VALUES(`moneyA`), `moneyH` = VALUES(`moneyH`),
  `subject` = VALUES(`subject`), `body` = VALUES(`body`), `active` = VALUES(`active`);

DELETE FROM `mail_server_template_items` WHERE `templateID` = 6948;
INSERT INTO `mail_server_template_items` (`templateID`, `faction`, `item`, `itemCount`) VALUES
(6948, 'Alliance', 6948, 1),
(6948, 'Horde', 6948, 1);

-- 1798752600 = 2027-01-01 05:30 server time. Later characters start with a Hearthstone.
DELETE FROM `mail_server_template_conditions` WHERE `templateID` = 6948;
INSERT INTO `mail_server_template_conditions` (`templateID`, `conditionType`, `conditionValue`, `conditionState`) VALUES
(6948, 'CreatedBefore', 1798752600, 0),
(6948, 'ItemMissing', 6948, 0);

-- Whoever owns one now never gets the mail, also not after destroying it.
INSERT IGNORE INTO `mail_server_character` (`guid`, `mailId`)
SELECT DISTINCT `owner_guid`, 6948 FROM `item_instance` WHERE `itemEntry` = 6948 AND `owner_guid` <> 0;
