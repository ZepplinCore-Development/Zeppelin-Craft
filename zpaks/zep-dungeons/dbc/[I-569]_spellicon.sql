-- ACI-569: icon of Pickaxe Boomerang (901165-901170), a file of zpak patch-custom-icons
DELETE FROM spellicon WHERE id = 514646;
INSERT INTO spellicon (id, name) VALUES (514646, 'Interface\\Icons\\RoM_quest_miningpick01');
