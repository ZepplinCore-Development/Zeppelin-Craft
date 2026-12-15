-- ACF-244 rare zone event: a skull on the world map where the zone's live rare is right now.
-- Built-in UI loaded from ZepFrameXML.toc. One rare is alive per zone (core ZepRares). The server whispers its
-- state as an addon message, prefix ZEPRARE, body
--   "<A|D|N> <zoneId> <entry> <spawnId> <x> <y> <name>"   (A alive, D dead - next one soon, N none; x/y world yards)
-- on entering the zone, when a rare spawns and when it dies. We ask for it with the player command "zeprare" over
-- AzerothCore's addon command channel (no chat is ever shown) on world entry and every POLL seconds while the
-- player is in a rare zone, so the skull follows a rare that wanders.
-- ZepRaresData.lua (generated from the rare plans) gives each rare zone's map file and world bounds.

if ( not ZepRaresData ) then
	return;
end

local POLL = 30;
local ICON_SIZE = 24;
local SKULL = "Interface\\TargetingFrame\\UI-RaidTargetingIcon_8";

local state = {};               -- zone id -> { s = "A"|"D"|"N", x, y, name }

local icon = CreateFrame("Button", "ZepRaresMapIcon", WorldMapButton);
icon:SetWidth(ICON_SIZE);
icon:SetHeight(ICON_SIZE);
icon:SetFrameLevel(WorldMapButton:GetFrameLevel() + 3);
icon.tex = icon:CreateTexture(nil, "OVERLAY");
icon.tex:SetAllPoints(icon);
icon.tex:SetTexture(SKULL);
icon:Hide();
-- WorldMapBlobFrame_OnUpdate hides WorldMapTooltip every frame the mouse is over no quest area, unless
-- WorldMapPOIFrame.allowBlobTooltip is false - stock quest POI buttons switch it off while hovered, so do we.
icon:SetScript("OnEnter", function (self)
	if ( WorldMapPOIFrame ) then
		WorldMapPOIFrame.allowBlobTooltip = false;
	end
	WorldMapTooltip:SetOwner(self, "ANCHOR_RIGHT");
	WorldMapTooltip:SetText(self.name or "Rare", 1, 0.5, 0);
	WorldMapTooltip:AddLine("Rare hunt: last seen here.", 1, 1, 1, true);
	WorldMapTooltip:Show();
end);
icon:SetScript("OnLeave", function ()
	if ( WorldMapPOIFrame ) then
		WorldMapPOIFrame.allowBlobTooltip = true;
	end
	WorldMapTooltip:Hide();
end);

local function Draw ()
	icon:Hide();
	local mapFile = GetMapInfo();
	if ( not mapFile ) then
		return;
	end
	for zoneId, zone in pairs(ZepRaresData) do
		local st = state[zoneId];
		if ( st and st.s == "A" and zone.map == mapFile ) then
			local x = (zone.left - st.y) / (zone.left - zone.right);
			local y = (zone.top - st.x) / (zone.top - zone.bottom);
			if ( x >= 0 and x <= 1 and y >= 0 and y <= 1 ) then
				icon.name = st.name;
				icon:ClearAllPoints();
				icon:SetPoint("CENTER", WorldMapButton, "TOPLEFT", x * WorldMapButton:GetWidth(), -y * WorldMapButton:GetHeight());
				icon:Show();
			end
		end
	end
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
events:SetScript("OnEvent", function (self, event, prefix, message)
	if ( event == "CHAT_MSG_ADDON" ) then
		if ( prefix ~= "ZEPRARE" ) then
			return;
		end
		local s, zone, x, y, name = string.match(message or "", "^(%a) (%d+) %d+ %d+ (%-?%d+) (%-?%d+) ?(.*)$");
		if ( s ) then
			zone = tonumber(zone);
			state[zone] = { s = s, x = tonumber(x), y = tonumber(y), name = name };
			-- the server answers for the player's own zone: keep polling while that is a rare zone
			inZone = ZepRaresData[zone] ~= nil;
			if ( WorldMapFrame:IsShown() ) then
				Draw();
			end
		end
	elseif ( event == "PLAYER_ENTERING_WORLD" ) then
		Ask();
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
WorldMapFrame:HookScript("OnShow", Draw);
