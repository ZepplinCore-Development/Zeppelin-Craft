-- ACI-569: displays of Mr. Smite's kegs: 900790 keg of rum, 900791 keg of powder (models 950090, 950091).
DELETE FROM creaturedisplayinfo WHERE id IN (900790, 900791);
CREATE TEMPORARY TABLE _i569_cdi SELECT * FROM creaturedisplayinfo WHERE id = 26252;
UPDATE _i569_cdi SET id = 900790, model_id = 950090, creature_model_scale = 1;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi;
UPDATE _i569_cdi SET id = 900791, model_id = 950091;
INSERT INTO creaturedisplayinfo SELECT * FROM _i569_cdi;
DROP TEMPORARY TABLE _i569_cdi;
