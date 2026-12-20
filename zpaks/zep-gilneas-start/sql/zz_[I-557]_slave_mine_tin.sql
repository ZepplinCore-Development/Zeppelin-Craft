-- ACI-557: Gilneas - Slave Mine - Tin: 6 spots x Tin Vein/Copper Vein, 4 up at once (zep world terrain nodes-add, ACF-170).
-- Spots on the navmesh around anchor spawns (lib/node_add.py); pools follow the stock mine pattern:
-- one spot pool (max 1) per spot holding the stacked entries, one mother pool over them.
-- Generated - rerun nodes-add, do not hand-edit. Rows we own: DELETE + INSERT.

DELETE FROM pool_gameobject WHERE guid IN (7590200, 7590201, 7590202, 7590203, 7590204, 7590205, 7590206, 7590207, 7590208, 7590209, 7590210, 7590211);
DELETE FROM gameobject WHERE guid IN (7590200, 7590201, 7590202, 7590203, 7590204, 7590205, 7590206, 7590207, 7590208, 7590209, 7590210, 7590211);
DELETE FROM pool_pool WHERE pool_id IN (242000, 242001, 242002, 242003, 242004, 242005, 242006) OR mother_pool IN (242000, 242001, 242002, 242003, 242004, 242005, 242006);
DELETE FROM pool_template WHERE entry IN (242000, 242001, 242002, 242003, 242004, 242005, 242006);

INSERT INTO pool_template (entry, max_limit, description) VALUES
  (242000, 4, 'Gilneas - Slave Mine - Tin - Master Pool - 4/6'),
  (242001, 1, 'Gilneas - Slave Mine - Tin - Spot 1'),
  (242002, 1, 'Gilneas - Slave Mine - Tin - Spot 2'),
  (242003, 1, 'Gilneas - Slave Mine - Tin - Spot 3'),
  (242004, 1, 'Gilneas - Slave Mine - Tin - Spot 4'),
  (242005, 1, 'Gilneas - Slave Mine - Tin - Spot 5'),
  (242006, 1, 'Gilneas - Slave Mine - Tin - Spot 6');

INSERT INTO pool_pool (pool_id, mother_pool, chance, description) VALUES
  (242001, 242000, 0, 'Gilneas - Slave Mine - Tin - Spot 1'),
  (242002, 242000, 0, 'Gilneas - Slave Mine - Tin - Spot 2'),
  (242003, 242000, 0, 'Gilneas - Slave Mine - Tin - Spot 3'),
  (242004, 242000, 0, 'Gilneas - Slave Mine - Tin - Spot 4'),
  (242005, 242000, 0, 'Gilneas - Slave Mine - Tin - Spot 5'),
  (242006, 242000, 0, 'Gilneas - Slave Mine - Tin - Spot 6');

INSERT INTO gameobject (guid, id, map, zoneId, areaId, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, ScriptName, VerifiedBuild, Comment) VALUES
  (7590200, 1732, 0, 0, 0, 1, 65535, -1184.3139, 1062.9633, 36.4376, 0.7000, 0, 0, 0.342898, 0.939373, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 1'),
  (7590201, 1731, 0, 0, 0, 1, 65535, -1184.3139, 1062.9633, 36.4376, 0.7000, 0, 0, 0.342898, 0.939373, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 1'),
  (7590202, 1732, 0, 0, 0, 1, 65535, -1073.4100, 920.9650, 36.8639, 1.7472, 0, 0, 0.766645, 0.642072, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 2'),
  (7590203, 1731, 0, 0, 0, 1, 65535, -1073.4100, 920.9650, 36.8639, 1.7472, 0, 0, 0.766645, 0.642072, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 2'),
  (7590204, 1732, 0, 0, 0, 1, 65535, -1158.8700, 1021.2900, 44.3811, 2.7944, 0, 0, 0.984970, 0.172728, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 3'),
  (7590205, 1731, 0, 0, 0, 1, 65535, -1158.8700, 1021.2900, 44.3811, 2.7944, 0, 0, 0.984970, 0.172728, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 3'),
  (7590206, 1732, 0, 0, 0, 1, 65535, -1182.0939, 920.6407, 23.1565, 3.8416, 0, 0, 0.939373, -0.342898, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 4'),
  (7590207, 1731, 0, 0, 0, 1, 65535, -1182.0939, 920.6407, 23.1565, 3.8416, 0, 0, 0.939373, -0.342898, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 4'),
  (7590208, 1732, 0, 0, 0, 1, 65535, -1132.5967, 887.1571, 26.4238, 4.8888, 0, 0, 0.642072, -0.766645, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 5'),
  (7590209, 1731, 0, 0, 0, 1, 65535, -1132.5967, 887.1571, 26.4238, 4.8888, 0, 0, 0.642072, -0.766645, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 5'),
  (7590210, 1732, 0, 0, 0, 1, 65535, -1073.8200, 1001.2100, 46.5109, 5.9360, 0, 0, 0.172728, -0.984970, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 6'),
  (7590211, 1731, 0, 0, 0, 1, 65535, -1073.8200, 1001.2100, 46.5109, 5.9360, 0, 0, 0.172728, -0.984970, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Tin spot 6');

INSERT INTO pool_gameobject (guid, pool_entry, chance, description) VALUES
  (7590200, 242001, 75, 'Gilneas - Slave Mine - Tin - Spot 1 - Tin Vein'),
  (7590201, 242001, 25, 'Gilneas - Slave Mine - Tin - Spot 1 - Copper Vein'),
  (7590202, 242002, 75, 'Gilneas - Slave Mine - Tin - Spot 2 - Tin Vein'),
  (7590203, 242002, 25, 'Gilneas - Slave Mine - Tin - Spot 2 - Copper Vein'),
  (7590204, 242003, 75, 'Gilneas - Slave Mine - Tin - Spot 3 - Tin Vein'),
  (7590205, 242003, 25, 'Gilneas - Slave Mine - Tin - Spot 3 - Copper Vein'),
  (7590206, 242004, 75, 'Gilneas - Slave Mine - Tin - Spot 4 - Tin Vein'),
  (7590207, 242004, 25, 'Gilneas - Slave Mine - Tin - Spot 4 - Copper Vein'),
  (7590208, 242005, 75, 'Gilneas - Slave Mine - Tin - Spot 5 - Tin Vein'),
  (7590209, 242005, 25, 'Gilneas - Slave Mine - Tin - Spot 5 - Copper Vein'),
  (7590210, 242006, 75, 'Gilneas - Slave Mine - Tin - Spot 6 - Tin Vein'),
  (7590211, 242006, 25, 'Gilneas - Slave Mine - Tin - Spot 6 - Copper Vein');
