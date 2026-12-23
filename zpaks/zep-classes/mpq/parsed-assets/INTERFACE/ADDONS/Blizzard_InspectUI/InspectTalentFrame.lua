
-- InspectTalentFrame.lua (ACI-147)
-- Stock 3.3.5a file (patch-enUS.MPQ) with 4th talent tree support. Only changes from stock:
--   1. InspectTalentFrame_OnLoad creates InspectTalentFrameTab4 (stock XML defines Tabs 1-3),
--      same TabButtonTemplate and OnClick as the stock tabs, before PanelTemplates_SetNumTabs.
--   2. InspectTalentFrame_UpdateTabs shaves the widest tab until all shown tabs fit the panel.
--   3. InspectTalentFrame_Update drops a selected tab the new target does not have (a Shaman's
--      tab 4 when the next target has 3 trees).
-- Never call TalentFrame_Update from InspectTalentFrame_Update: TalentFrame_Update calls
-- updateFunction (= InspectTalentFrame_Update) first, so that recurses until the stack overflows.

local talentSpecInfoCache = {};
local talentTabWidthCache = {};
-- stock tabs start 70 px in; the panel art ends ~40 px before the frame's right edge
local INSPECT_TALENT_TAB_LEFT = 70;
local INSPECT_TALENT_TAB_RIGHT = 40;

function InspectTalentFrameTalent_OnClick(self, button)
	if ( IsModifiedClick("CHATLINK") ) then
		local link = GetTalentLink(PanelTemplates_GetSelectedTab(InspectTalentFrame), self:GetID(),
			InspectTalentFrame.inspect, InspectTalentFrame.pet, InspectTalentFrame.talentGroup);
		if ( link ) then
			ChatEdit_InsertLink(link);
		end
	end
end

function InspectTalentFrameTalent_OnEvent(self, event, ...)
	if ( GameTooltip:IsOwned(self) ) then
		GameTooltip:SetTalent(PanelTemplates_GetSelectedTab(InspectTalentFrame), self:GetID(),
			InspectTalentFrame.inspect, InspectTalentFrame.pet, InspectTalentFrame.talentGroup);
	end
end

function InspectTalentFrameTalent_OnEnter(self)
	GameTooltip:SetOwner(self, "ANCHOR_RIGHT");
	GameTooltip:SetTalent(PanelTemplates_GetSelectedTab(InspectTalentFrame), self:GetID(),
		InspectTalentFrame.inspect, InspectTalentFrame.pet, InspectTalentFrame.talentGroup);
end

function InspectTalentFrame_UpdateTabs()
	local numTabs = GetNumTalentTabs(InspectTalentFrame.inspect, InspectTalentFrame.pet);
	local selectedTab = PanelTemplates_GetSelectedTab(InspectTalentFrame);
	local tab;
	local totalTabWidth = 0;
	for i = 1, MAX_TALENT_TABS do
		talentTabWidthCache[i] = 0;
		tab = _G["InspectTalentFrameTab"..i];
		if ( tab ) then
			talentSpecInfoCache[i] = talentSpecInfoCache[i] or { };
			if ( i <= numTabs ) then
				local name, icon, pointsSpent, background, previewPointsSpent = GetTalentTabInfo(i, InspectTalentFrame.inspect, InspectTalentFrame.pet, InspectTalentFrame.talentGroup);
				if ( i == selectedTab ) then
					-- If tab is the selected tab set the points spent info
					local displayPointsSpent = pointsSpent + previewPointsSpent;
					InspectTalentFrameSpentPointsText:SetFormattedText(MASTERY_POINTS_SPENT, name, HIGHLIGHT_FONT_COLOR_CODE..displayPointsSpent..FONT_COLOR_CODE_CLOSE);
					InspectTalentFrame.pointsSpent = pointsSpent;
					InspectTalentFrame.previewPointsSpent = previewPointsSpent;
				end
				tab:SetText(name);
				PanelTemplates_TabResize(tab, -10);
				talentTabWidthCache[i] = PanelTemplates_GetTabWidth(tab);
				totalTabWidth = totalTabWidth + talentTabWidthCache[i];
				tab:Show();
			else
				tab:Hide();
				talentSpecInfoCache[i].name = nil;
			end
		end
	end

	-- ACI-147: shave 10 px off the widest tab until the shown tabs fit the panel
	local maxTotalTabWidth = InspectTalentFrame:GetWidth() - INSPECT_TALENT_TAB_LEFT - INSPECT_TALENT_TAB_RIGHT;
	while ( maxTotalTabWidth > 0 and totalTabWidth > maxTotalTabWidth ) do
		local largestTab = 1;
		for i = 2, #talentTabWidthCache do
			if ( talentTabWidthCache[largestTab] < talentTabWidthCache[i] ) then
				largestTab = i;
			end
		end
		if ( talentTabWidthCache[largestTab] <= 40 ) then
			break;
		end
		talentTabWidthCache[largestTab] = talentTabWidthCache[largestTab] - 10;
		PanelTemplates_TabResize(_G["InspectTalentFrameTab"..largestTab], 0, talentTabWidthCache[largestTab]);
		totalTabWidth = totalTabWidth - 10;
	end
end

function InspectTalentFrame_Update()
	-- update spec info first
	TalentFrame_UpdateSpecInfoCache(talentSpecInfoCache, InspectTalentFrame.inspect, InspectTalentFrame.pet, InspectTalentFrame.talentGroup);

	-- update tabs

	-- ACI-147: forget a selected tab this target does not have (Shaman tab 4, then a 3-tree class)
	local selectedTab = PanelTemplates_GetSelectedTab(InspectTalentFrame);
	if ( selectedTab and selectedTab > GetNumTalentTabs(InspectTalentFrame.inspect, InspectTalentFrame.pet) ) then
		PanelTemplates_SetTab(InspectTalentFrame, nil);
	end

	-- select a tab if one is not already selected
	if ( not PanelTemplates_GetSelectedTab(InspectTalentFrame) ) then
		-- if there is a primary tab then we'll prefer that one
		if ( talentSpecInfoCache.primaryTabIndex > 0 ) then
			PanelTemplates_SetTab(InspectTalentFrame, talentSpecInfoCache.primaryTabIndex);
		else
			PanelTemplates_SetTab(InspectTalentFrame, DEFAULT_TALENT_TAB);
		end
	end
	InspectTalentFrame_UpdateTabs();

	-- update parent tabs
	PanelTemplates_UpdateTabs(InspectFrame);
end

function InspectTalentFrame_Refresh()
	InspectTalentFrame.talentGroup = GetActiveTalentGroup(InspectTalentFrame.inspect);
	InspectTalentFrame.unit = InspectFrame.unit;
	TalentFrame_Update(InspectTalentFrame);
end

function InspectTalentFrame_OnLoad(self)
	self.updateFunction = InspectTalentFrame_Update;
	self.inspect = true;
	self.pet = false;
	self.talentGroup = 1;

	TalentFrame_Load(self);

	local button;
	for i = 1, MAX_NUM_TALENTS do
		button = _G["InspectTalentFrameTalent"..i];
		if ( button ) then
			button:SetScript("OnClick",	InspectTalentFrameTalent_OnClick);
			button:SetScript("OnEvent", InspectTalentFrameTalent_OnEvent);
			button:SetScript("OnEnter", InspectTalentFrameTalent_OnEnter);
		end
	end

	-- ACI-147: the stock XML defines Tabs 1-3; build the rest like them
	for i = 4, MAX_TALENT_TABS do
		if ( not _G["InspectTalentFrameTab"..i] ) then
			local tab = CreateFrame("Button", "InspectTalentFrameTab"..i, self, "TabButtonTemplate");
			tab:SetID(i);
			tab:SetText("OK");
			tab:SetPoint("LEFT", _G["InspectTalentFrameTab"..(i - 1)], "RIGHT");
			tab:SetScript("OnClick", InspectTalentFrameTab_OnClick);
		end
	end

	-- setup tabs
	PanelTemplates_SetNumTabs(self, MAX_TALENT_TABS);
	PanelTemplates_UpdateTabs(self);
end

-- ACI-147: same as the stock XML OnClick of Tabs 1-3
function InspectTalentFrameTab_OnClick(self)
	PanelTemplates_Tab_OnClick(self, InspectTalentFrame);
	InspectTalentFrame_Update();
	TalentFrame_Update(InspectTalentFrame);
	PlaySound("igMainMenuOptionCheckBoxOn");
end

function InspectTalentFrame_OnShow()
	InspectTalentFrame:RegisterEvent("INSPECT_TALENT_READY");
	InspectTalentFrame_Refresh();
end

function InspectTalentFrame_OnHide()
	InspectTalentFrame:UnregisterEvent("INSPECT_TALENT_READY");
	wipe(talentSpecInfoCache);
end

function InspectTalentFrame_OnEvent(self, event, ...)
	if ( event == "INSPECT_TALENT_READY" ) then
		InspectTalentFrame_Refresh();
	end
end

function InspectTalentFrameDownArrow_OnClick(self)
	local parent = self:GetParent();
	parent:SetValue(parent:GetValue() + (parent:GetHeight() / 2));
	PlaySound("UChatScrollButton");
	UIFrameFlashStop(InspectTalentFrameScrollButtonOverlay);
end

function InspectTalentFramePointsBar_OnEnter(self)
	GameTooltip:SetOwner(self, "ANCHOR_RIGHT");
	GameTooltip:AddLine(TALENT_POINTS);
	local pointsColor;
	for index, info in ipairs(talentSpecInfoCache) do
		if ( info.name ) then
			if ( talentSpecInfoCache.primaryTabIndex == index ) then
				pointsColor = GREEN_FONT_COLOR;
			else
				pointsColor = HIGHLIGHT_FONT_COLOR;
			end
			GameTooltip:AddDoubleLine(
				info.name,
				info.pointsSpent,
				HIGHLIGHT_FONT_COLOR.r, HIGHLIGHT_FONT_COLOR.g, HIGHLIGHT_FONT_COLOR.b,
				pointsColor.r, pointsColor.g, pointsColor.b,
				1
			);
		end
	end
	
	GameTooltip:Show();
end

