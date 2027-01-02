-- ACF-251 Wide character panel (loaded from ZepFrameXML.toc, not an addon): the stock character window with a side pane,
-- for everyone, with or without ElvUI. Brought over from ElvUI_Enhanced's "Enhanced Character Frame".
--   Character   side tabs: Character Stats (categories fold on a click, move by dragging), Titles, Equipment Manager
--   Pet         the pet's stats
--   Companions, Mounts   a scrolling list: click = preview, click again or right-click = summon / dismiss, drag = bar
-- CharacterFrame itself keeps its stock size (384 x 512), so every stock anchor still holds. ZepCharacterPanel is the
-- visible window: 341 wide, or 538 with the side pane. Everything here hangs on that frame.
-- The look: with ElvUI's character skin on, ElvUI skins the window and this file only takes its colours, scroll bars and
-- arrow; otherwise SkinWindow() draws the flat look of our other windows. ElvUI sets sizes and points of stock frames
-- when it loads (PLAYER_LOGIN), so Layout() runs after it, at PLAYER_ENTERING_WORLD.
-- The stock companion buttons are secure frames and make the whole window protected in combat: they are parked in a
-- hidden frame, anchors included.

local NARROW, WIDE, HEIGHT = 341, 538, 424;
local LEFT, TOP = 11, 12;				-- the visible window inside CharacterFrame
local WHITE = "Interface\\Buttons\\WHITE8X8";
local SIDE_ICONS = "Interface\\ZepCharacterPanel\\PaperDollSidebarTabs";
local BACKDROP = { bgFile = WHITE, edgeFile = WHITE, edgeSize = 1 };
local BG, BORDER, BOX_BG = { 0.06, 0.06, 0.06, 0.92 }, { 0, 0, 0, 1 }, { 0.10, 0.10, 0.10, 1 };
local ACCENT = { 0.20, 0.80, 1.00 };
local ROW, TITLE_ROW = 44, 22;

-- collapsed = side pane hidden; order["player1"] = category names; folded["player1"]["DEFENSES"] = true.
-- player1 / player2 = talent spec, pet = the pet page.
ZEP_CHARACTER_PANEL = { order = {}, folded = {} };
RegisterForSavePerCharacter("ZEP_CHARACTER_PANEL");

local panel = CreateFrame("Frame", "ZepCharacterPanel", CharacterFrame);
panel:SetPoint("TOPLEFT", LEFT, -TOP);
panel:SetWidth(NARROW);
panel:SetHeight(HEIGHT);
panel:SetFrameLevel(CharacterFrame:GetFrameLevel());

local parked = CreateFrame("Frame", "ZepCharacterPanelParked", UIParent);
parked:SetWidth(1);
parked:SetHeight(1);
parked:SetPoint("TOPLEFT");
parked:Hide();

local companions = PetPaperDollFrameCompanionFrame;
local boxes, scrollBars, updates = {}, {}, {};
local sidebar = 1;
local Refresh;

-- ---------------------------------------------------------------------------------------------------------------------
-- Helpers
-- ---------------------------------------------------------------------------------------------------------------------

local function Settings (key)
	if ( type(ZEP_CHARACTER_PANEL) ~= "table" ) then
		ZEP_CHARACTER_PANEL = {};
	end
	if ( type(ZEP_CHARACTER_PANEL[key]) ~= "table" ) then
		ZEP_CHARACTER_PANEL[key] = {};
	end
	return ZEP_CHARACTER_PANEL[key];
end

local function Park (frame)
	frame:SetParent(parked);
	frame:ClearAllPoints();
	frame:SetPoint("TOPLEFT", parked, "TOPLEFT");
end

local function Place (region, ...)
	region:ClearAllPoints();
	region:SetPoint(...);
end

local function Flat (frame, bg)
	frame:SetBackdrop(BACKDROP);
	frame:SetBackdropColor(unpack(bg));
	frame:SetBackdropBorderColor(unpack(BORDER));
end

-- A bordered box; listed, so that Layout() can give it ElvUI's colours.
local function Box (frame)
	Flat(frame, BOX_BG);
	tinsert(boxes, frame);
end

local function HoverBorder (frame)
	frame:HookScript("OnEnter", function(self) self:SetBackdropBorderColor(unpack(ACCENT)); end);
	frame:HookScript("OnLeave", function(self) self:SetBackdropBorderColor(unpack(BORDER)); end);
end

local function Inset (region, parent)
	region:ClearAllPoints();
	region:SetPoint("TOPLEFT", parent, "TOPLEFT", 1, -1);
	region:SetPoint("BOTTOMRIGHT", parent, "BOTTOMRIGHT", -1, 1);
end

local function Bar (parent, layer, r, g, b, a)
	local bar = parent:CreateTexture(nil, layer);
	bar:SetTexture(WHITE);
	bar:SetVertexColor(r, g, b, a);
	Inset(bar, parent);
	return bar;
end

local function Tip (self, text)
	GameTooltip:SetOwner(self, "ANCHOR_RIGHT");
	GameTooltip:SetText(text, 1, 1, 1);
end

local function FlatButton (name, parent, text)
	local button = CreateFrame("Button", name, parent);
	button:SetHeight(22);
	button:SetNormalFontObject(GameFontNormal);
	button:SetHighlightFontObject(GameFontHighlight);
	button:SetDisabledFontObject(GameFontDisable);
	button:SetText(text);
	Box(button);
	HoverBorder(button);
	return button;
end

-- Runs func once on the next frame, however often it is asked for; not while the window is closed.
local queue = CreateFrame("Frame", nil, CharacterFrame);
queue:Hide();
queue:SetScript("OnUpdate", function(self)
	self:Hide();
	for func in pairs(updates) do
		updates[func] = nil;
		func();
	end
end);

local function Queue (func)
	updates[func] = true;
	queue:Show();
end

-- A side pane takes the full width while its scroll bar is hidden.
local function PaneWidth (pane, hasBar)
	local width = hasBar and 169 or 190;
	pane:SetWidth(width);
	pane:SetPoint("TOPRIGHT", panel, "TOPRIGHT", hasBar and -29 or -8, pane.top);
	pane.child:SetWidth(width);
	for _, row in ipairs(pane.buttons) do
		row:SetWidth(width);
	end
	if ( pane.OnWidth ) then
		pane.OnWidth(width);
	end
end

local function WatchScrollBar (pane)
	local bar = pane.scrollBar;
	local Show, Hide = bar.Show, bar.Hide;
	bar:ClearAllPoints();
	bar:SetPoint("TOPLEFT", pane, "TOPRIGHT", 3, -19);
	bar:SetPoint("BOTTOMLEFT", pane, "BOTTOMRIGHT", 3, 17);
	bar.Show = function(self)
		PaneWidth(pane, true);
		Show(self);
	end
	bar.Hide = function(self)
		PaneWidth(pane, false);
		Hide(self);
	end
	tinsert(scrollBars, bar);
end

-- A scrolling list of equal rows on the stock hybrid scroll frame. NewRow(name, parent) makes a row, Update() fills them.
local function ListPane (name, parent, top, rowHeight, NewRow, Update)
	local pane = CreateFrame("ScrollFrame", name, parent, "HybridScrollFrameTemplate");
	pane:SetFrameLevel(CharacterFrame:GetFrameLevel() + 4);
	pane:SetHeight(414 + top);
	pane.top = top;
	pane.buttons = {};
	pane.child = pane.scrollChild;
	pane.scrollBar = CreateFrame("Slider", name.."ScrollBar", pane, "HybridScrollBarTemplate");
	WatchScrollBar(pane);
	for i = 1, ceil(pane:GetHeight() / rowHeight) + 1 do
		local row = NewRow(name.."Button"..i, pane.child);
		row:SetHeight(rowHeight);
		row:SetPoint("TOPLEFT", 0, -(i - 1) * rowHeight);
		pane.buttons[i] = row;
	end
	pane.buttonHeight = rowHeight;
	PaneWidth(pane, false);
	pane.child:SetHeight(pane:GetHeight());
	pane.scrollBar:SetMinMaxValues(0, 1);
	pane.scrollBar:SetValueStep(0.005);
	pane.scrollBar:SetValue(0);
	pane.scrollBar:Hide();
	pane.update = Update;
	return pane;
end

local function ListRange (pane, count)
	HybridScrollFrame_Update(pane, count * pane.buttonHeight, pane:GetHeight());
end

local function Stripe (row, index)
	if ( index % 2 == 0 ) then
		row.stripe:Show();
	else
		row.stripe:Hide();
	end
end

-- Icon in a box on the left, name beside it, a stripe, hover and selection bar.
local function IconRow (name, parent)
	local row = CreateFrame("Button", name, parent);
	row.stripe = Bar(row, "BACKGROUND", 0.9, 0.9, 1, 0.1);
	row.hover = Bar(row, "BORDER", 0.3, 0.6, 1, 0.25);
	row.hover:Hide();
	row.selected = Bar(row, "BORDER", 1, 1, 1, 0.2);
	row.selected:Hide();

	row.box = CreateFrame("Frame", nil, row);
	row.box:SetPoint("LEFT", 3, 0);
	row.box:SetWidth(38);
	row.box:SetHeight(38);
	Box(row.box);
	row.icon = row.box:CreateTexture(name.."Icon", "ARTWORK");
	row.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92);
	Inset(row.icon, row.box);

	row.text = row:CreateFontString(name.."Text", "ARTWORK", "GameFontNormal");
	row.text:SetJustifyH("LEFT");
	row.text:SetHeight(38);
	row.text:SetPoint("LEFT", row.box, "RIGHT", 5, 0);
	row.text:SetPoint("RIGHT", -20, 0);
	return row;
end

-- ---------------------------------------------------------------------------------------------------------------------
-- Stats
-- ---------------------------------------------------------------------------------------------------------------------

local function PlayerOnly (func)
	return function(stat, unit)
		if ( unit == "player" ) then
			func(stat, unit);
		else
			stat:Hide();
		end
	end
end

local function Title (name, value)
	return HIGHLIGHT_FONT_COLOR_CODE..format(PAPERDOLLFRAME_TOOLTIP_FORMAT, name).." "..value..FONT_COLOR_CODE_CLOSE;
end

-- "120 (100+30 -10)": the tooltip title of a value changed by effects.
local function ChangedTitle (name, value, base, positive, negative)
	if ( positive == 0 and negative == 0 ) then
		return Title(name, value);
	end
	local text = value.." ("..base..FONT_COLOR_CODE_CLOSE;
	if ( positive > 0 ) then
		text = text..GREEN_FONT_COLOR_CODE.."+"..positive..FONT_COLOR_CODE_CLOSE;
	end
	if ( negative < 0 ) then
		text = text..RED_FONT_COLOR_CODE.." "..negative..FONT_COLOR_CODE_CLOSE;
	end
	return Title(name, text..HIGHLIGHT_FONT_COLOR_CODE..")");
end

local function PercentStat (stat, label, name, chance, line)
	stat.Label:SetFormattedText(STAT_FORMAT, label);
	stat.Value:SetFormattedText("%.2F%%", chance);
	stat.tooltip = Title(name, format("%.2F%%", chance));
	stat.tooltip2 = line;
end

local TITANS_GRIP = 46917;

local function ItemLevel (stat)
	local total, count, r, g, b, hasOffHand = 0, 0, 0, 0, 0, false;
	for slot = INVSLOT_FIRST_EQUIPPED, INVSLOT_LAST_EQUIPPED do
		local link = slot > 0 and slot ~= INVSLOT_BODY and slot ~= INVSLOT_TABARD and GetInventoryItemLink("player", slot);
		if ( link ) then
			local _, _, quality, level, _, _, _, _, equipLoc = GetItemInfo(link);
			if ( level ) then
				local qr, qg, qb = GetItemQualityColor(quality);
				total, count = total + level, count + 1;
				r, g, b = r + qr, g + qg, b + qb;
				if ( slot == INVSLOT_MAINHAND and (equipLoc ~= "INVTYPE_2HWEAPON" or IsSpellKnown(TITANS_GRIP)) ) then
					hasOffHand = true;
				end
			end
		end
	end
	if ( count == 0 ) then
		r, g, b, count = 1, 1, 1, 1;
	end
	stat.Label:SetFormattedText("%.1f", total / (hasOffHand and 17 or 16));
	stat.Label:SetTextColor(r / count, g / count, b / count);
end

local function PlayerStatLine (index, value)
	local line = _G["DEFAULT_STAT"..index.."_TOOLTIP"];
	if ( index == 1 ) then
		local _, class = UnitClass("player");
		line = format(line, GetAttackPowerForStat(index, value));
		if ( class == "WARRIOR" or class == "SHAMAN" or class == "PALADIN" ) then
			line = line.."\n"..format(STAT_BLOCK_TOOLTIP, max(0, value * BLOCK_PER_STRENGTH - 10));
		end
	elseif ( index == 2 ) then
		local power = GetAttackPowerForStat(index, value);
		line = format(line, GetCritChanceFromAgility("player"), value * ARMOR_PER_AGILITY);
		if ( power > 0 ) then
			line = format(STAT_ATTACK_POWER, power)..line;
		end
	elseif ( index == 3 ) then
		local base = min(20, value);
		line = format(line, (base + (value - base) * HEALTH_PER_STAMINA) * GetUnitMaxHealthModifier("player"));
		local pet = ComputePetBonus("PET_BONUS_STAM", value);
		if ( pet > 0 ) then
			line = line.."\n"..format(PET_BONUS_TOOLTIP_STAMINA, pet);
		end
	elseif ( index == 4 ) then
		local base = min(20, value);
		if ( UnitHasMana("player") ) then
			line = format(line, base + (value - base) * MANA_PER_INTELLECT, GetSpellCritChanceFromIntellect("player"));
		else
			line = nil;
		end
		local pet = ComputePetBonus("PET_BONUS_INT", value);
		if ( pet > 0 ) then
			line = (line and line.."\n" or "")..format(PET_BONUS_TOOLTIP_INTELLECT, pet);
		end
	else
		line = format(line, GetUnitHealthRegenRateFromSpirit("player"));
		if ( UnitHasMana("player") ) then
			line = line.."\n"..format(MANA_REGEN_FROM_SPIRIT, floor(GetUnitManaRegenRateFromSpirit("player") * 5));
		end
	end
	return line;
end

local function PetStatLine (index, value, base)
	local line = _G["DEFAULT_STAT"..index.."_TOOLTIP"];
	if ( index == 1 ) then
		line = format(line, value - 20);
	elseif ( index == 2 ) then
		line = format(strsub(line, 1, strfind(line, "|n") + 1), GetCritChanceFromAgility("pet"));
	elseif ( index == 3 ) then
		line = format(line, (value - base) * 10 * GetUnitHealthModifier("pet") * GetUnitMaxHealthModifier("pet"));
	elseif ( index == 4 ) then
		if ( UnitHasMana("pet") ) then
			line = format(line, ((value - 20) * 15 + 20) * GetUnitPowerModifier("pet"), GetSpellCritChanceFromIntellect("pet"));
		else
			line = format(strsub(line, strfind(line, "|n") + 2), GetSpellCritChanceFromIntellect("pet"));
		end
	else
		line = format(line, GetUnitHealthRegenRateFromSpirit("pet"));
		if ( UnitHasMana("pet") ) then
			line = line.."\n"..format(MANA_REGEN_FROM_SPIRIT, GetUnitManaRegenRateFromSpirit("pet"));
		end
	end
	return line;
end

local function Attribute (index)
	return function(stat, unit)
		local name = _G["SPELL_STAT"..index.."_NAME"];
		local value, effective, positive, negative = UnitStat(unit, index);
		local base = value - positive - negative;
		stat.Label:SetFormattedText(STAT_FORMAT, name);
		if ( negative < 0 ) then
			stat.Value:SetText(RED_FONT_COLOR_CODE..effective..FONT_COLOR_CODE_CLOSE);
		elseif ( positive > 0 ) then
			stat.Value:SetText(GREEN_FONT_COLOR_CODE..effective..FONT_COLOR_CODE_CLOSE);
		else
			stat.Value:SetText(effective);
		end
		stat.tooltip = ChangedTitle(name, effective, base, positive, negative);
		stat.tooltip2 = (unit == "player") and PlayerStatLine(index, effective) or PetStatLine(index, effective, base);
	end
end

local RESISTANCE_STEPS = {
	{ 5, RESISTANCE_EXCELLENT }, { 3.75, RESISTANCE_VERYGOOD }, { 2.5, RESISTANCE_GOOD },
	{ 1.25, RESISTANCE_FAIR }, { 0, RESISTANCE_POOR },
};

local function Resistance (index)
	local icon = "|TInterface\\PaperDollInfoFrame\\SpellSchoolIcon"..(index + 1)..":14:14:2:2:16:16:2:14:2:14|t ";
	return function(stat, unit)
		local name = _G["RESISTANCE"..index.."_NAME"];
		local base, value, positive, negative = UnitResistance(unit, index);
		stat.Label:SetText(icon..format(STAT_FORMAT, _G["SPELL_SCHOOL"..index.."_CAP"]));
		PaperDollFormatStat(name, base, positive, negative, stat, stat.Value);
		stat.tooltip = icon..ChangedTitle(name, value, base, positive, negative);

		local level, word = max(UnitLevel(unit), 20), RESISTANCE_NONE;
		for _, step in ipairs(RESISTANCE_STEPS) do
			if ( value / level > step[1] ) then
				word = step[2];
				break;
			end
		end
		stat.tooltip2 = format(RESISTANCE_TOOLTIP_SUBTEXT, _G["RESISTANCE_TYPE"..index], level, word);
		local pet = (unit == "player") and ComputePetBonus("PET_BONUS_RES", value) or 0;
		if ( pet > 0 ) then
			stat.tooltip2 = stat.tooltip2.."\n"..format(PET_BONUS_TOOLTIP_RESISTANCE, pet);
		end
	end
end

local function HandDPS (low, high, speed, bonusUp, bonusDown, percent)
	local base = (low + high) / 2 / percent - bonusUp - bonusDown;
	local full = (base + bonusUp + bonusDown) * percent;
	local text = format("%.1F", max(full, 1) / speed);
	if ( full - base >= 0.1 ) then
		return "|cff20ff20"..text.."|r";
	elseif ( full - base <= -0.1 ) then
		return "|cffff2020"..text.."|r";
	end
	return text;
end

local function MeleeDPS (stat, unit)
	local speed, offSpeed = UnitAttackSpeed(unit);
	local low, high, offLow, offHigh, bonusUp, bonusDown, percent = UnitDamage(unit);
	stat.Label:SetFormattedText(STAT_FORMAT, "Damage Per Second");
	if ( not speed or speed == 0 or percent == 0 ) then
		stat:Hide();
		return;
	end
	local text = HandDPS(low, high, speed, bonusUp, bonusDown, percent);
	if ( offSpeed and offSpeed > 0 ) then
		text = text.." / "..HandDPS(offLow, offHigh, offSpeed, bonusUp, bonusDown, percent);
	end
	stat.Value:SetText(text);
	stat.tooltip = HIGHLIGHT_FONT_COLOR_CODE..DAMAGE_PER_SECOND..FONT_COLOR_CODE_CLOSE;
end

local function MeleeCrit (stat)
	PercentStat(stat, MELEE_CRIT_CHANCE, MELEE_CRIT_CHANCE, GetCritChance(),
		format(CR_CRIT_MELEE_TOOLTIP, GetCombatRating(CR_CRIT_MELEE), GetCombatRatingBonus(CR_CRIT_MELEE)));
end

local function Dodge (stat)
	PercentStat(stat, STAT_DODGE, DODGE_CHANCE, GetDodgeChance(),
		format(CR_DODGE_TOOLTIP, GetCombatRating(CR_DODGE), GetCombatRatingBonus(CR_DODGE)));
end

local function Parry (stat)
	PercentStat(stat, STAT_PARRY, PARRY_CHANCE, GetParryChance(),
		format(CR_PARRY_TOOLTIP, GetCombatRating(CR_PARRY), GetCombatRatingBonus(CR_PARRY)));
end

local function Block (stat)
	PercentStat(stat, STAT_BLOCK, BLOCK_CHANCE, GetBlockChance(), ZepBlock_GetTooltip()	-- ACF-192, nil = stock flat block
		or format(CR_BLOCK_TOOLTIP, GetCombatRating(CR_BLOCK), GetCombatRatingBonus(CR_BLOCK), GetShieldBlock()));
end

local function Resilience (stat)
	local lowest = CR_CRIT_TAKEN_MELEE;
	for _, rating in ipairs({ CR_CRIT_TAKEN_RANGED, CR_CRIT_TAKEN_SPELL }) do
		if ( GetCombatRating(rating) < GetCombatRating(lowest) ) then
			lowest = rating;
		end
	end
	local value, bonus = GetCombatRating(lowest), GetCombatRatingBonus(lowest);
	stat.Label:SetFormattedText(STAT_FORMAT, STAT_RESILIENCE);
	stat.Value:SetText(value);
	stat.tooltip = Title(STAT_RESILIENCE, value);
	stat.tooltip2 = format(RESILIENCE_TOOLTIP, bonus,
		min(bonus * RESILIENCE_CRIT_CHANCE_TO_DAMAGE_REDUCTION_MULTIPLIER, GetMaxCombatRatingBonus(lowest)),
		bonus * RESILIENCE_CRIT_CHANCE_TO_CONSTANT_DAMAGE_REDUCTION_MULTIPLIER);
end

local function Rating (index)
	return PlayerOnly(function(stat) PaperDollFrame_SetRating(stat, index); end);
end

-- Each line: how to fill it, and its own tooltip function where the stock sheet has one. The stock functions are looked
-- up when they run, so a later change to them counts here too.
local CATEGORIES = {
	ITEM_LEVEL = { name = "Item Level", { ItemLevel } },
	BASE_STATS = { name = PLAYERSTAT_BASE_STATS,
		{ Attribute(1) }, { Attribute(2) }, { Attribute(3) }, { Attribute(4) }, { Attribute(5) },
	},
	MELEE_COMBAT = { name = PLAYERSTAT_MELEE_COMBAT,
		{ function(stat, unit) PaperDollFrame_SetDamage(stat, unit); end, function(self) CharacterDamageFrame_OnEnter(self); end },
		{ MeleeDPS },
		{ function(stat, unit) PaperDollFrame_SetAttackPower(stat, unit); end },
		{ function(stat, unit) PaperDollFrame_SetAttackSpeed(stat, unit); end },
		{ Rating(CR_HIT_MELEE) },
		{ PlayerOnly(MeleeCrit) },
		{ PlayerOnly(function(stat, unit) PaperDollFrame_SetExpertise(stat, unit); end) },
	},
	RANGED_COMBAT = { name = PLAYERSTAT_RANGED_COMBAT,
		{ function(stat, unit) PaperDollFrame_SetRangedDamage(stat, unit); end, function(self) CharacterRangedDamageFrame_OnEnter(self); end },
		{ function(stat, unit) PaperDollFrame_SetRangedAttackSpeed(stat, unit); end },
		{ function(stat, unit) PaperDollFrame_SetRangedAttackPower(stat, unit); end },
		{ Rating(CR_HIT_RANGED) },
		{ function(stat, unit) PaperDollFrame_SetRangedCritChance(stat, unit); end },
	},
	SPELL_COMBAT = { name = PLAYERSTAT_SPELL_COMBAT,
		{ function(stat, unit) PaperDollFrame_SetSpellBonusDamage(stat, unit); end, function(self) CharacterSpellBonusDamage_OnEnter(self); end },
		{ PlayerOnly(function(stat, unit) PaperDollFrame_SetSpellBonusHealing(stat, unit); end) },
		{ Rating(CR_HIT_SPELL) },
		{ function(stat, unit) PaperDollFrame_SetSpellCritChance(stat, unit); end, function(self) CharacterSpellCritChance_OnEnter(self); end },
		{ PlayerOnly(function(stat, unit) PaperDollFrame_SetSpellHaste(stat, unit); end) },
		{ PlayerOnly(function(stat, unit) PaperDollFrame_SetManaRegen(stat, unit); end) },
	},
	DEFENSES = { name = DEFENSE,
		{ function(stat, unit) PaperDollFrame_SetArmor(stat, unit); end },
		{ PlayerOnly(function(stat, unit) PaperDollFrame_SetDefense(stat, unit); end) },
		{ PlayerOnly(Dodge) }, { PlayerOnly(Parry) }, { PlayerOnly(Block) }, { PlayerOnly(Resilience) },
	},
	RESISTANCE = { name = "Resistance",
		{ Resistance(6) }, { Resistance(2) }, { Resistance(4) }, { Resistance(3) }, { Resistance(5) },
	},
};
local PLAYER_ORDER = { "ITEM_LEVEL", "BASE_STATS", "MELEE_COMBAT", "RANGED_COMBAT", "SPELL_COMBAT", "DEFENSES", "RESISTANCE" };
local PET_ORDER = { "BASE_STATS", "MELEE_COMBAT", "SPELL_COMBAT", "DEFENSES", "RESISTANCE" };

local stats = CreateFrame("ScrollFrame", "CharacterStatsPane", CharacterFrame, "UIPanelScrollFrameTemplate");
stats:SetFrameLevel(CharacterFrame:GetFrameLevel() + 4);
stats:SetHeight(350);
stats:EnableMouse(true);
stats:Hide();
stats.top = -64;
stats.scrollBar = CharacterStatsPaneScrollBar;
stats.scrollBarHideable = 1;
stats.buttons = {};				-- the seven categories
stats.order = {};				-- those on show, top to bottom
stats.child = CreateFrame("Frame", "CharacterStatsPaneScrollChild", stats);
stats.child:SetWidth(169);
stats.child:SetHeight(1);
stats:SetScrollChild(stats.child);

local function StatKey ()
	return (stats.unit == "pet") and "pet" or "player"..(GetActiveTalentGroup() or 1);
end

local function Folded ()
	local folded, key = Settings("folded"), StatKey();
	if ( type(folded[key]) ~= "table" ) then
		folded[key] = {};
	end
	return folded[key];
end

local function NewStat (category, index)
	local name = category:GetName().."Stat"..index;
	local stat = CreateFrame("Frame", name, category);
	stat:EnableMouse(true);
	-- The stock stat functions find these two by name.
	stat.Label = stat:CreateFontString(name.."Label", "ARTWORK", "GameFontNormalSmall");
	stat.Value = stat:CreateFontString(name.."StatText", "ARTWORK", "GameFontHighlightSmall");
	stat.Value:SetPoint("RIGHT", -3, 0);
	stat.Value:SetJustifyH("RIGHT");
	stat.shade = {};
	for side = 1, 2 do
		local shade = stat:CreateTexture(nil, "BACKGROUND");
		shade:SetTexture(WHITE);
		shade:SetWidth(80);
		shade:SetPoint(side == 1 and "TOPLEFT" or "TOPRIGHT", stat, "TOP");
		shade:SetPoint(side == 1 and "BOTTOMLEFT" or "BOTTOMRIGHT", stat, "BOTTOM");
		shade:SetGradientAlpha("HORIZONTAL", 0.8, 0.8, 0.8, side == 1 and 0.35 or 0, 0.8, 0.8, 0.8, side == 1 and 0 or 0.35);
		stat.shade[side] = shade;
	end
	stat:SetScript("OnLeave", function() GameTooltip:Hide(); end);
	category.stats[index] = stat;
	return stat;
end

local function StyleStat (stat, big)
	if ( stat.big == big ) then
		return;
	end
	stat.big = big;
	local file, size = GameFontNormalSmall:GetFont();
	stat:SetHeight(big and 30 or 15);
	stat.Label:ClearAllPoints();
	if ( big ) then
		stat.Label:SetFont(file, 20);
		stat.Label:SetPoint("CENTER");
	else
		stat.Label:SetFont(file, size);
		stat.Label:SetPoint("LEFT", 7, 0);
		stat.Label:SetTextColor(NORMAL_FONT_COLOR.r, NORMAL_FONT_COLOR.g, NORMAL_FONT_COLOR.b);
	end
	stat.Value:SetText("");
end

local function UpdateCategory (category)
	local info = CATEGORIES[category.key];
	category.bar.text:SetText(info.name);
	category.bar:SetAlpha(category.folded and 0.4 or 1);

	local shown, height = 0, 18;
	if ( not category.folded ) then
		height = 24;
		for _, line in ipairs(info) do
			local stat = category.stats[shown + 1] or NewStat(category, shown + 1);
			StyleStat(stat, category.key == "ITEM_LEVEL");
			stat:SetPoint("TOPLEFT", 0, -height);
			stat:SetPoint("TOPRIGHT", -4, -height);
			stat.tooltip, stat.tooltip2, stat.UpdateTooltip = nil, nil, nil;
			stat:SetScript("OnUpdate", nil);
			stat:SetScript("OnEnter", line[2] or PaperDollStatTooltip);
			stat:Show();
			line[1](stat, stats.unit);
			if ( stat:IsShown() ) then
				shown = shown + 1;
				height = height + stat:GetHeight();
				for _, shade in ipairs(stat.shade) do
					if ( shown % 2 == 0 or category.key == "ITEM_LEVEL" ) then
						shade:Show();
					else
						shade:Hide();
					end
				end
				if ( GameTooltip:GetOwner() == stat ) then
					stat:GetScript("OnEnter")(stat);
				end
			end
		end
	end
	for i = shown + 1, #category.stats do
		category.stats[i]:Hide();
	end
	category:SetHeight(height);
end

local function PlaceCategories ()
	local y = 4;
	for _, category in ipairs(stats.order) do
		category:ClearAllPoints();
		category:SetPoint("TOPLEFT", (category == stats.moving) and 4 or 0, -y);
		y = y + category:GetHeight() + 4;
	end
	stats.child:SetHeight(y + 6);
end

local function UpdateStats ()
	if ( not stats:IsVisible() or not stats.unit or (stats.unit == "pet" and not UnitExists("pet")) ) then
		return;
	end
	for _, category in ipairs(stats.order) do
		UpdateCategory(category);
	end
	PlaceCategories();
end

-- The saved order counts only while it names exactly the categories of this page.
local function SavedOrder (default)
	local saved, seen = Settings("order")[StatKey()], {};
	if ( type(saved) ~= "table" or #saved ~= #default ) then
		return default;
	end
	for _, key in ipairs(saved) do
		seen[key] = true;
	end
	for _, key in ipairs(default) do
		if ( not seen[key] ) then
			return default;
		end
	end
	return saved;
end

local function ShowStats (unit)
	stats.unit, stats.moving = unit, nil;
	wipe(stats.order);
	local folded = Folded();
	for i, key in ipairs(SavedOrder(unit == "pet" and PET_ORDER or PLAYER_ORDER)) do
		local category = stats.buttons[i];
		category.key, category.folded = key, folded[key];
		category:SetAlpha(1);
		category:Show();
		stats.order[i] = category;
	end
	for i = #stats.order + 1, #stats.buttons do
		stats.buttons[i]:Hide();
	end
	stats:Show();
	UpdateStats();
end

local function DragUpdate (self)
	local _, y = GetCursorPosition();
	y = y / self:GetEffectiveScale();
	local from, to = 1, 1;
	for i, category in ipairs(stats.order) do
		if ( category == self ) then
			from = i;
		elseif ( y < category:GetTop() - category:GetHeight() / 2 ) then
			to = to + 1;
		end
	end
	if ( from ~= to ) then
		tremove(stats.order, from);
		tinsert(stats.order, to, self);
		PlaceCategories();
	end
end

local function DragStop ()
	local moving = stats.moving;
	if ( not moving ) then
		return;
	end
	stats.moving = nil;
	moving:SetScript("OnUpdate", nil);
	local order = {};
	for i, category in ipairs(stats.order) do
		category:SetAlpha(1);
		order[i] = category.key;
	end
	Settings("order")[StatKey()] = order;
	PlaceCategories();
end

local function DragStart (self)
	stats.moving = self;
	GameTooltip:Hide();
	for _, category in ipairs(stats.order) do
		category:SetAlpha((category == self) and 1 or 0.6);
	end
	PlaceCategories();
	self:SetScript("OnUpdate", DragUpdate);
end

for i = 1, #PLAYER_ORDER do
	local category = CreateFrame("Frame", "CharacterStatsPaneCategory"..i, stats.child);
	category:SetHeight(18);
	category.stats = {};
	local bar = CreateFrame("Button", nil, category);
	bar:SetPoint("TOP");
	bar:SetHeight(18);
	bar:RegisterForDrag("LeftButton");
	Box(bar);
	HoverBorder(bar);
	bar.text = bar:CreateFontString(nil, "OVERLAY", "GameFontHighlight");
	bar.text:SetPoint("CENTER");
	bar:SetScript("OnClick", function()
		category.folded = not category.folded;
		Folded()[category.key] = category.folded or nil;
		UpdateStats();
	end);
	bar:SetScript("OnDragStart", function() DragStart(category); end);
	bar:SetScript("OnDragStop", DragStop);
	category.bar = bar;
	stats.buttons[i] = category;
end

stats.OnWidth = function(width)
	for _, category in ipairs(stats.buttons) do
		category.bar:SetWidth(width - 40);
	end
end
WatchScrollBar(stats);
stats.scrollBar:Hide();
stats:SetScript("OnHide", DragStop);
stats:SetScript("OnMouseWheel", function(self, delta)
	self.scrollBar:SetValue(self.scrollBar:GetValue() - delta * 50);
end);
stats:EnableMouseWheel(true);

-- ---------------------------------------------------------------------------------------------------------------------
-- Titles
-- ---------------------------------------------------------------------------------------------------------------------

local titles, titleList = nil, {};

local function UpdateTitleRows ()
	local offset, current = HybridScrollFrame_GetOffset(titles), GetCurrentTitle();
	for i, row in ipairs(titles.buttons) do
		local title = titleList[i + offset];
		if ( title ) then
			row.id = title.id;
			row.text:SetText(title.name);
			if ( title.id == current or (title.id == -1 and not (current and current > 0)) ) then
				row.check:Show();
				row.selected:Show();
			else
				row.check:Hide();
				row.selected:Hide();
			end
			Stripe(row, i + offset);
			row:Show();
		else
			row:Hide();
		end
	end
end

local function UpdateTitles ()
	if ( not titles:IsVisible() ) then
		return;
	end
	wipe(titleList);
	for i = 1, GetNumTitles() do
		local known, name = IsTitleKnown(i), GetTitleName(i);
		if ( known and known ~= 0 and name ) then
			tinsert(titleList, { id = i, name = strtrim(name) });
		end
	end
	sort(titleList, function(a, b) return a.name < b.name; end);
	tinsert(titleList, 1, { id = -1, name = NONE });
	ListRange(titles, #titleList);
	UpdateTitleRows();
end

titles = ListPane("PaperDollTitlesPane", PaperDollFrame, -64, TITLE_ROW, function(name, parent)
	local row = CreateFrame("Button", name, parent);
	row.stripe = Bar(row, "BACKGROUND", 0.9, 0.9, 1, 0.1);
	row.selected = Bar(row, "BORDER", 1, 0.8, 0.1, 0.25);
	row:SetHighlightTexture(WHITE);
	row:GetHighlightTexture():SetVertexColor(1, 1, 1, 0.12);
	row.check = row:CreateTexture(nil, "ARTWORK");
	row.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check");
	row.check:SetWidth(16);
	row.check:SetHeight(16);
	row.check:SetPoint("LEFT", 8, 0);
	row.text = row:CreateFontString(nil, "ARTWORK", "GameFontNormalSmallLeft");
	row.text:SetPoint("LEFT", row.check, "RIGHT", 3, 0);
	row.text:SetPoint("RIGHT", -3, 0);
	row:SetScript("OnClick", function(self)
		PlaySound("igMainMenuOptionCheckBoxOff");
		SetCurrentTitle(self.id);
		Queue(UpdateTitleRows);			-- and UNIT_NAME_UPDATE when the server has answered
	end);
	return row;
end, UpdateTitleRows);
titles:Hide();
titles:SetScript("OnShow", UpdateTitles);

-- ---------------------------------------------------------------------------------------------------------------------
-- Equipment sets: the stock popup (name + icon) saves a set, this pane replaces the stock GearManagerDialog
-- ---------------------------------------------------------------------------------------------------------------------

local sets;

local function UpdateSets ()
	if ( not sets:IsVisible() ) then
		return;
	end
	local count = GetNumEquipmentSets();
	local rows = min(count + 1, MAX_EQUIPMENT_SETS_PER_PLAYER);
	if ( sets.selectedSetName and not GetEquipmentSetInfoByName(sets.selectedSetName) ) then
		sets.selectedSetName = nil;
		PaperDollFrame_ClearIgnoredSlots();
	end
	GearManagerDialog.selectedSet = nil;
	GearManagerDialog.selectedSetName = sets.selectedSetName;
	if ( sets.selectedSetName ) then
		sets.EquipSet:Enable();
		sets.SaveSet:Enable();
	else
		sets.EquipSet:Disable();
		sets.SaveSet:Disable();
	end

	ListRange(sets, rows);
	local offset = HybridScrollFrame_GetOffset(sets);
	for i, row in ipairs(sets.buttons) do
		local index = i + offset;
		row.selected:Hide();
		if ( index <= count ) then
			local name, texture = GetEquipmentSetInfo(index);
			row.name = name;
			row.text:SetText(name);
			row.text:SetTextColor(NORMAL_FONT_COLOR.r, NORMAL_FONT_COLOR.g, NORMAL_FONT_COLOR.b);
			row.icon:SetTexture(texture or "Interface\\Icons\\INV_Misc_QuestionMark");
			if ( name == sets.selectedSetName ) then
				row.selected:Show();
			end
			row:Show();
		elseif ( index <= rows ) then
			row.name = nil;
			row.text:SetText("New Set");
			row.text:SetTextColor(GREEN_FONT_COLOR.r, GREEN_FONT_COLOR.g, GREEN_FONT_COLOR.b);
			row.icon:SetTexture("Interface\\Icons\\Spell_ChargePositive");
			row:Show();
		else
			row:Hide();
		end
		Stripe(row, index);
	end
	-- The popup reads name and icon of the selected set from here; a row may be scrolled out of sight.
	if ( sets.selectedSetName ) then
		sets.picked.name = sets.selectedSetName;
		sets.picked.icon:SetTexture((GetEquipmentSetInfoByName(sets.selectedSetName)) or "Interface\\Icons\\INV_Misc_QuestionMark");
		GearManagerDialog.selectedSet = sets.picked;
	end
end

local function SelectSet (name)
	sets.selectedSetName = name;
	PaperDollFrame_ClearIgnoredSlots();
	if ( name ) then
		PaperDollFrame_IgnoreSlotsForSet(name);
	end
	GearManagerDialogPopup:Hide();
	StaticPopup_Hide("CONFIRM_SAVE_EQUIPMENT_SET");
	StaticPopup_Hide("CONFIRM_OVERWRITE_EQUIPMENT_SET");
	UpdateSets();
end

local function SmallButton (row, texture, tip, OnClick)
	local button = CreateFrame("Button", nil, row);
	button:SetWidth(15);
	button:SetHeight(15);
	button:SetFrameLevel(row:GetFrameLevel() + 2);
	button:SetNormalTexture(texture);
	button:GetNormalTexture():SetAlpha(0.5);
	button:SetScript("OnEnter", function(self)
		self:GetNormalTexture():SetAlpha(1);
		Tip(self, tip);
	end);
	button:SetScript("OnLeave", function(self)
		self:GetNormalTexture():SetAlpha(0.5);
		GameTooltip:Hide();
	end);
	button:SetScript("OnClick", function() OnClick(row.name); end);
	button:Hide();
	return button;
end

sets = ListPane("PaperDollEquipmentManagerPane", PaperDollFrame, -90, ROW, function(name, parent)
	local row = IconRow(name, parent);
	row:RegisterForDrag("LeftButton");
	row.delete = SmallButton(row, "Interface\\Buttons\\UI-GroupLoot-Pass-Up", DELETE, function(set)
		local dialog = StaticPopup_Show("CONFIRM_DELETE_EQUIPMENT_SET", set);
		if ( dialog ) then
			dialog.data = set;
		else
			UIErrorsFrame:AddMessage(ERR_CLIENT_LOCKED_OUT, 1.0, 0.1, 0.1, 1.0);
		end
	end);
	row.delete:SetPoint("BOTTOMRIGHT", -3, 3);
	row.edit = SmallButton(row, "Interface\\WorldMap\\GEAR_64GREY", "Change Name/Icon", function(set)
		SelectSet(set);
		GearManagerDialogPopup:Show();
	end);
	row.edit:SetPoint("RIGHT", row.delete, "LEFT", -1, 0);
	row:SetScript("OnClick", function(self)
		PlaySound("igMainMenuOptionCheckBoxOn");
		SelectSet(self.name);
		if ( not self.name ) then
			GearManagerDialogPopup:Show();
		end
	end);
	row:SetScript("OnDoubleClick", function(self)
		if ( self.name ) then
			PlaySound("igCharacterInfoTab");
			EquipmentManager_EquipSet(self.name);
		end
	end);
	row:SetScript("OnDragStart", function(self)
		if ( self.name ) then
			PickupEquipmentSetByName(self.name);
		end
	end);
	row:SetScript("OnEnter", GearSetButton_OnEnter);
	row:SetScript("OnLeave", function() GameTooltip:Hide(); end);
	return row;
end, UpdateSets);
sets:Hide();

sets.picked = CreateFrame("Frame", nil, parked);
sets.picked.icon = sets.picked:CreateTexture();

sets.EquipSet = FlatButton("PaperDollEquipmentManagerPaneEquipSet", sets, EQUIPSET_EQUIP);
sets.EquipSet:SetPoint("BOTTOMLEFT", sets, "TOPLEFT", 0, 4);
sets.EquipSet:SetScript("OnClick", function()
	if ( sets.selectedSetName ) then
		PlaySound("igCharacterInfoTab");
		EquipmentManager_EquipSet(sets.selectedSetName);
	end
end);
sets.SaveSet = FlatButton("PaperDollEquipmentManagerPaneSaveSet", sets, SAVE);
sets.SaveSet:SetPoint("BOTTOMRIGHT", sets, "TOPRIGHT", 0, 4);
sets.SaveSet:SetScript("OnClick", GearManagerDialogSaveSet_OnClick);
sets.OnWidth = function(width)
	sets.EquipSet:SetWidth((width - 3) / 2);
	sets.SaveSet:SetWidth((width - 3) / 2);
end
PaneWidth(sets, false);

sets:RegisterEvent("EQUIPMENT_SWAP_FINISHED");
sets:RegisterEvent("EQUIPMENT_SETS_CHANGED");
sets:SetScript("OnEvent", function(self, event, completed, name)
	if ( not self:IsVisible() ) then
		return;
	elseif ( event == "EQUIPMENT_SWAP_FINISHED" ) then
		if ( completed ) then
			SelectSet(name);
		end
	else
		Queue(UpdateSets);
	end
end);
sets:SetScript("OnShow", function()
	EquipmentManagerClearIgnoredSlotsForSave();
	PaperDollFrameItemPopoutButton_ShowAll();
	if ( sets.selectedSetName and GetEquipmentSetInfoByName(sets.selectedSetName) ) then
		PaperDollFrame_IgnoreSlotsForSet(sets.selectedSetName);
	end
	UpdateSets();
end);
sets:SetScript("OnHide", function()
	PaperDollFrame_ClearIgnoredSlots();
	PaperDollFrameItemPopoutButton_HideAll();
	GearManagerDialogPopup:Hide();
	StaticPopup_Hide("CONFIRM_SAVE_EQUIPMENT_SET");
	StaticPopup_Hide("CONFIRM_OVERWRITE_EQUIPMENT_SET");
end);
sets:SetScript("OnUpdate", function()
	for _, row in ipairs(sets.buttons) do
		if ( row:IsMouseOver() and sets:IsMouseOver() ) then
			row.hover:Show();
			if ( row.name ) then
				row.delete:Show();
				row.edit:Show();
			else
				row.delete:Hide();
				row.edit:Hide();
			end
		elseif ( row.hover:IsShown() ) then
			row.hover:Hide();
			row.delete:Hide();
			row.edit:Hide();
		end
	end
end);

-- ---------------------------------------------------------------------------------------------------------------------
-- Companions and mounts
-- ---------------------------------------------------------------------------------------------------------------------

local list;

local function UpdateCompanions ()
	if ( not list or not list:IsVisible() ) then
		return;
	end
	local mode = companions.mode;
	local count, selected = GetNumCompanions(mode), PetPaperDollFrame_FindCompanionIndex();
	list.total:SetFormattedText("%s: %d", (mode == "MOUNT") and "Total Mounts" or "Total Companions", count);
	ListRange(list, count);
	local offset = HybridScrollFrame_GetOffset(list);
	for i, row in ipairs(list.buttons) do
		local index = i + offset;
		local creature, name, spell, icon, active;
		if ( index <= count ) then
			creature, name, spell, icon, active = GetCompanionInfo(mode, index);
		end
		if ( creature ) then
			row:SetID(index);
			row.creatureID, row.spellID, row.active = creature, spell, active;
			row.text:SetText(name);
			row.icon:SetTexture(icon);
			local start, duration, enable = GetCompanionCooldown(mode, index);
			if ( start and duration and enable ) then
				CooldownFrame_SetTimer(row.cooldown, start, duration, enable);
			else
				row.cooldown:Hide();
			end
			if ( index == selected ) then
				row.selected:SetVertexColor(1, 1, 1, 0.2);
				row.selected:Show();
			elseif ( active ) then
				row.selected:SetVertexColor(1, 1, 0, 0.2);
				row.selected:Show();
			else
				row.selected:Hide();
			end
			Stripe(row, index);
			row:Show();
		else
			row:Hide();
		end
	end
end

-- The stock event code calls these three for the 12 buttons of its pages; the list takes their place.
PetPaperDollFrame_UpdateCompanions = UpdateCompanions;
PetPaperDollFrame_UpdateCompanionCooldowns = UpdateCompanions;
PetPaperDollFrame_SetCompanionPage = function() UpdateCompanions(); end

list = ListPane("PetPaperDollCompanionPane", companions, -64, ROW, function(name, parent)
	local row = IconRow(name, parent);
	CompanionButton_OnLoad(row);
	row.cooldown = CreateFrame("Cooldown", name.."Cooldown", row.box, "CooldownFrameTemplate");
	Inset(row.cooldown, row.box);
	row:SetScript("OnClick", function(self, button)
		local key = (companions.mode == "MOUNT") and "idMount" or "idCritter";
		if ( IsModifiedClick() ) then
			CompanionButton_OnModifiedClick(self);
		elseif ( button == "LeftButton" and companions[key] ~= self.creatureID ) then
			companions[key] = self.creatureID;
			PetPaperDollFrame_UpdateCompanionPreview();
		elseif ( self.active ) then
			DismissCompanion(companions.mode);
		else
			CallCompanion(companions.mode, self:GetID());
		end
		UpdateCompanions();
		PlaySound("igMainMenuOptionCheckBoxOn");
	end);
	row:SetScript("OnDragStart", function(self) PickupCompanion(companions.mode, self:GetID()); end);
	row:SetScript("OnReceiveDrag", function(self) PickupCompanion(companions.mode, self:GetID()); end);
	row:SetScript("OnEnter", function(self)
		CompanionButton_OnEnter(self);
		self.hover:Show();
	end);
	row:SetScript("OnLeave", function(self)
		GameTooltip:Hide();
		self.hover:Hide();
	end);
	return row;
end, UpdateCompanions);
list.total = list:CreateFontString(nil, "OVERLAY", "GameFontHighlight");
list.total:SetPoint("BOTTOM", list, "TOP", 0, 10);
list:SetScript("OnShow", UpdateCompanions);

-- ---------------------------------------------------------------------------------------------------------------------
-- Side tabs, expand arrow, which pane shows
-- ---------------------------------------------------------------------------------------------------------------------

local SIDE = {
	{ "Character Stats" },
	{ "Titles", 0.015625, 0.53125, 0.32421875, 0.4609375 },
	{ "Equipment Manager", 0.015625, 0.53125, 0.46875, 0.60546875 },
};

local tabs = CreateFrame("Frame", "PaperDollSidebarTabs", PaperDollFrame);
tabs:SetFrameLevel(CharacterFrame:GetFrameLevel() + 4);
tabs:SetWidth(109);
tabs:SetHeight(35);
tabs:SetPoint("BOTTOMRIGHT", panel, "TOPRIGHT", -48, -59);

for i, info in ipairs(SIDE) do
	local tab = CreateFrame("Button", "PaperDollSidebarTab"..i, tabs);
	tab:SetWidth(33);
	tab:SetHeight(35);
	tab:SetPoint("LEFT", (i - 1) * 38, 0);
	Box(tab);
	tab.icon = tab:CreateTexture(nil, "ARTWORK");
	Inset(tab.icon, tab);
	if ( i == 1 ) then
		tab.icon:SetTexCoord(0.109375, 0.890625, 0.09375, 0.90625);	-- the character's portrait
	else
		tab.icon:SetTexture(SIDE_ICONS);
		tab.icon:SetTexCoord(select(2, unpack(info)));
	end
	tab.dark = tab:CreateTexture(nil, "OVERLAY");
	tab.dark:SetTexture(0, 0, 0, 0.8);
	Inset(tab.dark, tab);
	tab:SetHighlightTexture(WHITE);
	tab:GetHighlightTexture():SetVertexColor(1, 1, 1, 0.3);
	tab:SetScript("OnClick", function()
		sidebar = i;
		PlaySound("igMainMenuOption");
		Refresh();
	end);
	tab:SetScript("OnEnter", function(self) Tip(self, info[1]); end);
	tab:SetScript("OnLeave", function() GameTooltip:Hide(); end);
	tabs[i] = tab;
end

tabs[1]:RegisterEvent("UNIT_PORTRAIT_UPDATE");
tabs[1]:RegisterEvent("PLAYER_ENTERING_WORLD");
tabs[1]:SetScript("OnEvent", function(self, event, unit)
	if ( event == "PLAYER_ENTERING_WORLD" or unit == "player" ) then
		SetPortraitTexture(self.icon, "player");
	end
end);

local arrow = CreateFrame("Button", "CharacterFrameExpandButton", CharacterFrame);
arrow:SetWidth(19);
arrow:SetHeight(19);
arrow:SetPoint("BOTTOMLEFT", CharacterFrame, "BOTTOMLEFT", 325, 85);
arrow:SetFrameLevel(CharacterFrame:GetFrameLevel() + 5);
arrow.SetDirection = function() end		-- Layout() fills it in

local function ArrowTip (self)
	Tip(self, (ZEP_CHARACTER_PANEL.collapsed and "Show " or "Hide ")
		..(PaperDollFrame:IsShown() and "Character" or "Pet").." Information");
end
arrow:SetScript("OnEnter", ArrowTip);
arrow:SetScript("OnLeave", function() GameTooltip:Hide(); end);
arrow:SetScript("OnClick", function(self)
	ZEP_CHARACTER_PANEL.collapsed = not ZEP_CHARACTER_PANEL.collapsed;
	PlaySound(ZEP_CHARACTER_PANEL.collapsed and "igCharacterInfoClose" or "igCharacterInfoOpen");
	Refresh();
	ArrowTip(self);
end);

local function ShowIf (frame, shown)
	if ( shown ) then
		frame:Show();
	else
		frame:Hide();
	end
end

-- Mouse area = the visible window. The pages fill CharacterFrame, so the right inset goes negative when it is wide.
local function HitRect (frame, width)
	frame:SetHitRectInsets(LEFT, 384 - LEFT - width, TOP, 512 - TOP - HEIGHT);
end

local function SetWide (wide)
	local width = wide and WIDE or NARROW;
	panel:SetWidth(width);
	HitRect(PaperDollFrame, width);
	HitRect(PetPaperDollFrame, width);
	if ( CharacterFrame:GetAttribute("UIPanelLayout-width") ~= width + 7 ) then
		CharacterFrame:SetAttribute("UIPanelLayout-width", width + 7);
		if ( CharacterFrame:IsShown() ) then
			UpdateUIPanelPositions(CharacterFrame);
		end
	end
end

-- The one place that decides what shows; called whenever a page or a setting changes.
function Refresh ()
	local player = PaperDollFrame:IsShown();
	local pets = not player and PetPaperDollFrame:IsShown();
	local pet = pets and not companions:IsShown() and PetPaperDollFramePetFrame:IsShown();
	local open = (player or pet) and not ZEP_CHARACTER_PANEL.collapsed;

	SetWide(open or (pets and companions:IsShown()));
	ShowIf(arrow, player or pet);
	arrow.SetDirection(ZEP_CHARACTER_PANEL.collapsed and "right" or "left");
	ShowIf(tabs, player and open);
	for i, tab in ipairs(tabs) do
		ShowIf(tab.dark, i ~= sidebar);
	end
	ShowIf(titles, player and open and sidebar == 2);
	ShowIf(sets, player and open and sidebar == 3);
	if ( open and (pet or sidebar == 1) ) then
		ShowStats(pet and "pet" or "player");
	else
		stats:Hide();
	end
end

-- ---------------------------------------------------------------------------------------------------------------------
-- The stock pages
-- ---------------------------------------------------------------------------------------------------------------------

local function TalentSpec ()
	local best, spec = 0, nil;
	for i = 1, GetNumTalentTabs() do
		local name, _, points = GetTalentTabInfo(i);
		if ( points and points > best ) then
			best, spec = points, name;
		end
	end
	return spec;
end

function PaperDollFrame_SetLevel ()
	local class, key = UnitClass("player");
	local color = RAID_CLASS_COLORS[key];
	local spec = TalentSpec();
	CharacterLevelText:SetFormattedText("%s |cff%02x%02x%02x%s%s|r", format(UNIT_LEVEL_TEMPLATE, UnitLevel("player")),
		color.r * 255, color.g * 255, color.b * 255, spec and spec.." " or "", class);
end

PaperDollFrame:RegisterEvent("PLAYER_TALENT_UPDATE");
PaperDollFrame:RegisterEvent("ACTIVE_TALENT_GROUP_CHANGED");
PaperDollFrame:RegisterEvent("PLAYER_EQUIPMENT_CHANGED");
PaperDollFrame:SetScript("OnEvent", function(self, event, unit)
	if ( event == "PLAYER_ENTERING_WORLD" or (event == "UNIT_MODEL_CHANGED" and unit == "player") ) then
		CharacterModelFrame:SetUnit("player");
	elseif ( event == "KNOWN_TITLES_UPDATE" or (event == "UNIT_NAME_UPDATE" and unit == "player") ) then
		UpdateTitles();
	elseif ( not self:IsVisible() ) then
		return;
	elseif ( event == "ACTIVE_TALENT_GROUP_CHANGED" ) then
		PaperDollFrame_SetLevel();
		Refresh();
	else
		if ( event == "UNIT_LEVEL" or event == "PLAYER_TALENT_UPDATE" ) then
			PaperDollFrame_SetLevel();
		end
		if ( strsub(event, 1, 5) ~= "UNIT_" or unit == "player" ) then
			Queue(UpdateStats);
		end
	end
end);

PaperDollFrame:SetScript("OnShow", function()
	PaperDollFrame_SetLevel();
	ShowIf(CharacterAmmoSlot, not UnitHasRelicSlot("player"));
	Refresh();
end);
PaperDollFrame:SetScript("OnHide", function() Refresh(); end);

hooksecurefunc("PetPaperDollFrame_Update", function()
	if ( stats.unit == "pet" ) then
		Queue(UpdateStats);
	end
end);
for _, page in ipairs({ PetPaperDollFrame, PetPaperDollFramePetFrame, companions }) do
	page:HookScript("OnShow", function() Refresh(); end);
	page:HookScript("OnHide", function() Refresh(); end);
end

for _, frame in ipairs({ PlayerTitleFrame, PlayerTitlePickerFrame, CharacterAttributesFrame, CharacterResistanceFrame,
		GearManagerToggleButton, PetPaperDollCloseButton, PetAttributesFrame, PetResistanceFrame,
		CompanionSummonButton, CompanionPrevPageButton, CompanionNextPageButton }) do
	Park(frame);
end
for i = 1, NUM_COMPANIONS_PER_PAGE do
	Park(_G["CompanionButton"..i]);
end
CompanionPageNumber:Hide();
GearManagerDialogPopup:SetParent(PaperDollFrame);

-- ---------------------------------------------------------------------------------------------------------------------
-- Look and layout
-- ---------------------------------------------------------------------------------------------------------------------

local function HideTextures (frame)
	for _, region in ipairs({ frame:GetRegions() }) do
		if ( region:GetObjectType() == "Texture" ) then
			region:SetTexture(nil);
			region:SetAlpha(0);
		end
	end
end

local function FlatTab (tab, left, top, right, bottom)
	for _, part in ipairs({ "LeftDisabled", "MiddleDisabled", "RightDisabled", "Left", "Middle", "Right", "HighlightTexture" }) do
		local texture = _G[tab:GetName()..part];
		if ( texture ) then
			texture:SetTexture(nil);
		end
	end
	local highlight = tab:GetHighlightTexture();
	if ( highlight ) then
		highlight:SetTexture(nil);
	end
	local back = CreateFrame("Frame", nil, tab);
	back:SetFrameLevel(max(tab:GetFrameLevel() - 1, 0));
	back:SetPoint("TOPLEFT", left, top);
	back:SetPoint("BOTTOMRIGHT", right, bottom);
	Flat(back, BG);
	tab:SetHitRectInsets(left, -right, -top, bottom);
end

local SLOTS = { "Head", "Neck", "Shoulder", "Back", "Chest", "Shirt", "Tabard", "Wrist", "Hands", "Waist", "Legs", "Feet",
	"Finger0", "Finger1", "Trinket0", "Trinket1", "MainHand", "SecondaryHand", "Ranged", "Ammo" };
local flatSlots = {};

local function SlotBorder (slot)
	if ( flatSlots[slot] ) then
		local quality = GetInventoryItemTexture("player", slot:GetID()) and GetInventoryItemQuality("player", slot:GetID());
		if ( quality ) then
			local r, g, b = GetItemQualityColor(quality);
			slot:SetBackdropBorderColor(r, g, b, 1);
		else
			slot:SetBackdropBorderColor(unpack(BORDER));
		end
	end
end

-- The flat look for a window ElvUI does not skin: no window art, a dark panel, flat tabs and item slots.
local function SkinWindow ()
	Flat(panel, BG);
	for _, name in ipairs({ "CharacterFrame", "PaperDollFrame", "PetPaperDollFrame", "PetPaperDollFrameCompanionFrame",
			"ReputationFrame", "SkillFrame", "TokenFrame", "ReputationListScrollFrame", "SkillListScrollFrame",
			"SkillDetailScrollFrame", "SkillFrameExpandButtonFrame", "GearManagerDialogPopup", "GearManagerDialogPopupScrollFrame" }) do
		if ( _G[name] ) then
			HideTextures(_G[name]);
		end
	end
	for _, page in ipairs({ PetPaperDollFramePetFrame, companions, ReputationFrame, SkillFrame, TokenFrame }) do
		HitRect(page, NARROW);
	end
	for i = 1, 5 do
		FlatTab(_G["CharacterFrameTab"..i], 10, -1, -10, 3);
	end
	for i = 1, 3 do
		FlatTab(_G["PetPaperDollFrameTab"..i], 2, -7, -1, -1);
	end
	if ( TokenFrame ) then			-- it has a second close button of its own
		for _, child in ipairs({ TokenFrame:GetChildren() }) do
			if ( child:GetObjectType() == "Button" and not child:GetName() ) then
				child:Hide();
			end
		end
	end
	for _, bar in ipairs(scrollBars) do
		for _, part in ipairs({ "Top", "Middle", "Bottom" }) do
			local texture = _G[bar:GetName()..part];
			if ( texture ) then
				texture:SetTexture(nil);
			end
		end
	end

	for _, name in ipairs(SLOTS) do
		local slot = _G["Character"..name.."Slot"];
		local icon = _G["Character"..name.."SlotIconTexture"];
		for _, region in ipairs({ slot:GetRegions() }) do		-- what is left: icon, hover, pushed, "ignored" mark
			if ( region:GetObjectType() == "Texture" and (region == slot:GetNormalTexture() or not (region:GetName()
				or region == slot.ignoreTexture
				or region == slot:GetHighlightTexture() or region == slot:GetPushedTexture())) ) then
				region:SetAlpha(0);
			end
		end
		icon:SetTexCoord(0.08, 0.92, 0.08, 0.92);
		Inset(icon, slot);
		Flat(slot, BOX_BG);
		flatSlots[slot] = true;
		SlotBorder(slot);
		slot:SetFrameLevel(PaperDollFrame:GetFrameLevel() + 2);
	end
	Place(CharacterHeadSlot, "TOPLEFT", PaperDollFrame, "TOPLEFT", 19, -76);
	Place(CharacterHandsSlot, "TOPLEFT", PaperDollFrame, "TOPLEFT", 307, -76);
	Place(CharacterMainHandSlot, "TOPLEFT", PaperDollFrame, "BOTTOMLEFT", 110, 131);
	hooksecurefunc("PaperDollItemSlotButton_Update", SlotBorder);

	local popup = CreateFrame("Frame", nil, GearManagerDialogPopup);
	popup:SetFrameLevel(GearManagerDialogPopup:GetFrameLevel());
	popup:SetPoint("TOPLEFT", 5, -10);
	popup:SetPoint("BOTTOMRIGHT", -39, 8);
	popup:EnableMouse(true);
	Flat(popup, BG);

	PetPaperDollPetInfo:SetFrameLevel(PetModelFrame:GetFrameLevel() + 2);
	for _, region in ipairs({ PetPaperDollFrameExpBar:GetRegions() }) do
		if ( region:GetObjectType() == "Texture" and region ~= PetPaperDollFrameExpBar:GetStatusBarTexture() ) then
			region:SetAlpha(0);
		end
	end
	local exp = CreateFrame("Frame", nil, PetPaperDollFramePetFrame);
	exp:SetFrameLevel(max(PetPaperDollFrameExpBar:GetFrameLevel() - 1, 0));
	exp:SetPoint("TOPLEFT", PetPaperDollFrameExpBar, "TOPLEFT", -1, 1);
	exp:SetPoint("BOTTOMRIGHT", PetPaperDollFrameExpBar, "BOTTOMRIGHT", 1, -1);
	Flat(exp, BOX_BG);

	local texture = arrow:CreateTexture(nil, "ARTWORK");
	texture:SetPoint("TOPLEFT", -3, 3);
	texture:SetPoint("BOTTOMRIGHT", 3, -3);
	arrow:SetHighlightTexture("Interface\\Buttons\\UI-Common-MouseHilight", "ADD");
	arrow.SetDirection = function(direction)
		texture:SetTexture("Interface\\Buttons\\UI-SpellbookIcon-"..(direction == "left" and "Prev" or "Next").."Page-Up");
	end
end

-- ElvUI has skinned the window: put its backdrop on our panel and borrow its colours, scroll bars and arrow.
local function UseElvUI (E)
	local S = E:GetModule("Skins");
	CharacterFrame.backdrop:ClearAllPoints();
	CharacterFrame.backdrop:SetAllPoints(panel);
	BOX_BG, BORDER, ACCENT = E.media.backdropcolor, E.media.bordercolor, E.media.rgbvaluecolor;
	for _, box in ipairs(boxes) do
		Flat(box, BOX_BG);
	end
	for _, bar in ipairs(scrollBars) do
		S:HandleScrollBar(bar);
	end
	S:HandleNextPrevButton(arrow);
	arrow:SetWidth(19);
	arrow:SetHeight(19);
	arrow.SetDirection = function(direction)
		S:SetNextPrevButtonDirection(arrow, direction);
	end
end

local function Layout ()
	local E = ElvUI and ElvUI[1];
	local skins = E and E.private and E.private.skins and E.private.skins.blizzard;
	if ( skins and skins.enable and skins.character and CharacterFrame.backdrop ) then
		UseElvUI(E);
	else
		SkinWindow();
	end

	SetCVar("equipmentManager", 1);
	Place(CharacterFrameCloseButton, "CENTER", panel, "TOPRIGHT", -12, -13);
	Place(CharacterNameFrame, "CENTER", panel, "CENTER", 6, 200);
	Place(CharacterLevelText, "TOP", CharacterNameText, "BOTTOM", 0, -6);
	Place(PetNameText, "CENTER", panel, "CENTER", 0, 200);
	Place(PetLevelText, "TOP", panel, "TOP", 0, -20);
	Place(GearManagerDialogPopup, "BOTTOMLEFT", panel, "BOTTOMRIGHT", -6, -8);

	Place(CharacterModelFrame, "TOPLEFT", PaperDollFrame, "TOPLEFT", 63, -76);
	CharacterModelFrame:SetWidth(237);
	CharacterModelFrame:SetHeight(324);
	Place(PetModelFrame, "TOPLEFT", PetPaperDollFrame, "TOPLEFT", 19, -76);
	PetModelFrame:SetWidth(325);
	PetModelFrame:SetHeight(324);
	Place(PetModelFrameRotateLeftButton, "TOPLEFT", PetPaperDollFrame, "TOPLEFT", 23, -80);
	PetPaperDollFrameExpBar:SetWidth(297);		-- clear of the arrow
	Place(PetPaperDollFrameExpBar, "BOTTOMLEFT", PetPaperDollFrame, "BOTTOMLEFT", 20, 88);

	Place(CompanionModelFrame, "TOPLEFT", PetPaperDollFrame, "TOPLEFT", 19, -76);
	CompanionModelFrame:SetWidth(325);
	CompanionModelFrame:SetHeight(352);
	Place(CompanionModelFrameRotateLeftButton, "TOPLEFT", PetPaperDollFrame, "TOPLEFT", 23, -80);
	CompanionSelectedName:SetParent(CompanionModelFrame);
	Place(CompanionSelectedName, "BOTTOM", CompanionModelFrame, "BOTTOM", 0, 10);
	CompanionSelectedName:SetTextColor(1, 1, 1);

	Refresh();
end

panel:RegisterEvent("PLAYER_ENTERING_WORLD");
panel:SetScript("OnEvent", function(self)
	self:UnregisterEvent("PLAYER_ENTERING_WORLD");
	Layout();
end);
