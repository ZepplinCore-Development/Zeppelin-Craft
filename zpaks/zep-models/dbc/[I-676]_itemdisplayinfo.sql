-- ACI-676: red Tier 2 look-alike priest shoulder (Chancellor Bloodleaf 22012; on no item).
-- The HD shoulder model draws crystals, runes and smoke in cyan from a fixed texture, whatever the item's
-- colour. This row uses its own copy of the model with an orange glow (model_transforms.json).
UPDATE `itemdisplayinfo` SET
  `left_model` = 'LShoulder_Robe_RaidPriest_B_01Red.mdx',
  `right_model` = 'RShoulder_Robe_RaidPriest_B_01Red.mdx'
WHERE `id` = 43628;
