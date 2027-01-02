-- ACF-001: profession tool bonus-roll prompt. Built-in UI loaded from ZepFrameXML.toc.
-- The server sends SMSG_ZEP_BONUS_LOOT for loot that a tool's bonus roll added; the x64 client's
-- ZepBonusLoot extension turns it into:
--   event ZEP_BONUS_LOOT(toolSpellId, itemId, count)   once per bonus item (also with auto-loot)
--   GetLootSlotZepBonus(slot)                           tool spell for a loot-window slot, or nil
-- Here: a centre-screen notice + sound, a chat line, and a "Bonus" mark on the slot in the loot
-- window (ElvUI's ElvLootSlotN or the stock LootButtonN).
-- Crafting bonuses (ACF-001P) come as an addon message from the server, prefix ZEPBONUS, body type:spell:item:count:
--   F = free craft, no materials used (spell = the tool's buff, item = the tool, count 0)
--   E = extra items made (spell = the mastery, item = what was made, count = the extras only)
-- Same notice, sound and chat line; a new bonus only needs its line in CRAFT below.
-- A client without the extension (an older exe) has no GetLootSlotZepBonus and gets nothing.

if ( not GetLootSlotZepBonus ) then
	return;
end

local NOTICE_COLOR = { r = 1, g = 0.82, b = 0 };
local CHAT_PREFIX = "|cffffd100Bonus yield|r";
local SOUND = "Sound\\Interface\\LootCoinLarge.wav";
local LINK_WAIT = 2;          -- seconds to wait for an uncached item's link before printing its name
local SOUND_GAP = 0.5;        -- seconds between two crafting bonus sounds (a free craft with extras sends two messages)
local NAME_WAIT = 1;          -- seconds the notice waits for uncached item names (first loot of an item)
local MARK_COLOR = { 1, 0.82, 0 };

local pending = {};           -- bonus items from the current packet, announced once their names are known
local pendingAge = 0;
local waitLinks = {};         -- chat lines waiting for item links
local frame = CreateFrame("Frame");

local function ItemText (itemId, count)
	local name, link = GetItemInfo(itemId);
	local text = link or name;
	if ( text and count and count > 1 ) then
		text = text.." x"..count;
	end
	return text;
end

local function ToolName (toolSpellId)
	return GetSpellInfo(toolSpellId) or "Profession tool";
end

local function PendingNamesKnown ()
	for _, entry in ipairs(pending) do
		if ( not GetItemInfo(entry.item) ) then
			return false;
		end
	end
	return true;
end

-- One notice and one chat line per tool for everything that arrived in the same packet.
local function Announce ()
	local byTool, order = {}, {};
	for _, entry in ipairs(pending) do
		if ( not byTool[entry.tool] ) then
			byTool[entry.tool] = {};
			tinsert(order, entry.tool);
		end
		tinsert(byTool[entry.tool], entry);
	end
	wipe(pending);

	for _, tool in ipairs(order) do
		local names = {};
		for _, entry in ipairs(byTool[tool]) do
			local name = GetItemInfo(entry.item);
			tinsert(names, (name or "an extra item")..(entry.count > 1 and (" x"..entry.count) or ""));
		end
		RaidNotice_AddMessage(RaidWarningFrame, "Bonus yield!  "..ToolName(tool)..": "..table.concat(names, ", "), NOTICE_COLOR);
		tinsert(waitLinks, { tool = tool, items = byTool[tool], age = 0 });
	end
	PlaySoundFile(SOUND);
end

-- Chat lines carry item links; an item the client has not cached yet gets a short wait.
local function FlushChat (elapsed, force)
	local i = 1;
	while ( waitLinks[i] ) do
		local line = waitLinks[i];
		line.age = line.age + elapsed;
		local texts, ready = {}, true;
		for _, entry in ipairs(line.items) do
			local text = ItemText(entry.item, entry.count);
			if ( not text ) then
				ready = false;
				text = "item "..entry.item..(entry.count > 1 and (" x"..entry.count) or "");
			end
			tinsert(texts, text);
		end
		if ( ready or force or line.age >= LINK_WAIT ) then
			DEFAULT_CHAT_FRAME:AddMessage((line.prefix or (CHAT_PREFIX.." from "..ToolName(line.tool)))..": "..table.concat(texts, ", "), 1, 1, 1);
			tremove(waitLinks, i);
		else
			i = i + 1;
		end
	end
end

-- Crafting bonuses ------------------------------------------------------------------------

-- title = the notice's first words; source = name the spell in front of the item (the tool names itself)
local CRAFT = {
	F = { title = "No materials used!", chat = "No materials used" },
	E = { title = "Bonus craft!", chat = "Bonus craft", source = true },
};

local craftPending = {};      -- messages waiting for their item's name
local craftShown = {};        -- key -> { text, count }: the last notice of each bonus, to count up while it is on screen
local lastCraftSound = 0;

-- Crafting in a row: the same bonus counts up in the line it already has instead of pushing the other lines out.
local function ShowNotice (key, count, build)
	local notice = RaidWarningFrame;
	local shown = craftShown[key];
	if ( shown ) then
		for _, name in ipairs({ "slot1", "slot2" }) do
			local slot = notice[name];
			if ( slot:IsShown() and notice[name.."_text"] == shown.text ) then
				shown.count = shown.count + count;
				shown.text = build(shown.count);
				notice[name.."_text"] = shown.text;
				slot:SetText(shown.text);
				slot.startTime = GetTime() - slot.fadeInTime;   -- full hold time again, without a new fade-in
				slot.scrollTime = 0;
				return;
			end
		end
	end
	craftShown[key] = { text = build(count), count = count };
	RaidNotice_AddMessage(notice, craftShown[key].text, NOTICE_COLOR);
end

local function AnnounceCraft (entry)
	local kind = CRAFT[entry.kind];
	local source = GetSpellInfo(entry.spell) or "Profession";
	local name = entry.item > 0 and GetItemInfo(entry.item);
	if ( kind.source ) then
		name = source..": "..(name or "extra items");
	else
		name = name or source;
	end
	ShowNotice(entry.kind..":"..entry.spell..":"..entry.item, max(entry.count, 1), function (count)
		return kind.title.."  "..name..(count > 1 and (" x"..count) or "");
	end);

	local prefix = "|cffffd100"..kind.chat.."|r"..(kind.source and (" from "..source) or "");
	if ( entry.item > 0 ) then
		tinsert(waitLinks, { prefix = prefix, items = { { item = entry.item, count = entry.count } }, age = 0 });
	else
		DEFAULT_CHAT_FRAME:AddMessage(prefix..": "..source, 1, 1, 1);
	end

	if ( GetTime() - lastCraftSound >= SOUND_GAP ) then
		lastCraftSound = GetTime();
		PlaySoundFile(SOUND);
	end
end

local function ReadCraft (body)
	local kind, spell, item, count = strmatch(body or "", "^(%a+):(%d+):(%d+):(%d+)$");
	if ( kind and CRAFT[kind] ) then
		tinsert(craftPending, { kind = kind, spell = tonumber(spell), item = tonumber(item), count = tonumber(count), age = 0 });
	end
end

local function FlushCraft (elapsed)
	while ( craftPending[1] ) do
		local entry = craftPending[1];
		entry.age = entry.age + elapsed;
		if ( entry.item > 0 and not GetItemInfo(entry.item) and entry.age < NAME_WAIT ) then
			return;
		end
		tremove(craftPending, 1);
		AnnounceCraft(entry);
	end
end

-- Loot-window marks ------------------------------------------------------------------------

local function GetMark (button, anchor)
	local mark = button.zepBonusMark;
	if ( not mark ) then
		mark = CreateFrame("Frame", nil, button);
		mark:SetAllPoints(anchor);
		mark:SetFrameLevel(button:GetFrameLevel() + 5);
		local glow = mark:CreateTexture(nil, "OVERLAY");
		glow:SetTexture("Interface\\Buttons\\UI-ActionButton-Border");
		glow:SetBlendMode("ADD");
		glow:SetVertexColor(MARK_COLOR[1], MARK_COLOR[2], MARK_COLOR[3]);
		glow:SetAlpha(0.55);   -- full strength washes the item icon out
		glow:SetPoint("CENTER");
		local size = (anchor:GetWidth() > 0 and anchor:GetWidth() or 36) * 1.75;
		glow:SetWidth(size);
		glow:SetHeight(size);
		local label = mark:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall");
		label:SetPoint("TOP", mark, "TOP", 0, 2);
		label:SetText("Bonus");
		label:SetTextColor(MARK_COLOR[1], MARK_COLOR[2], MARK_COLOR[3]);
		mark.label = label;
		button.zepBonusMark = mark;
	end
	return mark;
end

local function MarkButton (button, anchor, slot)
	if ( not button ) then
		return;
	end
	if ( slot and button:IsShown() and GetLootSlotZepBonus(slot) ) then
		GetMark(button, anchor):Show();
	elseif ( button.zepBonusMark ) then
		button.zepBonusMark:Hide();
	end
end

local function MarkElvUI ()
	local index = 1;
	while ( _G["ElvLootSlot"..index] ) do
		local button = _G["ElvLootSlot"..index];
		MarkButton(button, button.iconFrame or button, button:GetID());
		index = index + 1;
	end
end

local function MarkStock ()
	for index = 1, LOOTFRAME_NUMBUTTONS or 4 do
		local button = _G["LootButton"..index];
		MarkButton(button, button, button and button.slot);
	end
end

local function MarkAll ()
	MarkElvUI();
	MarkStock();
end

if ( LootFrame_Update ) then
	hooksecurefunc("LootFrame_Update", MarkStock);
end

-- Events -----------------------------------------------------------------------------------

local markNextFrame = false;

frame:SetScript("OnEvent", function (self, event, ...)
	if ( event == "ZEP_BONUS_LOOT" ) then
		local tool, item, count = ...;
		tinsert(pending, { tool = tool, item = item, count = count or 1 });
	elseif ( event == "CHAT_MSG_ADDON" ) then
		-- the server writes in the player's own name: nobody else can fake a bonus
		local prefix, body, channel, sender = ...;
		if ( prefix == "ZEPBONUS" and channel == "WHISPER" and sender == UnitName("player") ) then
			ReadCraft(body);
		end
	else
		-- ElvUI fills its slots in its own LOOT_OPENED / LOOT_SLOT_* handlers, which may run after
		-- this one: mark on the next frame.
		markNextFrame = true;
	end
end);

frame:SetScript("OnUpdate", function (self, elapsed)
	if ( #pending > 0 ) then
		pendingAge = pendingAge + elapsed;
		if ( PendingNamesKnown() or pendingAge >= NAME_WAIT ) then
			pendingAge = 0;
			Announce();
		end
	end
	if ( #craftPending > 0 ) then
		FlushCraft(elapsed);
	end
	if ( #waitLinks > 0 ) then
		FlushChat(elapsed);
	end
	if ( markNextFrame ) then
		markNextFrame = false;
		MarkAll();
	end
end);

frame:RegisterEvent("ZEP_BONUS_LOOT");
frame:RegisterEvent("CHAT_MSG_ADDON");
frame:RegisterEvent("LOOT_OPENED");
frame:RegisterEvent("LOOT_SLOT_CLEARED");
frame:RegisterEvent("LOOT_SLOT_CHANGED");
frame:RegisterEvent("LOOT_CLOSED");
