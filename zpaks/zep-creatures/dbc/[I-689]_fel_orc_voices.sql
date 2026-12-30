-- ACI-689: fel orc NPCs speak when clicked.
-- Two stock orc male voices with a curated line list. Left out on purpose: "For the Horde",
-- "Lok'tar", every "honor" and "victory" line, and "Speak, friend".
-- The client plays these only on NPCs that are not hostile to the player.
-- NPCSounds: entry 1 = greeting (first five clicks), 2 = farewell, 3 = annoyed.

DELETE FROM soundentries WHERE id BETWEEN 138101 AND 138106;

-- Warrior voice (OrcMaleGuardNPC): Throm-ka / Zug zug / What do you need? / Blood and thunder! / What are you looking for?
INSERT INTO soundentries SET
  id = 138101, sound_type = 17, name = 'ZepFelOrcWarriorGreetings',
  file_1 = 'OrcMaleGuardNPCGreeting03.wav', file_2 = 'OrcMaleGuardNPCGreeting04.wav', file_3 = 'OrcMaleGuardNPCGreeting05.wav',
  file_4 = 'OrcMaleGuardNPCGreeting06.wav', file_5 = 'OrcMaleGuardNPCVendor01.wav',
  frequency_1 = 1, frequency_2 = 1, frequency_3 = 1, frequency_4 = 1, frequency_5 = 1,
  base_dir = 'Sound\\Creature\\OrcMaleGuardNPC', volume = 1, flags = 0, min_distance = 8, distance_cutoff = 45, eax_def = 0, advanced_id = 0;
-- Dabu / Strength
INSERT INTO soundentries SET
  id = 138102, sound_type = 17, name = 'ZepFelOrcWarriorFarewells',
  file_1 = 'OrcMaleGuardNPCFarewell01.wav', file_2 = 'OrcMaleGuardNPCFarewell04.wav',
  frequency_1 = 1, frequency_2 = 1,
  base_dir = 'Sound\\Creature\\OrcMaleGuardNPC', volume = 1, flags = 0, min_distance = 8, distance_cutoff = 45, eax_def = 0, advanced_id = 0;
-- Are you challenging me? / That's not funny! / Back off, whelp. / Will you stop touching me?!
INSERT INTO soundentries SET
  id = 138103, sound_type = 17, name = 'ZepFelOrcWarriorPissed',
  file_1 = 'OrcMaleGuardNPCPissed01.wav', file_2 = 'OrcMaleGuardNPCPissed02.wav', file_3 = 'OrcMaleGuardNPCPissed04.wav',
  file_4 = 'OrcMaleGuardNPCPissed05.wav',
  frequency_1 = 1, frequency_2 = 1, frequency_3 = 1, frequency_4 = 1,
  base_dir = 'Sound\\Creature\\OrcMaleGuardNPC', volume = 1, flags = 0, min_distance = 8, distance_cutoff = 45, eax_def = 0, advanced_id = 0;

-- Shady voice (OrcMaleShadyNPC): Mok'ra / Throm-ka / Speak! / Zug zug / Blood and thunder! / What are you looking for?
INSERT INTO soundentries SET
  id = 138104, sound_type = 17, name = 'ZepFelOrcShadyGreetings',
  file_1 = 'OrcMaleShadyNPCGreeting01.wav', file_2 = 'OrcMaleShadyNPCGreeting03.wav', file_3 = 'OrcMaleShadyNPCGreeting04.wav',
  file_4 = 'OrcMaleShadyNPCGreeting05.wav', file_5 = 'OrcMaleShadyNPCGreeting06.wav', file_6 = 'OrcMaleShadyNPCVendor01.wav',
  frequency_1 = 1, frequency_2 = 1, frequency_3 = 1, frequency_4 = 1, frequency_5 = 1, frequency_6 = 1,
  base_dir = 'Sound\\Creature\\OrcMaleShadyNPC', volume = 1, flags = 0, min_distance = 8, distance_cutoff = 45, eax_def = 0, advanced_id = 0;
-- Dabu / Farewell / Strength
INSERT INTO soundentries SET
  id = 138105, sound_type = 17, name = 'ZepFelOrcShadyFarewells',
  file_1 = 'OrcMaleShadyNPCFarewell01.wav', file_2 = 'OrcMaleShadyNPCFarewell02.wav', file_3 = 'OrcMaleShadyNPCFarewell05.wav',
  frequency_1 = 1, frequency_2 = 1, frequency_3 = 1,
  base_dir = 'Sound\\Creature\\OrcMaleShadyNPC', volume = 1, flags = 0, min_distance = 8, distance_cutoff = 45, eax_def = 0, advanced_id = 0;
-- Are you challenging me? / Back off, whelp!
INSERT INTO soundentries SET
  id = 138106, sound_type = 17, name = 'ZepFelOrcShadyPissed',
  file_1 = 'OrcMaleShadyNPCPissed01.wav', file_2 = 'OrcMaleShadyNPCPissed03.wav',
  frequency_1 = 1, frequency_2 = 1,
  base_dir = 'Sound\\Creature\\OrcMaleShadyNPC', volume = 1, flags = 0, min_distance = 8, distance_cutoff = 45, eax_def = 0, advanced_id = 0;

DELETE FROM npcsounds WHERE id IN (1001, 1002);
INSERT INTO npcsounds (id, sound_entry_1, sound_entry_2, sound_entry_3, sound_entry_4) VALUES
  (1001, 138101, 138102, 138103, 0),
  (1002, 138104, 138105, 138106, 0);

-- Every silent display on the FelOrcMale model, plus Mudlump (21403), Murg (21421) and
-- the second Dragonmaw Wind Reaver look (21546) on the orc models.
-- Shady voice: shamans 20499/20500, Horus, Gug, Rumpus, Ronag, Hurlunk, Murg. Everyone else: warrior voice.
-- The two peon displays (20890, 20891) keep their stock peon voice.
UPDATE creaturedisplayinfo
SET npc_sound_id = IF(id IN (20499, 20500, 21278, 21279, 21280, 21299, 21375, 21376, 21421), 1002, 1001)
WHERE (model_id = 2299 AND npc_sound_id IN (0, 1001, 1002)) OR id IN (21403, 21421, 21546);
