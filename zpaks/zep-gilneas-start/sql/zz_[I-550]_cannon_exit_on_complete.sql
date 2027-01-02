-- ACI-550, quest 14218 "By Blood and Ash": the 80th Bloodfang Stalker puts the player out of the Rebel Cannon 35317.
-- The row sits on the quest giver Tobias Mistmantle 35618 (13000783, within 60 yd of every cannon), not on the
-- cannon: a boarded cannon runs PossessedAI (Unit::UpdateCharmAI), so its own SmartAI gets no events.
-- Event 112 = SMART_EVENT_QUEST_COMPLETED (Zeppelin core: creatures within 150 yd of the completing player),
-- action 203 = EXIT_VEHICLE, target 7 = the completing player only. Does nothing for a player on foot.
-- Rows 0-1 belong to zz_[AUTO,F-242]_65_smart_scripts.sql.
DELETE FROM smart_scripts WHERE source_type = 0 AND entryorguid = 35618 AND id = 2;
INSERT INTO smart_scripts SET
  entryorguid = 35618,
  source_type = 0,
  id = 2,
  link = 0,
  event_type = 112,
  event_phase_mask = 0,
  event_chance = 100,
  event_flags = 0,
  event_param1 = 14218,
  event_param2 = 0,
  action_type = 203,
  target_type = 7,
  comment = 'Tobias Mistmantle - By Blood and Ash objectives done -> the player leaves the Rebel Cannon';
