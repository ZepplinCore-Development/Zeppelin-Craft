-- ============================================================================
-- ACI-594 14368 Save the Children! - the child speaks at once, then leaves
-- ============================================================================
-- Generated SmartAI (zz_[AUTO,F-242]_65_smart_scripts.sql): spellclick (73) on Cynthia 36287 /
-- Ashley 36288 / James 36289 -> actionlist 36287xx: row 0 clears npcflag, row 1 waits 3 s and
-- then says line 0, row 2 gives the kill credit, row 4 despawns 2 s (James 3 s) later.
-- The 3 s wait sat before the line, so nothing happened for 3 s after the click.
-- Now: the line plays on the click (row 1 0 ms) and the child despawns 3.5 s after it (row 4).
-- Overrides generated rows of creatures the port owns: this file sorts after [AUTO,F-242].
-- ============================================================================

UPDATE smart_scripts SET event_param1 = 0, event_param2 = 0
WHERE entryorguid IN (3628700, 3628800, 3628900) AND source_type = 9 AND id = 1;

UPDATE smart_scripts SET event_param1 = 3500, event_param2 = 3500, action_param1 = 0
WHERE entryorguid IN (3628700, 3628800, 3628900) AND source_type = 9 AND id = 4;
