-- ACI-499: 72870 Worgen Bite (Josiah Avery bites the player when 14159 The Rebel Lord's Arsenal is turned in,
-- 35370 SAI) is an infinite aura with AURA_INTERRUPT_FLAG_CHANGE_MAP: any teleport or map change strips it and
-- nothing put it back, so the debuff vanished mid-chain. Cata keeps it until 14222 Last Stand turns the
-- character worgen. spell_area holds it in Gilneas City (4755) and Gilneas (4714) from 14159 rewarded (64)
-- until 14222 is rewarded (quest_end_status 11 = still none / incomplete / complete).
DELETE FROM spell_area WHERE spell = 72870 AND area IN (4755, 4714);
INSERT INTO spell_area (spell, area, quest_start, quest_end, aura_spell, racemask, gender, autocast, quest_start_status, quest_end_status) VALUES
  (72870, 4755, 14159, 14222, 0, 0, 2, 1, 64, 11),
  (72870, 4714, 14159, 14222, 0, 0, 2, 1, 64, 11);
