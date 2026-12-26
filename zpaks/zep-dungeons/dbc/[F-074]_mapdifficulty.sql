-- ACF-074 Outland Mythic (difficulty 2). Copy of the map's Heroic row: same daily lockout.

-- Hellfire Ramparts
DELETE FROM `mapdifficulty` WHERE `id` = 804;
INSERT INTO `mapdifficulty` (`id`, `map_id`, `difficulty`, `message_enus`, `message_flags`, `lockout_duration`, `max_players`, `difficulty_string`) VALUES (804, 543, 2, '', 16712188, 86400, 5, '');
