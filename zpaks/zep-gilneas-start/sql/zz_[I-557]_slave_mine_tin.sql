-- ACI-557: Gilneas - Slave Mine - Copper: 6 spots x Copper Vein, 4 up at once (zep world terrain nodes-add, ACF-170).
-- Spots on the drawn WMO floor against a cave wall (--wall, lib/node_add.py wall_candidates); pools follow the stock mine pattern:
-- one spot pool (max 1) per spot holding the stacked entries, one mother pool over them.
-- Generated - rerun nodes-add, do not hand-edit. Rows we own: DELETE + INSERT.
-- Command: zep world terrain nodes-add -m 0 -a 37694 -a 37701 -a 37802 -e 1731 -n 6 --active 4 --covered --wall --wmo AZ_WORGENMINE --rock WALL --rock CEILING --rock FLOOR --avoid '-1210.35 928.57 8' --guid-block 7590200-7590299 --pool-block 242000-242099 --label 'Gilneas - Slave Mine - Copper' -i ACI-557 --name slave_mine_tin --zpak zep-gilneas-start

DELETE FROM pool_gameobject WHERE guid IN (7590200, 7590201, 7590202, 7590203, 7590204, 7590205, 7590206, 7590207, 7590208, 7590209, 7590210, 7590211);
DELETE FROM gameobject WHERE guid IN (7590200, 7590201, 7590202, 7590203, 7590204, 7590205, 7590206, 7590207, 7590208, 7590209, 7590210, 7590211);
DELETE FROM pool_pool WHERE pool_id IN (242000, 242001, 242002, 242003, 242004, 242005, 242006) OR mother_pool IN (242000, 242001, 242002, 242003, 242004, 242005, 242006);
DELETE FROM pool_template WHERE entry IN (242000, 242001, 242002, 242003, 242004, 242005, 242006);

INSERT INTO pool_template (entry, max_limit, description) VALUES
  (242000, 4, 'Gilneas - Slave Mine - Copper - Master Pool - 4/6'),
  (242001, 1, 'Gilneas - Slave Mine - Copper - Spot 1'),
  (242002, 1, 'Gilneas - Slave Mine - Copper - Spot 2'),
  (242003, 1, 'Gilneas - Slave Mine - Copper - Spot 3'),
  (242004, 1, 'Gilneas - Slave Mine - Copper - Spot 4'),
  (242005, 1, 'Gilneas - Slave Mine - Copper - Spot 5'),
  (242006, 1, 'Gilneas - Slave Mine - Copper - Spot 6');

INSERT INTO pool_pool (pool_id, mother_pool, chance, description) VALUES
  (242001, 242000, 0, 'Gilneas - Slave Mine - Copper - Spot 1'),
  (242002, 242000, 0, 'Gilneas - Slave Mine - Copper - Spot 2'),
  (242003, 242000, 0, 'Gilneas - Slave Mine - Copper - Spot 3'),
  (242004, 242000, 0, 'Gilneas - Slave Mine - Copper - Spot 4'),
  (242005, 242000, 0, 'Gilneas - Slave Mine - Copper - Spot 5'),
  (242006, 242000, 0, 'Gilneas - Slave Mine - Copper - Spot 6');

INSERT INTO gameobject (guid, id, map, zoneId, areaId, spawnMask, phaseMask, position_x, position_y, position_z, orientation, rotation0, rotation1, rotation2, rotation3, spawntimesecs, animprogress, state, ScriptName, VerifiedBuild, Comment) VALUES
  (7590200, 1731, 0, 0, 0, 1, 65535, -1179.3500, 957.5700, 29.1577, 0.7000, 0, 0, 0.342898, 0.939373, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Copper spot 1'),
  (7590201, 1731, 0, 0, 0, 1, 65535, -1109.3500, 865.5700, 40.9645, 1.7472, 0, 0, 0.766645, 0.642072, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Copper spot 2'),
  (7590202, 1731, 0, 0, 0, 1, 65535, -1108.3500, 827.5700, 40.2466, 2.7944, 0, 0, 0.984970, 0.172728, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Copper spot 3'),
  (7590203, 1731, 0, 0, 0, 1, 65535, -1106.3500, 847.5700, 39.2493, 3.8416, 0, 0, 0.939373, -0.342898, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Copper spot 4'),
  (7590204, 1731, 0, 0, 0, 1, 65535, -1092.3500, 821.5700, 35.6330, 4.8888, 0, 0, 0.642072, -0.766645, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Copper spot 5'),
  (7590205, 1731, 0, 0, 0, 1, 65535, -1164.3500, 959.5700, 30.8870, 5.9360, 0, 0, 0.172728, -0.984970, 900, 255, 1, '', 0, '[ACI-557 nodes-add] Gilneas - Slave Mine - Copper spot 6');

INSERT INTO pool_gameobject (guid, pool_entry, chance, description) VALUES
  (7590200, 242001, 0, 'Gilneas - Slave Mine - Copper - Spot 1 - Copper Vein'),
  (7590201, 242002, 0, 'Gilneas - Slave Mine - Copper - Spot 2 - Copper Vein'),
  (7590202, 242003, 0, 'Gilneas - Slave Mine - Copper - Spot 3 - Copper Vein'),
  (7590203, 242004, 0, 'Gilneas - Slave Mine - Copper - Spot 4 - Copper Vein'),
  (7590204, 242005, 0, 'Gilneas - Slave Mine - Copper - Spot 5 - Copper Vein'),
  (7590205, 242006, 0, 'Gilneas - Slave Mine - Copper - Spot 6 - Copper Vein');
