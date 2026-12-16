-- ACI-537: Gilnean Crow 50260 never seen at its spawns.
-- Donor SAI (OOC_LOS, not-hostile, 10 yd -> action list 5026000: random fly 100 yd, despawn after 5 s)
-- is meant to make the flock take off when a player walks up. The donor row has no PlayerOnly field,
-- so it ported as event_param5 = 0 and any non-hostile unit triggers it - including the crow's own
-- flock mates 1-5 yd away. AC forces a relocation notify on every respawn (Creature::Respawn,
-- m_last_notify_position = -5000), so each respawned crow sees its neighbours, flies off and despawns
-- again for 300 s: after the first take-off of a boot the flocks never come back
-- (characters.creature_respawn showed every flock re-despawning seconds after each respawn).
-- PlayerOnly = 1: only a player sets them off, as on retail.
UPDATE smart_scripts SET event_param5 = 1
WHERE entryorguid = 50260 AND source_type = 0 AND id = 0 AND event_type = 10;
