-- I-280: the hearthstone around Volcanoth's Lair (quests 24958 and 25023).
--
-- Handing in 24958 "Volcanoth!" casts 74103 (RewardSpell, from the generator), which binds
-- the player inside Volcanoth's Lair. The lair has no walk-out, so without a second bind a
-- player who has already escaped would hearth back into it and be stuck. The donor client
-- carries the other half: 73135 "Old Friends: Quest Accept & Bind", bound to Warchief's
-- Lookout (TDB 4.3.4 spell_target_position), cast by C++ when 25023 "Old Friends" is accepted.
-- SourceSpellID does that here: the core casts it on the player on accept (QuestHandler.cpp).
UPDATE quest_template_addon SET SourceSpellID = 73135 WHERE ID = 25023;
