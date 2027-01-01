-- ZepTerrain.lua  (F-196 terrain-swap driver) ------------------------------------------------
-- Server-pushed WarcraftXL terrain-phase swap, synced to the player's zone phase (Lost Isles 4720,
-- Gilneas 4714 / ACI-562).
--
-- WHY server-side: 3.3.5a clients have NO "is quest completed" Lua API, so a client addon
-- cannot know the terrain state. The server does: F-194's PhaseMgr sets m_phaseMask from quest
-- state. We read it (GetPhaseMask) and push the matching child-map dir to the client, which
-- drives WarcraftXL_SetTerrainPhase via the ZepTerrainRecv addon (PATCH-A).
--
-- DEPLOY (Unraid worldserver):
--   copy this file to   <ALE.ScriptPath>/ZepTerrain/ZepTerrain.lua
--     (ALE.ScriptPath = /azerothcore/bin/lua_scripts, per Configs/modules/mod_ale.conf)
--   then:  .reload ALE      (or restart the worldserver)
-----------------------------------------------------------------------------------------------

local CLEAR    = "-"      -- sentinel: restore base (avoids an empty-body addon message)
local POLL_MS  = 2000     -- safety net; see "WHY POLL" below
local RELOGIN_POLLS = 4   -- forced re-push ~8s after login; see "LOGIN RACE" below
local DEBUG    = true     -- log every swap to Server.log. Set false once the driver is proven.

-- ---------------------------------------------------------------------------------------------
-- GENERATED BLOCK - do not hand-edit. Produced by `zep world terrain swap-driver` from
-- acore_world.phase_definitions of every zone in cli/data/terrain_swaps.json: per zone, every
-- definition row in entry order as { phasemask, child dir or false (= base terrain) }.
-- Regenerate after any change to the phase rows.
--
-- resolve() below picks the terrain exactly like core TerrainSwapInfo::Resolve (PhaseMgr.cpp,
-- I-385), so client and server agree: exact match on the whole mask; else a mask with bit 1 is
-- base; else the swap every overlapping rule agrees on. Exact match alone is not enough: Gilneas
-- has OR rows (flags 0), e.g. 8 | 16 = 24 during the Koroth event.
-- ---------------------------------------------------------------------------------------------
-- >>> BEGIN GENERATED TERRAIN MAP
local TERRAIN = {
    [4714] = {   -- Gilneas (Duskhaven flood, ACI-562)
        { 4096  , false },
        { 1     , false },
        { 4     , "GilneasPhase1" },
        { 8     , "GilneasPhase2" },
        { 1024  , "GilneasPhase2" },
        { 2048  , "GilneasPhase2" },
        { 2     , false },
        { 2     , false },
        { 16    , "GilneasPhase2" },
        { 4194304, "GilneasPhase2" },
        { 0     , false },
        { 6     , "GilneasPhase1" },
        { 10    , "GilneasPhase2" },
        { 18    , "GilneasPhase2" },
        { 26    , "GilneasPhase2" },
        { 1026  , "GilneasPhase2" },
        { 2050  , "GilneasPhase2" },
        { 4196354, "GilneasPhase2" },
    },
    [4720] = {   -- Lost Isles
        { 2     , false },
        { 4     , false },
        { 4     , false },
        { 4     , false },
        { 2048  , "LostIslesPhase2" },
        { 2048  , "LostIslesPhase2" },
        { 4096  , "LostIslesPhase2" },
        { 8192  , "LostIslesPhase2" },
        { 8192  , "LostIslesPhase2" },
        { 8192  , "LostIslesPhase2" },
        { 32768 , "LostIslesPhase1" },
        { 32768 , "LostIslesPhase1" },
        { 16384 , "LostIslesPhase1" },
        { 16392 , "LostIslesPhase1" },
        { 32776 , "LostIslesPhase1" },
        { 32776 , "LostIslesPhase1" },
        { 32808 , "LostIslesPhase1" },
        { 1024  , "LostIslesPhase1" },
    },
}
-- <<< END GENERATED TERRAIN MAP

local last    = {}   -- guidLow -> last dir sent. Each swap re-streams the map, so never resend.
local recheck = {}   -- guidLow -> polls remaining before a forced re-push (login race, below)

-- a AND b for non-negative integers (no bit library assumed in the ALE Lua build).
local function band(a, b)
    local r, v = 0, 1
    while a > 0 and b > 0 do
        if a % 2 == 1 and b % 2 == 1 then r = r + v end
        a, b, v = math.floor(a / 2), math.floor(b / 2), v * 2
    end
    return r
end

local function resolve(rules, mask)
    for _, r in ipairs(rules) do
        if r[1] == mask then return r[2] end
    end
    if mask % 2 == 1 then return false end
    local found, any = false, false
    for _, r in ipairs(rules) do
        if band(r[1], mask) ~= 0 then
            if any and r[2] ~= found then return false end
            found, any = r[2], true
        end
    end
    return found
end

local function terrainFor(player)
    local rules = TERRAIN[player:GetZoneId()]
    if not rules then return CLEAR end
    return resolve(rules, player:GetPhaseMask()) or CLEAR
end

local function push(player)
    if not player then return end
    local guid = player:GetGUIDLow()
    local dir  = terrainFor(player)
    -- An unseeded guid means CLEAR, never "unknown". ON_UPDATE_ZONE (27) fires inside
    -- SendInitialPacketsAfterAddToMap (CharacterHandler.cpp:908), ~200 lines BEFORE
    -- OnPlayerLogin (:1114) seeds `last`, so on every login this ran with last[guid] = nil,
    -- read it as a CHANGE to CLEAR and whispered "-" to a player who was nowhere near the
    -- Lost Isles. The client had just reset `applied` on PLAYER_ENTERING_WORLD, so it was
    -- not deduped there either: WarcraftXL_ClearTerrainPhase() re-streamed the map the
    -- instant the player materialised and dropped them through the ground.
    if (last[guid] or CLEAR) == dir then last[guid] = dir; return end
    last[guid] = dir
    -- 7 = CHAT_MSG_WHISPER, sent to self. WHISPER is the safe distribution for addon messages;
    -- never GUILD (Warden claims CHAT_MSG_GUILD + LANG_ADDON and eats the message).
    player:SendAddonMessage("ZTP", dir, 7, player)
    if DEBUG then
        PrintInfo(string.format("ZepTerrain: %s zone=%d phasemask=%d -> %s",
            player:GetName(), player:GetZoneId(), player:GetPhaseMask(), dir))
    end
end

-- Event IDs (mod-ale Hooks.h): 3 ON_LOGIN, 4 ON_LOGOUT, 27 ON_UPDATE_ZONE,
-- 38 ON_QUEST_ABANDON, 54 ON_COMPLETE_QUEST, 63 ON_QUEST_ACCEPT.
RegisterPlayerEvent(3, function(_, p)
    local guid = p:GetGUIDLow()
    -- Seed as CLEAR, not nil. A fresh guid with `nil` makes the first push believe it is a
    -- CHANGE to CLEAR, so every player logging in ANYWHERE on the server got a spurious
    -- ClearTerrainPhase() (seen in Server.log as "Chat zone=6170 phasemask=1 -> -"). Seeding
    -- CLEAR means out-of-zone players send nothing at all, which is the correct baseline.
    last[guid] = CLEAR
    push(p)
    -- LOGIN RACE: ON_LOGIN can fire before ZepTerrainRecv has loaded, so this first push may be
    -- dropped with no way to notice. Schedule a forced re-push a few polls later. The addon
    -- dedupes on its side, so the retry is free when the first push did land.
    recheck[guid] = RELOGIN_POLLS
end)
RegisterPlayerEvent(4,  function(_, p) local g = p:GetGUIDLow(); last[g] = nil; recheck[g] = nil end)
RegisterPlayerEvent(27, function(_, p) push(p) end)
RegisterPlayerEvent(38, function(_, p) push(p) end)
RegisterPlayerEvent(54, function(_, p) push(p) end)
RegisterPlayerEvent(63, function(_, p) push(p) end)

-- WHY POLL: most Lost Isles phase conditions are type 8 QUEST_REWARDED, and mod-ale has NO
-- player-level quest-reward hook (only CREATURE_EVENT_ON_QUEST_REWARD = 34 and the gameobject
-- equivalent, which fire on the questgiver). So a turn-in can flip the phasemask with no player
-- event to observe it. PhaseMgr also recalculates on its own schedule, so an event can fire
-- before the mask has actually moved. The poll closes both gaps; `last` makes it a no-op unless
-- the mask really changed.
CreateLuaEvent(function()
    local players = GetPlayersInWorld()
    if not players then return end
    for _, p in pairs(players) do
        if p then
            local guid = p:GetGUIDLow()
            local n = recheck[guid]
            if n then
                if n <= 1 then
                    recheck[guid] = nil
                    last[guid] = CLEAR      -- force the re-push (CLEAR, not nil - see ON_LOGIN)
                else
                    recheck[guid] = n - 1
                end
            end
            if TERRAIN[p:GetZoneId()] then
                push(p)
            elseif last[guid] and last[guid] ~= CLEAR then
                push(p)                     -- left the zone: clear the overlay once
            end
        end
    end
end, POLL_MS, 0)   -- repeats 0 = infinite

do
    local z, n = 0, 0
    for _, rules in pairs(TERRAIN) do z = z + 1; n = n + #rules end
    PrintInfo(string.format(
        "ZepTerrain: loaded - %d zone(s), %d phase rules, poll %dms, debug=%s",
        z, n, POLL_MS, tostring(DEBUG)))
end
