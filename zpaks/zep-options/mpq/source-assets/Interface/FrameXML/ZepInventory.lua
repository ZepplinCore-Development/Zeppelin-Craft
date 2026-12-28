-- ACF-249 Built-in inventory: the client's own bag window (loaded from ZepFrameXML.toc, not an addon), in the flat
-- ElvUI look, with the account's Item Vault as a second tab.
--   Bags   the backpack and bags 1-4 as one grid: quality borders, item level on gear, search, free slots, money.
--          Alt + right-click a stack sends it to the vault (trade goods on the vault whitelist only, the server says
--          which); every other click is the stock bag button's.
--   Vault  every item the account holds in the Item Vault with its count. Click takes one full stack to the bags
--          (for trading, mail, the auction house); shift-click links it. Profession windows craft from the vault
--          without taking anything out (ACF-249 phase 1).
--   Deposit (both tabs) sends every whitelisted stack in the bags to the vault.
--   Sort (Bags tab) asks the server to merge stacks and order the backpack and general bags (ZepSortBags, core
--          ZepItemVault::SortBags); profession bags keep their own order.
--   Item tint (as ElvUI): red icon = you can't use it (a red line in its tooltip: level, skill, class, broken);
--          recipes: green = already known, red = can't learn yet, none = learnable now.
--   Bag bar toggle (Bags tab) shows the four bag slots above the grid: drop a bag on a slot to equip it, drag one
--          off to remove it; hovering a slot dims every other bag's items.
--   Bag columns (Interface options, "Inventory" page): 8 to 20, default 12, both tabs; kept per account.
-- Vault order = ZepVaultOrderData.lua (`zep build vault-order`, from the world table zep_item_vault_allowed).
-- The keyring and the bank's own bags stay stock container frames. ElvUI's bag module is switched off while this
-- frame exists (add-elvui Init.lua / Core.lua). Needs the WowClient64 ZepItemVault extension for the vault: without
-- GetItemVaultItems the Vault tab and the Deposit button are hidden.

local MIN_COLS, DEFAULT_COLS, MAX_COLS = 8, 12, 20;
local COLS, SIZE, GAP, PAD = DEFAULT_COLS, 32, 3, 8;   -- COLS follows the Bag columns setting (SetColumns)
local HEADER, FOOTER = PAD + 20 + 8, 30;
local VAULT_COLS = COLS - 1;   -- the last column holds the Vault tab's scroll bar, so both tabs keep one width
local BAR = SIZE + GAP + 4;
local MIN_VAULT_ROWS = 6;
local BACKDROP = { bgFile = "Interface\\Buttons\\WHITE8X8", edgeFile = "Interface\\Buttons\\WHITE8X8", edgeSize = 1 };
local BG, BORDER, SLOT_BG = { 0.06, 0.06, 0.06, 0.92 }, { 0, 0, 0, 1 }, { 0.10, 0.10, 0.10, 1 };
local ACCENT = { 0.20, 0.80, 1.00 };
local QUEST_BORDER = { 1.0, 0.82, 0.0 };
-- Specialist bags (GetContainerNumFreeSlots' second value, the bag family bit): their slots take the family colour
-- as background and as a stripe along the bottom, so general items visibly don't go there. Colours as ElvUI's.
local FAMILY_COLORS = {
	[0x0001] = { 1.00, 0.69, 0.41 },   -- quiver
	[0x0002] = { 1.00, 0.69, 0.41 },   -- ammo pouch
	[0x0004] = { 1.00, 0.69, 0.41 },   -- soul bag
	[0x0008] = { 0.88, 0.73, 0.29 },   -- leatherworking
	[0x0010] = { 0.29, 0.30, 0.88 },   -- inscription
	[0x0020] = { 0.07, 0.71, 0.13 },   -- herbs
	[0x0040] = { 0.76, 0.02, 0.80 },   -- enchanting
	[0x0080] = { 0.91, 0.46, 0.18 },   -- engineering
	[0x0200] = { 0.03, 0.71, 0.81 },   -- gems
	[0x0400] = { 0.54, 0.40, 0.04 },   -- mining
};
local FAMILY_SHADE = 0.35;

local function FamilyColor (bag)
	if ( bag < 1 ) then
		return nil;
	end
	local _, family = GetContainerNumFreeSlots(bag);
	family = family or 0;
	for bit, color in pairs(FAMILY_COLORS) do
		if ( family % (bit * 2) >= bit ) then
			return color;
		end
	end
	return nil;
end
local NUM_BAGS = NUM_BAG_SLOTS or 4;

local HAS_VAULT = type(GetItemVaultItems) == "function";
local HAS_SORT = type(ZepSortBags) == "function";

local frame = CreateFrame("Frame", "ZepInventoryFrame", UIParent);
local state = { tab = "bags", search = "", vaultOffset = 0 };
local bagFrames, bagButtons, vaultButtons = {}, {}, {};
local vaultItems = {};

local function Flat (f, bg, border)
	f:SetBackdrop(BACKDROP);
	f:SetBackdropColor(unpack(bg or BG));
	f:SetBackdropBorderColor(unpack(border or BORDER));
end

local function SearchMatch (name)
	if ( state.search == "" ) then
		return true;
	end
	return name and string.find(string.lower(name), state.search, 1, true) ~= nil;
end

local function CountText (n)
	if ( n >= 100000 ) then
		return math.floor(n / 1000) .. "k";
	elseif ( n >= 10000 ) then
		return string.format("%.1fk", n / 1000);
	end
	return tostring(n);
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Frame
-- ---------------------------------------------------------------------------------------------------------------------

frame:Hide();
frame:SetFrameStrata("MEDIUM");
frame:SetToplevel(true);
frame:SetMovable(true);
frame:SetClampedToScreen(true);
frame:EnableMouse(true);
frame:RegisterForDrag("LeftButton");
frame:SetScript("OnDragStart", function (self) self:StartMoving(); end);
frame:SetScript("OnDragStop", function (self) self:StopMovingOrSizing(); self:SetUserPlaced(true); end);
frame:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -24, 200);
Flat(frame);
tinsert(UISpecialFrames, "ZepInventoryFrame");

-- One header row: tabs on the left; bag slots, sort, search and close on the right.
frame.close = CreateFrame("Button", "ZepInventoryFrameCloseButton", frame, "UIPanelCloseButton");
frame.close:SetSize(26, 26);
frame.close:SetPoint("TOPRIGHT", -PAD + 5, -PAD + 3);

local function TabButton (name, label, tab)
	local b = CreateFrame("Button", name, frame);
	b:SetSize(64, 20);
	Flat(b, SLOT_BG);
	b.text = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
	b.text:SetPoint("CENTER");
	b.text:SetText(label);
	b:SetHighlightTexture("Interface\\Buttons\\WHITE8X8");
	b:GetHighlightTexture():SetVertexColor(1, 1, 1, 0.08);
	b:SetScript("OnClick", function () ZepInventory_SetTab(tab); end);
	b.tab = tab;
	return b;
end

frame.bagsTab = TabButton("ZepInventoryFrameBagsTab", "Bags", "bags");
frame.bagsTab:SetPoint("TOPLEFT", PAD, -PAD);
frame.vaultTab = TabButton("ZepInventoryFrameVaultTab", "Vault", "vault");
frame.vaultTab:SetPoint("LEFT", frame.bagsTab, "RIGHT", 4, 0);

frame.search = CreateFrame("EditBox", "ZepInventoryFrameSearch", frame);
frame.search:SetSize(150, 20);
frame.search:SetPoint("TOPRIGHT", -PAD - 22, -PAD);
frame.search:SetAutoFocus(false);
frame.search:SetFontObject(ChatFontSmall or GameFontHighlightSmall);
frame.search:SetTextInsets(6, 6, 0, 0);
Flat(frame.search, SLOT_BG);
frame.search.hint = frame.search:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall");
frame.search.hint:SetPoint("LEFT", 6, 0);
frame.search.hint:SetText(SEARCH or "Search");
frame.search:SetScript("OnEscapePressed", function (self) self:SetText(""); self:ClearFocus(); end);
frame.search:SetScript("OnEnterPressed", function (self) self:ClearFocus(); end);
frame.search:SetScript("OnEditFocusGained", function (self) self.hint:Hide(); end);
frame.search:SetScript("OnEditFocusLost", function (self) if ( self:GetText() == "" ) then self.hint:Show(); end end);
frame.search:SetScript("OnTextChanged", function (self)
	state.search = string.lower(self:GetText() or "");
	if ( state.search ~= "" ) then
		self.hint:Hide();
	end
	ZepInventory_ApplySearch();
end);

local function IconButton (name, icon, tip, text)
	local b = CreateFrame("Button", name, frame);
	b:SetSize(20, 20);
	Flat(b, SLOT_BG);
	b.icon = b:CreateTexture(nil, "ARTWORK");
	b.icon:SetPoint("TOPLEFT", 1, -1);
	b.icon:SetPoint("BOTTOMRIGHT", -1, 1);
	b.icon:SetTexture(icon);
	b.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92);
	b:SetHighlightTexture("Interface\\Buttons\\WHITE8X8");
	b:GetHighlightTexture():SetVertexColor(1, 1, 1, 0.15);
	b:SetScript("OnEnter", function (self)
		GameTooltip:SetOwner(self, "ANCHOR_TOP");
		GameTooltip:SetText(tip);
		GameTooltip:AddLine(text, 1, 1, 1, true);
		GameTooltip:Show();
	end);
	b:SetScript("OnLeave", function () GameTooltip:Hide(); end);
	return b;
end

frame.sort = IconButton("ZepInventoryFrameSort", "Interface\\Icons\\INV_Misc_EngGizmos_swissArmy", "Sort bags",
	"Stacks partial stacks together and orders your bags: profession tools first, then by quality "
	.. "(best first) and type, quest items last. Profession bags are left as they are.");
frame.sort:SetPoint("RIGHT", frame.search, "LEFT", -4, 0);
frame.sort:SetScript("OnClick", function ()
	if ( InCombatLockdown() ) then
		UIErrorsFrame:AddMessage(ERR_NOT_IN_COMBAT, 1.0, 0.1, 0.1, 1.0);
		return;
	end
	ZepSortBags();
end);

frame.barToggle = IconButton("ZepInventoryFrameBagBarToggle", "Interface\\Icons\\INV_Misc_Bag_08", "Bag slots",
	"Shows your four bag slots. Drop a bag on a slot to equip it.");
frame.barToggle:SetPoint("RIGHT", frame.sort, "LEFT", -4, 0);
frame.barToggle:SetScript("OnClick", function ()
	state.showBar = not state.showBar;
	ZepInventory_Update();
end);

-- The key ring stays the stock container (bag -2, not ours): this only opens it.
frame.keyring = IconButton("ZepInventoryFrameKeyRing", "Interface\\Icons\\INV_Misc_Key_14", KEYRING or "Key Ring",
	"Shows your key ring's slots at the top of your bags.");
frame.keyring:SetPoint("RIGHT", frame.barToggle, "LEFT", -4, 0);
frame.keyring:SetScript("OnClick", function ()
	state.showKeys = not state.showKeys;
	ZepInventory_Update();
end);

if ( not HAS_SORT ) then
	frame.sort:Hide();
	frame.barToggle:ClearAllPoints();
	frame.barToggle:SetPoint("RIGHT", frame.search, "LEFT", -4, 0);
end

frame.money = CreateFrame("Frame", "ZepInventoryFrameMoney", frame, "SmallMoneyFrameTemplate");
frame.money:SetPoint("BOTTOMRIGHT", 4, 9);

frame.status = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
frame.status:SetPoint("BOTTOMLEFT", PAD, 11);

frame.deposit = CreateFrame("Button", "ZepInventoryFrameDeposit", frame);
frame.deposit:SetSize(74, 18);
frame.deposit:SetPoint("BOTTOMLEFT", PAD, 7);
Flat(frame.deposit, SLOT_BG, { ACCENT[1] * 0.6, ACCENT[2] * 0.6, ACCENT[3] * 0.6, 1 });
frame.deposit.text = frame.deposit:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall");
frame.deposit.text:SetPoint("CENTER");
frame.deposit.text:SetText("Deposit");
frame.deposit:SetHighlightTexture("Interface\\Buttons\\WHITE8X8");
frame.deposit:GetHighlightTexture():SetVertexColor(ACCENT[1], ACCENT[2], ACCENT[3], 0.15);
frame.deposit:SetScript("OnClick", function () ItemVaultDepositAll(); end);
frame.deposit:SetScript("OnEnter", function (self)
	GameTooltip:SetOwner(self, "ANCHOR_TOP");
	GameTooltip:SetText("Deposit trade goods");
	GameTooltip:AddLine("Moves every trade good in your bags into the Item Vault, shared by all characters on your "
		.. "account. Profession windows craft straight from the vault.", 1, 1, 1, true);
	GameTooltip:AddLine("Alt + right-click a stack to deposit only that stack.", ACCENT[1], ACCENT[2], ACCENT[3], true);
	GameTooltip:Show();
end);
frame.deposit:SetScript("OnLeave", function () GameTooltip:Hide(); end);

frame.bags = CreateFrame("Frame", "ZepInventoryFrameBags", frame);
frame.bags:SetPoint("TOPLEFT", PAD, -HEADER);

frame.vault = CreateFrame("Frame", "ZepInventoryFrameVault", frame);
frame.vault:SetPoint("TOPLEFT", PAD, -HEADER);
frame.vault:Hide();
frame.vault:EnableMouseWheel(true);

frame.vault.empty = frame.vault:CreateFontString(nil, "OVERLAY", "GameFontDisable");
frame.vault.empty:SetPoint("TOPLEFT", 12, -12);
frame.vault.empty:SetPoint("BOTTOMRIGHT", -12, 12);
frame.vault.empty:SetJustifyH("CENTER");
frame.vault.empty:SetText("The vault is empty.\n\nTrade goods you deposit are kept here for every character on your "
	.. "account, and your profession windows craft straight from them.");

frame.vault.scroll = CreateFrame("ScrollFrame", "ZepInventoryVaultScroll", frame.vault, "FauxScrollFrameTemplate");
frame.vault.scroll:SetPoint("TOPLEFT");
frame.vault.scroll:SetPoint("BOTTOMRIGHT", -(SIZE + GAP) - 2, 0);
frame.vault.scroll:SetScript("OnVerticalScroll", function (self, offset)
	FauxScrollFrame_OnVerticalScroll(self, offset, SIZE + GAP, ZepInventory_UpdateVault);
end);

-- Bag bar: the four equipped-bag slots (inventory slots Bag0Slot-Bag3Slot, the stock CharacterBagNSlot ids).
frame.bar = CreateFrame("Frame", "ZepInventoryFrameBagBar", frame);
frame.bar:SetPoint("TOPLEFT", PAD, -HEADER);
frame.bar:SetSize(4 * (SIZE + GAP), SIZE);
frame.bar:Hide();
frame.barSlots = {};

for i = 1, NUM_BAGS do
	local b = CreateFrame("Button", "ZepInventoryBagBarSlot" .. i, frame.bar, "ItemButtonTemplate");
	b:SetID((GetInventorySlotInfo("Bag" .. (i - 1) .. "Slot")));
	b.bag = i;
	b:SetSize(SIZE, SIZE);
	b:SetNormalTexture("");
	Flat(b, SLOT_BG);
	local icon = _G[b:GetName() .. "IconTexture"];
	icon:ClearAllPoints();
	icon:SetPoint("TOPLEFT", 1, -1);
	icon:SetPoint("BOTTOMRIGHT", -1, 1);
	icon:SetTexCoord(0.08, 0.92, 0.08, 0.92);
	b.size = b:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall");
	b.size:SetPoint("BOTTOMRIGHT", -1, 2);
	b:SetPoint("TOPLEFT", (i - 1) * (SIZE + GAP), 0);
	b:RegisterForDrag("LeftButton");
	b:RegisterForClicks("LeftButtonUp", "RightButtonUp");
	b:SetScript("OnClick", function (self)
		if ( CursorHasItem() ) then
			PutItemInBag(self:GetID());
		end
	end);
	b:SetScript("OnReceiveDrag", function (self) PutItemInBag(self:GetID()); end);
	b:SetScript("OnDragStart", function (self) PickupBagFromSlot(self:GetID()); end);
	b:SetScript("OnEnter", function (self)
		BagSlotButton_OnEnter(self);
		state.hoverBag = self.bag;
		ZepInventory_ApplySearch();
	end);
	b:SetScript("OnLeave", function ()
		GameTooltip:Hide();
		ResetCursor();
		state.hoverBag = nil;
		ZepInventory_ApplySearch();
	end);
	frame.barSlots[i] = b;
end

local function UpdateBagBar ()
	for _, b in ipairs(frame.barSlots) do
		local texture = GetInventoryItemTexture("player", b:GetID());
		local icon = _G[b:GetName() .. "IconTexture"];
		if ( texture ) then
			icon:SetTexture(texture);
			b.size:SetText(GetContainerNumSlots(b.bag));
		else
			icon:SetTexture("Interface\\PaperDoll\\UI-PaperDoll-Slot-Bag");
			b.size:SetText("");
		end
		SetItemButtonDesaturated(b, IsInventoryItemLocked(b:GetID()));
		local quality = GetInventoryItemQuality("player", b:GetID());
		if ( quality and quality >= 2 ) then
			b:SetBackdropBorderColor(GetItemQualityColor(quality));
		else
			b:SetBackdropBorderColor(unpack(BORDER));
		end
	end
end

if ( not HAS_VAULT ) then
	frame.vaultTab:Hide();
	frame.deposit:Hide();
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Bag buttons (stock ContainerFrameItemButtonTemplate: the parent's ID is the bag, the button's ID the slot)
-- ---------------------------------------------------------------------------------------------------------------------

local function StyleSlot (button)
	local name = button:GetName();
	button:SetSize(SIZE, SIZE);
	button:SetNormalTexture("");
	Flat(button, SLOT_BG);

	local icon = _G[name .. "IconTexture"];
	icon:ClearAllPoints();
	icon:SetPoint("TOPLEFT", 1, -1);
	icon:SetPoint("BOTTOMRIGHT", -1, 1);
	icon:SetTexCoord(0.08, 0.92, 0.08, 0.92);

	local count = _G[name .. "Count"];
	count:ClearAllPoints();
	count:SetPoint("BOTTOMRIGHT", -1, 2);

	local cooldown = _G[name .. "Cooldown"];
	if ( cooldown ) then
		cooldown:ClearAllPoints();
		cooldown:SetAllPoints(icon);
	end

	local quest = _G[name .. "IconQuestTexture"];
	if ( quest ) then
		quest:ClearAllPoints();
		quest:SetAllPoints(icon);
	end

	button.ilvl = button:CreateFontString(nil, "OVERLAY", "NumberFontNormalSmall");
	button.ilvl:SetPoint("TOPLEFT", 2, -2);
	button.icon = icon;

	button.family = button:CreateTexture(nil, "ARTWORK");
	button.family:SetTexture("Interface\\Buttons\\WHITE8X8");
	button.family:SetPoint("BOTTOMLEFT", 1, 1);
	button.family:SetPoint("BOTTOMRIGHT", -1, 1);
	button.family:SetHeight(3);
	button.family:Hide();
end

local function DepositClick (self, button)
	if ( button == "RightButton" and IsAltKeyDown() and HAS_VAULT ) then
		local bag, slot = self:GetParent():GetID(), self:GetID();
		if ( GetContainerItemLink(bag, slot) ) then
			ItemVaultDeposit(bag, slot);
		end
		return true;
	end
end

local function BagButton (bag, slot)
	bagButtons[bag] = bagButtons[bag] or {};
	local button = bagButtons[bag][slot];
	if ( button ) then
		return button;
	end

	button = CreateFrame("Button", "ZepInventoryBag" .. (bag < 0 and "Keys" or bag) .. "Slot" .. slot, bagFrames[bag],
		"ContainerFrameItemButtonTemplate");
	button:SetID(slot);
	StyleSlot(button);

	local stockClick = button:GetScript("OnClick");
	button:SetScript("OnClick", function (self, mouse, down)
		if ( not DepositClick(self, mouse) ) then
			stockClick(self, mouse, down);
		end
	end);

	bagButtons[bag][slot] = button;
	return button;
end

-- The key ring (bag -2) is a section at the top of the grid, shown with the key button; its slots are not counted
-- in the free/total line.
local KEYS = KEYRING_CONTAINER or -2;
local KEY_GAP = 6;
for _, bag in ipairs({ KEYS, 0, 1, 2, 3, 4 }) do
	if ( bag == KEYS or bag <= NUM_BAGS ) then
		bagFrames[bag] = CreateFrame("Frame", "ZepInventoryBag" .. (bag < 0 and "Keys" or bag), frame.bags);
		bagFrames[bag]:SetID(bag);
		bagFrames[bag]:SetAllPoints(frame.bags);
	end
end

-- Item tint: read the item's tooltip once per item link and remember the answer until the character changes
-- (level, skills, spells or recipes learned, talents). A recipe's tooltip carries the made item's tooltip after
-- its own lines; only the recipe's own lines count, so a recipe is not red for its product's armour type or level.
local RED_TINT, KNOWN_TINT = { 1, 0.25, 0.25 }, { 0.35, 1, 0.35 };
local usability = {};
local scanner = CreateFrame("GameTooltip", "ZepInventoryScanTip", nil, "GameTooltipTemplate");

local function IsRed (fontString)
	if ( not fontString or not fontString:IsShown() or (fontString:GetText() or "") == "" ) then
		return false;
	end
	local r, g, b = fontString:GetTextColor();
	return r > 0.95 and g < 0.2 and b < 0.2;
end

-- First line of the made item inside a recipe's tooltip. The client puts the blank line in the name itself
-- ("\nGreen Whelp Armor"), not in a line of its own; an item it has not cached yet is one red "Retrieving" line.
local function StartsMadeItem (text)
	return text == RETRIEVING_ITEM_INFO or text:sub(1, 1) == "\n";
end

local function Usability (bag, slot, link, itemType)
	local cached = usability[link];
	if ( cached ~= nil ) then
		return cached or nil;
	end
	local isRecipe = itemType == "Recipe";
	scanner:SetOwner(WorldFrame, "ANCHOR_NONE");
	scanner:SetBagItem(bag, slot);
	local result = false;
	for i = 2, scanner:NumLines() do
		local left = _G["ZepInventoryScanTipTextLeft" .. i];
		local text = left:GetText() or "";
		if ( isRecipe and StartsMadeItem(text) ) then
			break;
		end
		if ( text == ITEM_SPELL_KNOWN ) then
			result = "known";
			break;
		end
		if ( IsRed(left) or IsRed(_G["ZepInventoryScanTipTextRight" .. i]) ) then
			result = "red";
			break;
		end
	end
	scanner:Hide();
	usability[link] = result;
	return result or nil;
end

local function UpdateSlot (bag, button)
	local slot = button:GetID();
	local texture, count, locked, _, readable = GetContainerItemInfo(bag, slot);
	local link = GetContainerItemLink(bag, slot);

	SetItemButtonTexture(button, texture);
	SetItemButtonCount(button, count);
	SetItemButtonDesaturated(button, locked, 0.5, 0.5, 0.5);
	button.hasItem = texture and 1 or nil;
	button.readable = readable;
	button.itemName = nil;
	button.ilvl:SetText("");

	local r, g, b = BORDER[1], BORDER[2], BORDER[3];
	local tint;
	if ( link ) then
		local name, _, quality, itemLevel, _, itemType, _, _, equipLoc = GetItemInfo(link);
		button.itemName = name;
		tint = name and not locked and Usability(bag, slot, link, itemType);
		if ( quality and quality >= 2 ) then
			r, g, b = GetItemQualityColor(quality);
		end
		if ( itemLevel and itemLevel > 1 and equipLoc and equipLoc ~= "" and equipLoc ~= "INVTYPE_BAG"
			and quality and quality >= 2 ) then
			button.ilvl:SetText(itemLevel);
		end
	end

	local quest = _G[button:GetName() .. "IconQuestTexture"];
	local isQuestItem, questId, isActive = GetContainerItemQuestInfo(bag, slot);
	if ( questId and not isActive ) then
		quest:SetTexture(TEXTURE_ITEM_QUEST_BANG);
		quest:Show();
	else
		quest:Hide();
	end
	if ( questId or isQuestItem ) then
		r, g, b = QUEST_BORDER[1], QUEST_BORDER[2], QUEST_BORDER[3];
	end
	button:SetBackdropBorderColor(r, g, b, 1);

	local family = button.familyColor;
	if ( family ) then
		button:SetBackdropColor(family[1] * FAMILY_SHADE, family[2] * FAMILY_SHADE, family[3] * FAMILY_SHADE, 1);
		button.family:SetVertexColor(family[1], family[2], family[3], 1);
		button.family:Show();
	else
		button:SetBackdropColor(unpack(SLOT_BG));
		button.family:Hide();
	end

	if ( texture ) then
		ContainerFrame_UpdateCooldown(bag, button);
	else
		_G[button:GetName() .. "Cooldown"]:Hide();
	end
	-- after the cooldown update: it resets the icon colour (white, or grey while the item can't be used yet)
	if ( tint and button.icon:GetVertexColor() > 0.99 ) then
		local c = tint == "red" and RED_TINT or KNOWN_TINT;
		button.icon:SetVertexColor(c[1], c[2], c[3]);
	end

	button:SetAlpha(SearchMatch(button.itemName) and 1 or 0.25);
end

-- Lays the bags out as one grid; returns the number of rows.
local function LayoutBags ()
	local index, free, total, offset = 0, 0, 0, 0;
	state.keyRows = 0;
	for _, bag in ipairs({ KEYS, 0, 1, 2, 3, 4 }) do
		if ( bag <= NUM_BAGS ) then
			local size;
			if ( bag == KEYS ) then
				size = (state.showKeys and state.tab == "bags") and (GetKeyRingSize() or 0) or 0;
			else
				size = GetContainerNumSlots(bag) or 0;
			end
			local slots = bagButtons[bag] or {};
			local family = FamilyColor(bag);
			for slot = 1, math.max(size, #slots) do
				if ( slot <= size ) then
					local button = BagButton(bag, slot);
					local row, col = math.floor(index / COLS), index % COLS;
					button:ClearAllPoints();
					button:SetPoint("TOPLEFT", frame.bags, "TOPLEFT", col * (SIZE + GAP), -row * (SIZE + GAP) - offset);
					button:Show();
					button.familyColor = family;
					UpdateSlot(bag, button);
					index = index + 1;
				elseif ( slots[slot] ) then
					slots[slot]:Hide();
				end
			end
			if ( bag == KEYS ) then
				if ( index > 0 ) then
					-- The bags start on a fresh row, a little below the keys.
					state.keyRows = math.ceil(index / COLS);
					index = state.keyRows * COLS;
					offset = KEY_GAP;
				end
			else
				free = free + (GetContainerNumFreeSlots(bag) or 0);
				total = total + size;
			end
		end
	end
	state.free, state.total = free, total;
	return math.max(1, math.ceil(index / COLS));
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Vault
-- ---------------------------------------------------------------------------------------------------------------------

local function VaultButton (i)
	local button = vaultButtons[i];
	if ( button ) then
		return button;
	end

	button = CreateFrame("Button", "ZepInventoryVaultItem" .. i, frame.vault);
	button:SetSize(SIZE, SIZE);
	button:SetFrameLevel(frame.vault.scroll:GetFrameLevel() + 2);
	Flat(button, SLOT_BG);
	button.icon = button:CreateTexture(nil, "ARTWORK");
	button.icon:SetPoint("TOPLEFT", 1, -1);
	button.icon:SetPoint("BOTTOMRIGHT", -1, 1);
	button.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92);
	button.count = button:CreateFontString(nil, "OVERLAY", "NumberFontNormal");
	button.count:SetPoint("BOTTOMRIGHT", -1, 2);
	button:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square");
	button:GetHighlightTexture():SetBlendMode("ADD");
	button:RegisterForClicks("LeftButtonUp", "RightButtonUp");

	button:SetScript("OnClick", function (self)
		if ( not self.itemId ) then
			return;
		end
		if ( IsModifiedClick() ) then
			local _, link = GetItemInfo(self.itemId);
			if ( link ) then
				HandleModifiedItemClick(link);
			end
			return;
		end
		ItemVaultWithdraw(self.itemId);
	end);

	button:SetScript("OnEnter", function (self)
		if ( not self.itemId ) then
			return;
		end
		GameTooltip:SetOwner(self, self:GetRight() >= GetScreenWidth() / 2 and "ANCHOR_LEFT" or "ANCHOR_RIGHT");
		GameTooltip:SetHyperlink("item:" .. self.itemId);
		GameTooltip:AddLine(" ");
		GameTooltip:AddDoubleLine("In the Item Vault", self.vaultCount, ACCENT[1], ACCENT[2], ACCENT[3], 1, 1, 1);
		GameTooltip:AddLine("Click to take a stack to your bags.", 0.6, 0.6, 0.6);
		GameTooltip:Show();
	end);
	button:SetScript("OnLeave", function () GameTooltip:Hide(); end);

	vaultButtons[i] = button;
	return button;
end

-- Sort key: item class, subclass, name; an item the client has not cached yet sorts last by id.
local function RebuildVaultItems ()
	wipe(vaultItems);
	local missing = false;
	for _, itemId in ipairs(GetItemVaultItems()) do
		local name, _, quality, _, _, class, subclass = GetItemInfo(itemId);
		if ( not name ) then
			missing = true;
		end
		if ( SearchMatch(name) or (not name and state.search == "") ) then
			tinsert(vaultItems, { id = itemId, name = name or "", class = class or "~", subclass = subclass or "",
				quality = quality, count = GetItemVaultCount(itemId) });
		end
	end
	local order = ZepVaultOrder or {};
	table.sort(vaultItems, function (a, b)
		local ra, rb = order[a.id], order[b.id];
		if ( ra and rb and ra ~= rb ) then
			return ra < rb;
		elseif ( (ra ~= nil) ~= (rb ~= nil) ) then
			return ra ~= nil;
		elseif ( a.class ~= b.class ) then
			return a.class < b.class;
		elseif ( a.subclass ~= b.subclass ) then
			return a.subclass < b.subclass;
		elseif ( a.name ~= b.name ) then
			return a.name < b.name;
		end
		return a.id < b.id;
	end);
	state.vaultMissing = missing;
end

function ZepInventory_UpdateVault ()
	local rows = state.rows or MIN_VAULT_ROWS;
	local total = math.ceil(#vaultItems / VAULT_COLS);
	FauxScrollFrame_Update(frame.vault.scroll, total, rows, SIZE + GAP);
	local offset = FauxScrollFrame_GetOffset(frame.vault.scroll);

	for i = 1, rows * VAULT_COLS do
		local button = VaultButton(i);
		local entry = vaultItems[offset * VAULT_COLS + i];
		if ( entry ) then
			local row, col = math.floor((i - 1) / VAULT_COLS), (i - 1) % VAULT_COLS;
			button:ClearAllPoints();
			button:SetPoint("TOPLEFT", frame.vault, "TOPLEFT", col * (SIZE + GAP), -row * (SIZE + GAP));
			button.itemId, button.vaultCount = entry.id, entry.count;
			button.icon:SetTexture(GetItemIcon(entry.id));
			button.count:SetText(CountText(entry.count));
			if ( entry.quality and entry.quality >= 2 ) then
				button:SetBackdropBorderColor(GetItemQualityColor(entry.quality));
			else
				button:SetBackdropBorderColor(unpack(BORDER));
			end
			button:Show();
		else
			button.itemId = nil;
			button:Hide();
		end
	end
	for i = rows * VAULT_COLS + 1, #vaultButtons do
		vaultButtons[i]:Hide();
	end

	if ( #vaultItems == 0 and state.search == "" ) then
		frame.vault.empty:Show();
	else
		frame.vault.empty:Hide();
	end
end

-- Items the client has never seen have no name or class until the server answers a query; one tooltip query
-- each, then a re-sort a moment later.
local scanTip = CreateFrame("GameTooltip", "ZepInventoryScanTooltip", nil, "GameTooltipTemplate");
local function QueryMissing ()
	if ( not state.vaultMissing or state.queried ) then
		return;
	end
	state.queried = true;
	scanTip:SetOwner(WorldFrame, "ANCHOR_NONE");
	for _, itemId in ipairs(GetItemVaultItems()) do
		if ( not GetItemInfo(itemId) ) then
			scanTip:SetHyperlink("item:" .. itemId);
		end
	end
	scanTip:Hide();
	state.requery = GetTime() + 1.5;
end

frame.vault:SetScript("OnMouseWheel", function (self, delta)
	local bar = _G["ZepInventoryVaultScrollScrollBar"];
	if ( bar and bar:IsShown() ) then
		bar:SetValue(bar:GetValue() - delta * (SIZE + GAP));
	end
end);

-- ---------------------------------------------------------------------------------------------------------------------
-- Update
-- ---------------------------------------------------------------------------------------------------------------------

local function SetTabLook (tab, active)
	if ( active ) then
		tab:SetBackdropBorderColor(ACCENT[1], ACCENT[2], ACCENT[3], 1);
		if ( tab.text ) then
			tab.text:SetTextColor(1, 1, 1);
		end
	else
		tab:SetBackdropBorderColor(unpack(BORDER));
		if ( tab.text ) then
			tab.text:SetTextColor(0.6, 0.6, 0.6);
		end
	end
end

-- The header keeps one row at every width: the search box gives way first, below 10 columns the tabs get narrower too.
local TAB_WIDTH, NARROW_TAB_WIDTH, SEARCH_WIDTH = 64, 48, 150;
local function LayoutHeader (total)
	local tab = COLS < 10 and NARROW_TAB_WIDTH or TAB_WIDTH;
	frame.bagsTab:SetWidth(tab);
	frame.vaultTab:SetWidth(tab);
	local tabs = PAD + tab * 2 + 4;
	local buttons = 3 * 24 + PAD + 22;   -- key ring, bag slots, sort; the close button
	frame.search:SetWidth(math.min(SEARCH_WIDTH, total - tabs - PAD - buttons));
end

function ZepInventory_Update ()
	state.dirty = nil;
	local bagRows = LayoutBags();
	local rows = state.tab == "vault" and math.max(bagRows, MIN_VAULT_ROWS) or bagRows;
	state.rows = rows;

	local width = COLS * SIZE + (COLS - 1) * GAP;
	local height = rows * SIZE + (rows - 1) * GAP + (state.keyRows > 0 and state.tab == "bags" and KEY_GAP or 0);
	local bar = state.showBar and state.tab == "bags";
	local gridTop = HEADER + (bar and BAR or 0);
	frame.bags:SetSize(width, height);
	frame.vault:SetSize(width, height);
	frame.bags:ClearAllPoints();
	frame.bags:SetPoint("TOPLEFT", PAD, -gridTop);
	if ( bar ) then
		UpdateBagBar();
		frame.bar:Show();
	else
		frame.bar:Hide();
	end
	LayoutHeader(width + PAD * 2);
	SetTabLook(frame.barToggle, bar);
	SetTabLook(frame.keyring, state.showKeys);

	-- Grow and shrink from the top right corner, so the tabs and the close button stay under the pointer when
	-- the height changes (tab switch, a bag equipped).
	local right, top = frame:GetRight(), frame:GetTop();
	if ( right and top ) then
		frame:ClearAllPoints();
		frame:SetPoint("TOPRIGHT", UIParent, "BOTTOMLEFT", right, top);
	end
	frame:SetSize(width + PAD * 2, height + gridTop + FOOTER);

	SetTabLook(frame.bagsTab, state.tab == "bags");
	SetTabLook(frame.vaultTab, state.tab == "vault");

	if ( state.tab == "vault" and HAS_VAULT ) then
		frame.bags:Hide();
		frame.vault:Show();
		frame.sort:Hide();
		frame.barToggle:Hide();
		frame.keyring:Hide();
		RebuildVaultItems();
		ZepInventory_UpdateVault();
		QueryMissing();
		frame.status:SetText("");
		frame.deposit:ClearAllPoints();
		frame.deposit:SetPoint("BOTTOMLEFT", PAD, 7);
	else
		frame.vault:Hide();
		frame.bags:Show();
		if ( HAS_SORT ) then
			frame.sort:Show();
		end
		frame.barToggle:Show();
		frame.keyring:Show();
		frame.status:SetFormattedText("%d/%d", state.total - state.free, state.total);
		frame.deposit:ClearAllPoints();
		frame.deposit:SetPoint("LEFT", frame.status, "RIGHT", 10, 0);
	end
end

function ZepInventory_ApplySearch ()
	if ( not frame:IsShown() ) then
		return;
	end
	if ( state.tab == "vault" ) then
		RebuildVaultItems();
		FauxScrollFrame_SetOffset(frame.vault.scroll, 0);
		_G["ZepInventoryVaultScrollScrollBar"]:SetValue(0);
		ZepInventory_UpdateVault();
		return;
	end
	for _, bag in ipairs({ KEYS, 0, 1, 2, 3, 4 }) do
		local dim = state.hoverBag and state.hoverBag ~= bag;
		for _, button in pairs(bagButtons[bag] or {}) do
			if ( button:IsShown() ) then
				button:SetAlpha((not dim and SearchMatch(button.itemName)) and 1 or 0.25);
			end
		end
	end
end

function ZepInventory_SetTab (tab)
	if ( tab == "vault" and not HAS_VAULT ) then
		tab = "bags";
	end
	state.tab = tab;
	state.queried = nil;
	if ( frame:IsShown() ) then
		ZepInventory_Update();
	else
		frame:Show();
	end
end

local function SetBagButtonsChecked (checked)
	local value = checked and 1 or 0;
	if ( MainMenuBarBackpackButton ) then
		MainMenuBarBackpackButton:SetChecked(value);
	end
	for i = 0, NUM_BAGS - 1 do
		local slot = _G["CharacterBag" .. i .. "Slot"];
		if ( slot ) then
			slot:SetChecked(value);
		end
	end
end

frame:SetScript("OnShow", function ()
	ZepInventory_Update();
	SetBagButtonsChecked(true);
	PlaySound("igBackPackOpen");
end);
frame:SetScript("OnHide", function (self)
	self.backpackWasOpen = nil;
	frame.search:ClearFocus();
	SetBagButtonsChecked(false);
	PlaySound("igBackPackClose");
end);
frame:SetScript("OnUpdate", function ()
	if ( state.dirty ) then
		ZepInventory_Update();
	elseif ( state.requery and GetTime() >= state.requery ) then
		state.requery = nil;
		if ( state.tab == "vault" ) then
			RebuildVaultItems();
			ZepInventory_UpdateVault();
		end
	end
end);

frame:RegisterEvent("BAG_UPDATE");
frame:RegisterEvent("ITEM_LOCK_CHANGED");
frame:RegisterEvent("UNIT_INVENTORY_CHANGED");
frame:RegisterEvent("BAG_UPDATE_COOLDOWN");
frame:RegisterEvent("UNIT_QUEST_LOG_CHANGED");
frame:RegisterEvent("PLAYER_ENTERING_WORLD");
-- what you can use or learn changed: forget the tints
local RETINT = { PLAYER_LEVEL_UP = true, SKILL_LINES_CHANGED = true, SPELLS_CHANGED = true,
	CHARACTER_POINTS_CHANGED = true, PLAYER_TALENT_UPDATE = true, ACTIVE_TALENT_GROUP_CHANGED = true,
	COMPANION_LEARNED = true };
for event in pairs(RETINT) do
	frame:RegisterEvent(event);
end
-- Learning a recipe fires no event of its own (the client skips SPELLS_CHANGED for tradeskill spells): the only
-- sign is the system message "You have learned how to create a new item: ...".
local LEARNED_RECIPE = ERR_LEARN_RECIPE_S:match("^(.-)%%s");
frame:RegisterEvent("CHAT_MSG_SYSTEM");
if ( HAS_VAULT ) then
	frame:RegisterEvent("ZEP_ITEM_VAULT_UPDATE");
end
frame:SetScript("OnEvent", function (self, event, message)
	if ( event == "CHAT_MSG_SYSTEM" ) then
		if ( message:sub(1, #LEARNED_RECIPE) ~= LEARNED_RECIPE ) then
			return;
		end
		wipe(usability);
	end
	if ( event == "ZEP_ITEM_VAULT_UPDATE" ) then
		state.queried = nil;
	end
	if ( RETINT[event] ) then
		wipe(usability);
	end
	if ( self:IsShown() ) then
		state.dirty = true;
	end
end);

-- ---------------------------------------------------------------------------------------------------------------------
-- The stock bag functions: bags 0-4 open this frame; the keyring and the bank's bags keep their stock frames.
-- ---------------------------------------------------------------------------------------------------------------------

local stockToggleBag, stockOpenBag, stockCloseBag, stockIsBagOpen = ToggleBag, OpenBag, CloseBag, IsBagOpen;
local stockCloseAllBags = CloseAllBags;

local function Owns (id)
	return id and id >= 0 and id <= NUM_BAGS;
end

local function Open ()
	if ( not CanOpenPanels() ) then
		if ( UnitIsDead("player") ) then
			NotWhileDeadError();
		end
		return;
	end
	frame:Show();
end

function ToggleBackpack ()
	if ( IsOptionFrameOpen() ) then
		return;
	end
	if ( frame:IsShown() ) then
		frame:Hide();
	else
		Open();
	end
end

-- The key binding and the main bar's key button: the key ring is a section of this window.
function ToggleKeyRing ()
	if ( IsOptionFrameOpen() ) then
		return;
	end
	if ( frame:IsShown() and state.showKeys and state.tab == "bags" ) then
		frame:Hide();
		return;
	end
	state.showKeys = true;
	state.tab = "bags";
	if ( frame:IsShown() ) then
		ZepInventory_Update();
	else
		Open();
	end
end

function ToggleBag (id)
	if ( not Owns(id) ) then
		return stockToggleBag(id);
	end
	ToggleBackpack();
end

function OpenBag (id)
	if ( not Owns(id) ) then
		return stockOpenBag(id);
	end
	Open();
end

function CloseBag (id)
	if ( not Owns(id) ) then
		return stockCloseBag(id);
	end
	frame:Hide();
end

function IsBagOpen (id)
	if ( not Owns(id) ) then
		return stockIsBagOpen(id);
	end
	return frame:IsShown() and 1 or nil;
end

-- Merchant and mail open the bags and close them again afterwards only if they were closed before.
function OpenBackpack ()
	if ( frame:IsShown() ) then
		frame.backpackWasOpen = 1;
		return 1;
	end
	Open();
	frame.backpackWasOpen = nil;
	return nil;
end

function CloseBackpack ()
	if ( frame:IsShown() and not frame.backpackWasOpen ) then
		frame:Hide();
	end
end

function OpenAllBags (forceOpen)
	if ( not UIParent:IsShown() ) then
		return;
	end
	local bank = BankFrame and BankFrame:IsShown();
	if ( frame:IsShown() and not forceOpen ) then
		frame:Hide();
		if ( bank ) then
			for id = NUM_BAGS + 1, NUM_BAGS + (NUM_BANKBAGSLOTS or 7) do
				stockCloseBag(id);
			end
		end
		return;
	end
	Open();
	if ( bank ) then
		for id = NUM_BAGS + 1, NUM_BAGS + (NUM_BANKBAGSLOTS or 7) do
			stockOpenBag(id);
		end
	end
end

function CloseAllBags ()
	frame:Hide();
	stockCloseAllBags();
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Bag columns: the "Inventory" page of the Interface options
-- ---------------------------------------------------------------------------------------------------------------------

-- Kept in the client's own per-account SavedVariables.lua: a CVar registered from Lua is never written to Config.wtf.
ZEP_INVENTORY_COLUMNS = DEFAULT_COLS;
RegisterForSave("ZEP_INVENTORY_COLUMNS");

local function SetColumns (value)
	value = math.max(MIN_COLS, math.min(MAX_COLS, math.floor((tonumber(value) or DEFAULT_COLS) + 0.5)));
	ZEP_INVENTORY_COLUMNS = value;
	if ( value == COLS ) then
		return;
	end
	COLS, VAULT_COLS = value, value - 1;
	FauxScrollFrame_SetOffset(frame.vault.scroll, 0);
	_G["ZepInventoryVaultScrollScrollBar"]:SetValue(0);
	if ( frame:IsShown() ) then
		ZepInventory_Update();
	end
end

local panel = CreateFrame("Frame", "ZepInventoryOptionsPanel", InterfaceOptionsFramePanelContainer);
panel.name = "Inventory";
panel:Hide();

panel.title = panel:CreateFontString("ZepInventoryOptionsPanelTitle", "ARTWORK", "GameFontNormalLarge");
panel.title:SetPoint("TOPLEFT", 16, -16);
panel.title:SetText("Inventory");

panel.subText = panel:CreateFontString("ZepInventoryOptionsPanelSubText", "ARTWORK", "GameFontHighlightSmall");
panel.subText:SetPoint("TOPLEFT", panel.title, "BOTTOMLEFT", 0, -8);
panel.subText:SetPoint("RIGHT", -32, 0);
panel.subText:SetJustifyH("LEFT");
panel.subText:SetText("These options change the bag window and its Vault tab.");

local slider = CreateFrame("Slider", "ZepInventoryOptionsPanelColumns", panel, "OptionsSliderTemplate");
slider:SetWidth(220);
slider:SetPoint("TOPLEFT", panel.subText, "BOTTOMLEFT", 4, -36);
slider:SetMinMaxValues(MIN_COLS, MAX_COLS);
slider:SetValueStep(1);
slider.tooltipText = "How many columns of slots the bag window shows, on the Bags tab and the Vault tab.";
_G[slider:GetName() .. "Low"]:SetText(MIN_COLS);
_G[slider:GetName() .. "High"]:SetText(MAX_COLS);

local function ShowColumns ()
	_G[slider:GetName() .. "Text"]:SetText("Bag columns: " .. COLS);
end

slider:SetValue(DEFAULT_COLS);
ShowColumns();
slider:SetScript("OnValueChanged", function (self, value)
	SetColumns(value);
	ShowColumns();
end);

-- Changes apply while the slider moves; Cancel goes back to the value the options were opened with.
panel.okay = function () end;
panel.refresh = function (self)
	self.oldColumns = COLS;
	slider:SetValue(COLS);
end;
panel.cancel = function (self)
	slider:SetValue(self.oldColumns or COLS);
end;
panel.default = function ()
	slider:SetValue(DEFAULT_COLS);
end;
InterfaceOptions_AddCategory(panel);

-- The saved value is loaded after this file, before VARIABLES_LOADED, and it is tainted: used as it is it would taint
-- the bag buttons, and using an item from them would be blocked. A frame ID carries only the number across.
local carrier = CreateFrame("Frame");
carrier:SetID(DEFAULT_COLS);
carrier:RegisterEvent("VARIABLES_LOADED");
carrier:SetScript("OnEvent", function (self)
	securecall(function ()
		self:SetID(tonumber(ZEP_INVENTORY_COLUMNS) or DEFAULT_COLS);
	end);
	SetColumns(self:GetID());
	slider:SetValue(COLS);
	ShowColumns();
end);
