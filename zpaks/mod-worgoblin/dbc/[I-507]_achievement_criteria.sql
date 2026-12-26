-- I-507: Realm First! Level 80 Goblin (1429) and Worgen (1430) were granted at any level.
-- The module import put the level in req_asset_id and left req_asset_count (the required level) at 0.
-- Same layout as the stock criteria (5235, Level 80 Orc): asset 0, count 80.

UPDATE `achievement_criteria` SET
  `req_asset_id` = 0,
  `req_asset_count` = 80
WHERE `id` IN (13477, 13478);
