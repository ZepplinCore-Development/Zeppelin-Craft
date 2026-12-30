-- ACI-569: displays of Mr. Smite's kegs: 900790 keg of rum, 900791 keg of powder (models 950090, 950091).
DELETE FROM creaturedisplayinfo WHERE id IN (900790, 900791);
CREATE TEMPORARY TABLE _i569_cdi SELECT * FROM creaturedisplayinfo WHERE id = 26252;
UPDATE _i569_cdi SET id = 900790, model_id = 950090, creature_model_scale = 1;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi;
UPDATE _i569_cdi SET id = 900791, model_id = 950091;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi;
DROP TEMPORARY TABLE _i569_cdi;

-- Cookie's dishes: 900792 roast boar, 900793 fish platter, 900794 fruit bowl (models 950092-950094).
DELETE FROM creaturedisplayinfo WHERE id BETWEEN 900792 AND 900794;
CREATE TEMPORARY TABLE _i569_cdi2 SELECT * FROM creaturedisplayinfo WHERE id = 26252;
UPDATE _i569_cdi2 SET id = 900792, model_id = 950092, creature_model_scale = 1;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi2;
UPDATE _i569_cdi2 SET id = 900793, model_id = 950093;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi2;
UPDATE _i569_cdi2 SET id = 900794, model_id = 950094;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi2;
DROP TEMPORARY TABLE _i569_cdi2;

-- Cookie's Rotten Ingredients (Mythic): 900795 the heap (model 950095), 900796 the galley rat = stock rat 16143 at 3 x.
DELETE FROM creaturedisplayinfo WHERE id IN (900795, 900796);
CREATE TEMPORARY TABLE _i569_cdi3 SELECT * FROM creaturedisplayinfo WHERE id = 26252;
UPDATE _i569_cdi3 SET id = 900795, model_id = 950095, creature_model_scale = 1;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi3;
DROP TEMPORARY TABLE _i569_cdi3;
CREATE TEMPORARY TABLE _i569_cdi4 SELECT * FROM creaturedisplayinfo WHERE id = 16143;
UPDATE _i569_cdi4 SET id = 900796, creature_model_scale = 3;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi4;
DROP TEMPORARY TABLE _i569_cdi4;
