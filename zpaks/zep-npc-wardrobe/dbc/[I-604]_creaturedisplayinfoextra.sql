-- [I-604] stock character displays that have no bake in stock either: the client sets no body texture for them.
-- Bakes: zep wardrobe extra-bake 10565 10566 11812 16377 19387

-- Rows with an empty bake name: Male Ghost (display 15331), Female Ghost (15332), blood elf woman (17116)
UPDATE `creaturedisplayinfoextra` SET `texture` = 'CreatureDisplayExtra-10565_HD.blp' WHERE `id` = 10565;
UPDATE `creaturedisplayinfoextra` SET `texture` = 'CreatureDisplayExtra-10566_HD.blp' WHERE `id` = 10566;
UPDATE `creaturedisplayinfoextra` SET `texture` = 'CreatureDisplayExtra-11812_HD.blp' WHERE `id` = 11812;
-- Ironforge Brigade Mortarman (15444): same face and clothes as row 6945, so its bake
UPDATE `creaturedisplayinfoextra` SET `texture` = 'CreatureDisplayExtra-06945_HD.blp' WHERE `id` = 10614;

-- Rows stock names but does not have
-- Scarlet Footman, woman (23886): the clothes of the man, row 16375
DELETE FROM `creaturedisplayinfoextra` WHERE `id` = 16377;
INSERT INTO `creaturedisplayinfoextra` SET
  `id` = 16377,
  `race` = 1,
  `gender` = 1,
  `skin_color` = 0,
  `face_type` = 0,
  `hair_style` = 0,
  `hair_color` = 0,
  `facial_hair` = 0,
  `helm_id` = 24045,
  `shoulders_id` = 21574,
  `shirt_id` = 14881,
  `chest_id` = 49630,
  `belt_id` = 13378,
  `legs_id` = 21197,
  `boots_id` = 43282,
  `wrists_id` = 0,
  `gloves_id` = 21716,
  `tabard_id` = 15817,
  `cape_id` = 0,
  `can_equip` = 0,
  `texture` = 'CreatureDisplayExtra-16377_HD.blp';
-- Dwarf man of the 19387-19390 set (29323): the clothes of the human man, row 19388
DELETE FROM `creaturedisplayinfoextra` WHERE `id` = 19387;
INSERT INTO `creaturedisplayinfoextra` SET
  `id` = 19387,
  `race` = 3,
  `gender` = 0,
  `skin_color` = 2,
  `face_type` = 2,
  `hair_style` = 1,
  `hair_color` = 4,
  `facial_hair` = 4,
  `helm_id` = 0,
  `shoulders_id` = 0,
  `shirt_id` = 0,
  `chest_id` = 54368,
  `belt_id` = 48099,
  `legs_id` = 24871,
  `boots_id` = 54369,
  `wrists_id` = 0,
  `gloves_id` = 0,
  `tabard_id` = 0,
  `cape_id` = 0,
  `can_equip` = 0,
  `texture` = 'CreatureDisplayExtra-19387_HD.blp';
