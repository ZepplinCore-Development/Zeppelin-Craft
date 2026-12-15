-- I-499, quest 14293 "Save Krennan Aranas": rider action bar for King Greymane's Horse
-- (OverrideSpellData 494, mnemonic = the horse's Vehicle.dbc id; free in stock 3.3.5a).
-- Applied to the RIDER by aura 900951 (dbc/[I-499]_spell.sql) from the horse's SmartAI.
-- Why not the vehicle's own bar: seat 5548 is uncontrolled, so (1) the client only shows
-- a vehicle's SMSG_PET_SPELLS bar while PLAYER_FARSIGHT is the vehicle, which AC sets only
-- for CAN_CONTROL seats, and (2) even with the bar shown the client sends its button as
-- CMSG_PET_ACTION, which AC rejects ("does not belong to player") for a vehicle the player
-- does not charm. The override bar is the ACI-311 cyclone mechanism: the player casts
-- 68219 himself (CMSG_CAST_SPELL; aura 293 temp-learns it). flags 1 = cyclone row 508.
DELETE FROM overridespelldata WHERE id = 494;
INSERT INTO overridespelldata SET
  id = 494,
  spellid_1 = 68219,
  spellid_2 = 0,
  spellid_3 = 0,
  spellid_4 = 0,
  spellid_5 = 0,
  spellid_6 = 0,
  spellid_7 = 0,
  spellid_8 = 0,
  spellid_9 = 0,
  spellid_10 = 0,
  flags = 1;

-- I-499, quest 14212 "Sacrifices": rider bar for Crowley's Horse 35231 (OverrideSpellData
-- 463 = the horse's Vehicle.dbc id; free in stock 3.3.5a). Seat 5106 is uncontrolled, so
-- the same reasons as row 494 apply. Applied to the rider by aura 900954 from the horse's
-- SmartAI (zz_[I-499]_sacrifices.sql): the player casts 67063 Throw Torch himself.
DELETE FROM overridespelldata WHERE id = 463;
INSERT INTO overridespelldata SET
  id = 463,
  spellid_1 = 67063,
  spellid_2 = 0,
  spellid_3 = 0,
  spellid_4 = 0,
  spellid_5 = 0,
  spellid_6 = 0,
  spellid_7 = 0,
  spellid_8 = 0,
  spellid_9 = 0,
  spellid_10 = 0,
  flags = 1;
