-- ACI-495: UnitBloodLevels row 5 -> UnitBlood 5 (purple) at violence levels 1 and 2,
-- none at level 0 (same shape as the stock green/black rows 2/3).
-- Client: CreatureDisplayInfo.blood_id, else CreatureModelData.blood_id, picks this row;
-- violence_level[ViolenceGetLevel()] picks the UnitBlood row.

DELETE FROM unitbloodlevels WHERE id = 5;
INSERT INTO unitbloodlevels SET
    id = 5,
    violence_level_1 = 0,
    violence_level_2 = 5,
    violence_level_3 = 5;
