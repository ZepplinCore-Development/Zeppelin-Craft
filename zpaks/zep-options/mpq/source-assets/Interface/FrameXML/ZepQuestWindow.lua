-- ACI-619: an open quest giver window follows the quest while it stays open.
-- Stock paints the quest icons and the Continue button once, when the server sends the page, so
-- materials that arrive afterwards (loot, mail, the Item Vault) only counted after closing the window
-- and talking to the NPC again. This repaints them while the window is up:
--   gossip + quest list : the "?" icon of each active quest (gold = can be handed in, grey = not yet)
--   hand-in page        : the Continue button
--   reward page         : the Complete Quest button goes grey if the materials are lost again
-- The client's own quest log and bags are the source; the server re-checks everything on the click
-- (CMSG_QUESTGIVER_REQUEST_REWARD), so a wrong button could never hand in an unfinished quest.

local INTERVAL = 0.2;
local MAX_LOG_LINES = 300;	-- 100 quests plus headers; the scan stops at the first line without a quest
local ICON_DONE = "Interface\\GossipFrame\\ActiveQuestIcon";
local ICON_NOT_DONE = "Interface\\GossipFrame\\IncompleteQuestIcon";

-- true / false = the quest is in the log and complete / not complete, nil = not in the log.
-- The hand-in page gives Lua only a title, so when two logged quests share it, both must be complete.
-- Reads past GetNumQuestLogEntries() on purpose: quests under a collapsed header sit after the shown ones.
local function LogComplete(title)
	local found;
	for i = 1, MAX_LOG_LINES do
		local name, _, _, _, isHeader, _, isComplete, _, questId = GetQuestLogTitle(i);
		if ( not isHeader and ( not questId or questId == 0 ) ) then
			break;
		end
		if ( not isHeader and name == title ) then
			if ( isComplete ~= 1 ) then
				return false;
			end
			found = true;
		end
	end
	return found;
end

local function HasRequiredItems()
	for i = 1, GetNumQuestItems() do
		local _, _, needed = GetQuestItemInfo("required", i);
		local link = GetQuestItemLink("required", i);
		if ( not link or GetItemCount(link) < needed ) then
			return false;
		end
	end
	return true;
end

local function CanHandIn()
	if ( GetQuestMoneyToGet() > GetMoney() ) then
		return false;
	end
	if ( IsQuestCompletable() ) then
		return true;	-- the server said yes when it sent the page, and the items are still in the bags
	end
	if ( not HasRequiredItems() ) then
		return false;
	end
	local complete = LogComplete(GetTitleText());
	if ( complete == nil ) then
		-- Repeatable turn-ins are never in the log: the items (and money) are the whole requirement.
		return GetNumQuestItems() > 0;
	end
	return complete;
end

local function SetEnabled(button, enable)
	if ( enable and button:IsEnabled() ~= 1 ) then
		button:Enable();
	elseif ( not enable and button:IsEnabled() == 1 ) then
		button:Disable();
	end
end

local function PaintGossip(...)
	for i = 1, NUMGOSSIPBUTTONS do
		local button = _G["GossipTitleButton"..i];
		if ( button:IsShown() and button.type == "Active" ) then
			local complete = select((button:GetID() - 1) * 4 + 4, ...);
			_G["GossipTitleButton"..i.."GossipIcon"]:SetTexture(complete and ICON_DONE or ICON_NOT_DONE);
		end
	end
end

local function PaintGreeting()
	for i = 1, GetNumActiveQuests() do
		local _, complete = GetActiveTitle(i);
		_G["QuestTitleButton"..i.."QuestIcon"]:SetTexture(complete and ICON_DONE or ICON_NOT_DONE);
	end
end

-- A child frame's OnUpdate runs only while its parent is on screen.
local function Watch(parent, paint)
	local frame = CreateFrame("Frame", nil, parent);
	local wait = 0;
	frame:SetScript("OnUpdate", function(self, elapsed)
		wait = wait - elapsed;
		if ( wait <= 0 ) then
			wait = INTERVAL;
			paint();
		end
	end);
	return frame;
end

Watch(GossipFrame, function() PaintGossip(GetGossipActiveQuests()); end);
Watch(QuestFrameGreetingPanel, PaintGreeting);
Watch(QuestFrameProgressPanel, function() SetEnabled(QuestFrameCompleteButton, CanHandIn()); end);

-- Only a quest that was complete on this page can lock it; anything else keeps the stock button.
local rewardTitle;
Watch(QuestFrameRewardPanel, function()
	local title = GetTitleText();
	local complete = LogComplete(title);
	if ( complete ) then
		rewardTitle = title;
	end
	if ( rewardTitle == title and complete ~= nil ) then
		SetEnabled(QuestFrameCompleteQuestButton, complete);
	end
end):SetScript("OnHide", function() rewardTitle = nil; end);
