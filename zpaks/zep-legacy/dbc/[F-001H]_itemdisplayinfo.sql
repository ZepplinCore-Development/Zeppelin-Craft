-- F-001H: item icons: drills, screwdrivers (unused)
DELETE FROM itemdisplayinfo WHERE id IN (154871, 154872, 154873, 154874, 154875, 154876, 154877);
INSERT INTO itemdisplayinfo (id, left_model, right_model, left_model_texture, right_model_texture, icon_1, icon_2, geoset_group_1, geoset_group_2, geoset_group_3, flags, spell_visual_id, group_sound_index, helmet_geoset_male, helmet_geoset_female, upper_arm_texture, lower_arm_texture, hands_texture, upper_torso_texture, lower_torso_texture, upper_leg_texture, lower_leg_texture, foot_texture, item_visual, particle_colour_id) VALUES
(154871, '', '', '', '', 'AO_EngineerDrill_DOMINANT_RED', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0),
(154872, '', '', '', '', 'AO_EngineerDrill_DOMINANT_YELLOW', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0),
(154873, '', '', '', '', 'AO_EngineerDrill_DOMINANT_GREEN', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0),
(154874, '', '', '', '', 'AO_EngineerDrill_DOMINANT_MINT', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0),
(154875, '', '', '', '', 'inv_misc_screwdriver_01_BASIC_RED', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0),
(154876, '', '', '', '', 'inv_misc_screwdriver_01_BASIC_GREEN', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0),
(154877, '', '', '', '', 'inv_misc_screwdriver_01_BASIC_MINT', '', 0, 0, 0, 0, 0, 0, 0, 0, '', '', '', '', '', '', '', '', 0, 0);
