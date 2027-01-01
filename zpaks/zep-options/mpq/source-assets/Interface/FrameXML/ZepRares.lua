-- ACF-244 rare zone event: a skull on the world map where each of the zone's live rares is right now.
-- Built-in UI loaded from ZepFrameXML.toc. Up to three rares are alive per zone (core ZepRares). The server whispers
-- their state as addon messages, prefix ZEPRARE, body
--   "<A|D|N> <zoneId> <entry> <spawnId> <x> <y> <name>"   (A alive, D dead - next one soon, N none; x/y world yards)
--   "L <zoneId> <entry>,<entry>,..."                      (ends a full answer: only these are alive, 0 = none)
-- One rare's line when it spawns or dies, a full answer on entering the zone and when we ask. We ask for it with the player command "zeprare" over
-- AzerothCore's addon command channel (no chat is ever shown) on world entry and every POLL seconds while the
-- player is in a rare zone, so a skull follows a rare that wanders.
-- A skull is green when this character has already handed in one of the rare's trophy quests (as the journal's tick,
-- ZepJournal.lua). The completed quests are asked for on login, when the map opens and when a quest window closes.
-- ZepRaresData.lua (generated from the rare plans) gives each rare zone's map file and world bounds, and
-- ZepRareQuests: each rare's trophy quests.

if ( not ZepRaresData ) then
	return;
end

local POLL = 30;
local ICON_SIZE = 24;
local SKULL = "Interface\\TargetingFrame\\UI-RaidTargetingIcon_8";

local live = {};                -- zone id -> { [entry] = { x, y, name } }: the rares that are alive
local questsDone = {};          -- quest id -> true: this character's rewarded quests (GetQuestsCompleted)

local function IsDone (entry)
	for _, q in ipairs(ZepRareQuests and ZepRareQuests[entry] or {}) do
		if ( questsDone[q] ) then
			return true;
		end
	end
	return false;
end

local function OnEnterSkull (self)
	-- WorldMapBlobFrame_OnUpdate hides WorldMapTooltip every frame the mouse is over no quest area, unless
	-- WorldMapPOIFrame.allowBlobTooltip is false - stock quest POI buttons switch it off while hovered, so do we.
	if ( WorldMapPOIFrame ) then
		WorldMapPOIFrame.allowBlobTooltip = false;
	end
	WorldMapTooltip:SetOwner(self, "ANCHOR_RIGHT");
	WorldMapTooltip:SetText(self.name or "Rare", 1, 0.5, 0);
	WorldMapTooltip:AddLine("Rare hunt: last seen here.", 1, 1, 1, true);
	if ( self.done ) then
		WorldMapTooltip:AddLine("Trophy already turned in.", 0.1, 1, 0.1, true);
	end
	WorldMapTooltip:Show();
end

local function OnLeaveSkull ()
	if ( WorldMapPOIFrame ) then
		WorldMapPOIFrame.allowBlobTooltip = true;
	end
	WorldMapTooltip:Hide();
end

local icons = {};
local function Icon (i)
	if ( not icons[i] ) then
		local icon = CreateFrame("Button", "ZepRaresMapIcon"..i, WorldMapButton);
		icon:SetWidth(ICON_SIZE);
		icon:SetHeight(ICON_SIZE);
		icon:SetFrameLevel(WorldMapButton:GetFrameLevel() + 3);
		icon.tex = icon:CreateTexture(nil, "OVERLAY");
		icon.tex:SetAllPoints(icon);
		icon.tex:SetTexture(SKULL);
		icon:SetScript("OnEnter", OnEnterSkull);
		icon:SetScript("OnLeave", OnLeaveSkull);
		icon:Hide();
		icons[i] = icon;
	end
	return icons[i];
end

-- Each rare keeps its own skull while it is alive: a redraw under the mouse must not turn it into another rare's.
local function IconFor (entry, taken)
	for i, icon in ipairs(icons) do
		if ( icon.entry == entry ) then
			return icon;
		end
	end
	local i = 1;
	while ( icons[i] and icons[i].entry and taken[icons[i].entry] ) do
		i = i + 1;
	end
	return Icon(i);
end

local function Draw ()
	local shown = {};           -- entry -> { rare, x, y }: what belongs on the map that is open
	local mapFile = GetMapInfo();
	for zoneId, rares in pairs(live) do
		local zone = ZepRaresData[zoneId];
		if ( mapFile and zone and zone.map == mapFile ) then
			for entry, rare in pairs(rares) do
				local x = (zone.left - rare.y) / (zone.left - zone.right);
				local y = (zone.top - rare.x) / (zone.top - zone.bottom);
				if ( x >= 0 and x <= 1 and y >= 0 and y <= 1 ) then
					shown[entry] = { rare = rare, x = x, y = y };
				end
			end
		end
	end
	for _, icon in ipairs(icons) do
		if ( icon.entry and not shown[icon.entry] ) then
			icon.entry = nil;
			icon:Hide();
		end
	end
	for entry, at in pairs(shown) do
		local icon = IconFor(entry, shown);
		icon.entry = entry;
		icon.name = at.rare.name;
		icon.done = IsDone(entry);
		if ( icon.done ) then
			icon.tex:SetVertexColor(0.1, 1, 0.1);
		else
			icon.tex:SetVertexColor(1, 1, 1);
		end
		icon:ClearAllPoints();
		icon:SetPoint("CENTER", WorldMapButton, "TOPLEFT", at.x * WorldMapButton:GetWidth(), -at.y * WorldMapButton:GetHeight());
		icon:Show();
	end
end

-- One line from the server. Returns the zone it is about.
local function Read (message)
	local zone, alive = string.match(message, "^L (%d+) ([%d,]+)$");
	if ( zone ) then
		zone = tonumber(zone);
		local keep = {};
		for entry in string.gmatch(alive, "%d+") do
			keep[tonumber(entry)] = true;
		end
		for entry in pairs(live[zone] or {}) do
			if ( not keep[entry] ) then
				live[zone][entry] = nil;
			end
		end
		return zone;
	end
	local s, z, entry, x, y, name = string.match(message, "^([ADN]) (%d+) (%d+) %d+ (%-?%d+) (%-?%d+) ?(.*)$");
	if ( not s ) then
		return;
	end
	zone, entry = tonumber(z), tonumber(entry);
	if ( s == "N" or not live[zone] ) then
		live[zone] = {};
	end
	if ( s == "A" ) then
		live[zone][entry] = { x = tonumber(x), y = tonumber(y), name = name };
	else
		live[zone][entry] = nil;
	end
	return zone;
end

local seq = 0;
local function Ask ()
	seq = seq % 9999 + 1;
	SendAddonMessage("AzerothCore", "i"..string.format("%04d", seq).."zeprare", "WHISPER", UnitName("player"));
end

local events = CreateFrame("Frame");
local elapsed, inZone = 0, false;
events:RegisterEvent("CHAT_MSG_ADDON");
events:RegisterEvent("PLAYER_ENTERING_WORLD");
events:RegisterEvent("WORLD_MAP_UPDATE");
events:RegisterEvent("QUEST_QUERY_COMPLETE");
events:RegisterEvent("QUEST_FINISHED");
events:SetScript("OnEvent", function (self, event, prefix, message)
	if ( event == "CHAT_MSG_ADDON" ) then
		if ( prefix ~= "ZEPRARE" ) then
			return;
		end
		local zone = Read(message or "");
		if ( zone ) then
			-- the server answers for the player's own zone: keep polling while that is a rare zone
			inZone = ZepRaresData[zone] ~= nil;
			if ( WorldMapFrame:IsShown() ) then
				Draw();
			end
		end
	elseif ( event == "PLAYER_ENTERING_WORLD" ) then
		Ask();
		QueryQuestsCompleted();
	elseif ( event == "QUEST_FINISHED" ) then
		-- a hand-in: the answer recolours an open map (a closed one asks when it opens)
		if ( WorldMapFrame:IsShown() ) then
			QueryQuestsCompleted();
		end
	elseif ( event == "QUEST_QUERY_COMPLETE" ) then
		questsDone = GetQuestsCompleted();
		if ( WorldMapFrame:IsShown() ) then
			Draw();
		end
	else
		Draw();
	end
end);
events:SetScript("OnUpdate", function (self, dt)
	elapsed = elapsed + dt;
	if ( elapsed >= POLL ) then
		elapsed = 0;
		if ( inZone ) then
			Ask();
		end
	end
end);
WorldMapFrame:HookScript("OnShow", function ()
	QueryQuestsCompleted();
	Draw();
end);
