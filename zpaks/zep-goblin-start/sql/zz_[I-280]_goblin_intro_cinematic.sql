-- ACI-280: goblin new-character intro = FlyByGoblin (CinematicSequences 172, camera 288).
-- The server picks the intro from ChrRaces, and AC's world table chrraces_dbc overrides the
-- server DBC row by row: mod-worgoblin's workflow chrraces_dbc.sql leaves race 9 on 141
-- (FlyByTauren), so new goblins got the Mulgore fly-by. Same trap as ACI-499 (worgen, 170).
UPDATE chrraces_dbc SET CinematicSequenceID = 172 WHERE ID = 9;
