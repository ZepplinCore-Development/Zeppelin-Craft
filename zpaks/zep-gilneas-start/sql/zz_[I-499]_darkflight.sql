-- ACI-499: Darkflight is learned when the character turns worgen, not at creation.
-- The auto-learn from the racial skill line is turned off in dbc/[I-499]_skilllineability.sql (client + server DBC)
-- and here in the world DB override: mod-worgoblin's data/sql skilllineability_dbc.sql ships row 21984 with
-- AcquireMethod 2, and that row shadows the DBC file on the server (found 2026-12-15: Darkflight still known before 14222).
UPDATE skilllineability_dbc SET AcquireMethod = 0 WHERE ID = 21984;

-- 1. 14222 Last Stand (the reward cutscene turns the character worgen) teaches it: 95759 Learn Darkflight.
UPDATE quest_template SET RewardSpell = 95759 WHERE ID = 14222;

-- 2. Worgen death knights start in Acherus and never see Gilneas: Darkflight at creation.
DELETE FROM playercreateinfo_spell_custom WHERE racemask = 2048 AND classmask = 32 AND Spell = 68992;
INSERT INTO playercreateinfo_spell_custom (racemask, classmask, Spell, Note) VALUES
  (2048, 32, 68992, 'Darkflight (worgen death knight, ACI-499)');
