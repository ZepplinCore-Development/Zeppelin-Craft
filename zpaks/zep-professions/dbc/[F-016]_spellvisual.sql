-- [F-016] zep-professions: Warbanner cast visual
-- Precast 545 = silent work animation for the 3 s plant; cast / impact / state = Heroism (visual 7922)
DELETE FROM `spellvisual` WHERE `id` = 90210;
INSERT INTO `spellvisual` SET
    `id` = 90210,
    `precast_kit` = 545,
    `cast_kit` = 6896,
    `impact_kit` = 6897,
    `state_kit` = 6895,
    `missile_dest_attachment` = 1,
    `missile_attachment` = 4294967295;
