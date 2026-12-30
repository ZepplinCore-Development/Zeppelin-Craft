-- ACI-569: Mr. Smite's kegs (Deadmines, Heroic + Mythic) as creatures players can target. Clones of stock 2884 (powder keg
-- with a fuse), which has no size at all; the boxes are those of the same models in gameobjectdisplayinfo (1727, 112).
-- Zep_RumKeg = the HD BeerKeg01 without its hidden gold layer, which showed while the keg faded out (model_transforms.json).
DELETE FROM creaturemodeldata WHERE id IN (950090, 950091);
CREATE TEMPORARY TABLE _i569_cmd SELECT * FROM creaturemodeldata WHERE id = 2884;
UPDATE _i569_cmd SET id = 950090, model_path = 'World\\Generic\\Human\\Passive Doodads\\BeerKegs\\Zep_RumKeg.mdx', collision_width = 0.6, collision_height = 1.3,
  geo_box_min_x = -0.83, geo_box_min_y = -0.7, geo_box_min_z = 0, geo_box_max_x = 0.53, geo_box_max_y = 0.7, geo_box_max_z = 1.3;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd;
UPDATE _i569_cmd SET id = 950091, model_path = 'World\\Generic\\Dwarf\\Passive Doodads\\PowderKegs\\PowderKegFused.mdx', collision_width = 0.35, collision_height = 1,
  geo_box_min_x = -0.31, geo_box_min_y = -0.36, geo_box_min_z = 0, geo_box_max_x = 0.31, geo_box_max_y = 0.35, geo_box_max_z = 0.97;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd;
DROP TEMPORARY TABLE _i569_cmd;

-- Cookie's dishes (all difficulties); the boxes are those of the same models in gameobjectdisplayinfo (566, 564, 563).
DELETE FROM creaturemodeldata WHERE id BETWEEN 950092 AND 950094;
CREATE TEMPORARY TABLE _i569_cmd2 SELECT * FROM creaturemodeldata WHERE id = 2884;
UPDATE _i569_cmd2 SET id = 950092, model_path = 'World\\Generic\\Human\\Passive Doodads\\Food\\RoastBoarPlatter_nocollision.mdx', collision_width = 0.9, collision_height = 1.25,
  geo_box_min_x = -1.12, geo_box_min_y = -1.66, geo_box_min_z = 0, geo_box_max_x = 1.01, geo_box_max_y = 1.28, geo_box_max_z = 1.25;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd2;
UPDATE _i569_cmd2 SET id = 950093, model_path = 'World\\Generic\\Human\\Passive Doodads\\Food\\Zep_FishPlatter.mdx', collision_width = 0.7, collision_height = 0.5,
  geo_box_min_x = -0.75, geo_box_min_y = -0.97, geo_box_min_z = 0, geo_box_max_x = 0.75, geo_box_max_y = 0.97, geo_box_max_z = 0.36;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd2;
UPDATE _i569_cmd2 SET id = 950094, model_path = 'World\\Generic\\Human\\Passive Doodads\\Food\\GoldFruitBowl01.mdx', collision_width = 0.55, collision_height = 0.55,
  geo_box_min_x = -0.54, geo_box_min_y = -0.66, geo_box_min_z = -0.11, geo_box_max_x = 0.59, geo_box_max_y = 0.64, geo_box_max_z = 0.52;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd2;
DROP TEMPORARY TABLE _i569_cmd2;

-- Cookie's Rotten Ingredients (Mythic): the HD meat pile with its flies, green (Zep_RottenMeat, model_transforms.json).
DELETE FROM creaturemodeldata WHERE id = 950095;
CREATE TEMPORARY TABLE _i569_cmd3 SELECT * FROM creaturemodeldata WHERE id = 2884;
UPDATE _i569_cmd3 SET id = 950095, model_path = 'World\\Generic\\Human\\Passive Doodads\\Meat\\Zep_RottenMeat.mdx', collision_width = 0.8, collision_height = 1.25,
  geo_box_min_x = -1.16, geo_box_min_y = -1.04, geo_box_min_z = -0.02, geo_box_max_x = 0.76, geo_box_max_y = 0.79, geo_box_max_z = 1.25;
INSERT INTO creaturemodeldata SELECT * FROM _i569_cmd3;
DROP TEMPORARY TABLE _i569_cmd3;
