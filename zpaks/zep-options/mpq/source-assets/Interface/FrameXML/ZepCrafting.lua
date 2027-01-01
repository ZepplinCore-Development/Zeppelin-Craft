-- ACF-250 Crafting window: one window for every profession (loaded from ZepFrameXML.toc, not an addon), in the flat
-- look of the bag window (ZepInventory.lua).
--   Left edge   one tab per known profession with recipes.
--   Left list   the open profession's recipes under their headers, coloured by difficulty, [n] = can make now.
--   Right       the selected recipe: tools, cooldown, reagents (bags + Item Vault), Create, Create All, count box.
-- Opens with /crafting (or /craft). While it is open it takes over from the stock profession window: a profession
-- spell opens on its tab here. While it is closed the stock window works as before. A profession link opens the
-- stock window.
-- Opening a profession is a client matter: the client answers the profession spell itself (effect TRADE_SKILL) and
-- sends no cast to the server. Casting the spell of the profession that is open CLOSES it, so never cast that one.
-- While the client still asks the server for made items the recipe list has no headers and its length is the last
-- profession's: ListReady().

local ROWS, ROW_H, LIST_W, DETAIL_W = 24, 16, 290, 330;
local TAB, PAD, HEADER = 36, 8, 56;
local WIDTH = PAD + TAB + PAD + LIST_W + PAD + DETAIL_W + PAD;
local HEIGHT = HEADER + ROWS * ROW_H + PAD + 4;
local MAX_REAGENTS, MAX_COUNT = 8, 999;
local WHITE = "Interface\\Buttons\\WHITE8X8";
local BACKDROP = { bgFile = WHITE, edgeFile = WHITE, edgeSize = 1 };
local BG, BORDER, SLOT_BG = { 0.06, 0.06, 0.06, 0.92 }, { 0, 0, 0, 1 }, { 0.10, 0.10, 0.10, 1 };
local ACCENT = { 0.20, 0.80, 1.00 };
local DIFFICULTY = {
	optimal = { 1.00, 0.50, 0.25 },
	medium  = { 1.00, 1.00, 0.00 },
	easy    = { 0.25, 0.75, 0.25 },
	trivial = { 0.60, 0.60, 0.60 },
	header  = { 1.00, 0.82, 0.00 },
};

-- Rank spells, lowest first. skill = a spell named like the skill line, where the opening spell is not.
local PROFESSIONS = {
	{ 2259, 3101, 3464, 11611, 28596, 51304 },          -- Alchemy
	{ 2018, 3100, 3538, 9785, 29844, 51300 },           -- Blacksmithing
	{ 7411, 7412, 7413, 13920, 28029, 51313 },          -- Enchanting
	{ 4036, 4037, 4038, 12656, 30350, 51306 },          -- Engineering
	{ 45357, 45358, 45359, 45360, 45361, 45363 },       -- Inscription
	{ 25229, 25230, 28894, 28895, 28897, 51311 },       -- Jewelcrafting
	{ 2108, 3104, 3811, 10662, 32549, 51302 },          -- Leatherworking
	{ 2656, skill = 2575 },                             -- Smelting (skill line Mining)
	{ 3908, 3909, 3910, 12180, 26790, 51309 },          -- Tailoring
	{ 2550, 3102, 3413, 18260, 33359, 51296 },          -- Cooking
	{ 3273, 3274, 7924, 10846, 27028, 45542 },          -- First Aid
};

local frame = CreateFrame("Frame", "ZepCraftingFrame", UIParent);
local state = { selected = {} };   -- open = index into PROFESSIONS, selected[open] = recipe spell id, resetFilters
local rows, tabs, reagents = {}, {}, {};
local Refresh;

local function Flat (f, bg, border)
	f:SetBackdrop(BACKDROP);
	f:SetBackdropColor(unpack(bg or BG));
	f:SetBackdropBorderColor(unpack(border or BORDER));
end

local function Highlight (b, alpha)
	b:SetHighlightTexture(WHITE);
	b:GetHighlightTexture():SetVertexColor(1, 1, 1, alpha);
end

local function Inset (texture)
	texture:SetPoint("TOPLEFT", 1, -1);
	texture:SetPoint("BOTTOMRIGHT", -1, 1);
	texture:SetTexCoord(0.08, 0.92, 0.08, 0.92);
end

local function HideTip ()
	GameTooltip:Hide();
	ResetCursor();
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Professions
-- ---------------------------------------------------------------------------------------------------------------------

local function KnownSpell (prof)
	for i = #prof, 1, -1 do
		if ( IsSpellKnown(prof[i]) ) then
			return prof[i];
		end
	end
end

-- Which of PROFESSIONS the client has open; nil = none or another one (Runeforging).
local function OpenProfession ()
	local line = GetTradeSkillLine();
	for i, prof in ipairs(PROFESSIONS) do
		if ( line == (GetSpellInfo(prof.skill or prof[1])) ) then
			return i;
		end
	end
end

local function OpenTab (index)
	local spell = PROFESSIONS[index] and KnownSpell(PROFESSIONS[index]);
	if ( spell and (IsTradeSkillLinked() or OpenProfession() ~= index) ) then
		CastSpellByID(spell);
	end
end

local function ListReady ()
	return GetNumTradeSkills() > 0 and select(2, GetTradeSkillInfo(1)) == "header";
end

local function RecipeSpell (index)
	local link = GetTradeSkillRecipeLink(index);
	return link and tonumber(string.match(link, "|H%a+:(%d+)"));
end

-- The selected recipe's index, or nil. The client keeps the selection by spell, so it survives a re-sorted list.
local function Selection ()
	local index = GetTradeSkillSelectionIndex();
	if ( index and index > 0 ) then
		local name, kind = GetTradeSkillInfo(index);
		if ( name and kind ~= "header" ) then
			return index;
		end
	end
end

local function Select (index)
	SelectTradeSkill(index);
	if ( state.open ) then
		state.selected[state.open] = RecipeSpell(index);
	end
	frame.count:SetNumber(GetTradeskillRepeatCount());
	frame.count:ClearFocus();
end

-- A newly opened profession starts on the recipe last looked at, else on its first one.
local function SelectDefault ()
	local wanted, first = state.open and state.selected[state.open], nil;
	for i = 1, GetNumTradeSkills() do
		local name, kind = GetTradeSkillInfo(i);
		if ( name and kind ~= "header" ) then
			first = first or i;
			if ( not wanted or RecipeSpell(i) == wanted ) then
				first = i;
				break;
			end
		end
	end
	if ( first ) then
		Select(first);
	end
end

-- The stock window's filters stay with the client when the same profession is opened again, and this window has no
-- controls for them yet: it would show part of the list without saying so.
local function ResetFilters ()
	SetTradeSkillItemNameFilter(nil);
	SetTradeSkillItemLevelFilter(0, 0);
	TradeSkillOnlyShowMakeable(false);
	TradeSkillOnlyShowSkillUps(false);
	SetTradeSkillSubClassFilter(0, 1, 1);
	SetTradeSkillInvSlotFilter(0, 1, 1);
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Frame
-- ---------------------------------------------------------------------------------------------------------------------

frame:Hide();
frame:SetSize(WIDTH, HEIGHT);
frame:SetFrameStrata("MEDIUM");
frame:SetToplevel(true);
frame:SetMovable(true);
frame:SetClampedToScreen(true);
frame:EnableMouse(true);
frame:RegisterForDrag("LeftButton");
frame:SetScript("OnDragStart", function (self) self:StartMoving(); end);
frame:SetScript("OnDragStop", function (self) self:StopMovingOrSizing(); self:SetUserPlaced(true); end);
frame:SetPoint("CENTER", UIParent, "CENTER", 0, 40);
Flat(frame);
tinsert(UISpecialFrames, "ZepCraftingFrame");

frame.close = CreateFrame("Button", "ZepCraftingFrameCloseButton", frame, "UIPanelCloseButton");
frame.close:SetSize(26, 26);
frame.close:SetPoint("TOPRIGHT", -PAD + 5, -PAD + 5);

frame.title = frame:CreateFontString(nil, "OVERLAY", "GameFontNormal");
frame.title:SetPoint("TOPLEFT", PAD + TAB + PAD, -PAD - 2);

frame.rank = CreateFrame("StatusBar", "ZepCraftingFrameRank", frame);
frame.rank:SetSize(LIST_W, 14);
frame.rank:SetPoint("TOPLEFT", PAD + TAB + PAD, -PAD - 22);
frame.rank:SetStatusBarTexture(WHITE);
frame.rank:SetStatusBarColor(0.15, 0.35, 0.65);
Flat(frame.rank, SLOT_BG);
frame.rank.text = frame.rank:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
frame.rank.text:SetPoint("CENTER");

frame.message = frame:CreateFontString(nil, "OVERLAY", "GameFontDisable");
frame.message:SetPoint("TOPLEFT", PAD + TAB + PAD, -HEADER - 20);
frame.message:SetWidth(LIST_W);

-- Tabs
for i in ipairs(PROFESSIONS) do
	local b = CreateFrame("Button", "ZepCraftingFrameTab" .. i, frame);
	b:SetSize(TAB, TAB);
	Flat(b, SLOT_BG);
	b.icon = b:CreateTexture(nil, "ARTWORK");
	Inset(b.icon);
	Highlight(b, 0.15);
	b:SetScript("OnClick", function () PlaySound("igMainMenuOptionCheckBoxOn"); OpenTab(i); end);
	b:SetScript("OnEnter", function (self)
		GameTooltip:SetOwner(self, "ANCHOR_LEFT");
		GameTooltip:SetText((GetSpellInfo(PROFESSIONS[i][1])), 1, 1, 1);
		GameTooltip:Show();
	end);
	b:SetScript("OnLeave", HideTip);
	tabs[i] = b;
end

local function UpdateTabs ()
	local shown = 0;
	for i, b in ipairs(tabs) do
		if ( KnownSpell(PROFESSIONS[i]) ) then
			b:ClearAllPoints();
			b:SetPoint("TOPLEFT", PAD, -PAD - shown * (TAB + 3));
			b.icon:SetTexture((select(3, GetSpellInfo(PROFESSIONS[i][1]))));
			local open = state.open == i;
			b:SetBackdropBorderColor(unpack(open and ACCENT or BORDER));
			b.icon:SetVertexColor(open and 1 or 0.6, open and 1 or 0.6, open and 1 or 0.6);
			b:Show();
			shown = shown + 1;
		else
			b:Hide();
		end
	end
	return shown;
end

-- Recipe list
frame.list = CreateFrame("Frame", "ZepCraftingFrameList", frame);
frame.list:SetSize(LIST_W, ROWS * ROW_H + 4);
frame.list:SetPoint("TOPLEFT", PAD + TAB + PAD, -HEADER + 8);
Flat(frame.list, SLOT_BG);

frame.scroll = CreateFrame("ScrollFrame", "ZepCraftingListScroll", frame.list, "FauxScrollFrameTemplate");
frame.scroll:SetPoint("TOPLEFT", 2, -2);
frame.scroll:SetPoint("BOTTOMRIGHT", -24, 2);
frame.scroll:SetScript("OnVerticalScroll", function (self, offset)
	FauxScrollFrame_OnVerticalScroll(self, offset, ROW_H, Refresh);
end);

local function ScrollToTop ()
	FauxScrollFrame_SetOffset(frame.scroll, 0);
	ZepCraftingListScrollScrollBar:SetValue(0);
end

for i = 1, ROWS do
	local b = CreateFrame("Button", "ZepCraftingFrameRow" .. i, frame.list);
	b:SetSize(LIST_W - 26, ROW_H);
	b:SetPoint("TOPLEFT", 2, -2 - (i - 1) * ROW_H);
	b.bg = b:CreateTexture(nil, "BACKGROUND");
	b.bg:SetAllPoints();
	b.bg:SetTexture(ACCENT[1], ACCENT[2], ACCENT[3], 0.25);
	b.sign = b:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall");
	b.sign:SetPoint("LEFT", 4, 0);
	b.count = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
	b.count:SetPoint("RIGHT", -4, 0);
	b.text = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
	b.text:SetPoint("LEFT", 16, 0);
	b.text:SetPoint("RIGHT", b.count, "LEFT", -4, 0);
	b.text:SetHeight(ROW_H);
	b.text:SetJustifyH("LEFT");
	Highlight(b, 0.08);
	b:SetScript("OnClick", function (self)
		local index = self:GetID();
		local name, kind, _, expanded = GetTradeSkillInfo(index);
		if ( not name ) then
			return;
		elseif ( kind == "header" ) then
			if ( expanded ) then CollapseTradeSkillSubClass(index); else ExpandTradeSkillSubClass(index); end
		elseif ( IsModifiedClick() ) then
			HandleModifiedItemClick(GetTradeSkillRecipeLink(index));
		else
			Select(index);
		end
		Refresh();
	end);
	rows[i] = b;
end

-- Selected recipe
local detail = CreateFrame("Frame", "ZepCraftingFrameDetail", frame);
frame.detail = detail;
detail:SetSize(DETAIL_W, ROWS * ROW_H + 4);
detail:SetPoint("TOPLEFT", frame.list, "TOPRIGHT", PAD, 0);
Flat(detail, SLOT_BG);

detail.icon = CreateFrame("Button", "ZepCraftingFrameIcon", detail);
detail.icon:SetSize(40, 40);
detail.icon:SetPoint("TOPLEFT", 10, -10);
Flat(detail.icon, SLOT_BG);
detail.icon.texture = detail.icon:CreateTexture(nil, "ARTWORK");
Inset(detail.icon.texture);
detail.icon.made = detail.icon:CreateFontString(nil, "OVERLAY", "NumberFontNormal");
detail.icon.made:SetPoint("BOTTOMRIGHT", -2, 2);
detail.icon:SetScript("OnEnter", function (self)
	local index = Selection();
	if ( index ) then
		GameTooltip:SetOwner(self, "ANCHOR_RIGHT");
		GameTooltip:SetTradeSkillItem(index);
		CursorUpdate(self);
	end
end);
detail.icon:SetScript("OnLeave", HideTip);
detail.icon:SetScript("OnClick", function ()
	local index = Selection();
	if ( index ) then
		HandleModifiedItemClick(GetTradeSkillItemLink(index));
	end
end);

local function Text (font, width)
	local text = detail:CreateFontString(nil, "OVERLAY", font);
	text:SetWidth(width);
	text:SetJustifyH("LEFT");
	return text;
end

detail.name = Text("GameFontNormal", DETAIL_W - 70);
detail.name:SetPoint("TOPLEFT", detail.icon, "TOPRIGHT", 8, -2);
detail.tools = Text("GameFontHighlightSmall", DETAIL_W - 70);
detail.tools:SetPoint("TOPLEFT", detail.name, "BOTTOMLEFT", 0, -4);
detail.info = Text("GameFontHighlightSmall", DETAIL_W - 20);   -- cooldown and description
detail.info:SetPoint("TOPLEFT", 10, -72);
detail.reagentLabel = Text("GameFontNormalSmall", DETAIL_W - 20);
detail.reagentLabel:SetPoint("TOPLEFT", detail.info, "BOTTOMLEFT", 0, -8);
detail.reagentLabel:SetText((string.gsub(SPELL_REAGENTS, "|n", "")));

local REAGENT_W = (DETAIL_W - 24) / 2;
for i = 1, MAX_REAGENTS do
	local b = CreateFrame("Button", "ZepCraftingFrameReagent" .. i, detail);
	b:SetSize(REAGENT_W, 34);
	b:SetPoint("TOPLEFT", detail.reagentLabel, "BOTTOMLEFT", ((i - 1) % 2) * (REAGENT_W + 4),
		-6 - math.floor((i - 1) / 2) * 38);
	b.slot = CreateFrame("Frame", nil, b);
	b.slot:SetSize(34, 34);
	b.slot:SetPoint("LEFT");
	Flat(b.slot, SLOT_BG);
	b.icon = b.slot:CreateTexture(nil, "ARTWORK");
	Inset(b.icon);
	b.text = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
	b.text:SetPoint("TOPLEFT", b.slot, "TOPRIGHT", 5, -1);
	b.text:SetSize(REAGENT_W - 40, 21);
	b.text:SetJustifyH("LEFT");
	b.text:SetJustifyV("TOP");
	b.count = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
	b.count:SetPoint("BOTTOMLEFT", b.slot, "BOTTOMRIGHT", 5, 1);
	Highlight(b, 0.06);
	b:SetScript("OnEnter", function (self)
		local index = Selection();
		if ( index ) then
			GameTooltip:SetOwner(self, "ANCHOR_TOPLEFT");
			GameTooltip:SetTradeSkillItem(index, i);
			CursorUpdate(self);
		end
	end);
	b:SetScript("OnLeave", HideTip);
	b:SetScript("OnClick", function ()
		local index = Selection();
		if ( index ) then
			HandleModifiedItemClick(GetTradeSkillReagentItemLink(index, i));
		end
	end);
	reagents[i] = b;
end

local function FlatButton (name, label, width)
	local b = CreateFrame("Button", name, detail);
	b:SetSize(width, 22);
	Flat(b, BG, { ACCENT[1] * 0.6, ACCENT[2] * 0.6, ACCENT[3] * 0.6, 1 });
	b:SetNormalFontObject(GameFontHighlightSmall);
	b:SetDisabledFontObject(GameFontDisableSmall);
	b:SetText(label);
	Highlight(b, 0.12);
	return b;
end

local function Craft (count)
	local index = Selection();
	if ( index ) then
		DoTradeSkill(index, count);
	end
	frame.count:ClearFocus();
end

local function Step (by)
	local count = math.min(MAX_COUNT, math.max(1, frame.count:GetNumber() + by));
	frame.count:SetNumber(count);
end

frame.createAll = FlatButton("ZepCraftingFrameCreateAll", CREATE_ALL, 90);
frame.createAll:SetPoint("BOTTOMLEFT", 10, 10);
frame.createAll:SetScript("OnClick", function ()
	local index = Selection();
	local available = index and select(3, GetTradeSkillInfo(index)) or 0;
	if ( available > 0 ) then
		frame.count:SetNumber(available);
		Craft(available);
	end
end);

frame.create = FlatButton("ZepCraftingFrameCreate", CREATE, 90);
frame.create:SetPoint("BOTTOMRIGHT", -10, 10);
frame.create:SetScript("OnClick", function () Craft(math.max(1, frame.count:GetNumber())); end);

frame.minus = FlatButton("ZepCraftingFrameMinus", "-", 22);
frame.minus:SetPoint("LEFT", frame.createAll, "RIGHT", 12, 0);
frame.minus:SetScript("OnClick", function () Step(-1); end);

frame.count = CreateFrame("EditBox", "ZepCraftingFrameCount", detail);
frame.count:SetSize(44, 22);
frame.count:SetPoint("LEFT", frame.minus, "RIGHT", 3, 0);
frame.count:SetAutoFocus(false);
frame.count:SetNumeric(true);
frame.count:SetMaxLetters(3);
frame.count:SetFontObject(GameFontHighlightSmall);
frame.count:SetJustifyH("CENTER");
Flat(frame.count, BG);
frame.count:SetNumber(1);
frame.count:SetScript("OnEscapePressed", function (self) self:ClearFocus(); end);
frame.count:SetScript("OnEnterPressed", function (self) self:ClearFocus(); end);
frame.count:SetScript("OnEditFocusGained", function (self) self:HighlightText(); end);
frame.count:SetScript("OnEditFocusLost", function (self)
	self:HighlightText(0, 0);
	if ( self:GetNumber() < 1 ) then self:SetNumber(1); end
end);

frame.plus = FlatButton("ZepCraftingFramePlus", "+", 22);
frame.plus:SetPoint("LEFT", frame.count, "RIGHT", 3, 0);
frame.plus:SetScript("OnClick", function () Step(1); end);

-- ---------------------------------------------------------------------------------------------------------------------
-- Update
-- ---------------------------------------------------------------------------------------------------------------------

local function UpdateList (selected)
	local total = GetNumTradeSkills();
	FauxScrollFrame_Update(frame.scroll, total, ROWS, ROW_H);
	local offset = FauxScrollFrame_GetOffset(frame.scroll);
	for i, b in ipairs(rows) do
		local index = i + offset;
		local name, kind, available, expanded = nil, nil, 0, nil;
		if ( index <= total ) then
			name, kind, available, expanded = GetTradeSkillInfo(index);
		end
		if ( name ) then
			local header = kind == "header";
			b:SetID(index);
			b.sign:SetText(header and (expanded and "-" or "+") or "");
			b.text:SetText(name);
			b.text:SetTextColor(unpack(DIFFICULTY[kind] or DIFFICULTY.trivial));
			b.count:SetText(not header and available > 0 and "[" .. available .. "]" or "");
			if ( index == selected ) then b.bg:Show(); else b.bg:Hide(); end
			b:Show();
		else
			b:Hide();
		end
	end
end

local function UpdateDetail (index)
	if ( not index ) then
		detail:Hide();
		return;
	end
	detail:Show();

	local name, kind, _, _, verb = GetTradeSkillInfo(index);
	local creatable = true;
	detail.name:SetText(name);
	detail.name:SetTextColor(unpack(DIFFICULTY[kind] or DIFFICULTY.trivial));
	detail.icon.texture:SetTexture(GetTradeSkillIcon(index));
	local low, high = GetTradeSkillNumMade(index);
	detail.icon.made:SetText(high and high > 1 and (low == high and high or low .. "-" .. high) or "");

	local tools = BuildColoredListString(GetTradeSkillTools(index));
	detail.tools:SetText(tools and REQUIRES_LABEL .. " " .. tools or "");

	local info, cooldown = GetTradeSkillDescription(index) or "", GetTradeSkillCooldown(index);
	if ( cooldown ) then
		info = "|cffff2020" .. COOLDOWN_REMAINING .. " " .. SecondsToTime(cooldown) .. "|r" .. (info ~= "" and "\n" or "") .. info;
	end
	detail.info:SetText(info ~= "" and info or " ");

	local count = GetTradeSkillNumReagents(index);
	if ( count > 0 ) then detail.reagentLabel:Show(); else detail.reagentLabel:Hide(); end
	for i, b in ipairs(reagents) do
		if ( i <= count ) then
			local reagent, texture, need, have = GetTradeSkillReagentInfo(index, i);
			local enough = reagent and have >= need;
			creatable = creatable and enough;
			b.icon:SetTexture(texture or "Interface\\Icons\\INV_Misc_QuestionMark");
			b.icon:SetVertexColor(enough and 1 or 0.5, enough and 1 or 0.5, enough and 1 or 0.5);
			b.text:SetText(reagent or "");
			b.text:SetTextColor(enough and 1 or 0.5, enough and 1 or 0.5, enough and 1 or 0.5);
			b.count:SetText(reagent and have .. " / " .. need or "");
			b.count:SetTextColor(enough and 0.25 or 1, enough and 0.75 or 0.25, 0.25);
			b:Show();
		else
			b:Hide();
		end
	end

	-- Enchants are cast on one item at a time: no count, no Create All.
	frame.create:SetText(verb or CREATE);
	for _, b in ipairs({ frame.createAll, frame.minus, frame.count, frame.plus }) do
		if ( verb ) then b:Hide(); else b:Show(); end
	end
	if ( creatable ) then
		frame.create:Enable();
		frame.createAll:Enable();
	else
		frame.create:Disable();
		frame.createAll:Disable();
	end
end

function Refresh ()
	if ( not frame:IsShown() or state.busy ) then
		return;
	end
	state.busy = true;   -- the filter and selection calls below announce a list update themselves
	state.open = not IsTradeSkillLinked() and OpenProfession() or nil;
	state.last = state.open or state.last;   -- /crafting reopens on it
	local known = UpdateTabs();
	local ready = state.open and ListReady();
	if ( ready ) then
		if ( state.resetFilters ) then
			state.resetFilters = nil;
			ResetFilters();
		end
		if ( not Selection() ) then
			SelectDefault();
		end
		local line, rank, maxRank = GetTradeSkillLine();
		frame.title:SetText(line);
		frame.rank:SetMinMaxValues(0, math.max(1, maxRank));
		frame.rank:SetValue(rank);
		frame.rank.text:SetText(rank .. " / " .. maxRank);
		frame.rank:Show();
		frame.list:Show();
		frame.message:Hide();
		local selected = Selection();
		UpdateList(selected);
		UpdateDetail(selected);
	else
		frame.title:SetText(state.open and (GetTradeSkillLine()) or TRADE_SKILLS);
		frame.message:SetText(known == 0 and "You have not learned a crafting profession yet."
			or state.open and "Loading recipes..." or "Choose a profession on the left.");
		frame.message:Show();
		frame.rank:Hide();
		frame.list:Hide();
		detail:Hide();
	end
	state.busy = nil;
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Opening, closing, and the stock window
-- ---------------------------------------------------------------------------------------------------------------------

local function Owns ()
	return frame:IsShown() and not IsTradeSkillLinked() and OpenProfession();
end

-- UIParent loads and shows the stock window on TRADE_SKILL_SHOW. Its Show function exists only once the
-- load-on-demand addon is in, so it is wrapped here, where UIParent asks for the addon just before calling it.
local stockLoadUI = TradeSkillFrame_LoadUI;
local wrapped;
function TradeSkillFrame_LoadUI ()
	if ( not Owns() ) then
		stockLoadUI();
	end
	if ( TradeSkillFrame_Show and TradeSkillFrame_Show ~= wrapped ) then
		local stockShow = TradeSkillFrame_Show;
		wrapped = function ()
			if ( not Owns() ) then
				stockShow();
			end
		end
		TradeSkillFrame_Show = wrapped;
	end
end

function ZepCrafting_Toggle ()
	if ( frame:IsShown() ) then
		frame:Hide();
		return;
	end
	local index = not IsTradeSkillLinked() and OpenProfession();
	if ( TradeSkillFrame and TradeSkillFrame:IsShown() ) then
		HideUIPanel(TradeSkillFrame);   -- closes the client's profession too
	end
	index = index or state.last;
	if ( not index or not KnownSpell(PROFESSIONS[index]) ) then
		index = nil;
		for i, prof in ipairs(PROFESSIONS) do
			if ( KnownSpell(prof) ) then
				index = i;
				break;
			end
		end
	end
	frame:Show();
	if ( index ) then
		OpenTab(index);
	end
end

frame:SetScript("OnShow", function ()
	PlaySound("igCharacterInfoOpen");
	state.resetFilters, state.busy = true, nil;
	Refresh();
end);
frame:SetScript("OnHide", function ()
	PlaySound("igCharacterInfoClose");
	state.open = nil;
	-- A profession link or another profession window has taken over the client's list: leave it open.
	if ( not state.handOver ) then
		CloseTradeSkill();
	end
end);

frame:RegisterEvent("TRADE_SKILL_SHOW");
frame:RegisterEvent("TRADE_SKILL_UPDATE");
frame:RegisterEvent("TRADE_SKILL_FILTER_UPDATE");
frame:RegisterEvent("TRADE_SKILL_CLOSE");
frame:RegisterEvent("UPDATE_TRADESKILL_RECAST");
frame:RegisterEvent("SPELLS_CHANGED");
frame:SetScript("OnEvent", function (self, event)
	if ( not self:IsShown() ) then
		return;
	end
	if ( event == "TRADE_SKILL_SHOW" ) then
		if ( not Owns() ) then
			state.handOver = true;
			self:Hide();
			state.handOver = nil;
			return;
		end
		state.resetFilters = true;
		ScrollToTop();
		Refresh();
	elseif ( event == "TRADE_SKILL_CLOSE" ) then
		self:Hide();
	elseif ( event == "UPDATE_TRADESKILL_RECAST" ) then
		frame.count:SetNumber(GetTradeskillRepeatCount());
	else
		Refresh();
	end
end);

SLASH_ZEPCRAFTING1 = "/crafting";
SLASH_ZEPCRAFTING2 = "/craft";
SlashCmdList["ZEPCRAFTING"] = function () ZepCrafting_Toggle(); end
