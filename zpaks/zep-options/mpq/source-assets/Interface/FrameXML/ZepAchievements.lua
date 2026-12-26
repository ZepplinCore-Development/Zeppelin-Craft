-- ACI-617: the parts list of the continent quest metas (Loremaster of Eastern Kingdoms ... Northrend).
-- Each lists the zone achievements of both factions, so most zones appear twice. The stock label is one
-- 125 px line, which cut "Eastern Plaguelands Quests (Horde)" and "(Alliance)" to the same text.
--   label   : the side is a faction emblem in front, " Quests" is dropped, a long name takes a second line
--   tooltip : full name, what to do, and the date when finished (stock shows only the date)
--   click   : a part that is not in this character's list (unfinished, other faction only) does nothing;
--             stock closed the meta and scrolled the list to its end

local CONTINENT_METAS = {
	[1676] = true, [1677] = true,	-- Eastern Kingdoms
	[1678] = true, [1680] = true,	-- Kalimdor
	[1262] = true, [1274] = true,	-- Outland
	[41] = true, [1360] = true,	-- Northrend
};
local EMBLEM = "|TInterface\\TargetingFrame\\UI-PVP-%s:14:14:0:0:64:64:2:40:2:40|t ";
local LABEL_WIDTH, LABEL_HEIGHT = 140, 27;	-- columns are 190 px apart, rows 28
local STOCK_WIDTH, STOCK_HEIGHT = 125, 20;

local function ShortName(name)
	local base, side = string.match(name, "^(.*) %((%a+)%)$");
	if ( side ~= "Horde" and side ~= "Alliance" ) then
		base, side = name, nil;
	end
	base = string.gsub(base, " Quests$", "");
	return side and string.format(EMBLEM, side)..base or base;
end

local function IsListed(id)
	local category = GetAchievementCategory(id);
	for i = 1, GetCategoryNumAchievements(category) do
		if ( GetAchievementInfo(category, i) == id ) then
			return true;
		end
	end
	return false;
end

local function HookButton(button)
	local onEnter, onClick = button:GetScript("OnEnter"), button:GetScript("OnClick");
	button:SetScript("OnEnter", function(self, ...)
		if ( not self.zepContinent or not self.id ) then
			if ( onEnter ) then
				onEnter(self, ...);
			end
			return;
		end
		local _, name, _, _, _, _, _, description = GetAchievementInfo(self.id);
		GameTooltip:SetOwner(self, "ANCHOR_RIGHT");
		GameTooltip:SetText(name, 1, 1, 1);
		GameTooltip:AddLine(description, nil, nil, nil, true);
		if ( self.date ) then
			GameTooltip:AddLine(string.format(ACHIEVEMENT_META_COMPLETED_DATE, self.date), 0, 1, 0);
		end
		GameTooltip:Show();
	end);
	button:SetScript("OnClick", function(self, ...)
		if ( self.zepContinent and self.id ) then
			local _, _, _, completed = GetAchievementInfo(self.id);
			if ( not completed and not IsListed(self.id) ) then
				return;
			end
		end
		if ( onClick ) then
			onClick(self, ...);
		end
	end);
	button.zepHooked = true;
end

local function DisplayCriteria(objectivesFrame, id)
	if ( not id ) then
		return;
	end
	local continent = CONTINENT_METAS[id];
	local metas = 0;
	for i = 1, GetAchievementNumCriteria(id) do
		local _, criteriaType, _, _, _, _, _, assetID = GetAchievementCriteriaInfo(id, i);
		if ( criteriaType == CRITERIA_TYPE_ACHIEVEMENT and assetID ) then
			metas = metas + 1;
			local button = AchievementButton_GetMeta(metas);
			-- the buttons are shared by every meta, so the others get the stock label back
			if ( continent or button.zepContinent ) then
				button.zepContinent = continent;
				button.label:SetWidth(continent and LABEL_WIDTH or STOCK_WIDTH);
				button.label:SetHeight(continent and LABEL_HEIGHT or STOCK_HEIGHT);
			end
			if ( continent ) then
				if ( not button.zepHooked ) then
					HookButton(button);
				end
				local _, name = GetAchievementInfo(assetID);
				if ( name ) then
					button.label:SetText(ShortName(name));
				end
			end
		end
	end
end

-- Blizzard_AchievementUI loads on demand, the first time the window opens.
local loader = CreateFrame("Frame");
loader:RegisterEvent("ADDON_LOADED");
loader:SetScript("OnEvent", function(self, event, addon)
	if ( addon == "Blizzard_AchievementUI" ) then
		self:UnregisterEvent("ADDON_LOADED");
		hooksecurefunc("AchievementObjectives_DisplayCriteria", DisplayCriteria);
	end
end);
