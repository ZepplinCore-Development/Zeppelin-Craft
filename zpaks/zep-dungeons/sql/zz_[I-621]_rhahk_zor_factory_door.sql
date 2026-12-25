-- ACI-621 Deadmines, Rhahk'Zor (644): the Factory Door stays open after his death on every difficulty.
-- Stock rows 2 + 3 were Normal only (event_flags 514 = 0x200 WHILE_CHARMED | 0x002 Normal), so on
-- Heroic and Mythic the door was never set ACTIVATED and instance data 0 stayed 0: the lever behind
-- the door could shut it for good. 512 = all difficulties.
-- Row 5 (zz_[I-569]_rhahk_zor_shift_whistle.sql) must stay: row 2 toggles the door, so it shuts one
-- that the Shift Whistle has open; row 5 runs after it and opens it again.

UPDATE smart_scripts SET
  event_flags = 512,
  comment = 'Rhahk Zor - On Just Died - Activate Gameobject'
WHERE entryorguid = 644 AND source_type = 0 AND id = 2;

UPDATE smart_scripts SET
  event_flags = 512,
  comment = 'Rhahk Zor - On Just Died - Set Instance Data 0 to 3'
WHERE entryorguid = 644 AND source_type = 0 AND id = 3;
