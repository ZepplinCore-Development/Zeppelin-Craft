-- ACI-507 Realm First! Level 80 Goblin (13477) and Worgen (13478): remove mod-worgoblin's shadow rows.
-- achievement_criteria_dbc overrides Achievement_Criteria.dbc on the server (DBCDatabaseLoader). The module's rows
-- (data/sql/db-world/workflow/achievement_criteria_dbc.sql) still require level 0; without them the server reads
-- level 80 from the DBC (dbc/[I-507]_achievement_criteria.sql), the same as the client. Needs a worldserver restart.
DELETE FROM `achievement_criteria_dbc` WHERE `ID` IN (13477, 13478);
