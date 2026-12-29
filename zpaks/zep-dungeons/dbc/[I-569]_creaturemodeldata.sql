-- ACI-569: Mr. Smite's kegs (Deadmines, Heroic + Mythic) as creatures players can target. Clones of stock 2884 (powder keg
-- with a fuse), which has no size at all; the boxes are those of the same models in gameobjectdisplayinfo (1727, 112).
DELETE FROM creaturemodeldata WHERE id IN (950090, 950091);
CREATE TEMPORARY TABLE _i569_cmd SELECT * FROM creaturemodeldata WHERE id = 2884;
UPDATE _i569_cmd SET id = 950090, model_path = 'World\\Generic\\Human\\Passive Doodads\\BeerKegs\\BeerKeg01.mdx', collision_width = 0.6, collision_height = 1.3,
  geo_box_min_x = -0.83, geo_box_min_y = -0.7, geo_box_min_z = 0, geo_box_max_x = 0.53, geo_box_max_y = 0.7, geo_box_max_z = 1.3;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd;
UPDATE _i569_cmd SET id = 950091, model_path = 'World\\Generic\\Dwarf\\Passive Doodads\\PowderKegs\\PowderKegFused.mdx', collision_width = 0.35, collision_height = 1,
  geo_box_min_x = -0.31, geo_box_min_y = -0.36, geo_box_min_z = 0, geo_box_max_x = 0.31, geo_box_max_y = 0.35, geo_box_max_z = 0.97;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd;
DROP TEMPORARY TABLE _i569_cmd;
