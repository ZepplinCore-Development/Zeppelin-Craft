-- ACI-653: grey-white turtle shell shield for Chalkback's Shell (item 86339).
-- Model and sound of the stock turtle shell shield (display 22805, Worn Turtle Shell Shield 6447); its green icon and
-- texture recoloured to chalk grey by zpaks/zep-models/model_transforms.json.
DELETE FROM `itemdisplayinfo` WHERE `id` = 204000;
INSERT INTO `itemdisplayinfo` SET
  `id` = 204000,
  `left_model` = 'Shield_Horde_A_04.mdx',
  `right_model` = '',
  `left_model_texture` = 'Shield_Horde_A_04Grey',
  `right_model_texture` = '',
  `icon_1` = 'INV_Shield_21_Grey',
  `icon_2` = '',
  `group_sound_index` = 9,
  `upper_arm_texture` = '',
  `lower_arm_texture` = '',
  `hands_texture` = '',
  `upper_torso_texture` = '',
  `lower_torso_texture` = '',
  `upper_leg_texture` = '',
  `lower_leg_texture` = '',
  `foot_texture` = '';
